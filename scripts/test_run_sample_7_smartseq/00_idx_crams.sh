#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=16G
#$ -N samtools
#$ -q short.q
#$ -e /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/logs/samtools.stderr
#$ -o /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_sample_7_smartseq/logs/samtools.stdout
#$ -m ae
#$ -M b.bowen@garvan.org.au

. /home/${USER}/micromamba/etc/profile.d/micromamba.sh
micromamba activate scancestry-env

BAM=/directflow/SCCGGroupShare/projects/blabow/scancestry/test_data_sample_7_smartseq/possorted_genome_cram.cram
FASTA=/directflow/GWCCGPipeline/projects/reference/refdata-cellranger-GRCh38-2020-A/fasta/genome.fa

# change chromosome annotations to compatible format , remove reads with >3 mismatched bases 
samtools view -H ${BAM} | sed -e 's/SN:\([0-9XY]\)/SN:chr\1/' -e 's/SN:MT/SN:chrM/' | samtools reheader - ${BAM}
samtools view -T ${FASTA} -e "[NM]<3" -C ${BAM} > ${BAM%.bam}_chr_nm_filtered.cram
samtools index ${BAM%.bam}_chr_nm_filtered.cram
