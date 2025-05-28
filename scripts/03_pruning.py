import argparse
import os
from timeit import default_timer as timer
import datetime
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat


from utility_functions import (
    validate_file,
    validate_directory,
    make_outdir,
    run_subprocess,
    get_chr_vcfs,
    log_function,
)


def parse_arguments():

    parser = argparse.ArgumentParser(
        description="Wrapper for execution of LD-pruning: performs LD-based pruning for the GLIMPSE phased + imputed SNP files. Outputs a pruned VCF (used for admixture estimation), as well as a pruned VCF with reference allele frequency (RAF) filtering (used for TRACE PCA analysis) "
    )
    # TODO: description =
    parser.add_argument(
        "--vcf-csv",
        required=True,
        type=lambda x: validate_file(x, "--vcf-csv"),
        help='Path to reference vcf csv, should be a csv containing 2 columns; column one should contain chromosome number (eg. "chr1" style notation), column two should contain the path to the corresponding reference VCF file for that chromosome containing candidate SNPs.',
    )
    parser.add_argument(
        "--phased-vcf-dir",
        required=True,
        type=lambda x: validate_directory(x, "--phased-vcf-dir"),
        help="Path to glimpse output directory, containing input *phased* VCF files containing candidate SNPs: currently only works with VCF for a single chromosome.",
    )
    parser.add_argument(
        "--min-raf",
        type=float,
        default=0.001,
        help="Minimum reference allele frequency to use for RAF-filtered vcf output (used in downstream trace PCA projection)",
    )
    parser.add_argument(
        "--outdir",
        required=True,
        type=str,
        help="Path to output directory for pruned plink files, will be created if it does not exist",
    )
    parser.add_argument(
        "--threads", type=int, default=1, help="Number of threads to use"
    )

    return parser.parse_args()


# utility function
@log_function
def remove_plink(plink_prefix):
    """Remove / delete plink fileset

    Args:
        plink_prefix (str): plink file prefix
    """
    for suffix in ["pgen", "psam", "pvar", "log", "prune.in", "prune.out"]:

        if os.path.isfile(f"{plink_prefix}.{suffix}"):
            print(f"🧹Removing temporary file: {plink_prefix}.{suffix}")
            os.remove(f"{plink_prefix}.{suffix}")


@log_function
def vcf_to_plink(phased_vcf_dir, outdir, chrom, threads=1):
    """convert vcf file to plink file

    Args:
        phased_vcf_dir (str): path to input vcf
        outdir (str): path to output plink file
    """

    # make the output directories if they don't already exist
    # os.makedirs(f"{outdir}/{chrom}", exist_ok=True)

    vcf = f"{phased_vcf_dir}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz"
    plink = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info"

    vcf_to_plink_cmd = f"plink2 --vcf {vcf} --make-pgen --out {plink} --max-alleles 2 --silent --threads {threads}"

    print(
        f"🔁 Converting vcf: {phased_vcf_dir} to plink at output directory: {phased_vcf_dir}/{chrom}/cellSNP.cells.phased"
    )

    run_subprocess(cmd=vcf_to_plink_cmd, step_name="Phased VCF to plink")

    make_temp_pvar_header_cmd = f"grep '#' {plink}.pvar > {plink}_tmp.pvar"  # make temp pvar file with the same header

    run_subprocess(
        cmd=make_temp_pvar_header_cmd, step_name="Make new plink.pvar header"
    )

    # this cmd reformats the pvar rsid column. rsid is replaced with chr_pos_ref_alt
    make_temp_pvar_cols_cmd = f'grep -v "#" {plink}.pvar | awk \'BEGIN{{FS=OFS="\\t"}}{{print $1 FS $2 FS $1 "_" $2 "_" $4 "_" $5 FS $4 FS $5 FS $6 FS $7}}\' >> {plink}_tmp.pvar'

    run_subprocess(
        cmd=make_temp_pvar_cols_cmd, step_name="Modify new plink.pvar columns"
    )

    # this cmd overwrites the input plink pvar file with the temporary plink pvar file, updating the rsid's for the original file
    overwrite_input_vcf_cmd = f"cp {plink}_tmp.pvar {plink}.pvar"

    run_subprocess(
        cmd=overwrite_input_vcf_cmd,
        step_name="Applying modifications to input plink file",
    )
    # file cleanup
    if os.path.isfile(f"{plink}_tmp.pvar"):
        print(f"🧹Removing temporary plink .pvar file: {plink}_tmp.pvar")
        os.remove(f"{plink}_tmp.pvar")


