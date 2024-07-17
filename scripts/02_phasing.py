# perform phasing with GLIMPSE 
import pandas as pd 
import argparse
import subprocess
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat

# TODO:
#  [x] Run GLIMPSE for single chunk
#  [x] Functionalise the program 
#  [x] Paralellize across multiple chunks with concurrent futures 
#  [] Improve error handling 
#  [] check for valid inputs

# REFER TO GLMPSE 1 manual: https://odelaneau.github.io/GLIMPSE/glimpse1/ 

def parse_arguments():

    parser = argparse.ArgumentParser(
        description='wrapper for execution of GLIMPSE: performs phasing for the cellsnp-lite SNP calls VCF.')

    parser.add_argument('--vcf', required=True, help='Input VCF file containing candidate SNPs: currently only works with VCF for a single chromosome')
    parser.add_argument('--chrom', required=True, help='Chromosome number eg. "chr1"')
    parser.add_argument('--input-snps', required=True, help='Input snps directory - corresponds to the cellsnp-lite output directory containing VCFs')
    parser.add_argument('--chunks', required=True, help='glimpse chunk coords for provided chromosome')
    parser.add_argument('--genome-map', required=True, help='file containing the genomic map for glimpse')
    parser.add_argument('--outdir', required=True, help='output directory for glimpse')
    parser.add_argument('--log', required=True, help='file to save glimpse log') # TODO make it optional to provide log file ?
    parser.add_argument('--threads', type=int, default=1, help='number of threads to use')

    return parser.parse_args()

def make_outdir(outdir, chrom):
    # make the output directory if they don't already exist 
    os.makedirs(f'{outdir}/{chrom}', exist_ok=True) 

def read_chunks(chunks):
    # read in the table defining the chunked genome, read in the required columns only 
    chunks_df = pd.read_csv(chunks, sep='\t', header=None, usecols=[0,2,3])
    chunks_df.columns = ['chunk_number', 'coords_with_buffer', 'coords_no_buffer']

    return chunks_df 

def run_glimpse_one_chunk(chunk_number, chunks_df, input_snps, chrom, vcf, genome_map, outdir, log):

    # glimpse runs on each chunk separately. 
    # get input and output regions for the chunk 
    input_region = chunks_df.loc[chunks_df['chunk_number'] == chunk_number, 'coords_with_buffer'].item() 
    output_region = chunks_df.loc[chunks_df['chunk_number'] == chunk_number, 'coords_no_buffer'].item()

    print(f'Running GLIMPSE phasing for {chrom} chunk {chunk_number}...')

    glimpse_cmd = f'GLIMPSE_phase --input {input_snps}/{chrom}/cellSNP.cells.vcf.gz \
                --reference {vcf} \
                --input-region {input_region} \
                --output-region {output_region} \
                --thread 1 \
                --map {genome_map} \
                --output {outdir}/{chrom}/glimpse_imputed_{chunk_number}.bcf \
                --log {log}'

    print(glimpse_cmd)
    # capture the stdout at the end for cleaner logging when running in parallel
    glimpse_process = subprocess.run(glimpse_cmd, shell=True, capture_output=True, text=True)
    print(glimpse_process.stdout)

    if glimpse_process.returncode == 0:
        print(f'✅ GLIMPSE phasing complete for chunk {chunk_number}!')
    else:
        print(f'❌ GLIMPSE phasing failed for chunk {chunk_number}!')
        print(f'return code: {glimpse_process.returncode}')
        print(f'Error output: {glimpse_process.stderr}')
        

def main():
    args = parse_arguments()
    make_outdir(outdir=args.outdir, chrom=args.chrom)
    chunks_df = read_chunks(chunks=args.chunks)
    chunk_numbers = chunks_df['chunk_number'].tolist()

    # run glimpse in parallel across each chromosome chunk 
    with ProcessPoolExecutor(max_workers=args.threads) as executor:
        executor.map(
            run_glimpse_one_chunk,
            chunk_numbers,
            repeat(chunks_df), 
            repeat(args.input_snps), 
            repeat(args.chrom), 
            repeat(args.vcf), 
            repeat(args.genome_map), 
            repeat(args.outdir), 
            repeat(args.log)
        )

    # run_glimpse_one_chunk(chunk_number=1, chunks_df=chunks_df, input_snps=args.input_snps, chrom=args.chrom, vcf=args.vcf, genome_map=args.genome_map, outdir=args.outdir, log=args.log)

if __name__ == "__main__":
    main()