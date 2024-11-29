import os
import argparse
import subprocess
import sys



# Argument validation ----

def validate_file(file_path, arg_name):
    """Check if the provided file path exists."""
    if not os.path.isfile(file_path):
        raise argparse.ArgumentTypeError(f"File {arg_name} does not exist: {file_path}")
    return file_path

def validate_directory(directory_path, arg_name):
    """Check if the provided directory exists."""
    if not os.path.isdir(directory_path):
        raise argparse.ArgumentTypeError(f"Directory {arg_name} does not exist: {directory_path}")
    return directory_path


def validate_chr(chr, arg_name):
    """check for valid chromosome name 

    Args:
        chr (_type_): _description_
        arg_name (_type_): _description_
    """

    # TODO: implement this function 


# basic utility functions used repeatedly throughout the pipeline 

def make_outdir(outdir, chrom):
    # make the output directory if they don't already exist 
    os.makedirs(f'{outdir}/{chrom}', exist_ok=True)

def run_subprocess (cmd, step_name):
    """ Subprocess runner with basic error handling/logging.

    Args:
        cmd (str): bash command to run
        step_name (str): Name of the step to use in logging eg "vcf conversion to plink"
    """

    process_out = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print(process_out.stdout)

    if process_out.returncode == 0:
        print(f'✅  {step_name} complete!')
    else:
        print(f'❌ {step_name} failed!')
        error_message = (
            f'❌ {step_name} failed!\n'
            f'Return code: {process_out.returncode}\n'
            f'Error output: {process_out.stderr}'
        )
        # print(error_message, file=sys.stderr)
        sys.exit(error_message)
