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
    validate_chr,
    run_subprocess,
    get_chr_vcfs,
    log_function,
)
from timeit import default_timer as timer
import datetime
from logger import logger as log

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Wrapper for execution of Cellsnp-lite: calls SNPs from a 10x BAM file. \nIf you use cellSNP-lite, please consider citing Huang et al. (https://doi.org/10.1093/bioinformatics/btab358)."
    )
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
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging verbosity (default: INFO)",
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
    nomenclature_header = subprocess.run(cmd, shell=True, check=True, text=True, capture_output=True)

    cmd = f"samtools view {bam} | head -n 1 | awk '{{print $3}}'"
    nomenclature_bam = subprocess.run(cmd, shell=True, check=True, text=True, capture_output=True)

    if nomenclature_header.returncode != 0 or nomenclature_bam.returncode != 0:
        log.error(f"❌ Could not determine chromosome nomenclature for --bam: {bam}")
        sys.exit(1)

    if (nomenclature_header.stdout.startswith("chr") and not nomenclature_bam.stdout.startswith("chr")) or (not nomenclature_header.stdout.startswith("chr") and nomenclature_bam.stdout.startswith("chr"))  :
        log.error("❌ Chromosome notation for BAM alignments does not match BAM header")
        sys.exit(1)

    else:
        if nomenclature_header.stdout.startswith("chr") and nomenclature_bam.stdout.startswith("chr"):
            log.debug("BAM file is using UCSC (chr) notation")
            return "UCSC"
        else:
            log.debug("BAM file is using ENSEMBL/NCBI (non-chr) notation")
            return "ENSEMBL/NCBI"


# create a function that returns the chromosome annotation style for a VCF file - either "UCSC" or "ENSEMBL/NCBI", using bcftools and run_subprocess
def get_vcf_chr_annotation_style(vcf):
    """Get the chromosome annotation style from the VCF header.

    Args:
        vcf (str): Path to input VCF file.

    Returns:
        str: "UCSC" or "ENSEMBL/NCBI" based on the chromosome naming convention.
    """
    cmd = f"bcftools view -h {vcf} | grep '^##contig=' | head -n 1 | awk -F '[<,>]' '{{print $2}}' | awk -F '=' '{{print $2}}'"
    # cmd = f"bcftools view -h {vcf} | grep '^##contig=' | head -n 1 | awk -F '[<,>]' '{{print $2}}' | awk -F '=' '{{print $1}}'" # test error handling with this
    nomenclature = subprocess.run(cmd, shell=True, check=True, text=True, capture_output=True)
    if nomenclature.returncode != 0:
        log.error(f"❌ Could not determine chromosome nomenclature for --vcf: {vcf}")
        sys.exit(1)
    else:
        if nomenclature.stdout.startswith("chr"):
            log.debug("VCF file is using UCSC (chr) notation")
            return "UCSC"
        else:
            log.debug("VCF file is using ENSEMBL/NCBI (non-chr) notation")
            return "ENSEMBL/NCBI"


@log_function
def check_chr_anno(bam, vcf):
    """check that chr annotation matches for the input VCF and BAM

    Args:
        bam (str): path to input bam file
        vcf (str): path to input vcf file (for a single chromosome)
    """
    log.debug("Checking genome nomenclature for vcf and bam files.")
    # compare_vcf_bam_script = "/scancestry/scripts/compare_vcf_bam_genome.sh"
    # compare_cmd = f"{compare_vcf_bam_script} {bam} {vcf}"
    # return_code = subprocess.run(compare_cmd, shell=True).returncode

    bam_anno = get_bam_chr_annotation_style(bam)
    vcf_anno = get_vcf_chr_annotation_style(vcf)

    if bam_anno != vcf_anno:
        log.error("❌ Chromosome nomenclature for --vcf and --bam does not match")
        sys.exit(1)
    else:
        log.debug("✅ Chromosome nomenclature matches for vcf and bam!")

    return bam_anno, vcf_anno


@log_function
def call_snps(bam, vcf, outdir, chrom):

    log.debug("🏃 Running cellsnp-lite SNP calling...")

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

    log.debug("📁 Indexing cellsnp-lite output vcf...")
    index_cmd = f"tabix -p vcf {outdir}/{chrom}/cellSNP.cells.vcf.gz"
    run_subprocess(index_cmd, "Indexing cellsnp-lite output vcf")

    log.debug("🧹 Cleaning up temporary files...")
    temp_files = [
        f"{outdir}/{chrom}/cellSNP.base.vcf.gz",
        f"{outdir}/{chrom}/cellSNP.samples.tsv",
        f"{outdir}/{chrom}/cellSNP.tag.AD.mtx",
        f"{outdir}/{chrom}/cellSNP.tag.DP.mtx",
        f"{outdir}/{chrom}/cellSNP.tag.OTH.mtx",
    ]

    for file in temp_files:
        if os.path.exists(file):
            os.remove(file)
            log.debug(f"🧹 Removed cellsnp output file: {file}")


