import argparse
import os
from utility_functions import (
    validate_file,
    validate_directory,
    make_outdir,
    run_subprocess,
)
from timeit import default_timer as timer
import datetime


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Wrapper for execution of trace: performs genotype PCA to estimate ancestry, applied to single cell data. \nIf you use trace, please consider citing Wang et al. (https://doi.org/10.1016/j.ajhg.2015.04.018)."
    )
    # TODO: description = 'Runs PCA projection as implemented through TRACE; reference ___ et al. nat methods 2016 '
    parser.add_argument(
        "--pruned-vcf",
        help="Input snps directory - corresponds to the pruning output directory containing LD-pruned VCFs",
    )
    parser.add_argument(
        "--min-raf",
        type=float,
        default=0.001,
        help="Minimum reference allele frequency to use for trace PCA projection",
    )
    parser.add_argument(
        "--outdir", required=True, help="Output directory for TRACE results"
    )
    parser.add_argument(
        "--threads", type=int, default=1, help="Number of threads to use"
    )
    parser.add_argument(
        "--ref-geno",
        type=lambda x: validate_file(x, "--ref-geno"),
        required=True,
        help="Path to the trace reference file in .geno format, a corresponding .site file must be present in the same directory",
    )
    parser.add_argument(
        "--ref-coord",
        type=lambda x: validate_file(x, "--ref-coord"),
        required=True,
        help="Path to the trace coordinate file",
    )

    return parser.parse_args()


# NOTE: maybe need to move this funtion to pruning script
def combine_chromosomes(pruned_vcf, outdir, threads):
    """combine the pruned individual chromosome vcfs into a single vcf including all chromosomes

    Args:
        pruned_vcf (str): path to folder containing individual chromosome vcf files
        outdir (str): output directory for all-chromosome-combined vcf
        threads (int): number of threads to use
    """

    print("🧬 Concatenating pruned single-chromosome VCF files ... ")

    # make directory for merged output
    merged_vcf_dir = f"{outdir}/merged"
    os.makedirs(merged_vcf_dir, exist_ok=True)

    # generate list of input file paths
    chrom_list = [f"chr{i}" for i in range(1, 23)]
    vcf_list = [
        f"{pruned_vcf}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz"
        for chrom in chrom_list
    ]

    # combine the chromosome vcfs into 1 file
    concat_cmd = f"bcftools concat {' '.join(vcf_list)} --threads {threads} -Oz -o {merged_vcf_dir}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz"
    run_subprocess(concat_cmd, step_name="Concatenating individual chromosome vcfs")


def filter_raf(min_raf, outdir, threads):
    """Filter vcf using a minimum reference allele frequency threshold

    Args:
        min_raf (float): Minimum reference allele frequency, SNPs with RAD below this threshold are removed
        outdir (str): output directory path
        threads (int): Number of threads to use
    """

    merged_vcf_dir = f"{outdir}/merged"

    # Generate path to the pruned cellSNP SNPs vcf
    pruned_vcf = f"{merged_vcf_dir}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz"

    filter_raf_cmd = f"bcftools filter -i 'RAF>{min_raf}' --threads {threads} -Oz -o {outdir}/merged/cellSNP.cells.phased.filtered.info.raf.pruned.vcf.gz {pruned_vcf}"
    run_subprocess(filter_raf_cmd, step_name=f"Filtering VCF on RAF > {min_raf}")

    tabix_cmd = f"tabix -p vcf {outdir}/merged/cellSNP.cells.phased.filtered.info.raf.pruned.vcf.gz"
    run_subprocess(tabix_cmd, step_name="Indexing RAF-filtered vcf")

    # file cleanup
    # if os.path.isfile(pruned_vcf):
    #     print(f"🧹Removing temporary file: {pruned_vcf}")
    #     os.remove(f"pruned_vcf")


def vcf_to_geno(outdir):
    """convert vcf to geno format for input into trace, wrapper around vcf2geno script from LASER

    Args:
        outdir (str): output directory path
    """

    vcf2geno_path = "/LASER-2.04/vcf2geno/vcf2geno"  # path to the LASER script - may need to update when switch to docker
    vcf_raf_filtered = f"{outdir}/merged/cellSNP.cells.phased.filtered.info.raf.pruned.vcf.gz"  # input file
    samp_geno = f"{outdir}/trace/sample"  # output location

    os.makedirs(f"{outdir}/trace", exist_ok=True)  # make outdir
    vcf2geno_cmd = f"{vcf2geno_path} --inVcf {vcf_raf_filtered} --out {samp_geno}"
    run_subprocess(vcf2geno_cmd, step_name="Converting VCF to geno format for trace")


def trace(ref_geno, ref_coord, outdir, threads):

    # TODO: check if site file is present in same directory as geno file? maybe trace already does this?

    trace_path = (
        "/LASER-2.04/trace"  # path to the trace script in singularity/docker img
    )
    samp_geno_file = f"{outdir}/trace/sample.geno"

    trace_output = f"{outdir}/trace/superpop_pc10"
    os.makedirs(f"{outdir}/trace/superpop_pc10", exist_ok=True)

    trace_cmd = f"{trace_path} -s {samp_geno_file} \
                        -g {ref_geno} \
                        -c {ref_coord} \
                        -o {trace_output} \
                        -K 10 \
                        -k 10 \
                        -nt {threads} "

    run_subprocess(
        trace_cmd, step_name="Running trace to estimate ancestry PCA coordinates"
    )


def main():
    start = timer()

    args = parse_arguments()
    os.makedirs(args.outdir, exist_ok=True)
    combine_chromosomes(
        pruned_vcf=args.pruned_vcf, outdir=args.outdir, threads=args.threads
    )
    filter_raf(min_raf=args.min_raf, outdir=args.outdir, threads=args.threads)
    vcf_to_geno(outdir=args.outdir)
    trace(
        ref_geno=args.ref_geno,
        ref_coord=args.ref_coord,
        outdir=args.outdir,
        threads=args.threads,
    )

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    print(f"⏰ Trace PCA finished in {elapsed}")


if __name__ == "__main__":
    main()
