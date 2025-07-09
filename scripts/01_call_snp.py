# Call SNPs from BAM file using Cellsnplite
import argparse
import subprocess
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from utility_functions import (
    validate_file,
    validate_directory,
    make_outdir,
    validate_chr,
    run_subprocess,
    get_chr_vcfs,
    log_function,
)
from timeit import default_timer as timer
import datetime


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Wrapper for execution of Cellsnp-lite: calls SNPs from a 10x BAM file. \nIf you use cellSNP-lite, please consider citing Huang et al. (https://doi.org/10.1093/bioinformatics/btab358)."
    )
    # TODO: description = add reference

    parser.add_argument(
        "--bam",
        required=True,
        type=lambda x: validate_file(x, "--bam"),
        help="Input cellranger bam",
    )
    parser.add_argument(
        "--vcf-csv",
        required=True,
        type=lambda x: validate_file(x, "--vcf-csv"),
        help='Path to reference vcf csv, should be a csv containing 2 columns; column one should contain chromosome number (eg. "chr1" style notation), column two should contain the path to the corresponding reference VCF file for that chromosome containing candidate SNPs',
    )
    parser.add_argument("--outdir", required=True, help="Output directory")
    parser.add_argument(
        "--threads", type=int, default=1, help="Number of threads to use"
    )

    return parser.parse_args()


def check_bam_indexed(bam):
    """Check if the input .bam or .cram file is indexed.

    Args:
        bam (str): Path to input BAM or CRAM file.

    Raises:
        FileNotFoundError: If the corresponding index file is missing.
    """
    if bam.endswith(".bam"):
        index_exists = os.path.exists(f"{bam}.bai")
    elif bam.endswith(".cram"):
        index_exists = os.path.exists(f"{bam}.crai")
    else:
        raise ValueError(f"Unsupported file format: {bam}")

    if not index_exists:
        raise FileNotFoundError(f"Missing index for input file: {bam}")


def get_bam_chr_annotation_style(bam):
    """Get the chromosome annotation style from the BAM header.

    Args:
        bam (str): Path to input BAM file.

    Returns:
        str: "UCSC" or "ENSEMBL/NCBI" based on the chromosome naming convention.
    """
    cmd = f"samtools view -H {bam} | grep '^@SQ' | head -n 1 | awk '{{print $2}}' | cut -d ':' -f 2"
    # result = run_subprocess(cmd, "Getting chromosome annotation style")
    result = subprocess.run(cmd, shell=True, check=True, text=True, capture_output=True)
    if result.returncode != 0:
        sys.exit(f"❌ Could not determine chromosome nomenclature for --bam: {bam}")
    else:
        if result.stdout.startswith("chr"):
            print("BAM file is using UCSC (chr) notation")
            return "UCSC"
        else:
            print("BAM file is using ENSEMBL/NCBI (non-chr) notation")
            return "ENSEMBL/NCBI"


# create a function that returns the chromosome annotation style for a VCF file - either "UCSC" or "ENSEMBL/NCBI", using bcftools and run_subprocess
def get_vcf_chr_annotation_style(vcf):
    """Get the chromosome annotation style from the VCF header.

    Args:
        vcf (str): Path to input VCF file.

    Returns:
        str: "UCSC" or "ENSEMBL/NCBI" based on the chromosome naming convention.
    """
    cmd = f"bcftools view -h {vcf} | grep '^##contig=' | head -n 1 | awk -F '=' '{{print $2}}' | cut -d ',' -f 1"
    result = subprocess.run(cmd, shell=True, check=True, text=True, capture_output=True)
    if result.returncode != 0:
        sys.exit(f"❌ Could not determine chromosome nomenclature for --vcf: {vcf}")
    else:
        if result.stdout.startswith("chr"):
            print("VCF file is using UCSC (chr) notation")
            return "UCSC"
        else:
            print("VCF file is using ENSEMBL/NCBI (non-chr) notation")
            return "ENSEMBL/NCBI"


@log_function
def check_chr_anno(bam, vcf):
    """check that chr annotation matches for the input VCF and BAM

    Args:
        bam (str): path to input bam file
        vcf (str): path to input vcf file (for a single chromosome)
    """
    print("Checking genome nomenclature for vcf and bam files.")
    # compare_vcf_bam_script = "/scancestry/scripts/compare_vcf_bam_genome.sh"
    # compare_cmd = f"{compare_vcf_bam_script} {bam} {vcf}"
    # return_code = subprocess.run(compare_cmd, shell=True).returncode

    bam_anno = get_bam_chr_annotation_style(bam)
    vcf_anno = get_vcf_chr_annotation_style(vcf)

    if bam_anno != vcf_anno:
        sys.exit("❌ Chromosome nomenclature for --vcf and --bam does not match")
    else:
        print("✅ Chromosome nomenclature matches for vcf and bam!")

    return bam_anno, vcf_anno


@log_function
def call_snps(bam, vcf, outdir, chrom):

    print("🏃 Running cellsnp-lite SNP calling...")

    # make the output directories if they don't already exist
    os.makedirs(f"{outdir}/{chrom}", exist_ok=True)

    # cellsnp-lite command
    cellsnp_cmd = f"cellsnp-lite -s {bam} \
        -O {outdir}/{chrom} \
        -T {vcf} \
        -p 20 \
        --minMAF 0 \
        --minCOUNT 1 \
        --gzip \
        --genotype \
        --chrom {chrom} \
        --UMItag None \
        --cellTAG None"

    run_subprocess(cellsnp_cmd, "Calling SNPs with cellsnp-lite")

    print("📁 Indexing cellsnp-lite output vcf...")
    index_cmd = f"tabix -p vcf {outdir}/{chrom}/cellSNP.cells.vcf.gz"
    run_subprocess(index_cmd, "Indexing cellsnp-lite output vcf")


def main():
    start = timer()

    args = parse_arguments()

    # check that the input bam file is indexed
    check_bam_indexed(args.bam)

    # chrom_list = [f'chr{i}' for i in range(1, 23)] replace this with keys in chrom dictionary
    vcf_path_dict = get_chr_vcfs(args.vcf_csv)

    with ProcessPoolExecutor(max_workers=args.threads) as executor:

        executor.map(check_chr_anno, repeat(args.bam), vcf_path_dict.values())

        executor.map(
            call_snps,
            repeat(args.bam),
            vcf_path_dict.values(),
            repeat(args.outdir),
            vcf_path_dict.keys(),
        )

        # may be slightly cleaner to just map over the dict.keys, provide the dict as an argument, and subset out the corresponding value within each function

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    print(f"⏰ Calling SNPs finished in {elapsed}")


if __name__ == "__main__":
    main()
