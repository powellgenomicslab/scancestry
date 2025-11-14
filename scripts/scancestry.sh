#!/bin/bash

# TODOs:
<<<<<<< HEAD

=======
>>>>>>> 5b24cd02fafb3834a8991e9b1abab2e07feca83a
# [x] enhance arg parsing including named arguments instead of positional
# [x] add in help message explaining usage and each argument  
# [] enhance the file cleanup and intermediate folder cleanup?
# [] put the final output files in more obvious 'output' directory 
# [] add checking for correct running between each command
# [] add restart from middle if intermediary files present
<<<<<<< HEAD
# [x] new script to compute QC stats and compile qc report for sample 
=======
# [] new script to compute QC stats and compile qc report for sample 

# Set default argument values ----

# Set default value and initialize required variables
THREADS=22
>>>>>>> 5b24cd02fafb3834a8991e9b1abab2e07feca83a

# Function to display help message ----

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
    -h, --help              Show this help message and exit

Examples:
    $(basename "$0") -b sample.bam -r /ref/data -o /output -t 8
    $(basename "$0") --bam sample.bam --reference /ref/data --output /output --threads 22

EOF
}

# Arg parsing ----

VALID_ARGS=$(getopt -o b:r:o:t:h --long bam:,reference:,output:,threads: -- "$@")

if [[ $? -ne 0 ]]; then
    exit 1
fi 

eval set -- "$VALID_ARGS"
while [ : ]; do
    case "$1" in
        -h | --help)
        show_help
        exit 0
        ;;
        -b | --bam)
            BAM=$2
            shift 2
            ;;
        -r | --reference)
            REF_DATA_DIR=$2
            shift 2
            ;;
        -o | --output)
            OUTDIR=$2
            shift 2
            ;;
        -t | --threads)
            THREADS=$2 
            shift 2
            ;;
        --) 
            shift 
            break 
            ;;
        *)  
            echo "Error: Unknown option $1" >&2
            show_help
            exit 1
        ;;
    esac
done

# Check required arguments are actually provided ----

if [[ -z "$BAM" ]]; then
    echo "Error: --bam argument is required" >&2
    show_help
    exit 1
fi

if [[ -z "$REF_DATA_DIR" ]]; then
    echo "Error: --reference argument is required" >&2
    show_help
    exit 1
fi

if [[ -z "$OUTDIR" ]]; then
    echo "Error: --output argument is required" >&2
    show_help
    exit 1
fi

echo "
Provided arguments:
    --bam ${BAM}
    --reference ${REF_DATA_DIR}
    --output ${OUTDIR}
    --threads ${THREADS}
"

# Arg validation ---- 

if [ ! -f ${BAM} ]; then
    echo "Error: BAM file not found at provided location: ${BAM}"
    exit 1
fi
if [ ! -f ${BAM}.crai ] && [ ! -f ${BAM}.bai ]; then
    echo "Error: BAM index file not found at provided location: ${BAM}.bai"
    exit 1
fi
if [ ! -d ${REF_DATA_DIR} ]; then
    echo "Error: Reference data directory not found at provided location: ${REF_DATA_DIR}"
    exit 1
fi


mkdir -p ${OUTDIR}

# Configure reference data paths ---- 

VCF_CSV_GLIMPSE=${REF_DATA_DIR}/chr_vcf_locations_glimpse.csv # path to vcfs used by drew's pipline for phasing ; contains sample genotypes for 300k samples 
GLIMPSE_CSV=${REF_DATA_DIR}/glimpse_chunks.csv
REF_VCF=${REF_DATA_DIR}/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.vcf.gz
REF_COORD=${REF_DATA_DIR}/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
REF_GENO=${REF_DATA_DIR}/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno
REF_FREQ=${REF_DATA_DIR}/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq
N_IND=${REF_DATA_DIR}/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd
SAMPLE_NAME=`basename ${OUTDIR}`

# check that the reference files exist ----

if [ ! -f ${VCF_CSV_GLIMPSE} ]; then
    echo "Error: Reference directory is missing VCF CSV for GLIMPSE, expected location: ${VCF_CSV_GLIMPSE}
    Please ensure that the reference dataset was downloaded and configured correctly."
    exit 1
fi  
if [ ! -f ${GLIMPSE_CSV} ]; then
    echo "Error: Reference directory is missing GLIMPSE CSV, expected location: ${GLIMPSE_CSV}
    Please ensure that the reference dataset was downloaded and configured correctly."
    exit 1
fi
if [ ! -f ${REF_VCF} ]; then
    echo "Error: Reference directory is missing reference VCF, expected location: ${REF_VCF}
    Please ensure that the reference dataset was downloaded and configured correctly."
    exit 1
