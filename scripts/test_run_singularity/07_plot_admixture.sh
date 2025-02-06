#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=24G
#$ -N scancestry_plot_admix
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/plot_admix.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/plot_admix.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

SAMPLE_ADMIX_PATH="/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/admix/fastNGSadmix/continental_admixture_no_mideast.qopt"
SAMPLE_NAME="SAMPLE1"
ADMIX_PLOT_OUTPUT="/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/admix/figures/admix_plot.png"

# make output directory for figures 

mkdir -p /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/admix/figures/

singularity exec \
    --bind /directflow/ \
    ${SIF} \
    Rscript /scancestry/scripts/07_plot_admixture.R \
        --sample-admix-path ${SAMPLE_ADMIX_PATH} \
        --sample-name ${SAMPLE_NAME} \
        --output ${ADMIX_PLOT_OUTPUT}