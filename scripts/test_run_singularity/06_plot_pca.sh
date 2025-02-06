#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=24G
#$ -N scancestry_plot
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/plot.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/plot.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

SAMPLE_COORD=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/pca/trace/superpop_pc10.ProPC.coord
REF_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
REF_METADATA_PATH=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/output/HGDP_1000G/gnomad_phasing/ref_ancestries_dt.csv
PCA_PLOT_OUTPUT=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/pca/trace/figures/pca_plot.png
SAMPLE_NAME="SAMPLE1"
# Rscript /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/06_plot_pca.R --sample-pca-path ${SAMPLE_PCA_PATH} --ref-pca-path ${REF_PCA_PATH} --ref-metadata-path ${REF_METADATA_PATH} --output ${OUTPUT}

mkdir -p /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/pca/trace/figures/

singularity exec \
    --bind /directflow/ \
    ${SIF} \
    Rscript /scancestry/scripts/06_plot_pca.R \
    --sample-coord ${SAMPLE_COORD} \
    --sample-name ${SAMPLE_NAME} \
    --ref-coord ${REF_COORD} \
    --ref-metadata-path ${REF_METADATA_PATH} \
    --output ${PCA_PLOT_OUTPUT}