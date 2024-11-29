#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=20G
#$ -N trace
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/trace.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/logs/trace.stdout
#$ -pe smp 4
#$ -m ae
#$ -M b.bowen@garvan.org.au

. /home/${USER}/micromamba/etc/profile.d/micromamba.sh
micromamba activate scancestry-env

# pruning args 
PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/pruning

# PCA args
PCA_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/pca
## TRACE input files 
TRACE_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
TRACE_SITEFILE=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/filter_missing/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.site
TRACE_GENO=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/filter_missing/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno

PYTHON=/directflow/SCCGGroupShare/projects/blabow/.conda/envs/scancestry-env/bin/python
PYSCRIPT=/directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/04_genotype_pca.py

${PYTHON} ${PYSCRIPT} --pruned-vcf=${PRUNING_OUTDIR} --outdir=${PCA_OUTDIR} --ref-geno=${TRACE_GENO} --ref-coord=${TRACE_COORD} --threads=4 
