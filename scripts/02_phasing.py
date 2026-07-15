# perform phasing with GLIMPSE
import argparse
import os
import re
import pandas as pd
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
from timeit import default_timer as timer
import datetime
from logger import logger as log


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Wrapper for execution of GLIMPSE1: performs phasing for the cellsnp-lite SNP calls VCF. \nIf you use GLIMPSE1, please cite Rubinacci et al. (https://doi.org/10.1038/s41588-020-00756-0)"
    )
    # TODO: description = add reference

    parser.add_argument(
        "--vcf-csv",
        required=True,
        type=lambda x: validate_file(x, "--vcf-csv"),
        help='Path to reference vcf csv, should be a csv containing 2 columns; column one should contain chromosome number (eg. "chr1" style notation), column two should contain the path to the corresponding reference VCF file for that chromosome containing candidate SNPs.',
    )
    parser.add_argument(
        "--input-snps",
        required=True,
        type=lambda x: validate_directory(x, "--input-snps"),
        help="Input snps directory - corresponds to the cellsnp-lite output directory containing VCFs",
    )
    # parser.add_argument('--chunks', required=True, type=lambda x: validate_file(x, '--chunks'),
    #                     help='Glimpse chunk coords for provided chromosome')

    parser.add_argument(
        "--glimpse-csv",
        required=True,
        type=lambda x: validate_file(x, "--glimpse-csv"),
        help="Path to csv with the following columns: (1) chromsome name (eg. chr1), (2) path to file containing Glimpse chunk coords for that chromosome, (3) path to file containing the genomic map for glimpse for that chromosome",
    )
    parser.add_argument(
        "--outdir",
        required=True,
        type=str,
        help="Output directory for glimpse",
    )
    # parser.add_argument(
    #     "--log",
    #     required=False,
    #     type = str,
    #     default = "glimpse.log",
    #     help="Path to glimpse log file")
    parser.add_argument(
        "--min-info",
        type=float,
        default=0.2,
        help="Minimum threshold for GLIMPSE INFO score, which measures imputation quality",
    )
    parser.add_argument(
        "--threads", type=int, default=1, help="Number of threads to use"
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging verbosity (default: INFO)",
    )

    args = parser.parse_args()

    # Optional validation: Check if --log is provided and is a valid file path
    # if args.log:
    #     if not os.path.isdir(os.path.dirname(args.log)):
    #         raise argparse.ArgumentTypeError(
    #             f"Directory for log file does not exist: {os.path.dirname(args.log)}"
    #         )

    return args


# TODO: validate chromosome(S) is actually present in --vcf: make sure


def read_chunks(chunks):
    # read in the table defining the chunked genome, read in the required columns only
    chunks_df = pd.read_csv(chunks, sep="\t", header=None, usecols=[0, 2, 3])
    chunks_df.columns = ["chunk_number", "coords_with_buffer", "coords_no_buffer"]

    return chunks_df


def read_glimpse_inputs(glimpse_csv):
    """read in the glimpse csv

    Args:
        glimpse_csv (str): Path to csv with the following columns: (1) chromsome name (eg. chr1), (2) path to file containing Glimpse chunk coords for that chromosome, (3) path to file containing the genomic map for glimpse for that chromosome
    """

    glimpse_df = pd.read_csv(glimpse_csv, header=None)
    glimpse_df.columns = ["chrom", "chunks", "genome_map"]

    return glimpse_df


