#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=16G
#$ -pe smp 22
#$ -N cellsnplite
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/cellsnp_lite.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/logs/cellsnp_lite.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

# cellsnp-lite inputs:
BAM=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/0_P5-RZ725_chr.bam
VCF_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/ref_data/chr_vcf_locations.csv

CELLSNP_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/cellsnp-lite

# Singularity image 
SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

# NOTE: make sure to bind any directories that need to be accesses with '--bind dir'  

singularity exec \
    --bind /directflow \
    ${SIF} \
    python /scancestry/scripts/01_call_snp.py \
        --bam=${BAM} \
        --vcf-csv=${VCF_CSV} \
        --outdir=${CELLSNP_OUTDIR} \
        --threads 22