# TODO: need to preprocess the reference same as above?
#       just need to convert rsid to chr_pos_ref_alt


@log_function
def vcf_to_plink_ref(vcf, outdir, chrom, threads=1):
    """convert reference vcf file to plink and change rsid to chr_pos_ref_alt format, to extract common snps between ref and query data

    Args:
        vcf (str): path to reference vcf file containing candidate snps
        outdir (str): directory to output the modified reference plink data
        chrom (str): chromosome
        threads (int): number of threads to use
    """
    # generate output file name
    if os.path.basename(vcf).endswith(".vcf.gz"):
        ref_basename = os.path.basename(vcf)[
            :-7
        ]  # get basename, remove .vcf.gz file extension
    else:
        raise ValueError(f"The input --vcf file: {vcf} is not a vcf.gz file")
    output_ref_plink = f"{outdir}/{chrom}/ref_{ref_basename}"
    vcf_to_plink_cmd = f"plink2 --vcf {vcf} --make-pgen --out {output_ref_plink} --silent --max-alleles 2 --threads {threads}"

    print(f"🔁 Converting vcf: {vcf} to plink at output directory: {outdir}/{chrom}")

    run_subprocess(cmd=vcf_to_plink_cmd, step_name="Reference VCF to plink conversion")

    # make_temp_pvar_header_cmd = f"grep '#' {output_ref_plink}.pvar > {output_ref_plink}_tmp.pvar"  # make temp pvar file with the same header

    # run_subprocess(
    #     cmd=make_temp_pvar_header_cmd, step_name="Make new plink.pvar header"
    # )

    # # this cmd reformats the pvar rsid column. rsid is replaced with chr_pos_ref_alt
    # make_temp_pvar_cols_cmd = f'grep -v "#" {output_ref_plink}.pvar | awk \'BEGIN{{FS=OFS="\\t"}}{{print $1 FS $2 FS $1 "_" $2 "_" $4 "_" $5 FS $4 FS $5 FS $6 FS $7}}\' >> {output_ref_plink}_tmp.pvar'

    # run_subprocess(
    #     cmd=make_temp_pvar_cols_cmd, step_name="Modify new plink.pvar columns"
    # )

    # # this cmd overwrites the input plink pvar file with the temporary plink pvar file, updating the rsid's for the original file
    # overwrite_input_vcf_cmd = f"cp {output_ref_plink}_tmp.pvar {output_ref_plink}.pvar"

    # run_subprocess(
    #     cmd=overwrite_input_vcf_cmd,
    #     step_name="Applying modifications to input plink file",
    # )
    # # file cleanup
    if os.path.isfile(f"{output_ref_plink}_tmp.pvar"):
        print(f"🧹Removing temporary plink .pvar file: {output_ref_plink}_tmp.pvar")
        os.remove(f"{output_ref_plink}_tmp.pvar")


