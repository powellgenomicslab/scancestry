# scancestry
Annotates the genetic ancestry of single cell samples. 

<img src="images/flowchart.png" alt="flowchart" height="400"/>


# Installation 

Install the singularity image:
```
singularity pull scancestry_0.0.sif docker://blakebowen/scancestry:0.0
```

# Reference dataset

A prepared reference dataset, made from publically available data (HGDP + 1000 Genomes) can be downloaded [here](https://drive.google.com/drive/folders/1I2w7bqsPyPioAHf1S_fen6INXHJVtHlJ)


# Quick-start guide

```

# Path to Singularity image
SIF=/path/to/scancestry_0.0.sif

# Path to inputs
FASTA=/path/to/ref_data/ref.fasta
BAM=/path/to/data/SAMPLE1_chr.bam
BAM_FILTERED=/path/to/data/SAMPLE1_chr_filtered.bam
VCF_CSV=/path/to/ref_data/chr_vcf_locations.csv
GLIMPSE_CSV=/path/to/ref_data/glimpse_input.csv
REF_COORD=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
REF_GENO=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno
REF_FREQ=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq
N_IND=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd

# Path to plotting inputs
SAMPLE_COORD=/path/to/output/pca/trace/superpop_pc10.ProPC.coord
REF_METADATA_PATH=/path/to/ref_data/ref_ancestries_dt.csv
SAMPLE_NAME=SAMPLE1
SAMPLE_ADMIX_PATH=/path/to/output/admix/fastNGSadmix/continental_admixture_no_mideast.qopt

# Path to outputs
CELLSNP_OUTDIR=/path/to/output/cellsnp-lite
GLIMPSE_OUTDIR=/path/to/output/glimpse
PRUNING_OUTDIR=/path/to/output/pruning
PCA_OUTDIR=/path/to/output/pca
ADMIX_OUTDIR=/path/to/output/admix
PCA_PLOT_OUTPUT=/path/to/output/figures/pca_plot.png
ADMIX_PLOT_OUTPUT=/path/to/output/figures/admix_plot.png
```
## 0. Preprocess input data

Filter BAM on edit distance between read and reference (NM<3)

```
singularity exec ${SIF} samtools view -T ${FASTA} -e "[NM]<3" -C -o ${BAM_FILTERED} ${BAM}
singularity exec ${SIF} samtools index ${BAM}
```


## 1. Run CellSNPlite to call SNPs for the single-cell data.
```
singularity exec \
	${SIF} \
	python /scancestry/scripts/01_call_snp.py \
	--bam=${BAM_FILTERED} \
	--vcf-csv=${VCF_CSV} \
	--outdir=${CELLSNP_OUTDIR} \
	--threads 22

```
## 2. Run GLIMPSE to phase genotypes. 
```
singularity exec \
	${SIF} \
	python /scancestry/scripts/02_phasing.py \
		--vcf-csv=${VCF_CSV} \
		--input-snps=${CELLSNP_OUTDIR} \
		--outdir=${GLIMPSE_OUTDIR} \
		--glimpse-csv=${GLIMPSE_CSV} \
		--outdir=${GLIMPSE_OUTDIR} \
		--threads 22

```
## 3. Perform LD-pruning on phased genotypes with plink.
```
singularity exec \
	${SIF} \
	python /scancestry/scripts/03_pruning.py \
		--vcf-csv=${VCF_CSV} \
		--phased-vcf-dir=${GLIMPSE_OUTDIR} \
		--outdir=${PRUNING_OUTDIR} \
		--threads 22

```
## 4. Run Trace to perform genotype PCA.
```
singularity exec \
	${SIF} \
		python /scancestry/scripts/04_genotype_pca.py \
		--pruned-vcf=${PRUNING_OUTDIR} \
		--outdir=${PCA_OUTDIR} \
		--ref-geno=${REF_GENO} \
		--ref-coord=${REF_COORD} \
		--threads=4
```
## 5. Estimate ancestry admixture with FastNGSadmix.
```
singularity exec \
	${SIF} \
	python /scancestry/scripts/05_estimate_admixture.py \
		--pruned-vcf=${PRUNING_OUTDIR} \
		--outdir=${ADMIX_OUTDIR} \
		--ref-freq=${REF_FREQ} \
		--n-ind=${N_IND} \
		--threads 22
```
## 6. Plot PCA results.
```
singularity exec \
	--bind /directflow/ \
	${SIF} \
	Rscript /scancestry/scripts/06_plot_pca.R \
		--sample-coord ${SAMPLE_COORD} \
		--sample-name ${SAMPLE_NAME} \
		--ref-coord ${REF_COORD} \
		--ref-metadata-path ${REF_METADATA_PATH} \
		--output ${PCA_PLOT_OUTPUT}
```
## 7. Plot Admixture results.
```
singularity exec \
	${SIF} \
	Rscript /scancestry/scripts/07_plot_admixture.R \
		--sample-admix-path ${SAMPLE_ADMIX_PATH} \
		--sample-name ${SAMPLE_NAME} \
		--output ${ADMIX_PLOT_OUTPUT}


```

# Output 

The tool can be used to generate principal components describing an individual's ancestral population(s), and estimate their admixture percentages. 


<p align="left">
  <img src="images/pca_plot.png" alt="pca_plot" width="60%">
&nbsp; &nbsp; &nbsp; &nbsp;
  <img src="images/admix_plot.png" alt="admixture_plot" width="30%">
</p>





