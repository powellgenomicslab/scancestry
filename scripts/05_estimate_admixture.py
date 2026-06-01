import argparse
import os
from utility_functions import (
    validate_file,
    validate_directory,
    make_outdir,
    run_subprocess,
)
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from timeit import default_timer as timer
import datetime
from logger import logger as log


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Wrapper for execution of fastNGSadmix: estimate ancestry admixture for single cell data. If you use fastNGSadmix, please cite Jørsboe et al. (https://doi.org/10.1093/bioinformatics/btx474)."
    )

    parser.add_argument(
        "--pruned-vcf",
        type=lambda x: validate_directory(x, "--pruned-vcf"),
        required=True,
        help="Input snps directory - corresponds to the pruning output directory containing LD-pruned VCFs",
    )
    parser.add_argument(
        "--ref-freq",
        type=lambda x: validate_file(x, "--ref-freq"),
        required=True,
        help="Path to .frq file containing ancestral population frequencies from reference panel",
    )
    parser.add_argument(
        "--n-ind",
        type=lambda x: validate_file(x, "--n-ind"),
        help="Path to .nInd file containing number of individuals in each reference population",
    )
    parser.add_argument(
        "--outdir", required=True, help="Output directory for TRACE results"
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


def gp_to_gl(pruned_vcf, outdir, chrom):

    gp_vcf = f"{pruned_vcf}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz"
    gl_vcf = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.gl.vcf.gz"

    if not os.path.isfile(gp_vcf):
        raise FileNotFoundError(
            f"Input VCF file {pruned_vcf}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.vcf.gz not found. Please ensure that pruning step (03_pruning.py) was run correctly and --pruned-vcf points to the output directory"
        )
    else:
        index_vcf_cmd = f"tabix -p vcf {gp_vcf} -f"
        run_subprocess(
            index_vcf_cmd, step_name=f"Tabix indexing pruned vcf for {chrom}"
        )

        gp_to_gl_cmd = f"bcftools +tag2tag {gp_vcf} -- --GP-to-GL | bgzip -c > {gl_vcf}"  # is -- a typo?
        run_subprocess(
            gp_to_gl_cmd, step_name=f"Converting VCF tags for beagle for {chrom}"
        )

        return "Success!"


def vcf_to_beagle(outdir, chrom):

    gl_vcf = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.gl.vcf.gz"
    beagle = f"{outdir}/{chrom}/cellSNP.cells.phased.filtered.info.pruned.beagle.gl"

    vcf2beagle_script = "/scancestry/scripts/vcf2beagle_edited.pl"

    vcf_to_beagle_cmd = f"perl {vcf2beagle_script} --in={gl_vcf} --out={beagle}"
    run_subprocess(
        vcf_to_beagle_cmd, step_name=f"Converting gl VCF to beagle format for {chrom}"
    )
    return "Success!"


def merge_beagle(outdir):

    # input
    beagle_chr_files = [
        f"{outdir}/chr{i}/cellSNP.cells.phased.filtered.info.pruned.beagle.gl"
        for i in range(1, 23)
    ]

    log.debug(f'🐶 Merging beagle files: {", ".join(beagle_chr_files)}')

    # output
    merged_beagle = (
        f"{outdir}/merged/cellSNP.cells.phased.filtered.info.pruned.beagle.gl"
    )

    os.makedirs(f"{outdir}/merged", exist_ok=True)

    create_header_cmd = f'echo "marker\talleleA\talleleB\tpossorted_genome_bam\tpossorted_genome_bam\tpossorted_genome_bam" > {merged_beagle}'
    run_subprocess(create_header_cmd, "Writing header to merged beagle file")

    merge_beagle_cmd = f'tail -n +2 {" ".join(beagle_chr_files)} >> {merged_beagle}'
    run_subprocess(merge_beagle_cmd, "Merging chromosome beagle files")

    # NOTE: from chatgpt - confirm this works as intended...
    format_merged_beagle_cmd = f"sed -i -e '/^$/d' \
       -e '/==>/d' \
       -e '/ N /d' \
       -e 's/:[ACTG]:[ACTG] / /g' \
       -e 's/:/_/g' \
       -e 's/ /\t/g' \
       -e 's/^chr//g' {merged_beagle} && gzip -f {merged_beagle}"

    run_subprocess(format_merged_beagle_cmd, "Formatting merged beagle files")


def estimate_admixture(outdir, ref_freq, n_ind):

    fastNGSadmix_path = "/fastNGSadmix/fastNGSadmix"

    # input
    merged_beagle_gz = (
        f"{outdir}/merged/cellSNP.cells.phased.filtered.info.pruned.beagle.gl.gz"
    )
    # output
    admix_output = f"{outdir}/fastNGSadmix/continental_admixture_no_mideast"

    os.makedirs(f"{outdir}/fastNGSadmix", exist_ok=True)

    estimate_admix_cmd = f"{fastNGSadmix_path} -likes {merged_beagle_gz} -fname {ref_freq} -Nname {n_ind} -out {admix_output} -whichPops 'all'"
    run_subprocess(estimate_admix_cmd, "Estimating admixture with fastNGSadmix")


# TODO wrap all parallel processes into a function


def main():
    start = timer()

    args = parse_arguments()
    log.setLevel(args.log_level)
    chrom_list = [f"chr{i}" for i in range(1, 23)]

    # execute in parallel across chromosomes
    with ProcessPoolExecutor(max_workers=args.threads) as executor:

        results = executor.map(make_outdir, repeat(args.outdir), chrom_list)

        # print("🏷️ Converting VCF tags...")
        results = executor.map(
            gp_to_gl, repeat(args.pruned_vcf), repeat(args.outdir), chrom_list
        )

        for i, result in enumerate(results):
            chromosome = chrom_list[i]
            try:
                log.debug(f"✅ Processed {chromosome} result: {result}")
            except Exception as e:
                log.error(f"❌ Error processing {chromosome}: {e}")

        # print("🐶 Converting VCF to Beagle...")
        results = executor.map(vcf_to_beagle, repeat(args.outdir), chrom_list)

        for i, result in enumerate(results):
            chromosome = chrom_list[i]
            try:
                log.debug(f"✅ Processed {chromosome} result: {result}")
            except Exception as e:
                log.error(f"❌ Error processing {chromosome}: {e}")

    merge_beagle(outdir=args.outdir)

    estimate_admixture(outdir=args.outdir, ref_freq=args.ref_freq, n_ind=args.n_ind)

    end = timer()
    elapsed = str(datetime.timedelta(seconds=(end - start))).split(".")[
        0
    ]  # get runtime in hh::mm:ss
    log.info(f"⏰ Admixture estimation finished in {elapsed}")


if __name__ == "__main__":
    main()