@log_function
def extract_shared_snps(vcf, outdir, chrom, threads=1):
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
    print(f"🪝 Extracting shared SNPs between input data and reference data (chromosome: {chrom}) ...")

    # plink file output from vcf_to_plink
    plink = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info"
    # plink file output from vcf_to_plink_ref
    if os.path.basename(vcf).endswith(".vcf.gz"):
        ref_basename = os.path.basename(vcf)[
            :-7
        ]  # get basename, remove .vcf.gz file extension
    else:
        raise ValueError(f"The input --vcf file: {vcf} is not a vcf.gz file")
    output_ref_plink = f"{outdir}/{chrom}/ref_{ref_basename}"

    # make TSVs containing shared snps based on chr, pos, ref, alt 
    make_shared_snp_tsvs_cmd = f"awk 'NR==FNR{{a[$1,$2,$4,$5];next}} ($1,$2,$4,$5) in a{{print $3}}' {plink}.pvar {output_ref_plink}.pvar > {output_ref_plink}.snps_ref && \
        awk 'NR==FNR{{a[$1,$2,$4,$5];next}} ($1,$2,$4,$5) in a{{print $3}}' {output_ref_plink}.pvar {plink}.pvar > {plink}.snps"

    run_subprocess(
        cmd=make_shared_snp_tsvs_cmd, step_name="Make TSV files containing shared SNPs"
    )

    # create plink files that are filtered so they only contain SNPs present in both data and reference
    filter_shared_plink_cmd = f"plink2 --threads {threads} --pfile {plink} --extract {plink}.snps --make-pgen 'psam-cols='fid,parents,sex,phenos --out {plink}_shared_snps --max-alleles 2 --rm-dup force-first && \
        plink2 --threads {threads} --pfile {output_ref_plink} --extract {output_ref_plink}.snps_ref --make-pgen --out {output_ref_plink}_shared_snps --max-alleles 2"

    run_subprocess(
        cmd=filter_shared_plink_cmd,
        step_name=f"Make filtered plink files containing shared SNPs: {plink}_shared_snps, {output_ref_plink}_shared_snps",
    )
    # file cleanup
    remove_plink(plink)
    remove_plink(output_ref_plink)

    for file in [f"{output_ref_plink}.snps_ref", f"{plink}.snps"]:
        print(f"🧹Removing temporary file: {outdir}/{chrom}/ld_snps2filter.tsv")
        os.remove(file)



# @log_function
# def prune(vcf, outdir, chrom, threads=1):
#     """Perform LD-pruning to remove highly correlated SNPs, retaining only one SNP from each LD block

#     Args:
#         vcf (str): path to vcf file containing reference dataset eg. 1000 genomes, hgdp, etc.
#         outdir (str): path to output plink file
#         chrom (str): chromosome
#         threads (int): number of threads to use
#     Raises:
#         ValueError: ValueError if vcf not ending in ".vcf.gz"
#     """
#     print(f"🪴 Performing LD-pruning")

#     plink_shared = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info_shared_snps"

#     # plink file output from extract_shared_snps
#     if os.path.basename(vcf).endswith(".vcf.gz"):
#         ref_basename = os.path.basename(vcf)[
#             :-7
#         ]  # get basename, remove .vcf.gz file extension
#     else:
#         raise ValueError(f"The input --vcf file: {vcf} is not a vcf.gz file")
#     output_ref_plink_shared = f"{outdir}/{chrom}/ref_{ref_basename}_shared_snps"

#     # Perform LD-pruning on the reference dataset to identify which SNPs to remove / keep

#     plinK_prune_ref_cmd = f" plink2 --threads {threads} \
#         --pfile {output_ref_plink_shared} \
#         --indep-pairwise 50 5 0.5 \
#         --max-alleles 2 \
#         --out {output_ref_plink_shared}_pruned"  # --rm-dup force-first \

#     run_subprocess(
#         cmd=plinK_prune_ref_cmd, step_name=f"Pruning {output_ref_plink_shared}_pruned"
#     )

#     # Create a new reference file containing only one SNP from each LD-block
#     apply_pruning_filter_ref_cmd = f" plink2 --threads {threads} \
#             --pfile {output_ref_plink_shared} \
#             --extract {output_ref_plink_shared}_pruned.prune.in \
#             --make-pgen \
#             --out {output_ref_plink_shared}_pruned"