@log_function
def glimpse_phase_chunk(
    chunk_number,
    input_region,
    output_region,
    input_snps,
    chrom,
    vcf_path_dict,
    genome_map,
    outdir,
    # log,
):
    """Run Glimpse phasing for a single chunk of a chromosome

    Args:
        chunk_number (int): Chromosome chunk index
        chunks_df (pandas DataFrame): dataframe containing all the chunk indices and corresponding chromosomal coordinates with and without buffer regions, as produced by glimpse chunk, and read_chunks function
        input_snps (str): path to input snps file
        chrom (str): chromosome number eg. "chr1"
        vcf_path_dict (dict): dict with mapping between chr and path to the input reference vcf file
        genome_map (str): path to the genome map file
        outdir (str): path to the output directory
        log (str): path to the log file for glimpse to save its logging output. NOTE this currently gets overwritten each time a new chunk is processed ...
    """

    # glimpse runs on each chunk separately.

    log.debug(f"👁️ Running GLIMPSE phasing for {chrom} chunk {chunk_number}...")

    vcf = vcf_path_dict[chrom]
    chunk_log = f"{outdir}/{chrom}/glimpse_chunk_{chunk_number}.log"

    glimpse_phase_cmd = f"GLIMPSE_phase --input {input_snps}/{chrom}/cellSNP.cells.vcf.gz \
                --reference {vcf} \
                --input-region {input_region} \
                --output-region {output_region} \
                --thread 1 \
                --map {genome_map} \
                --output {outdir}/{chrom}/glimpse_imputed_{chunk_number}.bcf \
                --log {chunk_log}"

    run_subprocess(
        glimpse_phase_cmd, f"Glimpse phasing for {chrom} chunk {chunk_number}"
    )
    return "Success!"


@log_function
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
    for root, dirs, files in os.walk(f"{outdir}/{chrom}"):
        for file in files:
            if re.match(r"glimpse_imputed_\d+\.bcf$", file):
                chunks_filepaths.append(f"{root}/{file}")

    with open(f"{outdir}/{chrom}/chunks_list.txt", "w") as f:
        for chunk in chunks_filepaths:
            f.write(f"{chunk}\n")

    # Ligate the chunks back into one chromosome bcf file
    log.debug(f"🔗 Ligating GLIMPSE chunks ...")
    glimpse_ligate_cmd = f"GLIMPSE_ligate --input {outdir}/{chrom}/chunks_list.txt \
        --output {outdir}/{chrom}/cellSNP.cells.phased.bcf \
        --thread {threads}"

    run_subprocess(glimpse_ligate_cmd, f"Glimpse ligation for {chrom}")

    # cleanup chunk files
    for file in chunks_filepaths:
        if os.path.isfile(file):
            log.debug(f"🧹Removing chunk file: {file}")
            os.remove(file)
        if os.path.isfile(f"{file}.csi"):  # remove the index files as well
            os.remove(f"{file}.csi")

    # index the output bcf
    bcftools_index_cmd = f"bcftools index -f {outdir}/{chrom}/cellSNP.cells.phased.bcf"
    run_subprocess(bcftools_index_cmd, "GLIMPSE output bcf indexation")

    # convert bcf to vcf
    bcf_to_vcf_cmd = f"bcftools convert -Oz -o {outdir}/{chrom}/cellSNP.cells.phased.vcf.gz {outdir}/{chrom}/cellSNP.cells.phased.bcf"
    run_subprocess(bcf_to_vcf_cmd, "GLIMPSE output bcf conversion to vcf")

    filter_info_cmd = f"bcftools filter -i 'INFO/INFO > {min_info}' -Oz -o {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz  {outdir}/{chrom}/cellSNP.cells.phased.vcf.gz"
    run_subprocess(filter_info_cmd, "GLIMPSE INFO filter")

    # index vcf
    tabix_index_cmd = (
        f"tabix -p vcf {outdir}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz"
    )
    run_subprocess(tabix_index_cmd, "GLIMPSE vcf tabix indexation")

    output_files = [
        f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz",
        f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz.tbi",
        # f"{outdir}/{chrom}/cellSNP.cells.phased.bcf",
        # f"{outdir}/{chrom}/cellSNP.cells.phased.bcf.csi",
        # f"{outdir}/{chrom}/cellSNP.cells.phased.vcf",
        # f"{outdir}/{chrom}/cellSNP.cells.phased.vcf.tbi",
        # f"{outdir}/{chrom}/chunks_list.txt",
    ]

    for file in output_files:
        if not os.path.isfile(file):
            raise FileNotFoundError(
                f"❌ The expected output file {file} was not created. Glimpse phasing may have failed"
            )
        else:
            return "Success!"

    # TODO: cleanup the bcf if this is no longer used downstream?


