#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=8G
#$ -pe smp 16
#$ -N glimpse
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/glimpse.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/glimpse.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

. /home/${USER}/micromamba/etc/profile.d/micromamba.sh
micromamba activate scancestry-env

# TEST OUT WITH CHR10

# cellsnp-lite inputs: (also used by glimpse)
# VCF=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/non_duplicated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.chr10.non_duplicated.vcf.gz
CELLSNP_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/cellsnp-lite
VCF_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/ref_data/chr_vcf_locations.csv

# CHROM="chr10"

# Glimpse inputs
GLIMPSE_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/ref_data/glimpse_input.csv
GLIMPSE_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/glimpse
# GLIMPSE_LOG=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/glimpse.log
THREADS=16 # use same nthreads as nprocessors requested (-pe flag)

mkdir -p ${GLIMPSE_OUTDIR}

PYTHON=/directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python
PYSCRIPT=/directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/02_phasing.py

# 2. Run GLIMPSE phasing

${PYTHON} ${PYSCRIPT} --vcf-csv=${VCF_CSV} --input-snps=${CELLSNP_OUTDIR} --outdir=${GLIMPSE_OUTDIR} --glimpse-csv=${GLIMPSE_CSV} --threads=${THREADS}

# echo "${PYTHON} ${PYSCRIPT} --vcf=${VCF} --chrom=${CHROM} --input-snps=${CELLSNP_OUTDIR} --outdir=${GLIMPSE_OUTDIR} --chunks=${GLIMPSE_CHUNKS} --map=${GLIMPSE_MAP} --log=${GLIMPSE_LOG} --threads=${THREADS}"

# NOTE: still need to modify this so that we can parallelize across all chromosomes 

# for i in {1..22}; do 
#     CHROM="chr${i}"
#     VCF=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/non_duplicated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.${CHROM}.non_duplicated.vcf.gz
#     GLIMPSE_CHUNKS=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/chunks/chunks.${CHROM}.txt
#     GLIMPSE_MAP=/directflow/SCCGGroupShare/projects/DrewNeavin/software/glimpse/map_w_chr/${CHROM}.b38.gmap.gz

#     ${PYTHON} ${PYSCRIPT} --vcf=${VCF} --chrom=${CHROM} --input-snps=${CELLSNP_OUTDIR} --outdir=${GLIMPSE_OUTDIR} --chunks=${GLIMPSE_CHUNKS} --genome-map=${GLIMPSE_MAP} --log=${GLIMPSE_LOG} --threads=${THREADS}
# done 
