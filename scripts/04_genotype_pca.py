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
        "--outdir", required=True, help="Output directory for TRACE results"
    )
    parser.add_argument(
        "--threads", type=int, default=1, help="Number of threads to use"
    )
    # parser.add_argument(
    #     "--ref-geno",
    #     type=lambda x: validate_file(x, "--ref-geno"),
    #     required=True,
    #     help="Path to the trace reference file in .geno format, a corresponding .site file must be present in the same directory",
    # )
    parser.add_argument(
        "--ref-coord",
        type=lambda x: validate_file(x, "--ref-coord"),
        required=True,
        help="Path to the trace coordinate file",
    )

    return parser.parse_args()


def combine_chromosomes(pruned_vcf, prefix, outdir, threads):
    """combine the pruned individual chromosome vcfs into a single vcf including all chromosomes

    Args:
        pruned_vcf (str): path to folder containing individual chromosome pruned and raf filtered vcf files
        prefix (str): file prefix for individidual chromosome vcf.gz files, eg "sample" for sample.vcf.gz   
        outdir (str): output directory for all-chromosome-combined vcf
        threads (int): number of threads to use
    """

    print("🧬 Concatenating pruned single-chromosome sample VCF files ... ")

    # make directory for merged output
    merged_vcf_dir = f"{outdir}/merged"
    os.makedirs(merged_vcf_dir, exist_ok=True)

    # generate list of input file paths
    chrom_list = [f"chr{i}" for i in range(1, 23)]
    vcf_list = [
        f"{pruned_vcf}/{chrom}/{prefix}.vcf.gz"
        for chrom in chrom_list
    ]

    # combine the chromosome vcfs into 1 file
    concat_cmd = f"bcftools concat {' '.join(vcf_list)} --threads {threads} -Oz -o {merged_vcf_dir}/{prefix}.vcf.gz"
    run_subprocess(concat_cmd, step_name="Concatenating individual chromosome vcfs")


def vcf_to_geno(outdir, prefix):
    """convert vcf to geno format for input into trace, wrapper around vcf2geno script from LASER

    Args:
        outdir (str): output directory path
        prefix (str): prefix for the vcf file to convert to geno format, eg "sample" for sample.vcf.gz 
    """

    vcf2geno_path = "/LASER-2.04/vcf2geno/vcf2geno"  # path to the LASER script - may need to update when switch to docker
    vcf = f"{outdir}/merged/{prefix}.vcf.gz"  # input file
    geno = f"{outdir}/trace/{prefix}"  # output location

    os.makedirs(f"{outdir}/trace", exist_ok=True)  # make outdir
    vcf2geno_cmd = f"{vcf2geno_path} --inVcf {vcf} --out {geno}"
    run_subprocess(vcf2geno_cmd, step_name="Converting VCF to geno format for trace")


def trace(ref_prefix, sample_prefix, ref_coord, outdir, threads):

    # TODO: check if site file is present in same directory as geno file? maybe trace already does this?

    trace_path = (
        "/LASER-2.04/trace"  # path to the trace script in singularity/docker img
    )
    samp_geno_file = f"{outdir}/trace/{sample_prefix}.geno"
    ref_geno_file = f"{outdir}/trace/{ref_prefix}.geno"

    trace_output = f"{outdir}/trace/superpop_pc10"
    os.makedirs(trace_output, exist_ok=True)

    trace_cmd = f"{trace_path} -s {samp_geno_file} \
                        -g {ref_geno_file} \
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
    
    # combine chromosomes for sample data 
    combine_chromosomes(
        pruned_vcf=args.pruned_vcf, outdir=args.outdir, prefix="cellSNP.cells.phased.filtered.info.raf.pruned",threads=args.threads
    )

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    print(f"⏰ combine chromosomes for sample finished in {elapsed}")
    # combine chromosomes for reference data
    combine_chromosomes(
        pruned_vcf=args.pruned_vcf, outdir=args.outdir, prefix="ref_pruned",threads=args.threads
    )

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    print(f"⏰ combine chromosomes for sample finished in {elapsed}")

    # filter_raf(min_raf=args.min_raf, outdir=args.outdir, threads=args.threads)

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    print(f"⏰ Filter RAF finished in {elapsed}")

    # run vcf2geno on the merged sample vcf
    vcf_to_geno(outdir=args.outdir, prefix = "cellSNP.cells.phased.filtered.info.raf.pruned")

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    print(f"⏰ VCF to geno (sample) finished in {elapsed}")
    
    # run vcf2geno on the merged reference vcf 
    vcf_to_geno(outdir=args.outdir, prefix = "ref_pruned")

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    print(f"⏰ VCF to geno (reference) finished in {elapsed}")

    trace(
        ref_prefix="ref_pruned",
        sample_prefix="cellSNP.cells.phased.filtered.info.raf.pruned",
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