#     run_subprocess(
#         cmd=apply_pruning_filter_ref_cmd,
#         step_name="Filtering pruned SNPS for reference",
#     )

#     # Create a new query file containing only one SNP from each LD-block (based on the reference pruning)
#     apply_pruning_filter_cmd = f"plink2 --threads {threads} \
#             --pfile {plink_shared} \
#             --extract {output_ref_plink_shared}_pruned.prune.in \
#             --make-pgen \
#             --out {plink_shared}_pruned"

#     run_subprocess(
#         cmd=apply_pruning_filter_cmd, step_name="Filtering pruned SNPS for query data"
#     )

#     # file cleanup
#     remove_plink(plink_shared)
#     remove_plink(output_ref_plink_shared)
#     remove_plink(f"{output_ref_plink_shared}_pruned") # remove pruned ref - not used downstream

#     # NOTE: skipping some steps from drews pipeline but I think they are unnecessary double check with her abt this


def prune_modified(vcf, outdir, chrom, threads=1):
    """Perform LD-pruning to remove highly correlated SNPs, retaining only one SNP from each LD block

    Args:
        vcf (str): path to vcf file containing reference dataset eg. 1000 genomes, hgdp, etc.
        outdir (str): path to output plink file
        chrom (str): chromosome
        threads (int): number of threads to use
    Raises:
        ValueError: ValueError if vcf not ending in ".vcf.gz"
    """
    print(f"🪴 Performing LD-pruning (chromosome: {chrom}) ...")

    plink_shared = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info_shared_snps"

    # plink file output from extract_shared_snps
    if os.path.basename(vcf).endswith(".vcf.gz"):
        ref_basename = os.path.basename(vcf)[
            :-7
        ]  # get basename, remove .vcf.gz file extension
    else:
        raise ValueError(f"The input --vcf file: {vcf} is not a vcf.gz file")
    output_ref_plink_shared = f"{outdir}/{chrom}/ref_{ref_basename}_shared_snps"

    # Perform LD-pruning on the reference dataset to identify which SNPs to remove / keep
    plinK_prune_ref_cmd = f" plink2 --threads {threads} \
            --pfile {output_ref_plink_shared} \
            --indep-pairwise 50 5 0.5 \
            --max-alleles 2 \
            --out {output_ref_plink_shared}_pruned"  # --rm-dup force-first \

    run_subprocess(
        cmd=plinK_prune_ref_cmd,
        step_name=f"Pruning reference file {output_ref_plink_shared}_pruned",
    )

    # Create a new reference file containing only one SNP from each LD-block
    apply_pruning_filter_ref_cmd = f" plink2 --threads {threads} \
            --pfile {output_ref_plink_shared} \
            --extract {output_ref_plink_shared}_pruned.prune.in \
            --make-pgen \
            --out {output_ref_plink_shared}_pruned"

    run_subprocess(
        cmd=apply_pruning_filter_ref_cmd,
        step_name="Filtering pruned SNPS for reference",
    )

    # join the reference and query files using the snp position and alleles
    join_cmd = f'awk -F"\\t" \'BEGIN{{OFS=FS = "\\t"}} NR==FNR{{a[$1 FS $2 FS $4 FS $5] = $0; next}} {{ind = $1 FS $2 FS $4 FS $5}} ind in a {{print a[ind], $3}}\' {output_ref_plink_shared}_pruned.pvar {plink_shared}.pvar | grep -v "##" > {outdir}/{chrom}/subset_pruned_data_1000g_key.txt'

    run_subprocess(cmd=join_cmd, step_name="Making key")

    # create the prune.in file to use
    make_prune_in_cmd = f'grep -v "##" {outdir}/{chrom}/subset_pruned_data_1000g_key.txt | awk \'BEGIN{{FS=OFS="\t"}}{{print $NF}}\' > {plink_shared}.prune.in'
    run_subprocess(cmd=make_prune_in_cmd, step_name="Making list of snps to keep")

    # Create a new query file containing only one SNP from each LD-block (based on the reference pruning)
    # NOTE: updated the --extract prune.in file
    apply_pruning_filter_cmd = f"plink2 --threads {threads} \
            --pfile {plink_shared} \
            --extract {plink_shared}.prune.in \
            --make-pgen \
            --rm-dup 'force-first' \
            --out {plink_shared}_pruned"

    run_subprocess(
        cmd=apply_pruning_filter_cmd, step_name="Filtering pruned SNPS for query data"
    )

    copy_pvar_cmd = f"cp {plink_shared}_pruned.pvar {plink_shared}_pruned_original.pvar"
    run_subprocess(cmd=copy_pvar_cmd, step_name="Copying output .pvar")

    # make list of snps to keep in the vcf
    make_snps2keep_cmd = f'grep -v "#" {plink_shared}_pruned_original.pvar | awk \'BEGIN{{FS=OFS="\t"}}{{print($3)}}\' > {outdir}/{chrom}/snps2keep.txt'
    run_subprocess(cmd=make_snps2keep_cmd, step_name="Making list of snps to keep")

    make_modified_pvar_header_cmd = f'grep "#CHROM" {outdir}/{chrom}/subset_pruned_data_1000g_key.txt > {plink_shared}_pruned.pvar'
    run_subprocess(
        cmd=make_modified_pvar_header_cmd, step_name="writing new .pvar header"
    )

    # get the SNPs that match between snps2keep and 1000g_key
    make_modified_pvar_cmd = f"grep -Ff {outdir}/{chrom}/snps2keep.txt {outdir}/{chrom}/subset_pruned_data_1000g_key.txt >> {plink_shared}_pruned.pvar"
    run_subprocess(cmd=make_modified_pvar_cmd, step_name="Writing modified .pvar file")

    # the next couple of commands replace the header for the pruned query plink file and use the header for the reference plink file

    # create a temporary pvar, with the last column removed
    make_temp_pvar_cmd = f"awk 'BEGIN{{FS=OFS=\"\\t\"}}NF{{NF-=1}};1' < {plink_shared}_pruned.pvar > {plink_shared}_pruned_temp.pvar"
    run_subprocess(cmd=make_temp_pvar_cmd, step_name="Writing modified temp .pvar file")

    create_header_again_cmd = (
        f'grep "##" {output_ref_plink_shared}_pruned.pvar > {plink_shared}_pruned.pvar'
    )
    run_subprocess(
        cmd=create_header_again_cmd, step_name="Re-writing modified .pvar file header"
    )
    # delete any empty lines in the temp pvar
    rm_empty_lines_cmd = f'sed -i "/^$/d" {plink_shared}_pruned_temp.pvar'

    run_subprocess(cmd=rm_empty_lines_cmd, step_name="Removing empty lines.")
    # add the original data back to the pruned query file (after updating the header)
    update_pvar_cmd = (
        f"cat {plink_shared}_pruned_temp.pvar >> {plink_shared}_pruned.pvar"
    )

    run_subprocess(
        cmd=update_pvar_cmd, step_name="Create query -pvar after updating header file."
    )  # NOTE: this pvar is used to create the filterfile (ld_snps2filter)


    # file cleanup
    remove_plink(plink_shared)
    remove_plink(output_ref_plink_shared)
    remove_plink(f"{output_ref_plink_shared}_pruned") # remove pruned ref - not used downstream
    remove_plink("f{plink_shared}_pruned_temp")

    for file in [f"{outdir}/{chrom}/snps2keep.txt", f"{outdir}/{chrom}/subset_pruned_data_1000g_key.txt", f"{plink_shared}_pruned_original.pvar", f"{plink_shared}_pruned_temp.pvar"]:
        if os.path.isfile(file):
            print(f"🧹Removing temporary file: {file}")
            os.remove(file)
    
    # make_reference_bed_cmd = f"plink2 --threads {threads} --pfile {output_ref_plink_shared}_pruned --make-bed --out {output_ref_plink_shared}_pruned"
    # # NOTE: this output is not used in any downstream commands, therefore this does nothing as far as I can tell
    # run_subprocess(
    #     cmd=make_reference_bed_cmd,
    #     step_name="Make reference bed file.",
    # )



