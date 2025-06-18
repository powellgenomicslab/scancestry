
#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=16G
#$ -pe smp 22
#$ -N scancestry
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/logs/scancestry.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/logs/scancestry.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

source /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/test_run_sample_7_smartseq/01_config.sh

# 1. Call SNPs

# singularity exec \
#     --bind /directflow \
#     ${SIF} \
#     python /scancestry/scripts/01_call_snp.py \
#         --bam=${BAM} \
#         --vcf-csv=${VCF_CSV} \
#         --outdir=${CELLSNP_OUTDIR} \
#         --threads 22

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
#         --threads 22

# 3. Prune

# singularity exec \
#     --bind /directflow \
# 	${SIF} \
# 	python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/03_pruning.py \
# 		--vcf-csv=${VCF_CSV_GLIMPSE} \
# 		--phased-vcf-dir=${GLIMPSE_OUTDIR} \
# 		--outdir=${PRUNING_OUTDIR} \
# 		--threads 22

# 4. PCA

singularity exec \
    --bind /directflow \
    ${SIF} \
        python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/04_genotype_pca.py \
        --pruned-vcf=${PRUNING_OUTDIR} \
        --outdir=${PCA_OUTDIR} \
        --ref-coord=${REF_COORD} \
        --ref-geno=${REF_GENO} \
        --threads 22

# 5. Admix 

# singularity exec \
#     --bind /directflow \
# 	${SIF} \
# 	python /scancestry/scripts/05_estimate_admixture.py \
# 		--pruned-vcf=${PRUNING_OUTDIR} \
# 		--outdir=${ADMIX_OUTDIR} \
# 		--ref-freq=${REF_FREQ} \
# 		--n-ind=${N_IND} \
# 		--threads 22