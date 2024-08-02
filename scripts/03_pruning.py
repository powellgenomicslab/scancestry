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

# rule cellSNP_vcf2plink
# vcf to plink 
def vcf_to_plink (vcf, outdir):

    print(f'Converting vcf: {vcf} to plink at output directory: {outdir}')