@log_function
def filter_umi(phased_vcf_dir, outdir, chrom, threads=1):
    """Filter VCF so that it contains only the LD-pruned snps (output from prune step)

    Args:
    vcf (str): path to vcf file containing the sample vcfs for each chromosome
    outdir (str): path to output plink file
    chrom (str): chromosome
    threads (int): number of threads to use
    """

    print(f"🪴 Applying LD-pruning to CellSNP VCF (chromosome: {chrom}) ...")

    vcf = f"{phased_vcf_dir}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz"
    plink_pruned = (
        f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info_shared_snps_pruned"
    )

    # NOTE: check if the filterfile is the same as plink_pruned.prune.in?? if so, and the pruned plink file is not used downstream, can skip filtering plink files above and maybe also some of this step
    make_ld_filtered_snps_tsv_cmd = f'grep -v "#" {plink_pruned}.pvar | awk \'BEGIN{{FS=OFS="\\t"}}{{print($1,$2)}}\' > {outdir}/{chrom}/ld_snps2filter.tsv'

    run_subprocess(
        cmd=make_ld_filtered_snps_tsv_cmd,
        step_name="Generating tsv with chromosome and position of SNPs to keep after LD-filtering",
    )

    apply_pruning_filter_vcf_cmd = f"gunzip -c {vcf} | sed 's/^chr//g' | bcftools view -T {outdir}/{chrom}/ld_snps2filter.tsv --threads {threads} -Oz -o {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz"

    run_subprocess(
        cmd=apply_pruning_filter_vcf_cmd,
        step_name="Removing pruned SNPs from the cellSNP VCF",
    )

    # NOTE: I added the indexing step to fix error in concatenation step, not in dre'ws original pipeline
    bcftools_index_cmd = f"bcftools index -f {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz"

    run_subprocess(bcftools_index_cmd, step_name="Indexing output vcf files")

    # file cleanup
    remove_plink(plink_pruned)

