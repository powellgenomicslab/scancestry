ref_data_dir=$1

# This can auto-configure the reference data for scAncestry, validates the downloaded files and modifies the paths within the vcf_csv files to point to the new location

if [ -z "${ref_data_dir}" ]; then
    echo "Error: No path provided"
    echo "Usage: $0 <reference_data_directory>"
    # exit 1
else
    echo "Provided variables:"
    echo "1 (output directory): ${ref_data_dir}"
fi

echo "Downloading reference data to: ${ref_data_dir} ..."

if [ ! -f "${ref_data_dir}" ]; then 
    # Check if the path is a directory or a file
    if [ -d "${ref_data_dir}" ]; then
        echo "Using existing directory: ${ref_data_dir} ..."
    else
        echo "Creating directory: ${ref_data_dir} ..."
        mkdir -p "${ref_data_dir}"
    fi
else
    echo "ERROR: Specified path is a file, should be an existing or new directory."
    exit 1
fi

# ----------------------------------------------------------------
# Validate the downloaded files 
# ----------------------------------------------------------------

# add in some checks to make sure all the files were downloaded 
cd ${ref_data_dir}

echo "Validating checksums for downloaded files..."
md5sum -c checksums.md5 > ${ref_data_dir}/md5_check_results.txt

if [[ $(grep "FAILED" ${ref_data_dir}/md5_check_results.txt | wc -l) -gt 0 ]]
then
    echo "The following files failed md5checksums"
    exit 1
fi

 
# ----------------------------------------------------------------
# Configure the reference data
# ----------------------------------------------------------------

# Set up the paths within the vcf_csv files to point to the correct location using absolute paths
vcf_csv_cellsnplite_chr="${ref_data_dir}"/chr_vcf_locations_cellsnplite_chr.csv
vcf_csv_cellsnplite_non_chr="${ref_data_dir}"/chr_vcf_locations_cellsnplite_non_chr.csv

vcf_csv_glimpse="${ref_data_dir}"/chr_vcf_locations_glimpse.csv
glimpse_chunks_csv="${ref_data_dir}"/glimpse_chunks.csv

# unzip the .geno file 
gunzip "${ref_data_dir}"/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno.gz

# use sed to replace the paths in the vcf_csv files with absolute paths based on new location
sed -i "s|/path/to/ref_data/|${ref_data_dir}/|g" "${vcf_csv_cellsnplite_chr}"
sed -i "s|/path/to/ref_data/|${ref_data_dir}/|g" "${vcf_csv_cellsnplite_non_chr}"
sed -i "s|/path/to/ref_data/|${ref_data_dir}/|g" "${vcf_csv_glimpse}"
sed -i "s|/path/to/ref_data/|${ref_data_dir}/|g" "${glimpse_chunks_csv}"

# re-index the glimpse vcf files 
# I noticed transferring the index to a new file system can change the file creation date, (even though they have the same checksum) causing an error in glimpse, so we re-index here to ensure index are not older than the vcf files
# I don't think this happens anymore with rclone but good to protect against this possiblity
# re-indexing is long and I don't think necessary, can just touch files to make sure newer than the vcf files
# echo "Re-indexing GLIMPSE VCF files..."
echo "Touch GLIMPSE VCF index files..."

for tbi in "${ref_data_dir}"/ref_vcfs_glimpse/*.vcf.gz.tbi; do
    touch $tbi
done

echo "Touch GLIMPSE VCF index files complete."

# TODO: maybe create all the index files here to reduce # files downloaded 
