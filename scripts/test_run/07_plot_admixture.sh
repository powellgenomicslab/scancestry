#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=24G
#$ -N scancestry_plot_admix
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/plot_admix.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/plot_admix.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

. /home/${USER}/micromamba/etc/profile.d/micromamba.sh
micromamba activate scancestry-env

SAMPLE_ADMIX_PATH="/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/admix/fastNGSadmix/continental_admixture_no_mideast.qopt"
SAMPLE_NAME="SAMPLE1"
OUTPUT="/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/admix/figures/admix_plot.png"

Rscript /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/07_plot_admixture.R --sample-admix-path ${SAMPLE_ADMIX_PATH} --sample-name ${SAMPLE_NAME} --output ${OUTPUT}