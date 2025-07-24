#$ -S /bin/bash
#$ -cwd
#$ -V
#$ -r yes
#$ -l mem_requested=24G
#$ -l tmp_requested=20G
#$ -l fast_dm=10
#$ -N rclone_ref_data
#$ -e /directflow/SCCGGroupShare/projects/blabow/utility_scripts/logs/rclone_ref_scancestry.stdout
#$ -o /directflow/SCCGGroupShare/projects/blabow/utility_scripts/logs/rclone_ref_scancestry.stderr
#$ -m ae
#$ -M b.bowen@garvan.org.au

# gzip /directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno

find /directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data -type f -exec md5sum {} + | sed 's|/directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/|./|' | grep -v 'checksums.md5' > /directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data/checksums.md5

rclone sync /directflow/SCCGGroupShare/projects/blabow/scancestry/ref_data 'Google Drive:/Users/Blake Bowen/scancestry_reference_data_public/ref_data' --transfers 8 --checkers 16
