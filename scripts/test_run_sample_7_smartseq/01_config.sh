# Path to Singularity image
SIF=/directflow/SCCGGroupShare/projects/blabow/scancestry/scancestry_0.0.sif

# Path to inputs

# Sample data ----
BAM=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data_sample_7_smartseq/possorted_genome_cram.cram_chr_nm_filtered.cram

SAMPLE_NAME="sample7"


# reference data ----

# SAMPLE_ADMIX_PATH="/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/scancestry/.test_outdir_gertrude_DrewRef/admix/fastNGSadmix/continental_admixture_no_mideast.qopt"
# SAMPLE_COORD=/directflow/SCCGGroupShare/projects/GOReilly/BlakesPipelineTest/scancestry/.test_outdir_gertrude_DrewRef/pca/trace/superpop_pc10.ProPC.coord

VCF_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data_sample_7_smartseq/chr_vcf_locations_ThatDrewUsed_12022025.csv # path to vcfs used by drew's pipeline for SNP calling with cellsnp-lite ; contains NO sample genotypes 
VCF_CSV_GLIMPSE=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data_sample_7_smartseq/chr_vcf_locations_glimpse_used_by_smk.csv # path to vcfs used by drew's pipline for phasing ; contains sample genotypes for 300k samples 
GLIMPSE_CSV=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data_sample_7_smartseq/DrewRef_CHUNKS.csv
REF_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
REF_GENO=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/filter_missing/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno
REF_FREQ=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq
N_IND=/directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd

# Path to plotting inputs ----
# REF_COORD=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord
# REF_METADATA_PATH=/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/output/HGDP_1000G/gnomad_phasing/ref_ancestries_dt.csv

# Path to outputs ----
CELLSNP_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/cellsnp-lite
GLIMPSE_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/glimpse
PRUNING_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/pruning
PCA_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/pca
ADMIX_OUTDIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/admix
# PCA_PLOT_OUTPUT=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/pca_plot.png
# ADMIX_PLOT_OUTPUT=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/admix_plot.png