def get_glimpse_arg_df(glimpse_path_df):
    """Get chunks for each chromosome, return the iterables to map over i.e. each chromosome/chunk combination, path to glimpse map and chunk files

    Args:
        glimpse_path_df (pandas dataframe): pandas dataframe as output by read_glimpse_inputs
    """

    chunk_df_list = []

    # read in the chunk df for each chromsome

    for chrom in glimpse_path_df["chrom"].tolist():
        # get chunks for this chromosome
        chunks = glimpse_path_df.loc[glimpse_path_df["chrom"] == chrom, "chunks"].iloc[
            0
        ]
        chunks_df = read_chunks(chunks=chunks)
        chunks_df["chrom"] = chrom
        chunk_df_list.append(chunks_df)

    # combine into single df with all chunks for all chroms
    all_chrom_chunks_df = pd.concat(chunk_df_list, axis=0, ignore_index=True)

    # combine with the glimpse input paths specified in glimpse csv
    # each row in this df represents the combinaiton of arguments to run the pipeline on 1 chunk

    glimpse_arg_df = pd.merge(
        glimpse_path_df, all_chrom_chunks_df, on="chrom", how="outer"
    )

    return glimpse_arg_df


def main():
    start = timer()

    args = parse_arguments()
    log.setLevel(args.log_level)

    glimpse_path_df = read_glimpse_inputs(args.glimpse_csv)
    glimpse_arg_df = get_glimpse_arg_df(glimpse_path_df=glimpse_path_df)
    vcf_path_dict = get_chr_vcfs(args.vcf_csv)

    os.makedirs(args.outdir, exist_ok=True)
    for chrom in set(glimpse_arg_df["chrom"]):
        make_outdir(
            outdir=args.outdir, chrom=chrom
        )  # TODO maybe replace this function with os.makedirs

    # run glimpse in parallel across chromosome chunks
    with ProcessPoolExecutor(max_workers=args.threads) as executor:

        results = executor.map(
            glimpse_phase_chunk,
            glimpse_arg_df["chunk_number"].tolist(),
            glimpse_arg_df["coords_with_buffer"].tolist(),  # input region
            glimpse_arg_df["coords_no_buffer"].tolist(),  # output region
            repeat(args.input_snps),
            glimpse_arg_df["chrom"].tolist(),
            repeat(vcf_path_dict),  # TODO: read in the vcf as dict;
            glimpse_arg_df["genome_map"].tolist(),
            repeat(args.outdir),
            # repeat(args.log),
        )

        for i, result in enumerate(results):
            try:
                log.debug(
                    f'Task {i+1} (chunk {glimpse_arg_df["chunk_number"][i]}) result: {result}'
                )
            except Exception as e:
                log.error(
                    f'Task {i+1}  (chunk {glimpse_arg_df["chunk_number"][i]}) failed: {e}'
                )

    # use extra threads if possible. only used if multiples of n_chrom are used eg 22, 44
    nchrom = glimpse_arg_df["chrom"].nunique()
    threads_per_chrom = 1 if nchrom < args.threads else nchrom // args.threads

    # ligate the chunks together into phased chromosome, convert to vcf and index
    chroms = list(set(glimpse_arg_df["chrom"]))
    with ProcessPoolExecutor(max_workers=max(22, nchrom)) as executor:

        ligate_results = executor.map(
            glimpse_ligate_chunks,
            chroms,
            repeat(args.outdir),
            repeat(threads_per_chrom),
            repeat(args.min_info),
        )

        for i, result in enumerate(ligate_results):
            chromosome = chroms[i]
            try:
                log.info(f"✅ Processed {chromosome} result: {result}")
            except Exception as e:
                log.error(f"❌ Error processing {chromosome}: {e}")
    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    log.info(f"⏰ Phasing finished in {elapsed}")


if __name__ == "__main__":
    main()

# REFER TO GLMPSE 1 manual: https://odelaneau.github.io/GLIMPSE/glimpse1/
