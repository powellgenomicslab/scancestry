#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=20G
#$ -pe smp 22
#$ -N pruning
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/pruning.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/pruning.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

# CellSNP args (also used for pruning)
VCF_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/ref_data/chr_vcf_locations.csv

# Glimpse args (same as for pruning)
GLIMPSE_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/glimpse

# pruning args 
PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/pruning

# ${PYTHON} ${PYSCRIPT} 

singularity exec \
    --bind /directflow \
    ${SIF} \
    python /scancestry/scripts/03_pruning.py \
        --vcf-csv=${VCF_CSV} \
        --phased-vcf-dir=${GLIMPSE_OUTDIR} \
        --outdir=${PRUNING_OUTDIR} \
        --threads 22