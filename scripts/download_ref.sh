ref_data_dir=$1
ref_data_dir=/directflow/SCCGGroupShare/projects/blabow/ref_data_scancestry

# this script downloads the reference data for scAncestry, from google drive to the specified directory, and modifies the paths within the vcf_csv files to point to the new location

if [ -z "${ref_data_dir}" ]; then
    echo "Error: No path provided"
    echo "Usage: $0 <reference_data_directory>"
    exit 1
fi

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

# Ref data folder
drive_folder=https://drive.google.com/drive/folders/1DRB8jWNDEeIVJCs4OpDplmFhm5WVEVG_?usp=drive_link

# convert the folder link into a download link
folder_id=$(echo $drive_folder | grep -oP '(?<=folders/)[^?]+')
download_link="https://drive.google.com/uc?export=download&id=$folder_id"

# curl -L -o "${ref_data_dir}"/scAncestry_ref_data.zip "$download_link" && unzip -q "${ref_data_dir}"/scAncestry_ref_data.zip -d "${ref_data_dir}"

cd "${ref_data_dir}" && wget "$download_link" 

# error if gdown not installed
if ! command -v gdown &> /dev/null; then
    echo "gdown could not be found, please add it to your path or install it using 'pip install gdown'"
    exit 1
fi

# gdown command to download the folder
download_command="gdown --folder --id $folder_id -O "${ref_data_dir}""

echo $download_command
eval $download_command

# Set up the paths within the vcf_csv files to point to the correct location using absolute paths
vcf_csv_cellsnplite="${ref_data_dir}"/chr_vcf_locations_cellsnplite.csv
vcf_csv_glimpse="${ref_data_dir}"/chr_vcf_locations_glimpse.csv
glimpse_chunks_csv="${ref_data_dir}"/glimpse_chunks.csv

# use sed to replace the paths in the vcf_csv files with absolute paths
sed -i "s|/path/to/ref_data/|${ref_data_dir}/|g" "${vcf_csv_cellsnplite}"
sed -i "s|/path/to/ref_data/|${ref_data_dir}/|g" "${vcf_csv_glimpse}"
sed -i "s|/path/to/ref_data/|${ref_data_dir}/|g" "${glimpse_chunks_csv}"



