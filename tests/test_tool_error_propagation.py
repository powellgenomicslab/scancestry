"""Per-tool error-propagation tests. Invoke each bash tool with input that
makes it exit non-zero; assert that `run_subprocess` surfaces this as a
non-zero `SystemExit` and logs the step name. Fails when a tool
is absent — these are expected to run inside the scancestry container.
"""
import os
import shutil

import pytest

from utility_functions import run_subprocess


TOOL_FAILURE_CASES = [
    (
        "samtools",
        "samtools view /nonexistent-file-xyz.bam",
        "samtools bad BAM",
    ),
    (
        "bcftools",
        "bcftools view /nonexistent-file-xyz.vcf.gz",
        "bcftools bad VCF",
    ),
    (
        "tabix",
        "tabix -p vcf /nonexistent-file-xyz.vcf.gz",
        "tabix bad VCF",
    ),
    (
        "bgzip",
        "bgzip /nonexistent-file-xyz.file",
        "bgzip bad file",
    ),
    (
        "cellsnp-lite",
        "cellsnp-lite -s /nonexistent-file-xyz.bam -O /tmp/scancestry_test "
        "-T /nonexistent-file-xyz.vcf --chrom chr1",
        "cellsnp-lite bad BAM",
    ),
    (
        "GLIMPSE_phase",
        "GLIMPSE_phase --input /nonexistent-file-xyz.vcf "
        "--reference /nonexistent-file-xyz.vcf "
        "--map /nonexistent-file-xyz.gmap "
        "--output /tmp/scancestry_test.bcf "
        "--input-region chr1:1-1000000 --output-region chr1:1-1000000",
        "GLIMPSE_phase bad input",
    ),
    (
        "GLIMPSE_ligate",
        "GLIMPSE_ligate --input /nonexistent-file-xyz.txt "
        "--output /tmp/scancestry_test.bcf",
        "GLIMPSE_ligate bad input",
    ),
    (
        "plink2",
        "plink2 --vcf /nonexistent-file-xyz.vcf.gz --out /tmp/scancestry_test",
        "plink2 bad VCF",
    ),
    (
        "/LASER-2.04/vcf2geno/vcf2geno",
        "/LASER-2.04/vcf2geno/vcf2geno --inVcf /nonexistent-file-xyz.vcf "
        "--out /tmp/scancestry_test",
        "vcf2geno bad VCF",
    ),
    (
        "/LASER-2.04/trace",
        "/LASER-2.04/trace -p /nonexistent-file-xyz.conf",
        "trace bad config",
    ),
    # fastNGSadmix exits 0 on bad args — see test_fastngsadmix_diagnostic_captured.
    # (
    #     "/fastNGSadmix/fastNGSadmix",
    #     "/fastNGSadmix/fastNGSadmix -likes /nonexistent-file-xyz.beagle "
    #     "-fname /nonexistent-file-xyz.frq "
    #     "-Nname /nonexistent-file-xyz.nInd "
    #     "-out /tmp/scancestry_test",
    #     "fastNGSadmix bad input",
    # ),
    (
        "perl",
        "perl /nonexistent-path/vcf2beagle_edited.pl --in=/foo --out=/bar",
        "perl bad script path",
    ),
]


def _tool_available(probe):
    if os.path.isabs(probe):
        return os.path.isfile(probe) and os.access(probe, os.X_OK)
    return shutil.which(probe) is not None


@pytest.mark.parametrize(
    "tool,cmd,step_name",
    TOOL_FAILURE_CASES,
    ids=[os.path.basename(case[0]) for case in TOOL_FAILURE_CASES],
)
def test_external_tool_failure_raises_systemexit(tool, cmd, step_name, caplog_scancestry):
    assert _tool_available(tool), f"{tool} not found"

    with pytest.raises(SystemExit) as excinfo:
        run_subprocess(cmd, step_name)

    assert excinfo.value.code != 0
    assert step_name in caplog_scancestry.text
    assert "failed" in caplog_scancestry.text.lower()


def test_fastngsadmix_diagnostic_captured(caplog_scancestry):
    tool = "/fastNGSadmix/fastNGSadmix"
    assert _tool_available(tool), f"{tool} not found"
    run_subprocess(
        f"{tool} -likes /nonexistent.beagle -fname /nonexistent.frq "
        f"-Nname /nonexistent.nInd -out /tmp/scancestry_test",
        "fastNGSadmix bad input",
    )
    assert "populations" in caplog_scancestry.text.lower()