@log_function
def call_chromosome_snps(bam, vcf, outdir, chrom):
    """Wrapper function to call SNPs for a specific chromosome. First checks the chromosome annotation matches for the reference VCF and input BAM, then calls SNPs.

    Args:
        bam (str): Path to input BAM file.
        vcf (str): Path to input VCF file for the chromosome.
        outdir (str): Output directory.
        chrom (str): Chromosome name.
    """
    log.debug(f"🔍 Checking chromosome annotation for {chrom}...")
    bam_anno, vcf_anno = check_chr_anno(bam, vcf)
    log.debug(f"📞 Calling SNPs for {chrom}...")
    call_snps(bam, vcf, outdir, chrom)
    log.debug(f"📞  SNP calling for {chrom} completed.")

    # Handle 'non-chr' style chromosome names
    if bam_anno == "ENSEMBL/NCBI":
        log.debug("🔃 Converting chromosome name to UCSC 'chr' style for output VCF...")

        # TODO might be cleaner to just include this in the singularity image rather than manually create the extra file every time
        make_chrom_map_cmd = f'echo -e "1\tchr1\n2\tchr2\n3\tchr3\n4\tchr4\n5\tchr5\n6\tchr6\n7\tchr7\n8\tchr8\n9\tchr9\n10\tchr10\n11\tchr11\n12\tchr12\n13\tchr13\n14\tchr14\n15\tchr15\n16\tchr16\n17\tchr17\n18\tchr18\n19\tchr19\n20\tchr20\n21\tchr21\n22\tchr22\nX\tchrX\nY\tchrY\nM\tchrM\nMT\tchrM" > {outdir}/{chrom}/chr_mapping.txt'

        # convert chromosome name to UCSC "chr" style
        run_subprocess(make_chrom_map_cmd, "Creating chromosome mapping file")
        rename_chrs_cmd = f"bcftools annotate --rename-chrs {outdir}/{chrom}/chr_mapping.txt {outdir}/{chrom}/cellSNP.cells.vcf.gz | bgzip -c > {outdir}/{chrom}/cellSNP.cells.temp.vcf.gz"
        run_subprocess(rename_chrs_cmd, "Renaming chromosomes in output VCF")
        os.remove(f"{outdir}/{chrom}/cellSNP.cells.vcf.gz")  # remove the old file
        os.rename(
            f"{outdir}/{chrom}/cellSNP.cells.temp.vcf.gz",
            f"{outdir}/{chrom}/cellSNP.cells.vcf.gz",  # replace it with the renamed one
        )

        os.remove(f"{outdir}/{chrom}/chr_mapping.txt")

        log.debug("📁 Indexing renamed-chrs cellsnp-lite output vcf...")
        index_cmd = f"tabix -f -p vcf {outdir}/{chrom}/cellSNP.cells.vcf.gz"
        run_subprocess(index_cmd, "Indexing renamed-chrs cellsnp-lite output vcf")

    else:
        log.debug("✅ Input BAM file is already in UCSC 'chr' style, no conversion needed.")
        # just copy the output VCF to the final name

    if not os.path.exists(f"{outdir}/{chrom}/cellSNP.cells.vcf.gz"):
        raise FileNotFoundError(
            f"Output VCF file {outdir}/{chrom}/cellSNP.cells.vcf.gz not found. Cellsnp-lite may have failed for {chrom}."
        )
    else:
        return "Success!"  # return the path to the output VCF


def main():
    start = timer()

    args = parse_arguments()
    log.setLevel(args.log_level)

    # check that the input bam file is indexed
    check_bam_indexed(args.bam)

    # chrom_list = [f'chr{i}' for i in range(1, 23)] replace this with keys in chrom dictionary
    vcf_path_dict = get_chr_vcfs(args.vcf_csv)

    with ProcessPoolExecutor(max_workers=args.threads) as executor:

        results = executor.map(
            call_chromosome_snps,
            repeat(args.bam),
            vcf_path_dict.values(),
            repeat(args.outdir),
            vcf_path_dict.keys(),
        )

        # this is kind of hacky way to ensure the errors are printed to the log
        # processpoolexecutor docs: If a fn call raises an exception, then that exception will be raised when its value is retrieved from the iterator
        # This helps to ensure exceptions are raised, and errors within the child processes are printed to the stderr/stdout

        for i, result in enumerate(results):
            chromosome = list(vcf_path_dict.keys())[i]
            try:
                log.info(f"✅ Processed {chromosome} result: {result}")
            except Exception as e:
                log.error(f"❌ Error processing {chromosome}: {e}")

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    log.info(f"⏰ Calling SNPs finished in {elapsed}")


if __name__ == "__main__":
    main()
