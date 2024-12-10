# Call SNPs from BAM file using cellSNPlite 
import argparse
import subprocess
import os 
import sys 
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from utility_functions import validate_file, validate_directory, make_outdir, validate_chr, run_subprocess
from timeit import default_timer as timer
import datetime

# USAGE :
# run for each chromosome separately 
# python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/01_call_snp.py --bam=${BAM} --vcf=${VCF} --outdir=${OUTDIR} --chrom=${CHROM}

# TODO:
# [x] functionalise the program for consistency with other scripts
# [] paralellise across chromosomes 
# [x] improve error handling
# [] validate arguments before running

def parse_arguments():
    parser = argparse.ArgumentParser(
        description='Wrapper for execution of cellsnp-lite: calls SNPs from a 10x BAM')
    # TODO: description = add reference

    parser.add_argument('--bam', required=True, help='Input cellranger bam')
    parser.add_argument('--outdir', required=True, help='Output directory')
    parser.add_argument('--vcf-csv', required=True, help='path to reference vcf csv, should be a csv containing 2 columns; column one should contain chromosome number (eg. "chr1" style notation), column two should contain the path to the corresponding reference VCF file for that chromosome.  ')
    # parser.add_argument('--chrom', required=True, help='Chromosome number eg. "chr1", Ensure that chr nomenclature in bam and vcf matches')
    parser.add_argument('--threads', type=int, default=1, help='Number of threads to use')

    return parser.parse_args()

def get_chr_vcfs(vcf_csv):
    """ read in the file paths for each chromosome for easy access by the parallel functions 

    Args:
        vcf_csv (str): path to reference vcf csv; should be a csv containing 2 columns; column one should contain chromosome number ('chr1' style notation), column two should contain the path to the corresponding reference VCF file for that chromosome.  
    """

    # read in the csv containing 

    vcf_path_dict = {} 

    with open(vcf_csv, mode='r', newline='') as csvfile:
        csvreader = csv.reader(csvfile)

        for row in csvreader:
            if len(row) == 2 :
                chr_number = validate_chr(row[0].strip()) # strip whitespace and validate
                vcf_paths = validate_file(row[1].strip(), arg_name="Reference vcf file path") # strip whitespace and validate
                # make dict with chr number as keys and file paths as values 
                vcf_path_dict[chr_number] = vcf_paths
            else:
                sys.exit("VCF csv should contain only 2 columns (chr number (eg 'chr1') and path to the reference csv)")

    return vcf_path_dict

def check_chr_anno(bam, vcf):
    # check that chr annotation matches for the input VCF and BAM
    print('Checking genome nomenclature for vcf and bam files.')
    compare_vcf_bam_script = os.path.join(__location__, 'compare_vcf_bam_genome.sh')
    compare_cmd = f'{compare_vcf_bam_script} {bam} {vcf}'
    return_code = subprocess.run(compare_cmd, shell = True).returncode

    if return_code != 0:
        sys.exit('❌ Chromosome nomenclature for --vcf and --bam does not match')
    else:
        print('✅ Chromosome nomenclature matches for vcf and bam!')

def call_snps(bam, vcf, outdir, chrom):

    print('🏃 Running cellsnp-lite SNP calling...')

    # make the output directories if they don't already exist
    os.makedirs(f'{outdir}/{chrom}', exist_ok=True) 

    # cellsnp-lite command
    cellsnp_cmd = f'cellsnp-lite -s {bam} \
        -O {outdir}/{chrom} \
        -T {vcf} \
        -p 20 \
        --minMAF 0 \
        --minCOUNT 1 \
        --gzip \
        --genotype \
        --chrom {chrom} \
        --UMItag None \
        --cellTAG None'

    run_subprocess(cellsnp_cmd, 'Calling SNPs with cellsnp-lite')

    print('📁 Indexing cellsnp-lite output vcf...')
    index_cmd = f'tabix -p vcf {outdir}/{chrom}/cellSNP.cells.vcf.gz'
    run_subprocess(index_cmd, 'Indexing cellsnp-lite output vcf')

def main():
    start = timer()

    __location__ = os.path.realpath(
    os.path.join(os.getcwd(), os.path.dirname(__file__)))

    args = parse_arguments()

    # chrom_list = [f'chr{i}' for i in range(1, 23)] replace this with keys in chrom dictionary 
    vcf_path_dict = get_chr_vcfs(args.vcf_csv)

    with ProcessPoolExecutor(max_workers = args.threads) as executor:
        
        executor.map(
            check_chr_anno,
            repeat(args.bam),
            vcf_path_dict.values()
        )
        
        executor.map(
            call_snps,
            repeat(args.bam),
            vcf_path_dict.values(),
            repeat(args.outdir),
            vcf_path_dict.keys()
        )

        # may be slightly cleaner to just map over the dict.keys, provide the dict as an argument, and subset out the corresponding value within each function 

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split('.')[0] # get runtime in hh::mm:ss
    print(f'⏰ Calling SNPs finished in {elapsed}')

if __name__ == "__main__":
    main()