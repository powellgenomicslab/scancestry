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

# CellSNP args (also used for pruning)
# VCF=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/non_duplicated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.chr10.non_duplicated.vcf.gz

# Glimpse args (same as for pruning)
# CHROM="chr10"
GLIMPSE_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/glimpse

# pruning args 
PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/pruning

PYTHON=/directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python
PYSCRIPT=/directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/03_pruning.py

# run for every chromosome sequentially 
for i in {1..22}; do
    CHROM="chr${i}"
    VCF=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/non_duplicated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.${CHROM}.non_duplicated.vcf.gz
    ${PYTHON} ${PYSCRIPT} --vcf=${VCF} --phased-vcf=${GLIMPSE_OUTDIR} --chrom=${CHROM} --outdir=${PRUNING_OUTDIR}
done

# ${PYTHON} ${PYSCRIPT} --vcf=${VCF} --phased-vcf=${GLIMPSE_OUTDIR} --chrom=${CHROM} --outdir=${PRUNING_OUTDIR}