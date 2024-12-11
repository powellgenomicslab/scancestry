# perform phasing with GLIMPSE 
import argparse
import subprocess
import os
import sys
import re
import pandas as pd 
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from utility_functions import validate_file, validate_directory, make_outdir, run_subprocess, get_chr_vcfs
from timeit import default_timer as timer
import datetime

# TODO:
#  [] Improve error handling: cancel all glimpse phase processes if there is an error in one
#  [] check for valid inputs
#       [] --log
#       [] --chr (maybe make a chr format checker function in utility scripts?)
#  REFACTOR: 
#       [] switch repeated code to the run_subprocess function where appropriate 
# 
# REFER TO GLMPSE 1 manual: https://odelaneau.github.io/GLIMPSE/glimpse1/ 

def parse_arguments():
    parser = argparse.ArgumentParser(
        description='Wrapper for execution of GLIMPSE: performs phasing for the cellsnp-lite SNP calls VCF.')
    # TODO: description = add reference

    parser.add_argument('--vcf', required=True, type=lambda x: validate_file(x, '--vcf'),
                        help='Path to input reference VCF file containing candidate SNPs: currently only works with VCF for a single chromosome, must be indexed')
    parser.add_argument('--chrom', required=True, type=str,
                        help='Chromosome number eg. "chr1"')
    parser.add_argument('--input-snps', required=True, type=lambda x: validate_directory(x, '--input-snps'),
                        help='Input snps directory - corresponds to the cellsnp-lite output directory containing VCFs')
    parser.add_argument('--chunks', required=True, type=lambda x: validate_file(x, '--chunks'),
                        help='Glimpse chunk coords for provided chromosome')
    parser.add_argument('--genome-map', required=True, type=lambda x: validate_file(x, '--genome-map'),
                        help='File containing the genomic map for glimpse')
    parser.add_argument('--outdir', required=True, type=lambda x: validate_directory(x, '--outdir'),
                        help='Output directory for glimpse')
    parser.add_argument('--log', required=False,
                        help='File to save glimpse log')
    parser.add_argument('--min-info', type=float, default=0.2,
                        help='Minimum threshold for GLIMPSE INFO score, which measures imputation quality')
    parser.add_argument('--threads', type=int, default=1,
                        help='Number of threads to use')

    args = parser.parse_args()

    # Optional validation: Check if --log is provided and is a valid file path
    if args.log:
        if not os.path.isdir(os.path.dirname(args.log)):
            raise argparse.ArgumentTypeError(f"Directory for log file does not exist: {os.path.dirname(args.log)}")

    return args

# TODO: validate chromosome(S) is actually present in --vcf: make sure


def read_chunks(chunks):
    # read in the table defining the chunked genome, read in the required columns only 
    chunks_df = pd.read_csv(chunks, sep='\t', header=None, usecols=[0,2,3])
    chunks_df.columns = ['chunk_number', 'coords_with_buffer', 'coords_no_buffer']

    return chunks_df 

def glimpse_phase_chunk(chunk_number, chunks_df, input_snps, chrom, vcf, genome_map, outdir, log):
    """ Run Glimpse phasing for a single chunk of a chromosome 

    Args:
        chunk_number (int): Chromosome chunk index
        chunks_df (pandas DataFrame): dataframe containing all the chunk indices and corresponding chromosomal coordinates with and without buffer regions, as produced by glimpse chunk, and read_chunks function
        input_snps (str): path to input snps file 
        chrom (str): chromosome number eg. "chr1"
        vcf (str): path to the input vcf file 
        genome_map (str): path to the genome map file 
        outdir (str): path to the output directory 
        log (str): path to the log file for glimpse to save its logging output. NOTE this currently gets overwritten each time a new chunk is processed ...
    """

    # glimpse runs on each chunk separately. 
    # get input and output regions for the chunk 
    input_region = chunks_df.loc[chunks_df['chunk_number'] == chunk_number, 'coords_with_buffer'].item()
    output_region = chunks_df.loc[chunks_df['chunk_number'] == chunk_number, 'coords_no_buffer'].item()

    print(f'👁️ Running GLIMPSE phasing for {chrom} chunk {chunk_number}...')

    glimpse_phase_cmd = f'GLIMPSE_phase --input {input_snps}/{chrom}/cellSNP.cells.vcf.gz \
                --reference {vcf} \
                --input-region {input_region} \
                --output-region {output_region} \
                --thread 1 \
                --map {genome_map} \
                --output {outdir}/{chrom}/glimpse_imputed_{chunk_number}.bcf \
                --log {log}'

    print(glimpse_phase_cmd)
    # capture the stdout at the end for cleaner logging when running in parallel
    glimpse_phase_process = subprocess.run(glimpse_phase_cmd, shell=True, capture_output=True, text=True)
    print(glimpse_phase_process.stdout)

    if glimpse_phase_process.returncode == 0:
        print(f'✅ GLIMPSE phasing complete for chunk {chunk_number}!')
    else:
        print(f'❌ GLIMPSE phasing failed for chunk {chunk_number}!')
        print(f'Return code: {glimpse_phase_process.returncode}')
        print(f'Error output: {glimpse_phase_process.stderr}')
        sys.exit()

