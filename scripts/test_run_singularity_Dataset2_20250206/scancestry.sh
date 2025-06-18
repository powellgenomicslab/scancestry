#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=8G
#$ -pe smp 16
#$ -N scancestry
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/logs/scancestry.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/logs/scancestry.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

# Path to Singularity image
SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

# Path to inputs
BAM=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/Dataset2_20250206/possorted_genome_NMFiltered_bam.bam

# BAM=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/Dataset2_20250206/possorted_genome_cram.cram

SAMPLE_NAME="Gertrude_DrewRef"
# SAMPLE_ADMIX_PATH="/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/scancestry/.test_outdir_gertrude_DrewRef/admix/fastNGSadmix/continental_admixture_no_mideast.qopt"
# SAMPLE_COORD=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/scancestry/.test_outdir_gertrude_DrewRef/pca/trace/superpop_pc10.ProPC.coord

VCF_CSV=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/input/chr_vcf_locations_ThatDrewUsed_12022025.csv # path to vcfs used by drew's pipeline for SNP calling with cellsnp-lite ; contains NO sample genotypes 
VCF_CSV_GLIMPSE=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/ref_data/chr_vcf_locations_glimpse_used_by_smk.csv # path to vcfs used by drew's pipline for phasing ; contains sample genotypes for 300k samples 
GLIMPSE_CSV=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/input/DrewRef_CHUNKS.csv
REF_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
REF_GENO=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/filter_missing/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno
REF_FREQ=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq
N_IND=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd

# Path to plotting inputs
# REF_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
# REF_METADATA_PATH=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/output/HGDP_1000G/gnomad_phasing/ref_ancestries_dt.csv

# Path to outputs
CELLSNP_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/cellsnp-lite
GLIMPSE_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/glimpse
PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/pruning
PCA_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/pca
ADMIX_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/admix
# PCA_PLOT_OUTPUT=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/pca_plot.png
# ADMIX_PLOT_OUTPUT=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/admix_plot.png

# 1. Call SNPs

# mkdir -p /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/logs

# singularity exec \
#     --bind /directflow \
#     ${SIF} \
#     python /scancestry/scripts/01_call_snp.py \
#         --bam=${BAM} \
#         --vcf-csv=${VCF_CSV} \
#         --outdir=${CELLSNP_OUTDIR} \
#         --threads 16

# # 2. Phase

# singularity exec \
#     --bind /directflow \
#     ${SIF} \
#     python /scancestry/scripts/02_phasing.py \
#         --vcf-csv=${VCF_CSV_GLIMPSE} \
#         --input-snps=${CELLSNP_OUTDIR} \
#         --outdir=${GLIMPSE_OUTDIR} \
#         --glimpse-csv=${GLIMPSE_CSV} \
#         --outdir=${GLIMPSE_OUTDIR} \
#         --threads 16

# # 3. Prune

singularity exec \
    --bind /directflow \
	${SIF} \
	python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/03_pruning.py \
		--vcf-csv=${VCF_CSV_GLIMPSE} \
		--phased-vcf-dir=${GLIMPSE_OUTDIR} \
		--outdir=${PRUNING_OUTDIR} \
		--threads 16

# # 4. TRACE pca
# # note: previous steps were run with 22 cores and 88gb Mem
# # this step was unable to run with 88gb memory, it also doesn't appear to speed up with more cores?

singularity exec \
    --bind /directflow \
    ${SIF} \
        python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/04_genotype_pca.py \
        --pruned-vcf=${PRUNING_OUTDIR} \
        --outdir=${PCA_OUTDIR} \
        --ref-geno=${REF_GENO} \
        --ref-coord=${REF_COORD} \
        --threads 16

# 5. 

singularity exec \
    --bind /directflow \
	${SIF} \
	python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/05_estimate_admixture.py \
		--pruned-vcf=${PRUNING_OUTDIR} \
		--outdir=${ADMIX_OUTDIR} \
		--ref-freq=${REF_FREQ} \
		--n-ind=${N_IND} \
		--threads 16

# singularity exec \
#     --bind /directflow \
# 	${SIF} \
# 	python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/05_estimate_admixture.py \
# 		--pruned-vcf=${PRUNING_OUTDIR} \
# 		--outdir=${ADMIX_OUTDIR} \
# 		--ref-freq=qwertyuiopasdfghjklzxcvbnm \
# 		--n-ind=${N_IND} \
# 		--threads 22


## compare with output from Drew's pipeline here:
# /directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/results/90bd6933-40c0-48d4-8d76-778c103bf545/Smart-seq2/Subject3

# Run with HTOP to see if all cores are being utilised by trace 
# test with a few different numbers
# maybe due to interaction with singularity image
# try to set BLAS environment variables to use extra threads 