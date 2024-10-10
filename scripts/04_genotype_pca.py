import argparse
import subprocess
import os
import sys


def parse_arguments():
    parser.add_argument('--pruned-snps, 
        help='Input snps directory - corresponds to the pruning output directory containing LD-pruned VCFs')
    parser.add_argument('--min-raf', type=float, default=0.001,
        help='Minimum reference allele frequency to use for TRACE PCA projection')
    parser.add_argument('--chrom', required=True,
         help='Chromosome number eg. "chr1"')
    parser.add_argument('--outdir', required=True, 
        help='Output directory for TRACE results')
    parser.add_argument('--threads', type=int, default=1,
        help='Number of threads to use')

    return parser.parse_args()


def filter_raf(pruned_snps, min_raf, chrom, outdir, threads):

    # Generate path to the pruned cellSNP SNPs vcf 
    pruned_vcf = f"{pruned_snps}/{chrom}/cellSNP.cells.phased.fitered.info.pruned.vcf.gz

    filter_raf_cmd = f"bcftools filter -i 'RAF>{min_raf}' -Oz -o {output.vcf} {pruned_vcf}"
    tabix_cmd = f"tabix -p vcf {output.vcf}"


def main():
    make_outdir(outdir=args.outdir, chrom=args.chrom)
    filter_raf(outdir=args.outdir, chrom=args.chrom) 

if __name__ = "__main__":
    main()