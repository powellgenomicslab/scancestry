"""Black-box tests for scancestry.sh: CLI validation and stage sequencing.

The stage-failure test uses real cellsnp-lite with a deliberately invalid
reference VCF to force a genuine stage-1 failure (same "real tool, bad
input" style as test_tool_error_propagation.py / test_estimate_admixture.py,
rather than mocking python/Rscript). Fails when cellsnp-lite/samtools are
absent -- these are expected to run inside the scancestry container.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCANCESTRY_SH = REPO_ROOT / "scripts" / "scancestry.sh"

REQUIRED_TOOLS = ["samtools", "cellsnp-lite"]

# Files scancestry.sh only ever existence-checks before stage 1 runs; content
# is irrelevant here since the pipeline never reaches the stages that read
# them (it's expected to stop at stage 1).
PLACEHOLDER_REF_FILES = [
    "chr_vcf_locations_cellsnplite_chr.csv",
    "chr_vcf_locations_glimpse.csv",
    "glimpse_chunks.csv",
    "gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.vcf.gz",
    "gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord",
    "gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno",
    "gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq",
    "gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd",
    "ref_ancestries_dt.csv",
]


def _tool_available(tool):
    return shutil.which(tool) is not None


def _run_scancestry(args):
    return subprocess.run(
        ["bash", str(SCANCESTRY_SH), *args],
        capture_output=True,
        text=True,
    )


@pytest.fixture
def ref_data_dir(tmp_path):
    ref_dir = tmp_path / "ref_data"
    ref_dir.mkdir()
    for name in PLACEHOLDER_REF_FILES:
        (ref_dir / name).touch()

    # Real but content-invalid VCF for chr1 -- cellsnp-lite will genuinely
    # reject this as "not detected as bcf or vcf format".
    bad_vcf = tmp_path / "bad_chr1.vcf"
    bad_vcf.touch()
    (ref_dir / "chr_vcf_locations_cellsnplite_non_chr.csv").write_text(
        f"chr1,{bad_vcf}\n"
    )
    return ref_dir


@pytest.fixture
def bam_file(tmp_path):
    """Header-only BAM (no aligned reads), ENSEMBL/NCBI ('1', not 'chr1')
    notation -- enough for scancestry.sh's own @SQ-header detection to pass;
    no read data is needed since the run is expected to fail downstream at
    cellsnp-lite's VCF parsing, not at read-level processing."""
    assert _tool_available("samtools"), "samtools not found"
    bam = tmp_path / "minimal.bam"
    subprocess.run(
        r"printf '@HD\tVN:1.6\tSO:coordinate\n@SQ\tSN:1\tLN:1000\n' "
        f"| samtools view -bS - > {bam}",
        shell=True,
        check=True,
    )
    subprocess.run(["samtools", "index", str(bam)], check=True)
    return bam


def test_no_args_shows_help_and_exits_nonzero():
    result = _run_scancestry([])
    assert result.returncode == 1
    assert "Usage:" in result.stdout


def test_missing_bam_arg_shows_help(ref_data_dir, tmp_path):
    result = _run_scancestry(
        ["--reference", str(ref_data_dir), "--output", str(tmp_path / "out")]
    )
    assert result.returncode == 1
    assert "--bam argument is required" in result.stdout
    assert "Required Arguments:" in result.stdout


def test_stage1_failure_stops_pipeline_before_stage2(ref_data_dir, bam_file, tmp_path):
    for tool in REQUIRED_TOOLS:
        assert _tool_available(tool), f"{tool} not found"

    result = _run_scancestry(
        [
            "--bam", str(bam_file),
            "--reference", str(ref_data_dir),
            "--output", str(tmp_path / "out"),
            "--threads", "1",
        ]
    )

    assert result.returncode == 1
    assert "Stage 1 (cellsnp-lite SNP calling) failed" in result.stdout
    # 01_call_snp.py's chromosome loop only logs "Processed <chrom> result"
    # after successfully fetching a worker's result; a genuinely failed
    # chromosome should never reach that line.
    assert "Processed chr1" not in result.stdout
    assert "Running stage 2" not in result.stdout
