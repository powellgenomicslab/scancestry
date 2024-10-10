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
        phased_vcf (str): path to input vcf 
        outdir (str): path to output plink file 
    """
    
    vcf = f'{phased_vcf}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz'
    plink = f'{outdir}/{chrom}/cellSNP.cells.phased.filtered.info'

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


def vcf_to_plink_blakes(vcf, outdir, chrom, threads):
    """ convert vcf file to plink file 

    Args:
        phased_vcf (str): path to input vcf 
        outdir (str): path to output plink file 
    """

    # TODO: implement my method and compare the differences?

    print(f'Converting vcf: {phased_vcf} to plink at output directory: {outdir}')


def extract_shared_snps(vcf, outdir, chrom, threads):
    """  
    filter each of the reference and query dataset, outputting a version of each containing only SNPs that are in both plink files 
    
    Args:
        vcf (str): path to vcf file containing reference dataset eg. 1000 genomes, hgdp, etc.
        outdir (str): path to output plink file 
        chrom (str): chromosome
        threads (int): number of threads to use 
    Raises:
        ValueError: ValueError if vcf not ending in ".vcf.gz"
    """
    print(f'🪝 Extracting shared SNPs between input data and reference data')

    # plink file output from vcf_to_plink
    plink = f'{outdir}/{chrom}/cellSNP.cells.phased.filtered.info'
    # plink file output from vcf_to_plink_ref
    if os.path.basename(vcf).endswith(".vcf.gz"):
        ref_basename = os.path.basename(vcf)[:-7] # get basename, remove .vcf.gz file extension 
    else:
        raise ValueError(f"The input --vcf file: {vcf} is not a vcf.gz file")
    output_ref_plink = f"{outdir}/{chrom}/ref_{ref_basename}"

    # make TSVs containing shared snps 
    make_shared_snp_tsvs_cmd = f"awk 'NR==FNR{{a[$1,$2,$4,$5];next}} ($1,$2,$4,$5) in a{{print $3}}' {plink}.pvar {output_ref_plink}.pvar > {output_ref_plink}.snps_ref && \
        awk 'NR==FNR{{a[$1,$2,$4,$5];next}} ($1,$2,$4,$5) in a{{print $3}}' {output_ref_plink}.pvar {plink}.pvar > {plink}.snps"
    
    run_subprocess(cmd=make_shared_snp_tsvs_cmd, step_name="Make TSV files containing shared SNPs")

    # create plink files that are filtered so they only contained SNPs present in both data and reference 
    filter_shared_plink_cmd = f"plink2 --threads {threads} --pfile {plink} --extract {plink}.snps --make-pgen 'psam-cols='fid,parents,sex,phenos --out {plink}_shared_snps && \
        plink2 --threads {threads} --pfile {output_ref_plink} --extract {output_ref_plink}.snps_ref --make-pgen --out {output_ref_plink}_shared_snps"

    run_subprocess(cmd=filter_shared_plink_cmd, step_name=f"Make filtered plink files containing shared SNPs: {plink}_shared_snps, {output_ref_plink}_shared_snps")


def prune(vcf, outdir, chrom, threads):
    """Perform LD-pruning to remove highly correlated SNPs, retaining only one SNP from each LD block 

    Args:
        vcf (str): path to vcf file containing reference dataset eg. 1000 genomes, hgdp, etc.
        outdir (str): path to output plink file 
        chrom (str): chromosome
        threads (int): number of threads to use 
    Raises:
        ValueError: ValueError if vcf not ending in ".vcf.gz"
    """
    print(f'🪴 Performing LD-pruning')

    plink_shared = f'{outdir}/{chrom}/cellSNP.cells.phased.filtered.info_shared_snps'

    # plink file output from extract_shared_snps
    if os.path.basename(vcf).endswith(".vcf.gz"):
        ref_basename = os.path.basename(vcf)[:-7] # get basename, remove .vcf.gz file extension 
    else:
        raise ValueError(f"The input --vcf file: {vcf} is not a vcf.gz file")
    output_ref_plink_shared = f"{outdir}/{chrom}/ref_{ref_basename}_shared_snps"

    # Perform LD-pruning on the reference dataset to identify which SNPs to remove / keep 
    plinK_prune_ref_cmd = f" plink2 --threads {threads} \
            --pfile {output_ref_plink_shared} \
            --indep-pairwise 50 5 0.5 \
            --out {output_ref_plink_shared}_pruned"
    
    run_subprocess(cmd=plinK_prune_ref_cmd, step_name=f"Pruning {output_ref_plink_shared}_pruned")

    # Create a new reference file containing only one SNP from each LD-block 
    apply_pruning_filter_ref_cmd = f" plink2 --threads {threads} \
            --pfile {output_ref_plink_shared} \
            --extract {output_ref_plink_shared}_pruned.prune.in \
            --make-pgen \
            --out {output_ref_plink_shared}_pruned"

    run_subprocess(cmd=apply_pruning_filter_ref_cmd, step_name="Filtering pruned SNPS for reference")

    # Create a new query file containing only one SNP from each LD-block (based on the reference pruning)
    apply_pruning_filter_cmd = f"plink2 --threads {threads} \
            --pfile {plink_shared} \
            --extract {output_ref_plink_shared}_pruned.prune.in \
            --make-pgen \
            --out {plink_shared}_pruned"

    run_subprocess(cmd=apply_pruning_filter_cmd, step_name="Filtering pruned SNPS for query data")

    # NOTE: skipping some steps from drews pipeline but I think they are unnecessary 


def filter_umi(phased_vcf, outdir, chrom, threads):
    """ Filter VCF so that it contains only the LD-pruned snps (output from prune step)

    Args:
    vcf (str): path to vcf file containing reference dataset eg. 1000 genomes, hgdp, etc.
    outdir (str): path to output plink file 
    chrom (str): chromosome
    threads (int): number of threads to use 
    """

    print(f'🪴 Applying LD-pruning to CellSNP VCF')

    vcf = f'{phased_vcf}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz'
    plink_pruned = f'{outdir}/{chrom}/cellSNP.cells.phased.filtered.info_shared_snps_pruned'
    
    #NOTE: check if the filterfile is the same as plink_pruned.prune.in?? if so, and the pruned plink file is not used downstream, can skip filtering plink files above and maybe also some of this step 
    make_ld_filtered_snps_tsv_cmd = f'grep -v "#" {plink_pruned}.pvar | awk \'BEGIN{{FS=OFS="\\t"}}{{print($1,$2)}}\' > {outdir}/{chrom}/ld_snps2filter.tsv'
    
    run_subprocess(cmd=make_ld_filtered_snps_tsv_cmd, step_name="Generating tsv with chromosome and position of SNPs to keep after LD-filtering")

    apply_pruning_filter_vcf_cmd = f"gunzip -c {vcf} | sed 's/^chr//g' | bcftools view -T {outdir}/{chrom}/ld_snps2filter.tsv --threads {threads} -Oz -o {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz -"
    
    run_subprocess(cmd=apply_pruning_filter_vcf_cmd, step_name="Removing pruned SNPs from the cellSNP VCF")


######################### complete and test this #########################
#NOTE: RUN phasing + pruning for all chromosomes otherwise this step won't work. 
#NOTE probably need to move this to the genoPCA script as it will expect data for all chromosomes, also only needs to be run once, whereas all the stuff above needs to be run for each chromosome 

def combine_chromosomes(outdir, threads):
    """ combine the pruned individual chromosome vcfs into a single vcf including all chromosomes 

    Args:
        phased_vcf (_type_): _description_
        outdir (_type_): _description_
        threads (_type_): _description_
    """

    # make directory for merged output
    merged_vcf_dir = f"{outdir}/merged"
    os.makedirs(merged_vcf_dir, exist_ok=True)

    # generate list of input file paths 
    chromlist = ["chr" + str(i) for i in range(1,23)]
    vcf_list = [f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz" for chrom in chromlist]
    
    # combine the chromosome vcfs into 1 file 
    concat_cmd = f"bcftools concat {' '.join(vcf_list)} -Oz -o {merged_vcf_dir}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz"
    run_subprocess(concat_cmd, step_name = "Concatenating individual chromosome vcfs")


# TODO make function to cleanup the old files ???

def main():
    args = parse_arguments()
    print(args)
    make_outdir(outdir=args.outdir, chrom=args.chrom)
    vcf_to_plink_drews(phased_vcf=args.phased_vcf, outdir=args.outdir, chrom=args.chrom, threads=args.threads)
    vcf_to_plink_ref(vcf=args.vcf, outdir=args.outdir, chrom=args.chrom, threads=args.threads)
    extract_shared_snps(vcf=args.vcf, outdir=args.outdir, chrom=args.chrom, threads=args.threads)
    prune(vcf=args.vcf, outdir=args.outdir, chrom=args.chrom, threads=args.threads)
    filter_umi(phased_vcf=args.phased_vcf, outdir=args.outdir, chrom=args.chrom, threads=args.threads)

if __name__ == "__main__":
    main()