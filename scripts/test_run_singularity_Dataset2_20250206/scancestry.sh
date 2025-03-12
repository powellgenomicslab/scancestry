#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=4G
#$ -pe smp 22
#$ -N scancestry
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/scancestry.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/scancestry.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

# Path to Singularity image
SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

# Path to inputs
BAM=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/Dataset2_20250206/possorted_genome_cram.cram
SAMPLE_NAME="Gertrude_DrewRef"
# SAMPLE_ADMIX_PATH="/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/scancestry/.test_outdir_gertrude_DrewRef/admix/fastNGSadmix/continental_admixture_no_mideast.qopt"
# SAMPLE_COORD=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/scancestry/.test_outdir_gertrude_DrewRef/pca/trace/superpop_pc10.ProPC.coord

VCF_CSV=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/input/chr_vcf_locations_ThatDrewUsed_12022025.csv

GLIMPSE_CSV=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/input/DrewRef_CHUNKS.csv
# REF_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
# REF_GENO=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/filter_missing/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno
# REF_FREQ=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq
# N_IND=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd

# Path to plotting inputs
# REF_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
# REF_METADATA_PATH=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/output/HGDP_1000G/gnomad_phasing/ref_ancestries_dt.csv

# Path to outputs
CELLSNP_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/cellsnp-lite
GLIMPSE_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/glimpse
# PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/pruning
# PCA_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/pca
# ADMIX_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206a/dmix
# PCA_PLOT_OUTPUT=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/pca_plot.png
# ADMIX_PLOT_OUTPUT=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/admix_plot.png

# 1. Call SNPs

# singularity exec \
#     --bind /directflow \
#     ${SIF} \
#     python /scancestry/scripts/01_call_snp.py \
#         --bam=${BAM} \
#         --vcf-csv=${VCF_CSV} \
#         --outdir=${CELLSNP_OUTDIR} \
#         --threads 22

# 2. Phase 

singularity exec \
    --bind /directflow \
    ${SIF} \
    python /scancestry/scripts/02_phasing.py \
        --vcf-csv=${VCF_CSV} \
        --input-snps=${CELLSNP_OUTDIR} \
        --outdir=${GLIMPSE_OUTDIR} \
        --glimpse-csv=${GLIMPSE_CSV} \
        --outdir=${GLIMPSE_OUTDIR} \
        --threads 22