# add in: filter RAF here 

def filter_raf(min_raf, outdir, chrom, threads):
    """Filter vcf using a minimum reference allele frequency threshold

    Args:
        min_raf (float): Minimum reference allele frequency, SNPs with RAD below this threshold are removed
        outdir (str): output directory path
        threads (int): Number of threads to use
    """

    print(f"🧬 Filtering pruned sample VCF for RAF > {min_raf} (chromosome: {chrom}).")

    # Generate path to the pruned cellSNP SNPs vcf
    pruned_vcf = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz"

    filter_raf_cmd = f"bcftools filter -i 'RAF>{min_raf}' --threads {threads} -Oz -o {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.raf.pruned.vcf.gz {pruned_vcf}"
    run_subprocess(filter_raf_cmd, step_name=f"Filtering VCF on RAF > {min_raf}")

    tabix_cmd = f"tabix -p vcf {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.raf.pruned.vcf.gz"
    run_subprocess(tabix_cmd, step_name="Indexing RAF-filtered vcf")


def filter_umi_ref(vcf, outdir, chrom, threads=1):
    """Filter VCF so that it contains only the LD-pruned snps (output from prune step)

    Args:
    ref_vcf (str): path to vcf file containing reference dataset eg. 1000 genomes, hgdp, etc.
    outdir (str): path to output plink file
    chrom (str): chromosome
    threads (int): number of threads to use
    """

    print(f"🪴 Creating a vcf for reference data containing the pruned sample SNPs (chromosome: {chrom})")
    
    # sample / query pruned vcf 
    pruned_vcf  = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info.raf.pruned.vcf.gz"

    # generate output file name
    if os.path.basename(vcf).endswith(".vcf.gz"):
        ref_basename = os.path.basename(vcf)[
            :-7
        ]  # get basename, remove .vcf.gz file extension
    else:
        raise ValueError(f"The input --vcf file: {vcf} is not a vcf.gz file")

    pruned_ref_vcf = f"{outdir}/{chrom}/ref_{ref_basename}_pruned.vcf.gz"

    # apply_pruning_filter_ref_vcf_cmd = f"gunzip -c {vcf} | sed 's/^chr//g' | bcftools view -T {outdir}/{chrom}/ld_snps2filter.tsv --threads {threads} -Oz -o {pruned_ref_vcf}"

    # filter the reference VCF to contain just the SNPs in the pruned sample vcf 
    apply_pruning_filter_ref_vcf_cmd = f"bcftools view --regions-file {pruned_vcf} {vcf} -Oz -o {pruned_ref_vcf}"

    run_subprocess(
        cmd=apply_pruning_filter_ref_vcf_cmd,
        step_name="Removing pruned SNPs from the reference VCF",
    )
    bcftools_index_cmd = f"bcftools index -f {pruned_ref_vcf}"

    run_subprocess(bcftools_index_cmd, step_name="Indexing pruned reference vcf")

    if os.path.isfile(f"{outdir}/{chrom}/ld_snps2filter.tsv"):
        print(f"🧹Removing temporary file: {outdir}/{chrom}/ld_snps2filter.tsv")
        os.remove(f"{outdir}/{chrom}/ld_snps2filter.tsv")


