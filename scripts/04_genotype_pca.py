import argparse
import subprocess
import os
import sys
from utility_functions import validate_file, validate_directory, make_outdir, run_subprocess


def parse_arguments():
    parser = argparse.ArgumentParser(
        description='Wrapper for execution of TRACE: performs genotype PCA to estimate ancestry, applied to single cell data.')
    
    parser.add_argument('--pruned-vcf', 
        help='Input snps directory - corresponds to the pruning output directory containing LD-pruned VCFs')
    parser.add_argument('--min-raf', type=float, default=0.001,
        help='Minimum reference allele frequency to use for TRACE PCA projection')
    parser.add_argument('--outdir', required=True, 
        help='Output directory for TRACE results')
    parser.add_argument('--threads', type=int, default=1,
        help='Number of threads to use')

    return parser.parse_args()

def combine_chromosomes(pruned_vcf, outdir, threads):
    """ combine the pruned individual chromosome vcfs into a single vcf including all chromosomes 

    Args:
        pruned_vcf (str): path to folder containing individual chromosome vcf files 
        outdir (str): output directory for all-chromosome-combined vcf
        threads (int): number of threads to use 
    """

    # make directory for merged output
    merged_vcf_dir = f"{outdir}/merged"
    os.makedirs(merged_vcf_dir, exist_ok=True)

    # generate list of input file paths 
    chromlist = ["chr" + str(i) for i in range(1,23)]
    vcf_list = [f"{pruned_vcf}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz" for chrom in chromlist]
    
    # combine the chromosome vcfs into 1 file 
    concat_cmd = f"bcftools concat {' '.join(vcf_list)} -Oz -o {merged_vcf_dir}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz --threads {threads}"
    run_subprocess(concat_cmd, step_name = "Concatenating individual chromosome vcfs")

# def filter_raf(pruned_vcf, min_raf, chrom, outdir, threads):

#     # Generate path to the pruned cellSNP SNPs vcf 
#     pruned_vcf = f"{pruned_vcf}/{chrom}/cellSNP.cells.phased.fitered.info.pruned.vcf.gz

#     filter_raf_cmd = f"bcftools filter -i 'RAF>{min_raf}' -Oz -o {output.vcf} {pruned_vcf}"
#     tabix_cmd = f"tabix -p vcf {output.vcf}"


def main():
    args = parse_arguments()
    os.makedirs(args.outdir, exist_ok=True)
    combine_chromosomes(pruned_vcf=args.pruned_vcf, outdir=args.outdir, threads = args.threads)
    # filter_raf(outdir=args.outdir, chrom=args.chrom) 

if __name__ == "__main__":
    main()