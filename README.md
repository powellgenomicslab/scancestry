<img src="images/logo_v1.png" alt="scAncestry logo" height="75"/>

[![Docker Image Version (latest by date)](https://img.shields.io/docker/v/blakebowen/scancestry?sort=date)](https://hub.docker.com/repository/docker/blakebowen/scancestry/general) [![Docker Pulls](https://img.shields.io/docker/pulls/blakebowen/scancestry)](https://hub.docker.com/repository/docker/blakebowen/scancestry/general) [![Docker Image Size](https://img.shields.io/docker/image-size/blakebowen/scancestry)](https://hub.docker.com/repository/docker/blakebowen/scancestry/general)

<!--
add these when we make it public
[![Last Commit](https://img.shields.io/github/last-commit/powellgenomicslab/scancestry)](https://github.com/powellgenomicslab/scancestry/commits/main)
-->


**A fast and accurate tool for inferring genetic ancestry from single-cell genomics data.**

scAncestry calculates ancestry principal components and admixture percentages of individual samples from single-cell CRAM or BAM files using a built-in reference panel.

#### Core features:
* Per-sample processing — run new samples without reprocessing the whole cohort
* Standardized HGDP + 1000 Genomes reference panel for reproducible estimates that are comparable across studies
* Outputs estimates that are consistent with whole-genome sequencing
* Works across many single cell sequencing technologies, including scRNA-seq, scATAC-seq, and long-read sequencing
* Fully containerized (Docker/Singularity) for easy installation on systems including HPC clusters 

## ⚡ Quick Start

Two one-time setup commands, then one command per sample:

```
# 1. install the image
singularity pull scancestry_0.3.0.sif docker://blakebowen/scancestry:0.3.0

# 2. download the reference dataset (one-time, ~185GiB, ~0.5-1.5 hours)
singularity exec --bind /path scancestry_0.3.0.sif /scancestry/scripts/download_ref.sh /path/to/ref_data

# 3. run on a sample (22 cores, ~80-180GB RAM, ~45min-8hrs depending on input size)
singularity exec --bind /path scancestry_0.3.0.sif scancestry --bam sample.bam --reference /path/to/ref_data --output /path/to/output
```

See **Installation and setup** and the **Full usage guide** below for full details, including recommended input preprocessing.

## 🌎 Overview

To run scAncestry, you will need a CRAM or BAM that contains a single sample as well as some reference files that we provide. It uses these files to:

1. Call genetic variants from your sample
2. Impute variants with low coverage
3. Remove low-confidence variants
4. Estimate genetic admixture using a reference (provided)
5. Estimate genetic principal components using a reference (provided)

## 🤖 System requirements
scAncestry runs best on an HPC system: it needs ~273 GiB of disk space for reference data (~185 GiB downloaded), and is optimised for 22 parallel cores.

This table details how much time and memory is used to run scAncestry on some different sized input BAM files.

| Input BAM size (GB) | Time (hours:mins:seconds) | Memory usage | Number of cores used |
| :--- | :--- | :--- | :--- |
| 1.6 | 0:45:42 | 82.8GB | 22 |
| 12 | 0:56:13 | 116.22GB | 22 |
| 37 | 7:41:08 | 179.4GB | 22 |

## 📦 Dependencies

* [singularity](https://docs.sylabs.io/guides/3.5/user-guide/introduction.html)
* `huggingface_hub` (bundled in the singularity image; used to download the reference dataset)
* [rclone](https://rclone.org/) (optional fallback for downloading the reference dataset from Google Drive)

## 🔨 Installation and setup

### 1. Install the singularity image
```
singularity pull scancestry_0.3.0.sif docker://blakebowen/scancestry:0.3.0
```

If you can't use [singularity](https://docs.sylabs.io/guides/3.5/user-guide/introduction.html) on your system, please open an issue or contact us and we'll do our best to help.

> [!Tip]
> Singularity is similar to docker but is available on most HPCs. Singularity by default only mounts the directory where you are running the command from, and the home directory. This means any files in other directories won't be available unless you tell it which additional directories to mount via the `--bind` argument. For all the singularity commands below we define a directory to bind so that it mounts that directory. Please make sure this directory is upstream of all your files that singularity may need to access. You can alternatively bind multiple directories if necessary.

### 2. Install the reference dataset
scAncestry estimates genetic ancestry using a reference built from publicly available data (HGDP + 1000 Genomes), available on HuggingFace at [powellgenomicslab/scancestry-reference-data](https://huggingface.co/datasets/powellgenomicslab/scancestry-reference-data).
The dataset is ~185 GiB on HuggingFace and expands to ~273 GiB on disk after post-processing. We recommend submitting this as a job on an HPC. In our experience the download takes ~0.5–1.5 hours.

> [!NOTE]
> The scAncestry reference is based on the hg38 reference genome. If your data is not aligned to hg38, please realign to the hg38 reference genome to ensure compatibility with the reference dataset.

#### Run the download script

The download script fetches the reference files from HuggingFace, validates md5 checksums, decompresses the `.geno.gz`, and rewrites placeholder paths in the bundled CSVs to point at your install location.

```
# Set up file and directory variables
REF_DATA_DIR=/path/to/ref_data       # where to install the reference data
SIF=/path/to/scancestry_0.3.0.sif    # path to the downloaded singularity image
BIND=/path                           # top directory to bind that has all files below it

# Run the script (HF is the default --source)
singularity exec --bind "${BIND}" "${SIF}" /scancestry/scripts/download_ref.sh "${REF_DATA_DIR}"
```

The script accepts:
- `--source hf|rclone` &mdash; download source (default: `hf`)
- `--repo <id>` &mdash; HF dataset repo id (default: `powellgenomicslab/scancestry-reference-data`)
- `--parallel N` &mdash; number of parallel transfers (default: 4)
- `--gdrive <remote>` &mdash; rclone remote name (only with `--source rclone`)

<details>
<summary><b>rclone fallback (legacy Google Drive download)</b></summary>

If HuggingFace is unavailable or you'd prefer the original [Google Drive folder](https://drive.google.com/drive/folders/1I2w7bqsPyPioAHf1S_fen6INXHJVtHlJ), pass `--source rclone`. You'll need [rclone](https://rclone.org/) installed and a Google Drive remote configured (**any account works**) &mdash; see the [rclone docs](https://rclone.org/drive/). On an HPC without a browser, answer `n` to `Use web browser to automatically authenticate rclone with remote?`.

```
RCLONE=`which rclone`
singularity exec --bind "${BIND}" --bind $RCLONE:/usr/bin/rclone "${SIF}" \
    /scancestry/scripts/download_ref.sh --source rclone --gdrive gdrive_personal --parallel 16 "${REF_DATA_DIR}"
```
</details>

## 🧪 Test dataset
We have provided a CRAM file that can be used to test the pipeline. This is ~1 GB.

You can download this cram file with:

```
wget "https://www.dropbox.com/scl/fi/k05nyf4sxssa2y620twhz/possorted_genome_cram.cram?rlkey=gsj8ohngn638skm80oasck6k3&st=pqjb8pql&dl=1" -O /path/to/data/possorted_genome_cram.cram
wget "https://www.dropbox.com/scl/fi/vdi1yvhavf1va5dcqtkvg/possorted_genome_cram.cram.crai?rlkey=ozu0z81ss3zse9womo2uexsu9&st=aakrfuon&dl=1" -O /path/to/data/possorted_genome_cram.cram.crai
```


## 🏎️ User guide

Run scAncestry with the provided reference dataset (see Installation and setup above). Your data must be aligned to hg38 to use this reference.

### 1. Preprocess input data: filter BAM on mismatching reads

scAncestry takes as input a scRNA-seq BAM (or CRAM) file for one sample. Prior to running scAncestry, we strongly recommend to filter the input BAM/CRAM on edit distance between read and reference (NM<3), or alternatively on number of mismatching reads between read and reference (nM<3).

To run this step, you will need a reference genome fasta file. It's easiest if you use the fasta file that was used for data alignment (eg. for cellranger or STARsolo). If you don't have access to that file, you can download one from the [10x Genomics website](https://www.10xgenomics.com/support/software/cell-ranger/latest/release-notes/cr-reference-release-notes#2020-a). Please remember that the chromosome encoding (chr1 vs 1) will need to match between your fasta and your bam files.

<details>
<summary><b>How to check if your BAM/CRAM contains NM or nM tags</b></summary>

Depending on which aligner was used, your CRAM/BAM may not contain the NM tag. If this is the case, we suggest using the nM tag, an alternative metric which will provide a similar quality filter for alignments.

```
BIND=/path
SIF=/path/to/scancestry_0.3.0.sif
FASTA=/path/to/refdata-cellranger-GRCh38-2020-A/fasta/genome.fa
CRAM=/path/to/data/possorted_genome_cram.cram

# This command will check if the CRAM contains the NM tag
# If the NM tag is present, this will print alignments to the standard output
# if the NM tag is not present, nothing will be printed
singularity exec --bind "${BIND}" "${SIF}" samtools view -T "${FASTA}" "${CRAM}" | head -n100 | grep "NM:i"

# Similarly, this command will print alignments to standard output if they contain the nM tag
# if the nM tag is not present, nothing will be printed
singularity exec --bind "${BIND}" "${SIF}" samtools view -T "${FASTA}" "${CRAM}" | head -n100 | grep "nM:i"
```
</details>

```
# Path to Singularity image
SIF=/path/to/scancestry_0.3.0.sif

BIND=/path   # see the --bind note above

# Path to reference Fasta
FASTA=/path/to/refdata-cellranger-GRCh38-2020-A/fasta/genome.fa

# Path to the input CRAM or BAM file
CRAM=/path/to/data/possorted_genome_cram.cram

# Path to the NM-Filtered (output) CRAM file
CRAM_FILTERED=/path/to/data/SAMPLE1_chr_filtered.cram

# Recommended preprocessing: filter the input CRAM/BAM file based on NM (edit distance between read and reference) < 3
# IMPORTANT: This command will only work if your BAM contains the NM tag.
# Please use nM instead of NM if your CRAM/BAM does not contain the NM tag, or skip this step if neither tag is present in your file
singularity exec --bind "${BIND}" "${SIF}" samtools view -T "${FASTA}" -e "[NM]<3" -C -o "${CRAM_FILTERED}" "${CRAM}"
singularity exec --bind "${BIND}" "${SIF}" samtools index "${CRAM_FILTERED}"
```

### 2. Run full scAncestry pipeline with the provided reference data
We provide a [script](https://github.com/powellgenomicslab/scancestry/blob/main/scripts/scancestry.sh) (built into the singularity image) to automatically run scAncestry using the provided reference data, designed to be used in conjunction with the downloader script.
We recommend running this with 22 cores with at least 4GB of memory per core for optimal performance.

> [!NOTE]
> The output directory should be different for each input sample/BAM. If you are running multiple samples, you will need to submit this script for each sample separately. The output files will be the same for each sample so you should save each sample to a **different folder**.

```
# Path to the location to put the output of scAncestry
OUTDIR=/path/to/outdir/sample1
REF_DATA_DIR=/path/to/ref_data

# Path to Singularity image and directory to bind (see --bind note above)
SIF=/path/to/scancestry_0.3.0.sif
BIND=/path

# Number of parallel processes to use, please ensure your session has access to this many processors
# scAncestry processes each chromosome in parallel, currently there is no performance benefit to using > 22 threads
THREADS=22

CRAM_FILTERED=/path/to/data/SAMPLE1_chr_filtered.cram

singularity exec --bind "${BIND}" "${SIF}" scancestry \
    --bam "${CRAM_FILTERED}" \
    --reference "${REF_DATA_DIR}" \
    --output "${OUTDIR}" \
    --threads "${THREADS}"

```

> [!Tip]
> The image symlinks the pipeline runner to `scancestry` on `$PATH` (`/usr/local/bin/scancestry`), so you can call it by name instead of the full script path. The older `singularity exec "${SIF}" /scancestry/scripts/scancestry.sh ...` form still works — same result.
>
> Add `--log-level DEBUG` (default: `INFO`) for verbose per-chromosome logging when troubleshooting a failed run.

## 🌳 Results

There will be multiple intermediary files produced running this pipeline but the files that have the most important results are:
- `$OUTDIR/admix/fastNGSadmix/continental_admixture_no_mideast.qopt`: admixture results
- `$OUTDIR/admix/fastNGSadmix/admix_plot.png`: visualisation of the admixture for this donor
- `$OUTDIR/pca/trace/superpop_pc10.ProPC.coord`: genetic principal component results
- `$OUTDIR/pca/trace/pca_plot.png`: visualisation of the first 2 genetic principal components

Here are the output files and figures you will get if you used the test cram file. The figures are relatively self-explanatory:
**Left**: genetic principal components of your sample relative to the 1000G and HGDP reference dataset
**Right**: proportion of genome attributed to different genetic ancestral regions based on the reference

<p align="left">
  <img src="https://github.com/user-attachments/assets/ce572363-b5cd-4291-856e-409ff859b706" alt="pca_plot" width="60%">
&nbsp; &nbsp; &nbsp; &nbsp;
  <img src="https://github.com/user-attachments/assets/19e22033-f93e-4f85-b90d-7f38288c6aca" alt="admixture_plot" width="25%">
</p>

<details>
<summary><b>Understanding your output files</b></summary>

`$OUTDIR/admix/fastNGSadmix/continental_admixture_no_mideast.qopt`

- Space-delimited file containing the proportion of this sample's genome that can be attributed to different ancestral regions

| African | East_Asian | European | Indigenous_American | Oceanian | South_Asian |
|---|---|---|---|---|---|
| 0.0000 | 0.0000 | 0.0022 | 0.0000 | 0.0000 | 0.9978 |

`$OUTDIR/pca/trace/superpop_pc10.ProPC.coord`

- Tab-delimited file containing the principal component estimates for this sample

| popID | indivID | L | K | t | Z | PC1 | PC2 | PC3 | PC4 | PC5 | PC6 | PC7 | PC8 | PC9 | PC10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sample_0 | Sample_0 | 52315 | 10 | 0.984602 | 15.7824 | 112.185 | -25.3542 | 53.5099 | 131.52 | 8.60789 | -2.44529 | -2.32624 | -3.495 | -0.774521 | -1.31865 |

- **popID**: will always be Sample_0 in the outputs from this pipeline; can be ignored
- **indivID**: will always be Sample_0 in the outputs from this pipeline; can be ignored
- **L**: the number of variants that were used for PC projection. We have found that < 20,000 variants leads to poor estimates
- **t**: Procrustes similarity score indicating how well the projected data aligned to the reference PC space; values closer to 1 indicate better alignment
- **Z**: Reflects if the individual's genetic ancestry is represented in the reference PC map; large Z indicates the sample's genetic ancestry might not be represented in the reference dataset
- **PC1 to PC10**: The estimate of the sample's location across 10 PCs

`$OUTDIR/qc_report.tsv`

- .txt file describing key quality control metrics, and whether these pass our recommended thresholds
- For robust PCA estimates, we typically recommend at least 20,000 loci overlapping between the sample and reference, as well as Procrustes Similarity score above 0.9815

```
Number of variants called by cellsnp-lite:	9345566
Number of pruned variants used for Admixture estimation:	1158589
PCA number of overlapping loci (L):	52315
PCA number of overlapping loci (L) > 20000 (False = poor quality):	True
PCA Procrustes similarity score (t):	0.984602
PCA Procrustes similarity score (t) > 0.9815 (False = poor quality):	True
```
</details>

In the future, we hope to implement a script that will combine results from multiple samples into one figure each for admixture and PCs. In the meantime, please let us know if you would like some assistance doing this manually.

## Citation
***Put citation for scAncestry paper here when it's ready***

If you use this tool, please consider citing the following underlying software:
* [Huang et al.](https://doi.org/10.1093/bioinformatics/btab358) (cellsnp-lite)
* [Rubinacci et al.](https://doi.org/10.1038/s41588-020-00756-0) (GLIMPSE1)
* [Wang et al.](https://doi.org/10.1016/j.ajhg.2015.04.018) (TRACE)
* [Jørsboe et al.](https://doi.org/10.1093/bioinformatics/btx474) (fastNGSadmix)


---

<details>
<summary><b>🔧 For power-users: running scAncestry with a custom reference or individual pipeline steps</b></summary>

We provide instructions here if you would like to use a different reference or need to run specific steps instead of the pipeline as a whole. Most users won't need this section.

### Generating your own references

To generate your own references, you will need to make one set of files for the admixture estimation and another set for the PC projection. Admixture references should follow the structure outlined by fastNGSadmix. PC projection references should follow the structure outlined by TRACE. You can also provide different VCFs to indicate variant-calling locations and sample-imputation data. The pipeline is built to have each chromosome as a separate file.

#### 1. Preparing scAncestry to use your custom reference

scAncestry uses two csv files to indicate the paths that will be used for the reference for calling genetic variants from the data, imputing them and subsetting them for genetic ancestry inference. If you are using a custom reference for these steps, you will need to update the csv file to point to the correct files. See [here](https://github.com/powellgenomicslab/scancestry/tree/main/example_input) for examples of how this should be formatted.

Common setup for all steps below:
```
SIF=/path/to/scancestry_0.3.0.sif
BIND=/path   # see the --bind note under "Installation and setup" above
```

#### 2. Run CellSNPlite to call SNPs for the single-cell data

```
# Use the _chr or _non_chr variant depending on whether your BAM uses UCSC
# ("chr1") or ENSEMBL/NCBI ("1") chromosome notation
VCF_CSV=/path/to/ref_data/chr_vcf_locations_cellsnplite_chr.csv
CELLSNP_OUTDIR=/path/to/output/cellsnp-lite

singularity exec \
	--bind ${BIND} \
	${SIF} \
	python /scancestry/scripts/01_call_snp.py \
	--bam=${CRAM_FILTERED} \
	--vcf-csv=${VCF_CSV} \
	--outdir=${CELLSNP_OUTDIR} \
	--threads 22
```
#### 3. Run GLIMPSE to phase genotypes
```
VCF_CSV_GLIMPSE=/path/to/ref_data/chr_vcf_locations_glimpse.csv
GLIMPSE_CSV=/path/to/ref_data/glimpse_chunks.csv
GLIMPSE_OUTDIR=/path/to/output/glimpse

singularity exec \
	--bind ${BIND} \
	${SIF} \
	python /scancestry/scripts/02_phasing.py \
		--vcf-csv=${VCF_CSV_GLIMPSE} \
		--input-snps=${CELLSNP_OUTDIR} \
		--outdir=${GLIMPSE_OUTDIR} \
		--glimpse-csv=${GLIMPSE_CSV} \
		--threads 22
```
#### 4. Perform LD-pruning on phased genotypes with plink
```
PRUNING_OUTDIR=/path/to/output/pruning

singularity exec \
	--bind ${BIND} \
	${SIF} \
	python /scancestry/scripts/03_pruning.py \
		--vcf-csv=${VCF_CSV_GLIMPSE} \
		--phased-vcf-dir=${GLIMPSE_OUTDIR} \
		--outdir=${PRUNING_OUTDIR} \
		--threads 22
```
#### 5. Run Trace to perform genotype PCA
```
REF_COORD=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
REF_VCF=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.vcf.gz
PCA_OUTDIR=/path/to/output/pca

singularity exec \
	--bind ${BIND} \
	${SIF} \
	python /scancestry/scripts/04_genotype_pca.py \
		--pruned-vcf=${PRUNING_OUTDIR} \
		--outdir=${PCA_OUTDIR} \
		--ref-coord=${REF_COORD} \
		--ref-vcf=${REF_VCF} \
		--threads 22
```
#### 6. Estimate ancestry admixture with FastNGSadmix
```
REF_FREQ=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq
N_IND=/path/to/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd
ADMIX_OUTDIR=/path/to/output/admix

singularity exec \
	--bind ${BIND} \
	${SIF} \
	python /scancestry/scripts/05_estimate_admixture.py \
		--pruned-vcf=${PRUNING_OUTDIR} \
		--outdir=${ADMIX_OUTDIR} \
		--ref-freq=${REF_FREQ} \
		--n-ind=${N_IND} \
		--threads 22
```
#### 7. Plot PCA results
```
SAMPLE_COORD=/path/to/output/pca/trace/superpop_pc10.ProPC.coord
REF_METADATA_PATH=/path/to/ref_data/ref_ancestries_dt.csv
SAMPLE_NAME=SAMPLE1
PCA_PLOT_OUTPUT=/path/to/output/figures/pca_plot.png

singularity exec \
	--bind ${BIND} \
	${SIF} \
	Rscript /scancestry/scripts/06_plot_pca.R \
		--sample-coord ${SAMPLE_COORD} \
		--sample-name ${SAMPLE_NAME} \
		--ref-coord ${REF_COORD} \
		--ref-metadata-path ${REF_METADATA_PATH} \
		--output ${PCA_PLOT_OUTPUT}
```
#### 8. Plot Admixture results
```
SAMPLE_ADMIX_PATH=/path/to/output/admix/fastNGSadmix/continental_admixture_no_mideast.qopt
ADMIX_PLOT_OUTPUT=/path/to/output/figures/admix_plot.png

singularity exec \
	--bind ${BIND} \
	${SIF} \
	Rscript /scancestry/scripts/07_plot_admixture.R \
		--sample-admix-path ${SAMPLE_ADMIX_PATH} \
		--sample-name ${SAMPLE_NAME} \
		--output ${ADMIX_PLOT_OUTPUT}
```

</details>
