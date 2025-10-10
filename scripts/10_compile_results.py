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


    return parser.parse_args()

# outdir="/g/data/ei56/bb3762/data/scancestry/run_scripts/martin_results/output/"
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
        exit('Error: ❌ Could not determine number of SNPs called by cellsnp-lite')
    else:
        return int(nsnps_result.stdout)


def get_n_variants_admixture(outdir:str) -> int:
    # Get number of rows in the beagle file used for input into admixture estimation 
    beagle_file = f"{outdir}/admix/merged/cellSNP.cells.phased.filtered.info.pruned.beagle.gl.gz"
    get_n_snps_cmd = f"zcat {beagle_file} | wc -l" # just get rownum for the beagle file 
    nsnps_result = subprocess.run(get_n_snps_cmd, shell=True, check=True, text=True, capture_output=True)

    if nsnps_result.returncode != 0:
        exit('Error: ❌ Could not determine number of SNPs used for admixture estimation')
    else:
        return (int(nsnps_result.stdout) - 1) # minus one to account for the row names 


def get_qc_metrics_trace(outdir:str) -> dict:
    # read in trace output
    trace_results_file = f"{outdir}/pca/trace/superpop_pc10.ProPC.coord"
    trace_results = pd.read_csv(trace_results_file, sep='\t')

    # Fetch QC related stats
    trace_qc_metrics =  trace_results[["L", "K", "t", "Z"]].to_dict(orient="list")

    return trace_qc_metrics


def write_qc_report(outdir:str, n_var_cellsnp:int, n_var_admix:int, trace_qc_metrics:dict):
    """Write a txt file using metrics provided as arguments

    Args:
        n_var_cellsnp (int): Number of variants called for sample by cellsnp-lite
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
            "Number of variants called by cellsnp-lite:": [n_var_cellsnp],
            "Number of pruned variants used for Admixture estimation:": [n_var_admix],
            "PCA number of overlapping loci (L):": trace_qc_metrics["L"],
            f"PCA number of overlapping loci (L) > {VAR_THRESH} (False = poor quality):": int(trace_qc_metrics["L"][0]) > VAR_THRESH,
            "PCA Procrustes similarity score (t):": trace_qc_metrics["t"],
            f"PCA Procrustes similarity score (t) > {T_THRESH} (False = poor quality):": [trace_qc_metrics["t"][0] > T_THRESH ]
        }
    ).transpose()

    outfile_path = f"{outdir}/qc_report.tsv"
    qc_report.to_csv(outfile_path, sep='\t', index=True,  header=False)


def main():
    args = parse_arguments()
    
    # get various qc metrics. Performs some checks and write to output qc report tsv

    # get the number of variants called in each chromosome by cellsnp-lite
    chrom_list = [f"chr{i}" for i in range(1,23)]
    with ProcessPoolExecutor(max_workers=args.threads) as executor:
        n_snps_per_chr = executor.map(
            get_n_variants_cellsnplite,
            repeat(args.outdir),
            chrom_list,
            )
    n_var_cellsnp = sum(n_snps_per_chr)
    n_var_admix = get_n_variants_admixture(outdir = args.outdir)
    trace_qc_metrics = get_qc_metrics_trace(outdir=args.outdir)

    write_qc_report(
        outdir=args.outdir,
        n_var_cellsnp=n_var_cellsnp,
        n_var_admix=n_var_admix,
        trace_qc_metrics=trace_qc_metrics
    )
    

if __name__ == "__main__":
    main()