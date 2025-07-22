#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=24G
#$ -pe smp 12
#$ -l tmp_requested=20G
#$ -N prep_new_ref_vcfs
#$ -e /directflow/SCCGGroupShare/projects/blabow/utility_scripts/logs/intersect_ref_vcfs.stdout
#$ -o /directflow/SCCGGroupShare/projects/blabow/utility_scripts/logs/intersect_ref_vcfs.stderr
#$ -m ae
#$ -M b.bowen@garvan.org.au

. /home/${USER}/micromamba/etc/profile.d/micromamba.sh
micromamba activate scancestry-env

# Test for one of the chromosomes
chr=1

cellsnp_vcf_dir=/directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/ref_vcfs_cellsnplite_chr
glimpse_vcf_dir=/directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/ref_vcfs_glimpse

# output dir
INTERSECTIONS_DIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/intersecting_snps

# filter vcf using the intersections file 
# Uses the -n=2 flag to output records present in exactly 2 files
# Uses -w1 to write records from the first file
# -c argument controls how record with the same position are handled, "none" will only keep records if they have the same position AND the same alleles, "all" will intersect based on position only

# parallel -j 12 "mkdir -p $INTERSECTIONS_DIR/chr{} && \
#   bcftools isec \
#     -p $INTERSECTIONS_DIR/chr{} \
#     -n=2 \
#     -c none \
#     -w1 \
#     $cellsnp_vcf_dir/TOPMed_fulldata_noGenotypes_maskfiltered_chr{}.vcf.gz \
#     $glimpse_vcf_dir/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.chr{}.non_duplicated.updated_ids.vcf.gz && \
#   bgzip $INTERSECTIONS_DIR/chr{}/0000.vcf && \
#   tabix -p vcf $INTERSECTIONS_DIR/chr{}/0000.vcf.gz" ::: {1..22}

# mkdir -p $INTERSECTIONS_DIR/intersecting_vcf_cellsnplite

# parallel -j 12 mv $INTERSECTIONS_DIR/chr{}/0000.vcf.gz $INTERSECTIONS_DIR/intersecting_vcf_cellsnplite/TOPMed_fulldata_noGenotypes_maskfiltered_intersecting_allelesmatched_chr{}.vcf.gz ::: {1..22}
# parallel -j 12 mv $INTERSECTIONS_DIR/chr{}/0000.vcf.gz.tbi $INTERSECTIONS_DIR/intersecting_vcf_cellsnplite/TOPMed_fulldata_noGenotypes_maskfiltered_intersecting_allelesmatched_chr{}.vcf.gz.tbi ::: {1..22}

# parallel -j 12 "mkdir -p $INTERSECTIONS_DIR/chr{} && \
#   bcftools isec \
#     -p $INTERSECTIONS_DIR/chr{} \
#     -n=2 \
#     -c all \
#     -w1 \
#     $cellsnp_vcf_dir/TOPMed_fulldata_noGenotypes_maskfiltered_chr{}.vcf.gz \
#     $glimpse_vcf_dir/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.chr{}.non_duplicated.updated_ids.vcf.gz && \
#   bgzip $INTERSECTIONS_DIR/chr{}/0000.vcf && \
#   tabix -p vcf $INTERSECTIONS_DIR/chr{}/0000.vcf.gz" ::: {1..22}

# parallel -j 12 mv $INTERSECTIONS_DIR/chr{}/0000.vcf.gz $INTERSECTIONS_DIR/intersecting_vcf_cellsnplite/TOPMed_fulldata_noGenotypes_maskfiltered_intersecting_position_chr{}.vcf.gz ::: {1..22}
# parallel -j 12 mv $INTERSECTIONS_DIR/chr{}/0000.vcf.gz.tbi $INTERSECTIONS_DIR/intersecting_vcf_cellsnplite/TOPMed_fulldata_noGenotypes_maskfiltered_intersecting_position_chr{}.vcf.gz.tbi ::: {1..22}

# TESTING : 
# figure out which SNPs are different (non-intersecting) in the output files for chr1

# mkdir -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections/intersections_chr1_pos_allele_based 
# mkdir -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections/intersections_chr1_pos_based

# # intersect before vs after phasing for original scancestry (old ref)

# bcftools index /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/cellsnp-lite/chr1/cellSNP.cells.vcf.gz
# bcftools index /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz

# bcftools isec -c none --threads 12 -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections/intersections_chr1_pos_allele_based /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/cellsnp-lite/chr1/cellSNP.cells.vcf.gz /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz
# bcftools isec -c all --threads 12 -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections/intersections_chr1_pos_based /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/cellsnp-lite/chr1/cellSNP.cells.vcf.gz /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz

# intersect new ref vs old ref // after glimpse (old results

# bcftools index -f /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22_intersecting_ref/glimpse/chr1/cellSNP.cells.phased.vcf.gz
# bcftools index -f /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz

# bcftools isec -c none --threads 12 \
#   -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections/intersections_chr1_pos_allele_based \
#   /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22_intersecting_ref/glimpse/chr1/cellSNP.cells.phased.vcf.gz \
#   /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz

# bcftools isec -c all --threads 12 \
#   -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections/intersections_chr1_pos_based \
#   /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22_intersecting_ref/glimpse/chr1/cellSNP.cells.phased.vcf.gz \
#   /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz

# Look 

bcftools index -f /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22_intersecting_ref_allelesmatched/glimpse/chr1/cellSNP.cells.phased.vcf.gz
bcftools index -f /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz

mkdir -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections_allelesmatched/intersections_chr1_pos_allele_based
bcftools isec -c none --threads 12 \
  -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections/intersections_chr1_pos_allele_based \
  /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22_intersecting_ref_allelesmatched/glimpse/chr1/cellSNP.cells.phased.vcf.gz \
  /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz

mkdir -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections_allelesmatched/intersections_chr1_pos_based 
bcftools isec -c all --threads 12 \
  -p /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_intersections_allelesmatched/intersections_chr1_pos_based \
  /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22_intersecting_ref_allelesmatched/glimpse/chr1/cellSNP.cells.phased.vcf.gz \
  /directflow/SCCGGroupShare/projects/blabow/scancestry/output/test_outdir_sample_7_smartseq_mem_4G_cores_22/glimpse/chr1/cellSNP.cells.phased.vcf.gz
