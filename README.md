# scAncestry
Annotates the genetic ancestry of single cell samples. 

<img src="images/flowchart.png" alt="flowchart" height="400"/>


# Installation and setup

Dependencies:
* [singularity](https://docs.sylabs.io/guides/3.5/user-guide/introduction.html)

Install the singularity image:
```
singularity pull scancestry_0.1.0.sif docker://blakebowen/scancestry:0.1.0
```

# Reference dataset

A prepared reference dataset made from publicly available data (HGDP + 1000 Genomes, hg38 assembly) can be downloaded [here](https://drive.google.com/drive/folders/1I2w7bqsPyPioAHf1S_fen6INXHJVtHlJ), or by running this [downloader script](https://github.com/powellgenomicslab/scancestry/blob/main/scripts/download_ref.sh) to automatically download and configure the reference dataset. 
Due to the large size of the reference dataset, we recommend running submitting this as a job to the cluster. If the files were not completely downloaded and you get an error, please try running the script after a few minutes, and it should continue from where it left off.

```
# how to run the downloader script - 1st argument is the path where to install the reference data, second argument is the scAncestry.sif
chmod u+x download_ref.sh
REF_DATA_DIR=/path/to/ref_data
./download_ref.sh ${REF_DATA_DIR} scancestry_0.1.0.sif

```

# Quick-start guide
This quick-start guide shows how to run scAncestry with the provided reference dataset, obtained by running the downloader script above.

### 1. Preprocess input data.

scAncestry takes as input a scRNA-seq BAM (or CRAM) file. Prior to running scAncestry, we stronly recommend to filter the input BAM on edit distance between read and reference (NM<3).
To run this step, you will need to download a reference genome fasta file, which can be downloaded from the [10x Genomics website](https://www.10xgenomics.com/support/software/cell-ranger/latest/release-notes/cr-reference-release-notes#2020-a) as part of the Cellranger reference pack.

```

# Path to Singularity image
SIF=/path/to/scancestry_0.1.0.sif
# Path to reference Fasta
FASTA=/path/to/refdata-cellranger-GRCh38-2020-A/fasta/genome.fa
# Path to the input BAM file 
BAM=/path/to/data/SAMPLE1_chr.bam
# Path to the NM-Filtered (output) BAM file 
BAM_FILTERED=/path/to/data/SAMPLE1_chr_filtered.bam

singularity exec ${SIF} samtools view -T ${FASTA} -e "[NM]<3" -C -o ${BAM_FILTERED} ${BAM}
singularity exec ${SIF} samtools index ${BAM_FILTERED}
```

### 2. Run full scAncestry with the provided reference data
We provide a [script](https://github.com/powellgenomicslab/scancestry/blob/main/scripts/scancestry.sh) to automatically run scAncestry using the provided reference data, designed to be used in conjunction with the downloader script. 

```
# Path to the location to put the output of scAncestry
OUTDIR=/path/to/outdir/sample1
# Number of parallel processes to use, please ensure your session has access to the number of processeors requested
# scAncestry processes each chromosome in parallel, currenlty there is no performance benefit to using > 22 threads 
THREADS=22

chmod u+x ./scancestry.sh
./scancestry.sh ${BAM_FILTERED} ${REF_DATA_DIR} ${SIF} ${OUTDIR} ${THREADS}

```


# For power-users: How to run scAncestry with custom reference / individual steps
### 1. Preprocess input data.

scAncestry takes as input a scRNA-seq BAM (or CRAM) file. Prior to running scAncestry, filter the input BAM on edit distance between read and reference (NM<3).
To run this step, you will need to download a reference genome fasta file, which can be downloaded from the [10x Genomics website](https://www.10xgenomics.com/support/software/cell-ranger/latest/release-notes/cr-reference-release-notes#2020-a) as part of the Cellranger reference pack.

```

# Path to Singularity image
SIF=/path/to/scancestry_0.1.0.sif
FASTA=/path/to/refdata-cellranger-GRCh38-2020-A/fasta/genome.fa 
BAM=/path/to/data/SAMPLE1_chr.bam
BAM_FILTERED=/path/to/data/SAMPLE1_chr_filtered.bam

singularity exec ${SIF} samtools view -T ${FASTA} -e "[NM]<3" -C -o ${BAM_FILTERED} ${BAM}
singularity exec ${SIF} samtools index ${BAM_FILTERED}
```

### 2. Run CellSNPlite to call SNPs for the single-cell data.

The vcf-csv contains a mapping of each chromosome and the path to the corresponding reference VCF - see [here](https://github.com/powellgenomicslab/scancestry/tree/main/example_input) for examples of how this should be formatted.

```

VCF_CSV=/path/to/ref_data/chr_vcf_locations.csv 
CELLSNP_OUTDIR=/path/to/output/cellsnp-lite

singularity exec \
	${SIF} \
	python /scancestry/scripts/01_call_snp.py \
	--bam=${BAM_FILTERED} \
	--vcf-csv=${VCF_CSV} \
	--outdir=${CELLSNP_OUTDIR} \
	--threads 22

```
## 3. Run GLIMPSE to phase genotypes. 
```
GLIMPSE_CSV=/path/to/ref_data/glimpse_input.csv
GLIMPSE_OUTDIR=/path/to/output/glimpse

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
### 4. Perform LD-pruning on phased genotypes with plink.
```
PRUNING_OUTDIR=/path/to/output/pruning

singularity exec \
    --bind /directflow \
	${SIF} \
	python /scancestry/scripts/03_pruning.py \
		--vcf-csv=${VCF_CSV_GLIMPSE} \
		--phased-vcf-dir=${GLIMPSE_OUTDIR} \
		--outdir=${PRUNING_OUTDIR} \
		--threads 22


```
### 5. Run Trace to perform genotype PCA.
```

REF_COORD=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
REF_VCF=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.vcf.gz

PCA_OUTDIR=/path/to/output/pca
singularity exec \
    --bind /directflow \
    ${SIF} \
        python /directflow/SCCGGroupShare/projects/blabow/scancestry/scripts/04_genotype_pca.py \
        --pruned-vcf=${PRUNING_OUTDIR} \
        --outdir=${PCA_OUTDIR} \
        --ref-coord=${REF_COORD} \
        --ref-vcf=${REF_VCF} \
        --threads 22
```
### 6. Estimate ancestry admixture with FastNGSadmix.
```
REF_FREQ=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq
N_IND=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd
ADMIX_OUTDIR=/path/to/output/admix

singularity exec \
	${SIF} \
	python /scancestry/scripts/05_estimate_admixture.py \
		--pruned-vcf=${PRUNING_OUTDIR} \
		--outdir=${ADMIX_OUTDIR} \
		--ref-freq=${REF_FREQ} \
		--n-ind=${N_IND} \
		--threads 22
```
### 7. Plot PCA results.
```

SAMPLE_COORD=/path/to/output/pca/trace/superpop_pc10.ProPC.coord
REF_METADATA_PATH=/path/to/ref_data/ref_ancestries_dt.csv
SAMPLE_NAME=SAMPLE1

PCA_PLOT_OUTPUT=/path/to/output/figures/pca_plot.png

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
### 8. Plot Admixture results.
```
SAMPLE_ADMIX_PATH=/path/to/output/admix/fastNGSadmix/continental_admixture_no_mideast.qopt

ADMIX_PLOT_OUTPUT=/path/to/output/figures/admix_plot.png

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





