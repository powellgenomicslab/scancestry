#!/bin/bash

VERSION="0.3.0"

# TODOs:

# [x] enhance arg parsing including named arguments instead of positional
# [x] add in help message explaining usage and each argument
# [] enhance the file cleanup and intermediate folder cleanup?
# [] put the final output files in more obvious 'output' directory
# [x] add checking for correct running between each command
# [] add restart from middle if intermediary files present
# [x] new script to compute QC stats and compile qc report for sample
# [x] sourced-safe: wrap in main(), use return instead of exit
# [x] --log-level flag, propagated to python stages

# matches the python logger format:
#   "YYYY-MM-DD HH:MM:SS scancestry [LEVEL  ] : message"
# The level field is padded to 7 chars so the `:` separator lines up across
# DEBUG / INFO / STAGE / ERROR / WARNING entries.
log() { printf '%s scancestry [%-7s] : %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$1" "${*:2}"; }

# Same format as log() but uses a distinct [STAGE] level so pipeline stage
# banners stand out from regular INFO/DEBUG lines when scanning a log.
log_stage() { printf '%s scancestry [%-7s] : %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "STAGE" "$*"; }

show_help() {
    cat << EOF
Usage: $(basename "$0") [OPTIONS]

Description:
    scAncestry calculates ancestry principal components and admixture percentages of
    individual samples from single-cell CRAM or BAM files using a built-in reference panel.

Required Arguments:
    -b, --bam FILE          Path to BAM file
    -r, --reference DIR     Path to reference data directory
    -o, --output DIR        Path to output directory

Optional Arguments:
    -t, --threads NUM       Number of threads to use (default: 22)
    -l, --log-level LEVEL   Verbosity level used for logging: DEBUG, INFO, WARNING, ERROR (default: INFO)
    -h, --help              Show this help message and exit
    -V, --version           Show version and exit

Examples:
    $(basename "$0") -b sample.bam -r /ref/data -o /output -t 8
    $(basename "$0") --bam sample.bam --reference /ref/data --output /output --threads 22
    $(basename "$0") --bam sample.bam --reference /ref/data --output /output --log-level DEBUG

EOF
}

main() {
    # NOTE: do NOT add `set -e` here. `set -e` set inside a function persists
    # in the calling shell — when sourced (`. scancestry.sh`), a non-zero
    # return from main triggers `set -e` in the user's interactive shell and
    # kills their terminal. Every command below has an explicit
    # `|| { log ERROR ...; return 1; }` guard instead.

    # Defaults
    local BAM=""
    local REF_DATA_DIR=""
    local OUTDIR=""
    local THREADS=22
    local LOG_LEVEL="INFO"

    # Arg parsing
    local VALID_ARGS
    VALID_ARGS=$(getopt -o b:r:o:t:l:hV --long bam:,reference:,output:,threads:,log-level:,help,version -- "$@") \
        || { show_help; return 1; }

    eval set -- "$VALID_ARGS"
    while [ : ]; do
        case "$1" in
            -h | --help)              show_help; return 0 ;;
            -V | --version)           echo "scancestry $VERSION"; return 0 ;;
            -b | --bam)               BAM=$2;          shift 2 ;;
            -r | --reference)         REF_DATA_DIR=$2; shift 2 ;;
            -o | --output)            OUTDIR=$2;       shift 2 ;;
            -t | --threads)           THREADS=$2;      shift 2 ;;
            -l | --log-level)         LOG_LEVEL=$2;    shift 2 ;;
            --) shift; break ;;
            *) log ERROR "Unexpected option: $1"; show_help; return 1 ;;
        esac
    done

    # Validate required args
    [[ -n "$BAM"          ]] || { log ERROR "--bam argument is required"; show_help; return 1; }
    [[ -n "$REF_DATA_DIR" ]] || { log ERROR "--reference argument is required"; show_help; return 1; }
    [[ -n "$OUTDIR"       ]] || { log ERROR "--output argument is required"; show_help; return 1; }
    [[ "$THREADS" =~ ^[0-9]+$ ]] && (( THREADS >= 1 )) \
        || { log ERROR "--threads must be a positive integer, got: $THREADS"; return 1; }
    case "$LOG_LEVEL" in
        DEBUG|INFO|WARNING|ERROR) ;;
        *) log ERROR "--log-level must be one of DEBUG, INFO, WARNING, ERROR (got: $LOG_LEVEL)"; return 1 ;;
    esac

    # Validate input files
    [[ -f "$BAM" ]] \
        || { log ERROR "BAM file not found: $BAM"; return 1; }
    [[ -f "${BAM}.crai" || -f "${BAM}.bai" ]] \
        || { log ERROR "BAM index file not found: ${BAM}.bai or ${BAM}.crai"; return 1; }
    [[ -d "$REF_DATA_DIR" ]] \
        || { log ERROR "Reference data directory not found: $REF_DATA_DIR"; return 1; }

    mkdir -p "$OUTDIR" \
        || { log ERROR "Failed to create output directory: $OUTDIR"; return 1; }

    # Reference data paths
    local VCF_CSV_GLIMPSE="$REF_DATA_DIR/chr_vcf_locations_glimpse.csv"
    local GLIMPSE_CSV="$REF_DATA_DIR/glimpse_chunks.csv"
    local REF_VCF="$REF_DATA_DIR/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.vcf.gz"
    local REF_COORD="$REF_DATA_DIR/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord"
    local REF_GENO="$REF_DATA_DIR/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno"
    local REF_FREQ="$REF_DATA_DIR/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq"
    local N_IND="$REF_DATA_DIR/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd"
    local REF_METADATA="$REF_DATA_DIR/ref_ancestries_dt.csv"
    local SAMPLE_NAME
    SAMPLE_NAME=$(basename "$OUTDIR")

    log_stage "🚀 scancestry $VERSION starting for $SAMPLE_NAME"

    # Emit the parsed args as a single multi-line log entry so the banner stays
    # tidy and it's obvious which values came from the CLI. Embedded newlines
    # are preserved by printf, so only the first line carries the [INFO] prefix.
    log INFO "Specified arguments:
    bam        : $BAM
    reference  : $REF_DATA_DIR
    output     : $OUTDIR
    threads    : $THREADS
    log-level  : $LOG_LEVEL"

    # Check reference files exist
    local hint="Please ensure the reference dataset was downloaded and configured correctly."
    [[ -f "$VCF_CSV_GLIMPSE" ]] || { log ERROR "Missing GLIMPSE VCF CSV: $VCF_CSV_GLIMPSE. $hint"; return 1; }
    [[ -f "$GLIMPSE_CSV"     ]] || { log ERROR "Missing GLIMPSE CSV: $GLIMPSE_CSV. $hint"; return 1; }
    [[ -f "$REF_VCF"         ]] || { log ERROR "Missing reference VCF: $REF_VCF. $hint"; return 1; }
    [[ -f "$REF_COORD"       ]] || { log ERROR "Missing reference PCA coordinates: $REF_COORD. $hint"; return 1; }
    [[ -f "$REF_GENO"        ]] || { log ERROR "Missing reference geno file: $REF_GENO. $hint"; return 1; }
    [[ -f "$REF_FREQ"        ]] || { log ERROR "Missing reference frequency file: $REF_FREQ. $hint"; return 1; }
    [[ -f "$N_IND"           ]] || { log ERROR "Missing reference nInd file: $N_IND. $hint"; return 1; }
    [[ -f "$REF_METADATA"    ]] || { log ERROR "Missing reference ancestry metadata: $REF_METADATA. $hint"; return 1; }

    # Detect chr-notation style from BAM header
    local FIRST_SQ
    FIRST_SQ=$(samtools view -H "$BAM" | awk '/^@SQ/{n=split($2,a,":"); if (n>=2) {print a[2]; exit}}') \
        || { log ERROR "Could not read @SQ headers from BAM/CRAM: $BAM"; return 1; }
    [[ -n "$FIRST_SQ" ]] \
        || { log ERROR "Could not read @SQ headers from BAM/CRAM: $BAM (file empty, missing header, or unreadable)"; return 1; }

    local VCF_CSV
    if [[ "$FIRST_SQ" == chr* ]]; then
        log INFO "BAM file is using UCSC (chr) notation"
        VCF_CSV="$REF_DATA_DIR/chr_vcf_locations_cellsnplite_chr.csv"
    else
        log INFO "BAM file is using ENSEMBL/NCBI (non-chr) notation"
        VCF_CSV="$REF_DATA_DIR/chr_vcf_locations_cellsnplite_non_chr.csv"
    fi
    [[ -f "$VCF_CSV" ]] \
        || { log ERROR "VCF CSV for cellsnp-lite not found: $VCF_CSV"; return 1; }

    # Output / intermediate dirs
    local CELLSNP_OUTDIR="$OUTDIR/cellsnp-lite"
    local GLIMPSE_OUTDIR="$OUTDIR/glimpse"
    local PRUNING_OUTDIR="$OUTDIR/pruning"
    local PCA_OUTDIR="$OUTDIR/pca"
    local ADMIX_OUTDIR="$OUTDIR/admix"

    # Pipeline stages

    log_stage "📞 Stage 1: cellsnp-lite SNP calling"
    python /scancestry/scripts/01_call_snp.py \
            --bam="$BAM" \
            --vcf-csv="$VCF_CSV" \
            --outdir="$CELLSNP_OUTDIR" \
            --threads="$THREADS" \
            --log-level="$LOG_LEVEL" \
        || { log ERROR "❌ Stage 1 (cellsnp-lite SNP calling) failed; stopping pipeline."; return 1; }

    log_stage "🧬 Stage 2: GLIMPSE phasing"
    python /scancestry/scripts/02_phasing.py \
            --vcf-csv="$VCF_CSV_GLIMPSE" \
            --input-snps="$CELLSNP_OUTDIR" \
            --glimpse-csv="$GLIMPSE_CSV" \
            --outdir="$GLIMPSE_OUTDIR" \
            --threads="$THREADS" \
            --log-level="$LOG_LEVEL" \
        || { log ERROR "❌ Stage 2 (GLIMPSE phasing) failed; stopping pipeline."; return 1; }

    log_stage "✂️  Stage 3: LD pruning"
    python /scancestry/scripts/03_pruning.py \
            --vcf-csv="$VCF_CSV_GLIMPSE" \
            --phased-vcf-dir="$GLIMPSE_OUTDIR" \
            --outdir="$PRUNING_OUTDIR" \
            --threads="$THREADS" \
            --log-level="$LOG_LEVEL" \
        || { log ERROR "❌ Stage 3 (LD pruning) failed; stopping pipeline."; return 1; }

    log_stage "📐 Stage 4: TRACE PCA projection"
    python /scancestry/scripts/04_genotype_pca.py \
            --pruned-vcf="$PRUNING_OUTDIR" \
            --outdir="$PCA_OUTDIR" \
            --ref-coord="$REF_COORD" \
            --ref-vcf="$REF_VCF" \
            --threads="$THREADS" \
            --log-level="$LOG_LEVEL" \
        || { log ERROR "❌ Stage 4 (TRACE PCA projection) failed; stopping pipeline."; return 1; }

    log_stage "🧮 Stage 5: fastNGSadmix admixture estimation"
    python /scancestry/scripts/05_estimate_admixture.py \
            --pruned-vcf="$PRUNING_OUTDIR" \
            --outdir="$ADMIX_OUTDIR" \
            --ref-freq="$REF_FREQ" \
            --n-ind="$N_IND" \
            --threads="$THREADS" \
            --log-level="$LOG_LEVEL" \
        || { log ERROR "❌ Stage 5 (fastNGSadmix admixture estimation) failed; stopping pipeline."; return 1; }

    log_stage "📊 Stage 6: PCA plot"
    Rscript /scancestry/scripts/06_plot_pca.R \
            --sample-coord "$PCA_OUTDIR/trace/superpop_pc10.ProPC.coord" \
            --sample-name "$SAMPLE_NAME" \
            --ref-coord "$REF_COORD" \
            --ref-metadata-path "$REF_METADATA" \
            --output "$PCA_OUTDIR/trace/pca_plot.png" \
        || { log ERROR "❌ Stage 6 (PCA plot) failed; stopping pipeline."; return 1; }

    log_stage "📈 Stage 7: admixture plot"
    Rscript /scancestry/scripts/07_plot_admixture.R \
            --sample-admix-path "$ADMIX_OUTDIR/fastNGSadmix/continental_admixture_no_mideast.qopt" \
            --sample-name "$SAMPLE_NAME" \
            --output "$ADMIX_OUTDIR/fastNGSadmix/admix_plot.png" \
        || { log ERROR "❌ Stage 7 (admixture plot) failed; stopping pipeline."; return 1; }

    log_stage "📋 Stage 8: QC report"
    python /scancestry/scripts/10_compile_results.py \
            --outdir="$OUTDIR" \
            --threads="$THREADS" \
            --log-level="$LOG_LEVEL" \
        || { log ERROR "❌ Stage 8 (QC report) failed; stopping pipeline."; return 1; }

    log INFO "✅ scAncestry pipeline complete for $SAMPLE_NAME"
}

main "$@"
