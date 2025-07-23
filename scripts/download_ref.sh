ref_data_dir=$1

# this script downloads the reference data for scAncestry, from google drive to the specified directory, and modifies the paths within the vcf_csv files to point to the new location

if [ -z "${ref_data_dir}" ]; then
    echo "Error: No path provided"
    echo "Usage: $0 <reference_data_directory>"
    # exit 1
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
    echo "Specified path is a file, should be an existing or new directory."
    exit 1
fi

# ----------------------------------------------------------------
# Download files with gdown
# ----------------------------------------------------------------

# Ref data folder
drive_folder=https://drive.google.com/drive/folders/1DRB8jWNDEeIVJCs4OpDplmFhm5WVEVG_?usp=drive_link # parent folder
# drive_folder="https://drive.google.com/drive/folders/1VQFusYALB8B65tCc71xu5L818L3xv5Tv?usp=drive_link" # cellsnplite chr vcf files

# error if gdown not installed
if ! command -v gdown &> /dev/null; then
    echo "gdown could not be found, please add it to your path or install it using 'pip install gdown'"
    exit 1
fi

# gdown command to download the folder
# use gdown because it doesn't need to be configured or set up, can be installed easily with pip install, and only requires the google drive download link 
echo "Downloading reference data using gdown..."
download_command="gdown --folder -O "${ref_data_dir}" --continue $drive_folder" 
echo $download_command
eval $download_command
echo "Waiting ..."
sleep 200 # wait to avoid rate limiting
echo "Re-running gdown to ensure all files were downloaded (run #2)" 
eval $download_command # need to re-run sometimes to ensure all of the files are downloaded gdown is a bit unreliable for this many files 
echo "Waiting ..."
sleep 200
echo "Re-running gdown to ensure all files were downloaded (run #3)" 
eval $download_command

# Set up the paths within the vcf_csv files to point to the correct location using absolute paths
vcf_csv_cellsnplite_chr="${ref_data_dir}"/chr_vcf_locations_cellsnplite_chr.csv
vcf_csv_cellsnplite_non_chr="${ref_data_dir}"/chr_vcf_locations_cellsnplite_non_chr.csv

vcf_csv_glimpse="${ref_data_dir}"/chr_vcf_locations_glimpse.csv
glimpse_chunks_csv="${ref_data_dir}"/glimpse_chunks.csv

# add in some checks to make sure all the files were downloaded 
cd ${ref_data_dir}

echo "Validating checksums for downloaded files..."
md5sum -c checksums.md5 

# ----------------------------------------------------------------
# Configure the reference data
# ----------------------------------------------------------------

# unzip the .geno file 
gunzip "${ref_data_dir}"/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno.gz

# use sed to replace the paths in the vcf_csv files with absolute paths based on new location
sed -i "s|/path/to/|${ref_data_dir}/|g" "${vcf_csv_cellsnplite_chr}"
sed -i "s|/path/to/|${ref_data_dir}/|g" "${vcf_csv_cellsnplite_non_chr}"
sed -i "s|/path/to/|${ref_data_dir}/|g" "${vcf_csv_glimpse}"
sed -i "s|/path/to/|${ref_data_dir}/|g" "${glimpse_chunks_csv}"
