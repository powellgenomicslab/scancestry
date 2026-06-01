import argparse
import os
import subprocess
import pandas as pd
from timeit import default_timer as timer
import datetime
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
import warnings
from utility_functions import (
    validate_file,
)
from logger import logger as log

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Compute quality metrics and organise pipeline outputs."
    )

    parser.add_argument(
        "--outdir",
        type=str,
        required=True,
        help="Output directory containing scAncestry results.",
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


    return parser.parse_args()

# get the number of variants called by cellsnp-lite 
def get_n_variants_cellsnplite(outdir:str, chrom:str) -> int:
    """get number of variants called for a single chromosome from the cellsnp-lite output vcf

    Args:
        outdir (str): output directory for scancestry 
        chrom (str): chromosome name ("chr1" etc.)

    Returns:
        int: the number of SNPs called for the provided chromosome
    """

    # get result for one chromosome
    vcf = f"{outdir}/cellsnp-lite/{chrom}/cellSNP.cells.vcf.gz"

    get_n_snps_cmd = f"bcftools stats {vcf} | grep '^SN.*number of SNPs' | cut -f 4" # parse output field from bcftools stats 
    nsnps_result = subprocess.run(get_n_snps_cmd, shell=True, check=True, text=True, capture_output=True)

    if nsnps_result.returncode != 0:
        log.error('❌ Could not determine number of SNPs called by cellsnp-lite')
        exit(1)
    else:
        return int(nsnps_result.stdout)


def get_info_filtered_stats(outdir:str, chrom:str) -> dict:
    """get total variants and 0/0, 0/1, 1/1 genotype counts for a single chromosome from the post-imputation INFO-filtered VCF

    Args:
        outdir (str): output directory for scancestry
        chrom (str): chromosome name ("chr1" etc.)

    Returns:
        dict: keys n_snps, n_ref_hom, n_non_ref_hom, n_hets
    """

    vcf = f"{outdir}/glimpse/{chrom}/cellSNP.cells.phased.filtered.info.vcf.gz"

    cmd = f"bcftools stats -s - {vcf}" # PSC line gives per-sample 0/0, 0/1, 1/1 counts
    result = subprocess.run(cmd, shell=True, check=True, text=True, capture_output=True)

    if result.returncode != 0:
        log.error('❌ Could not get bcftools stats for post-imputation INFO-filtered VCF')
        exit(1)

    n_snps = n_ref_hom = n_non_ref_hom = n_hets = None
    for line in result.stdout.splitlines():
        if line.startswith("#"):
            continue
        fields = line.split("\t")
        if fields[0] == "SN" and "number of SNPs" in line:
            n_snps = int(fields[3])
        elif fields[0] == "PSC":
            # PSC cols: id sample nRefHom nNonRefHom nHets ...
            n_ref_hom = int(fields[3])
            n_non_ref_hom = int(fields[4])
            n_hets = int(fields[5])

    return {
        "n_snps": n_snps,
        "n_ref_hom": n_ref_hom,
        "n_non_ref_hom": n_non_ref_hom,
        "n_hets": n_hets,
    }


def get_n_variants_admixture(outdir:str) -> int:
    # Get number of rows in the beagle file used for input into admixture estimation 
    beagle_file = f"{outdir}/admix/merged/cellSNP.cells.phased.filtered.info.pruned.beagle.gl.gz"
    get_n_snps_cmd = f"zcat {beagle_file} | wc -l" # just get rownum for the beagle file 
    nsnps_result = subprocess.run(get_n_snps_cmd, shell=True, check=True, text=True, capture_output=True)

    if nsnps_result.returncode != 0:
        log.error('❌ Could not determine number of SNPs used for admixture estimation')
        exit(1)
    else:
        return (int(nsnps_result.stdout) - 1) # minus one to account for the row names


def get_qc_metrics_trace(outdir:str) -> dict:
    # read in trace output
    trace_results_file = f"{outdir}/pca/trace/superpop_pc10.ProPC.coord"
    trace_results = pd.read_csv(trace_results_file, sep='\t')

    # Fetch QC related stats
    trace_qc_metrics =  trace_results[["L", "K", "t", "Z"]].to_dict(orient="list")

    return trace_qc_metrics


def write_qc_report(outdir:str, n_var_cellsnp:int, info_filtered_totals:dict, n_var_admix:int, trace_qc_metrics:dict):
    """Write a txt file using metrics provided as arguments

    Args:
        n_var_cellsnp (int): Number of variants called for sample by cellsnp-lite (raw, pre-imputation)
        info_filtered_totals (dict): Total + 0/0, 0/1, 1/1 counts from the post-imputation INFO-filtered VCF
        n_var_admix (int): Number of pruned variants used for admixture estimation
        trace_qc_metrics (dict): PCA QC metrics from TRACE
    """

    # Rule-of-thumb quality thresholds based on Drew's testing
    T_THRESH=0.9815
    VAR_THRESH=20000

    # warn user about potential sample quality issues
    if trace_qc_metrics["t"][0] < T_THRESH:
        warnings.warn(
            f"❗️ PCA Procrustes similarity score (t) is below the recommended threshold ({T_THRESH})."
        )
    if trace_qc_metrics["L"][0] < VAR_THRESH:
        warnings.warn(
            f"❗️ Number of overlapping variants between sample and reference is below recommended threshold ({VAR_THRESH})"
        )

    qc_report = pd.DataFrame(
        {
            "Number of variants called by cellsnp-lite (raw, pre-imputation):": [f"{n_var_cellsnp:,}"],
            "Number of variants post-imputation and INFO filter:": [f"{info_filtered_totals['n_snps']:,}"],
            "  Homozygous reference (0/0):": [f"{info_filtered_totals['n_ref_hom']:,}"],
            "  Heterozygous (0/1):": [f"{info_filtered_totals['n_hets']:,}"],
            "  Homozygous alternate (1/1):": [f"{info_filtered_totals['n_non_ref_hom']:,}"],
            "Number of pruned variants used for Admixture estimation:": [f"{n_var_admix:,}"],
            "PCA number of overlapping loci (L):": [f"{int(trace_qc_metrics['L'][0]):,}"],
            f"PCA number of overlapping loci (L) > {VAR_THRESH} (False = poor quality):": int(trace_qc_metrics["L"][0]) > VAR_THRESH,
            "PCA Procrustes similarity score (t):": trace_qc_metrics["t"],
            f"PCA Procrustes similarity score (t) > {T_THRESH} (False = poor quality):": [trace_qc_metrics["t"][0] > T_THRESH ]
        }
    ).transpose()

    outfile_path = f"{outdir}/qc_report.tsv"
    qc_report.to_csv(outfile_path, sep='\t', index=True,  header=False)


def main():
    args = parse_arguments()
    log.setLevel(args.log_level)

    # get various qc metrics. Performs some checks and write to output qc report tsv

    # get the number of variants called in each chromosome by cellsnp-lite (raw, pre-imputation)
    chrom_list = [f"chr{i}" for i in range(1,23)]
    with ProcessPoolExecutor(max_workers=args.threads) as executor:
        n_snps_per_chr = executor.map(
            get_n_variants_cellsnplite,
            repeat(args.outdir),
            chrom_list,
            )
    n_var_cellsnp = sum(n_snps_per_chr)

    # get total + genotype-class counts from the post-imputation INFO-filtered VCF
    with ProcessPoolExecutor(max_workers=args.threads) as executor:
        info_filtered_per_chr = list(executor.map(
            get_info_filtered_stats,
            repeat(args.outdir),
            chrom_list,
            ))
    info_filtered_totals = {
        key: sum(d[key] for d in info_filtered_per_chr)
        for key in ["n_snps", "n_ref_hom", "n_non_ref_hom", "n_hets"]
    }

    n_var_admix = get_n_variants_admixture(outdir = args.outdir)
    trace_qc_metrics = get_qc_metrics_trace(outdir=args.outdir)

    write_qc_report(
        outdir=args.outdir,
        n_var_cellsnp=n_var_cellsnp,
        info_filtered_totals=info_filtered_totals,
        n_var_admix=n_var_admix,
        trace_qc_metrics=trace_qc_metrics
    )
    

if __name__ == "__main__":
    main()
