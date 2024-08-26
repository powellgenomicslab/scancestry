import argparse
import subprocess
import os
import sys

def parse_arguments():

    parser = argparse.ArgumentParser(description='Wrapper for execution of LD-pruning: performs LD-based purning for the GLIMPSE phased + imputed SNP files.')
        parser.add_argument('--vcf', required=True, help='Input *phased* VCF file containing candidate SNPs: currently only works with VCF for a single chromosome')
        parser.add_argument('--chrom', required=True, help='Chromosome number eg. "chr1"')
        parser.add_argument('--outdir', required=True, help='Output directory for pruned plink files')
        parser.add_argument('--threads', type=int, default=1, help='Number of threads to use')

    return parser.parse_args()

def vcf_to_plink_drews (vcf, outdir, chrom, threads):
    """ convert vcf file to plink file 

    Args:
        vcf (str): path to input vcf 
        outdir (str): path to output vcf 
    """
    print(f'Converting vcf: {vcf} to plink at output directory: {outdir}')



def vcf_to_plink_blakes (vcf, outdir, chrom, threads):
    """ convert vcf file to plink file 

    Args:
        vcf (str): path to input vcf 
        outdir (str): path to output vcf 
    """

    print(f'Converting vcf: {vcf} to plink at output directory: {outdir}')

def extract_shared_snps ():
    """ filter each of the reference and query dataset, outputting a version of each containing only SNPs that are in both plink files """

def prune():
    """ Perform LD-pruning to remove highly correlated SNPs, retaining only one SNP from each LD block 
    """

def main():
    args = parse_arguments()
    vcf_to_plink(vcf=args.vcf, outdir=args.outdir, threads=args.threads)

if __name__ == "__main__":
    main()