@log_function
def prune_chromosome(phased_vcf_dir, vcf, min_raf, outdir, chrom, threads=1):
    """Runs all the pruning functions for one chromosome; feeds the command line args to each function

    Args:
        phased_vcf_dir (str): Path to glimpse output directory, containing input *phased* VCF files containing candidate SNPs: currently only works with VCF for a single chromosome.
        vcf (str): Path to VCF files from the input vcf_csv file
        outdir (str): Path to output directory for pruned plink files, will be created if it does not exist
        chrom (str): Chromosome number for the vcf provided to --vcf, in the format "chr1", "chr2" etc, from the vcf_csv
        threads (int, optional): Number of threads to use. Defaults to 1.
    """

    make_outdir(outdir=outdir, chrom=chrom)
    vcf_to_plink(
        phased_vcf_dir=phased_vcf_dir, outdir=outdir, chrom=chrom, threads=threads
    )
    vcf_to_plink_ref(vcf=vcf, outdir=outdir, chrom=chrom, threads=threads)
    extract_shared_snps(vcf=vcf, outdir=outdir, chrom=chrom, threads=threads)
    prune_modified(vcf=vcf, outdir=outdir, chrom=chrom, threads=threads)
    # prune(vcf=vcf, outdir=outdir, chrom=chrom, threads=threads)
    filter_umi(
        phased_vcf_dir=phased_vcf_dir, outdir=outdir, chrom=chrom, threads=threads
    )
    filter_raf(min_raf=min_raf, outdir=outdir, chrom=chrom, threads=threads)
    filter_umi_ref(vcf=vcf, outdir=outdir, chrom=chrom, threads=1)

def main():
    start = timer()
    args = parse_arguments()

    # chrom_list = [f'chr{i}' for i in range(1, 23)] replace this with keys in chrom dictionary
    vcf_path_dict = get_chr_vcfs(args.vcf_csv)

    ## DEBUGGING:
    print(vcf_path_dict)
    print(args)

    # map functions across each chromosome

    with ProcessPoolExecutor(max_workers=args.threads) as executor:

        executor.map(
            prune_chromosome,
            repeat(args.phased_vcf_dir),
            vcf_path_dict.values(),
            repeat(args.min_raf),
            repeat(args.outdir),
            vcf_path_dict.keys(),
        )

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    print(f"⏰ Pruning finished in {elapsed}")


if __name__ == "__main__":
    main()
