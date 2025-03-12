#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=20G
#$ -N trace
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/trace.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/trace.stdout
#$ -pe smp 4
#$ -m ae
#$ -M b.bowen@garvan.org.au

SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

# pruning args 
PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/pruning

# PCA args
PCA_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/pca
## TRACE input files 
REF_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
REF_GENO=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/filter_missing/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno

singularity exec \
    --bind /directflow/ \
    ${SIF} \
    python /scancestry/scripts/04_genotype_pca.py \
        --pruned-vcf=${PRUNING_OUTDIR} \
        --outdir=${PCA_OUTDIR} \
        --ref-geno=${REF_GENO} \
        --ref-coord=${REF_COORD} \
        --threads=4 