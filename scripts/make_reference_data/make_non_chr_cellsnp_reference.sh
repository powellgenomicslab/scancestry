#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=24G
#$ -pe smp 12
#$ -l tmp_requested=20G
#$ -N prep_new_ref_vcfs
#$ -e /directflow/SCCGGroupShare/projects/blabow/utility_scripts/logs/make_nonchr_scancestry.stdout
#$ -o /directflow/SCCGGroupShare/projects/blabow/utility_scripts/logs/make_nonchr_scancestry.stderr
#$ -m ae
#$ -M b.bowen@garvan.org.au

. /home/${USER}/micromamba/etc/profile.d/micromamba.sh
micromamba activate scancestry-env

CHROMOSOME_NAMES=/directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/chr_names_mapping_chr_nonchr.txt
INPUT_VCF_DIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/ref_vcfs_cellsnplite_chr
OUTPUT_VCF_DIR=/directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/ref_vcfs_cellsnplite_non_chr

mkdir -p ${OUTPUT_VCF_DIR}
# parallel -j 12 bcftools annotate --rename-chrs ${CHROMOSOME_NAMES} -Oz -o ${OUTPUT_VCF_DIR}/TOPMed_fulldata_noGenotypes_maskfiltered_chr{}.vcf.gz ${INPUT_VCF_DIR}/TOPMed_fulldata_noGenotypes_maskfiltered_chr{}.vcf.gz ::: {1..22}
# tabix index all of the vcfs 
parallel -j 12 tabix -p vcf ${OUTPUT_VCF_DIR}/TOPMed_fulldata_noGenotypes_maskfiltered_chr{}.vcf.gz ::: {1..22}

# NOTE: only the standard chromosomes are converted, these are the only ones that are used in the pipeline so it should be fine. 

