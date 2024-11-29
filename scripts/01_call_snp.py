# Call SNPs from BAM file using cellSNPlite 
import argparse
import subprocess
import os 
import sys 

# USAGE :
# run for each chromosome separately 
# python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/01_call_snp.py --bam=${BAM} --vcf=${VCF} --outdir=${OUTDIR} --chrom=${CHROM}

# TODO:
# [] functionalise the program for consistency with other scripts
# [] paralellise across chromosomes 
# [] improve error handling
# [] validate arguments before running

__location__ = os.path.realpath(
    os.path.join(os.getcwd(), os.path.dirname(__file__)))

parser = argparse.ArgumentParser(
    description='Wrapper for execution of cellsnp-lite: calls SNPs from a 10x BAM')
 # TODO: description = add reference

  

parser.add_argument('--bam', required=True, help='Input cellranger bam')
parser.add_argument('--outdir', required=True, help='Output directory')
parser.add_argument('--vcf', required=True, help='Path to input reference VCF file containing candidate SNPs: currently only works with VCF for a single chromosome')
parser.add_argument('--chrom', required=True, help='Chromosome number eg. "chr1", Ensure that chr nomenclature in bam and vcf matches')

args = parser.parse_args()

# check that chr annotation matches for the input VCF and BAM
print('Checking genome nomenclature for vcf and bam files.')
compare_vcf_bam_script = os.path.join(__location__, 'compare_vcf_bam_genome.sh')
compare_cmd = f'{compare_vcf_bam_script} {args.bam} {args.vcf}'
return_code = subprocess.run(compare_cmd, shell = True).returncode

if return_code != 0:
    sys.exit('❌ Chromosome nomenclature for --vcf and --bam does not match')
else:
    print('✅ Chromosome nomenclature matches for vcf and bam!')

print('🏃 Running cellsnp-lite SNP calling...')

# generate vcf filename 
chrs = args.chrom.split(",")
vcf_chr = args.vcf

# make the output directories if they don't already exist
os.makedirs(f'{args.outdir}/{args.chrom}', exist_ok=True) 

# cellsnp-lite command
cellsnp_cmd = f'cellsnp-lite -s {args.bam} \
     -O {args.outdir}/{args.chrom} \
     -T {args.vcf} \
     -p 20 \
     --minMAF 0 \
     --minCOUNT 1 \
     --gzip \
     --genotype \
     --chrom {args.chrom} \
     --UMItag None \
     --cellTAG None'

subprocess.run(cellsnp_cmd, shell=True)
print('✅ cellsnp-lite SNP calling complete!')

print('📁 Indexing cellsnp-lite output vcf...')
index_cmd = f'tabix -p vcf {args.outdir}/{args.chrom}/cellSNP.cells.vcf.gz'
subprocess.run(index_cmd, shell=True)
print('✅ cellsnp-lite output vcf indexing complete!')