def glimpse_ligate_chunks(chrom, outdir, threads, min_info):
    """merge phased chunks back together 

    Args:
        chrom (str): chromosome number eg. "chr1"
        outdir (str): output directory
        threads (int): number of threads to use
        min_info (float): threshold for minimum INFO value to use for filtering the output phased VCF
    """

    # create a txt file with a list of all the chunk file paths
    chunks_filepaths = []
    for root, dirs, files in os.walk(f'{outdir}/{chrom}'):
        for file in files:
            if re.match(r'glimpse_imputed_\d+\.bcf$', file):
                chunks_filepaths.append(f'{root}/{file}')

    with open(f'{outdir}/{chrom}/chunks_list.txt', 'w') as f:
        for chunk in chunks_filepaths:
            f.write(f'{chunk}\n')

    # Ligate the chunks back into one chromosome bcf file
    print(f'🔗 Ligating GLIMPSE chunks ...')
    glimpse_ligate_cmd = f'GLIMPSE_ligate --input {outdir}/{chrom}/chunks_list.txt \
        --output {outdir}/{chrom}/cellSNP.cells.phased.bcf \
        --thread {threads}'
    print(glimpse_ligate_cmd)
    glimpse_ligate_process = subprocess.run(glimpse_ligate_cmd, shell=True, capture_output=True, text=True)
    print(glimpse_ligate_process.stdout)
    if glimpse_ligate_process.returncode == 0:
        print(f'✅ GLIMPSE ligation complete!')
    else:
        print(f'❌ GLIMPSE ligation failed!')
        print(f'Return code: {glimpse_ligate_process.returncode}')
        print(f'Error output: {glimpse_ligate_process.stderr}')
        sys.exit()

    # cleanup chunk files 
    for file in chunks_filepaths:
        if os.path.isfile(file):
            print(f'🧹Removing chunk file: {file}')
            os.remove(file)
        if os.path.isfile(f'{file}.csi'): # remove the index files as well  
            os.remove(f'{file}.csi')

    # index the output bcf
    bcftools_index_cmd = f'bcftools index -f {outdir}/{chrom}/cellSNP.cells.phased.bcf'
    print(bcftools_index_cmd)
    bcftools_index_process = subprocess.run(bcftools_index_cmd, shell=True, capture_output=True, text=True)
    print(bcftools_index_process.stdout)
    print(bcftools_index_process.stderr)
 
    if bcftools_index_process.returncode == 0:
        print(f'✅ GLIMPSE output bcf indexation complete!')
    else:
        print(f'❌ GLIMPSE output bcf indexation failed!')

    # convert bcf to vcf 
    bcf_to_vcf_cmd = f'bcftools convert -Oz -o {outdir}/{chrom}/cellSNP.cells.phased.vcf.gz {outdir}/{chrom}/cellSNP.cells.phased.bcf'
    print(bcf_to_vcf_cmd)
    bcf_to_vcf_process = subprocess.run(bcf_to_vcf_cmd, shell=True, capture_output=True, text=True)
    print(bcf_to_vcf_process.stdout)
    print(bcf_to_vcf_process.stderr)
    if bcf_to_vcf_process.returncode == 0:
        print(f'✅ bcf conversion to vcf complete!')
    else:
        print(f'❌ bcf conversion to vcf failed!')

    # TODO: CellSNP GLIMPSE INFO filter 
    filter_info_cmd = f"bcftools filter -i 'INFO/INFO > {min_info}' -Oz -o {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz  {outdir}/{chrom}/cellSNP.cells.phased.vcf.gz"
    print(filter_info_cmd)
    filter_info_process = subprocess.run(filter_info_cmd, shell=True, capture_output=True, text=True)
    print(filter_info_process.stdout)
    print(filter_info_process.stderr)
    if filter_info_process.returncode == 0:
        print(f'✅ GLIMPSE INFO filter complete!')
    else:
        print(f'❌ GLIMPSE INFO filter indexation failed!')

    # index vcf 
    tabix_index_cmd = f'tabix -p vcf {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz'
    print(tabix_index_cmd)
    tabix_index_process = subprocess.run(tabix_index_cmd, shell=True, capture_output=True, text=True)
    print(tabix_index_process.stdout)
    print(tabix_index_process.stderr)
    if tabix_index_process.returncode == 0:
        print(f'✅ vcf tabix indexation complete!')
    else:
        print(f'❌ vcf tabix indexation failed!')

    # TODO: cleanup the bcf if this is no longer used downstream?

def main():
    start = timer()

    args = parse_arguments()
    make_outdir(outdir=args.outdir, chrom=args.chrom) # makes separate output directories for each chromosome 
    chunks_df = read_chunks(chunks=args.chunks)

    # get the chunk indices to paralellize across 
    chunk_numbers = chunks_df['chunk_number'].tolist()

    # TODO: paralellize across chromosomes: 
    # [] make a function that gets the chunk 

    # run glimpse phasing in parallel across each chromosome chunk 
    with ProcessPoolExecutor(max_workers=args.threads) as executor:
        executor.map(
            glimpse_phase_chunk,
            chunk_numbers,
            repeat(chunks_df),
            repeat(args.input_snps),
            repeat(args.chrom),
            repeat(args.vcf),
            repeat(args.genome_map),
            repeat(args.outdir),
            repeat(args.log)
        )

    # ligate the chunks together into phased chromosome, convert to vcf and index 
    glimpse_ligate_chunks(chrom=args.chrom, outdir=args.outdir, threads=args.threads, min_info=args.min_info)

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split('.')[0] # get runtime in hh::mm:ss
    print(f'⏰ Phasing finished in {elapsed}')

if __name__ == "__main__":
    main()