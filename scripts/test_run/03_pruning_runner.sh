#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=20G
#$ -N pruning
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/pruning.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/pruning.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

. /home/${USER}/micromamba/etc/profile.d/micromamba.sh
micromamba activate scancestry-env

# Glimpse args (same as for pruning)
CHROM="chr10"
GLIMPSE_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/glimpse

# pruning args 
PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/pruning

PYTHON=/directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python
PYSCRIPT=/directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/03_pruning.py

${PYTHON} ${PYSCRIPT} --phased-vcf=${GLIMPSE_OUTDIR} --chrom=${CHROM} --outdir=${PRUNING_OUTDIR} 