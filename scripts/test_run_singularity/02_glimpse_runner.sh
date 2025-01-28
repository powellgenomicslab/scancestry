#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=8G
#$ -pe smp 22
#$ -N glimpse
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/glimpse.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/glimpse.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au


SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

# cellsnp-lite inputs: (also used by glimpse)
CELLSNP_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/cellsnp-lite
VCF_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/ref_data/chr_vcf_locations.csv

# Glimpse inputs
GLIMPSE_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/ref_data/glimpse_input.csv
GLIMPSE_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/glimpse
THREADS=16 # use same nthreads as nprocessors requested (-pe flag)

mkdir -p ${GLIMPSE_OUTDIR}

# PYTHON=/directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python
# PYSCRIPT=/directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/02_phasing.py

# 2. Run GLIMPSE phasing

# ${PYTHON} ${PYSCRIPT} --vcf-csv=${VCF_CSV} --input-snps=${CELLSNP_OUTDIR} --outdir=${GLIMPSE_OUTDIR} --glimpse-csv=${GLIMPSE_CSV} --threads=${THREADS}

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
