#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=16G
#$ -pe smp 22
#$ -N cellsnplite
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/cellsnp_lite.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/cellsnp_lite.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

. /home/${USER}/micromamba/etc/profile.d/micromamba.sh
micromamba activate scancestry-env

# TEST OUT WITH CHR10

# cellsnp-lite inputs:
BAM=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/0_P5-RZ725_chr.bam
VCF_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data/ref_data/chr_vcf_locations.csv

# VCF=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/non_duplicated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.chr10.non_duplicated.vcf.gz
CELLSNP_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/cellsnp-lite
# CHROM="chr10"

# 1. RUN cellsnp-lite (single chromosome)
# echo "/directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/01_call_snp.py --bam=${BAM} --vcf=${VCF} --outdir=${CELLSNP_OUTDIR} --chrom=${CHROM}"
# /directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/01_call_snp.py --bam=${BAM} --vcf=${VCF} --outdir=${CELLSNP_OUTDIR} --chrom=${CHROM}

# for i in {1..22}; do 
#     CHROM="chr${i}"
#     VCF=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/non_duplicated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.${CHROM}.non_duplicated.vcf.gz
#     /directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/01_call_snp.py --bam=${BAM} --vcf=${VCF} --outdir=${CELLSNP_OUTDIR} --chrom=${CHROM}
# done 


/directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/01_call_snp.py --bam=${BAM} --vcf-csv=${VCF_CSV} --outdir=${CELLSNP_OUTDIR} --threads 22
