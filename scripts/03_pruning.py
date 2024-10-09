import argparse
import subprocess
import os
import sys

from utility_functions import validate_file, validate_directory, make_outdir, run_subprocess

# TODO: add argument validation boilerplate...
def parse_arguments():

    parser = argparse.ArgumentParser(
        description='Wrapper for execution of LD-pruning: performs LD-based purning for the GLIMPSE phased + imputed SNP files.')
    parser.add_argument('--vcf', required=True, type=lambda x: validate_file(x, '--vcf'),
        help='Path to input reference VCF file containing candidate SNPs: currently only works with VCF for a single chromosome, must be indexed')
    parser.add_argument('--phased-vcf', required=True,
        help='Path to glimpse output directory, containing input *phased* VCF files containing candidate SNPs: currently only works with VCF for a single chromosome.')
    parser.add_argument('--chrom', required=True,
         help='Chromosome number eg. "chr1"')
    parser.add_argument('--outdir', required=True, 
        help='Output directory for pruned plink files')
    parser.add_argument('--threads', type=int, default=1,
        help='Number of threads to use')

    return parser.parse_args()

def vcf_to_plink_drews (phased_vcf, outdir, chrom, threads):
    """ convert vcf file to plink file 

    Args:
        vcf (str): path to input vcf 
        outdir (str): path to output plink file 
    """
    
    vcf = f'{phased_vcf}/{chrom}/cellSNP.cells.phased.fitered.info.0.9.vcf.gz'
    plink = f'{outdir}/{chrom}/cellSNP.cells.phased.fitered.info.0.9'

    vcf_to_plink_cmd = f'plink2 --vcf {vcf} --make-pgen --out {plink} --max-alleles 2 --threads {threads}'

    print(f'🔁 Converting vcf: {phased_vcf} to plink at output directory: {phased_vcf}/{chrom}/cellSNP.cells.phased')

    run_subprocess(cmd=vcf_to_plink_cmd, step_name="Phased VCF to plink")

    make_temp_pvar_header_cmd = f"grep '#' {plink}.pvar > {plink}_tmp.pvar" # make temp pvar file with the same header
    
    run_subprocess(cmd=make_temp_pvar_header_cmd, step_name="Make new plink.pvar header")

    # this cmd reformats the pvar rsid column. rsid is replaced with chr_pos_ref_alt
    make_temp_pvar_cols_cmd = f'grep -v "#" {plink}.pvar | awk \'BEGIN{{FS=OFS="\\t"}}{{print $1 FS $2 FS $1 "_" $2 "_" $4 "_" $5 FS $4 FS $5 FS $6 FS $7}}\' >> {plink}_tmp.pvar'
    
    run_subprocess(cmd=make_temp_pvar_cols_cmd, step_name="Modify new plink.pvar columns")

    # this cmd overwrites the input plink pvar file with the temporary plink pvar file, updating the rsid's for the original file 
    overwrite_input_vcf_cmd = f"cp {plink}_tmp.pvar {plink}.pvar"
    
    run_subprocess(cmd=overwrite_input_vcf_cmd, step_name="Applying modifications to input plink file")

    if os.path.isfile(f"{plink}_tmp.pvar"):
        print(f'🧹Removing temporary plink .pvar file: {plink}_tmp.pvar')
        os.remove(f"{plink}_tmp.pvar")

# TODO: need to preprocess the reference same as above?
#       just need to convert rsid to chr_pos_ref_alt

def vcf_to_plink_ref(vcf, outdir, chrom, threads):
    """convert reference vcf file to plink and change rsid to chr_pos_ref_alt format, to extract common snps between ref and query data 

    Args:
        vcf (str): path to reference vcf file containing candidate snps 
        outdir (str): directory to output the modified reference plink data 
        chrom (str): chromosome 
        threads (int): number of threads to use 
    """
    # generate output file name 
    if os.path.basename(vcf).endswith(".vcf.gz"):
        ref_basename = os.path.basename(vcf)[:-7] # get basename, remove .vcf.gz file extension 
    else:
        raise ValueError(f"The input --vcf file: {vcf} is not a vcf.gz file")
    output_ref_plink = f"{outdir}/{chrom}/ref_{ref_basename}"
    vcf_to_plink_cmd = f'plink2 --vcf {vcf} --make-pgen --out {output_ref_plink} --max-alleles 2 --threads {threads}'
    
    print(f'🔁 Converting vcf: {vcf} to plink at output directory: {outdir}/{chrom}')
    
    run_subprocess(cmd=vcf_to_plink_cmd, step_name="Reference VCF to plink conversion")

    make_temp_pvar_header_cmd = f"grep '#' {output_ref_plink}.pvar > {output_ref_plink}_tmp.pvar" # make temp pvar file with the same header
    
    run_subprocess(cmd=make_temp_pvar_header_cmd, step_name="Make new plink.pvar header")

    # this cmd reformats the pvar rsid column. rsid is replaced with chr_pos_ref_alt
    make_temp_pvar_cols_cmd = f'grep -v "#" {output_ref_plink}.pvar | awk \'BEGIN{{FS=OFS="\\t"}}{{print $1 FS $2 FS $1 "_" $2 "_" $4 "_" $5 FS $4 FS $5 FS $6 FS $7}}\' >> {output_ref_plink}_tmp.pvar'
    
    run_subprocess(cmd=make_temp_pvar_cols_cmd, step_name="Modify new plink.pvar columns")

    # this cmd overwrites the input plink pvar file with the temporary plink pvar file, updating the rsid's for the original file 
    overwrite_input_vcf_cmd = f"cp {output_ref_plink}_tmp.pvar {output_ref_plink}.pvar"
    
    run_subprocess(cmd=overwrite_input_vcf_cmd, step_name="Applying modifications to input plink file")

    if os.path.isfile(f"{output_ref_plink}_tmp.pvar"):
        print(f'🧹Removing temporary plink .pvar file: {output_ref_plink}_tmp.pvar')
        os.remove(f"{output_ref_plink}_tmp.pvar")


def vcf_to_plink_blakes (phased_vcf, outdir, chrom, threads):
    """ convert vcf file to plink file 

    Args:
        phased_vcf (str): path to input vcf 
        outdir (str): path to output plink file 
    """

    # TODO: implement my method and compare the differences?

    print(f'Converting vcf: {phased_vcf} to plink at output directory: {outdir}')


def extract_shared_snps  (ref_plink, outdir, chrom, threads):
    """  
    filter each of the reference and query dataset, outputting a version of each containing only SNPs that are in both plink files 
    
    Args:
        phased_vcf (_type_): path to input vcf 
        ref_vcf (_type_): path to vcf file containing reference dataset eg. 1000 genomes, hgdp, etc.
        outdir (_type_): path to output plink file 
        chrom (_type_): chromosome
        threads (_type_): number of threads to use 
    """
    
    # plink file output from vcf_to_plink
    plink = f'{outdir}/{chrom}/cellSNP.cells.phased.fitered.info.0.9'



def prune():
    """ Perform LD-pruning to remove highly correlated SNPs, retaining only one SNP from each LD block 
    """


def main():
    args = parse_arguments()
    print(args)
    make_outdir(outdir=args.outdir, chrom=args.chrom)
    vcf_to_plink_drews(phased_vcf=args.phased_vcf, outdir=args.outdir, chrom=args.chrom, threads=args.threads)
    vcf_to_plink_ref(vcf=args.vcf, outdir=args.outdir, chrom=args.chrom, threads=args.threads)

if __name__ == "__main__":
    main()