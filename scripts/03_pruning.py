import argparse
import subprocess
import os
import sys

from utility_functions import validate_file, validate_directory, make_outdir, run_subprocess

# TODO: add argument validation boilerplate...
def parse_arguments():

    parser = argparse.ArgumentParser(description='Wrapper for execution of LD-pruning: performs LD-based purning for the GLIMPSE phased + imputed SNP files.')
    parser.add_argument('--phased-vcf', required=True, help='Path to glimpse output directory, containing input *phased* VCF files containing candidate SNPs: currently only works with VCF for a single chromosome.')
    parser.add_argument('--chrom', required=True, help='Chromosome number eg. "chr1"')
    parser.add_argument('--outdir', required=True, help='Output directory for pruned plink files')
    parser.add_argument('--threads', type=int, default=1, help='Number of threads to use')

    return parser.parse_args()

def vcf_to_plink_drews (phased_vcf, outdir, chrom, threads):
    """ convert vcf file to plink file 

    Args:
        vcf (str): path to input vcf 
        outdir (str): path to output vcf 
    """
    
    vcf = f'{phased_vcf}/{chrom}/cellSNP.cells.phased.fitered.info.0.9.vcf.gz'
    plink = f'{outdir}/{chrom}/cellSNP.cells.phased.fitered.info.0.9'

    vcf_to_plink_cmd = f'plink2 --vcf {vcf} --make-pgen --out {plink} --max-alleles 2'

    print(f'🔁 Converting vcf: {phased_vcf} to plink at output directory: {phased_vcf}/{chrom}/cellSNP.cells.phased')

    run_subprocess(cmd=vcf_to_plink_cmd, step_name="Phased VCF to plink")


def vcf_to_plink_blakes (phased_vcf, outdir, chrom, threads):
    """ convert vcf file to plink file 

    Args:
        phased_vcf (str): path to input vcf 
        outdir (str): path to output vcf 
    """

    print(f'Converting vcf: {phased_vcf} to plink at output directory: {outdir}')


def extract_shared_snps ():
    """ filter each of the reference and query dataset, outputting a version of each containing only SNPs that are in both plink files """


def prune():
    """ Perform LD-pruning to remove highly correlated SNPs, retaining only one SNP from each LD block 
    """


def main():
    args = parse_arguments()
    print(args)
    make_outdir(outdir=args.outdir, chrom=args.chrom)
    vcf_to_plink_drews(phased_vcf=args.phased_vcf, outdir=args.outdir, chrom=args.chrom, threads=args.threads)

if __name__ == "__main__":
    main()