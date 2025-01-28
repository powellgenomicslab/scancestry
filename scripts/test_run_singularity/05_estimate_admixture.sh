#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=10G
#$ -N admix
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/admix.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/admix.stdout
#$ -pe smp 22
#$ -m ae
#$ -M b.bowen@garvan.org.au

SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

# pruning args // input
PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/pruning

# Admix args

REF_FREQ=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq
N_IND=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd
ADMIX_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity/admix

PYTHON=/directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python
PYSCRIPT=/directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/05_estimate_admixture.py

# CHROM="chr10"
# ${PYTHON} ${PYSCRIPT} --pruned-vcf=${PRUNING_OUTDIR} --outdir=${ADMIX_OUTDIR} --chrom=${CHROM} 
# ${PYTHON} ${PYSCRIPT} --pruned-vcf=${PRUNING_OUTDIR} --outdir=${ADMIX_OUTDIR} --ref-freq=${REF_FREQ} --n-ind=${N_IND} --threads 22

singularity exec \
    --bind /directflow/ \
    ${SIF} \
    python /scancestry/scripts/05_estimate_admixture.py \
    --pruned-vcf=${PRUNING_OUTDIR} \
    --outdir=${ADMIX_OUTDIR} \
    --ref-freq=${REF_FREQ} \
    --n-ind=${N_IND} \
    --threads 22