fi
if [ ! -f ${REF_COORD} ]; then
    echo "Error: Reference directory is missing reference PCA coordinates, expected location:${REF_COORD}
    Please ensure that the reference dataset was downloaded and configured correctly."
    exit 1
fi
if [ ! -f ${REF_GENO} ]; then
    echo "Error: Reference directory is missing reference genotype file, expected location: ${REF_GENO}
    Please ensure that the reference dataset was downloaded and configured correctly."
    exit 1
fi
if [ ! -f ${REF_FREQ} ]; then
    echo "Error: Reference directory is missing reference frequency file, expected location: ${REF_FREQ}
    Please ensure that the reference dataset was downloaded and configured correctly."
    exit 1
fi
if [ ! -f ${N_IND} ]; then
    echo "Error: Reference directory is missing reference number of individuals file, expected location: ${N_IND} 
    Please ensure that the reference dataset was downloaded and configured correctly."
    exit 1
fi

# Use correct cellsnp reference based on BAM file notation style ----

if $(samtools view ${BAM} | head -n 1 | awk '{print $3}' | grep -q 'chr')
then
    echo "BAM file is using UCSC (chr) notation"
    VCF_CSV="${REF_DATA_DIR}/chr_vcf_locations_cellsnplite_chr.csv"
else
    echo "BAM file is using ENSEMBL/NCBI (non-chr) notation"
    VCF_CSV="${REF_DATA_DIR}/chr_vcf_locations_cellsnplite_non_chr.csv"
fi

if [ ! -f ${VCF_CSV} ]; then
    echo "Error: VCF CSV for cellsnp-lite not found at ${VCF_CSV}"
    exit 1
fi


# Output / intermediate files directories ----

CELLSNP_OUTDIR=${OUTDIR}/cellsnp-lite
GLIMPSE_OUTDIR=${OUTDIR}/glimpse
PRUNING_OUTDIR=${OUTDIR}/pruning
PCA_OUTDIR=${OUTDIR}/pca
ADMIX_OUTDIR=${OUTDIR}/admix

# RUN scAncestry for 1 sample -----

# 1. Call SNPs

python /scancestry/scripts/01_call_snp.py \
        --bam=${BAM} \
        --vcf-csv=${VCF_CSV} \
        --outdir=${CELLSNP_OUTDIR} \
        --threads 22

# 2. Phase

python /scancestry/scripts/02_phasing.py \
        --vcf-csv=${VCF_CSV_GLIMPSE} \
        --input-snps=${CELLSNP_OUTDIR} \
        --outdir=${GLIMPSE_OUTDIR} \
        --glimpse-csv=${GLIMPSE_CSV} \
        --outdir=${GLIMPSE_OUTDIR} \
        --threads 22

# 3. Prune

python /scancestry/scripts/03_pruning.py \
		--vcf-csv=${VCF_CSV_GLIMPSE} \
		--phased-vcf-dir=${GLIMPSE_OUTDIR} \
		--outdir=${PRUNING_OUTDIR} \
		--threads 22

# 4. PCA

python /scancestry/scripts/04_genotype_pca.py \
        --pruned-vcf=${PRUNING_OUTDIR} \
        --outdir=${PCA_OUTDIR} \
        --ref-coord=${REF_COORD} \
        --ref-vcf=${REF_VCF} \
        --threads 22

# 5. Admix 

python /scancestry/scripts/05_estimate_admixture.py \
		--pruned-vcf=${PRUNING_OUTDIR} \
		--outdir=${ADMIX_OUTDIR} \
		--ref-freq=${REF_FREQ} \
		--n-ind=${N_IND} \
		--threads 22

# 6. Plot PCA

Rscript /scancestry/scripts/06_plot_pca.R \
		--sample-coord ${PCA_OUTDIR}/trace/superpop_pc10.ProPC.coord \
		--sample-name ${SAMPLE_NAME} \
		--ref-coord ${REF_COORD} \
		--ref-metadata-path ${REF_DATA_DIR}/ref_ancestries_dt.csv \
		--output ${PCA_OUTDIR}/trace/pca_plot.png


# 7. Plot Admix 

Rscript /scancestry/scripts/07_plot_admixture.R \
		--sample-admix-path ${ADMIX_OUTDIR}/fastNGSadmix/continental_admixture_no_mideast.qopt \
		--sample-name ${SAMPLE_NAME} \
		--output ${ADMIX_OUTDIR}/fastNGSadmix/admix_plot.png

# 8. Compile QC report 

python /scancestry/scripts/10_compile_results.py \
    --outdir=${OUTDIR} \
    --threads=${THREADS}
