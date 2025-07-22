import os
import argparse
import subprocess
import sys
import csv
from functools import wraps

# Argument validation ----


def validate_file(file_path, arg_name):
    """Check if the provided file path exists."""
    if not os.path.isfile(file_path):
        raise argparse.ArgumentTypeError(f"File {arg_name} does not exist: {file_path}")
    return file_path


def validate_directory(directory_path, arg_name):
    """Check if the provided directory exists."""
    if not os.path.isdir(directory_path):
        raise argparse.ArgumentTypeError(
            f"Directory {arg_name} does not exist: {directory_path}"
        )
    return directory_path


def validate_chr(chr_name):
    """check for valid chromosome name

    Args:
        chr (str): chromosome name to check validity
    """

    valid_chr_list = [f"chr{i}" for i in range(1, 23)]

    if chr_name not in valid_chr_list:
        sys.exit(
            f"Chromosome name '{chr_name}' not valid; use correct format eg. 'chr1'"
        )
    else:
        return chr_name


# basic utility functions used repeatedly throughout the pipeline


# TODO: maybe just remove this function as its just a one-liner....
def make_outdir(outdir, chrom):
    # make the output directory if they don't already exist
    os.makedirs(f"{outdir}/{chrom}", exist_ok=True)


def get_chr_vcfs(vcf_csv):
    """read in the file paths for each chromosome for easy access by the parallel functions

    Args:
        vcf_csv (str): path to reference vcf csv; should be a csv containing 2 columns; column one should contain chromosome number ('chr1' style notation), column two should contain the path to the corresponding reference VCF file for that chromosome.
    """

    # read in the csv containing

    vcf_path_dict = {}

    with open(vcf_csv, mode="r", newline="") as csvfile:
        csvreader = csv.reader(csvfile)

        for row in csvreader:
            if len(row) == 2:
                chr_number = validate_chr(
                    row[0].strip()
                )  # strip whitespace and validate
                vcf_paths = validate_file(
                    row[1].strip(), arg_name="Reference vcf file path"
                )  # strip whitespace and validate
                # make dict with chr number as keys and file paths as values
                vcf_path_dict[chr_number] = vcf_paths
            else:
                sys.exit(
                    "VCF csv should contain only 2 columns (chr number (eg 'chr1') and path to the reference csv)"
                )

    return vcf_path_dict


# decorator functions


# based on snippet from here: https://stackoverflow.com/questions/65544232/why-is-concurrent-futures-processpoolexecutor-skipping-iterations
# need this to allow errors to be reported when running functions in parallel
def log_function(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            print(args, kwargs, repr(e), flush=True)
            sys.exit(e)

            # TODO: for some reason errors not being handled properly. Error in the phasing child processes are not creating error in the parent process; subsequent pipeline steps are still run

        # except Exception as exc:
        #     print(
        #         f"Error in function {func.__name__} with args {args}, kwargs {kwargs}",
        #         flush=True,
        #     )
        #     raise exc  # Re-raise the exception to propagate it

    return wrapper


@log_function
def run_subprocess(cmd, step_name):
    """Subprocess runner with basic error handling/logging. Used to run the command-line tools in the scAncestry pipeline.

    Args:
        cmd (str): bash command to run
        step_name (str): Name of the step to use in logging eg "vcf conversion to plink"
    """

    # TODO:
    #  [] add parameter to modify verbosity setting, eg only print system commands if verbosity='debug'

    print("Running system command:")
    print(cmd)

    process_out = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print(process_out.stdout, flush=True)

    if process_out.returncode == 0:
        if process_out.stderr:
            print(
                process_out.stderr,
                file=sys.stderr,
                flush=True,  # some of the cmd line tools error without correct exit code, so always print any stderr just in case, could maybe try to parse this and return the correct error code if stderr contains eg "error"
            )
        print(f"✅ {step_name} complete!", flush=True)

    else:
        print(f"❌ {step_name} failed!", flush=True)
        error_message = (
            f"❌ {step_name} failed!\n"
            f"Return code: {process_out.returncode}\n"
            f"Error output: {process_out.stderr}\n\n"
        )
        # print(error_message, flush=True)
        print(
            error_message, file=sys.stderr, flush=True
        )  # for some reason the below sys.exit() does not always end parent process // print errors : printing to stderr until i fix
        sys.exit(process_out.returncode)
        # sys.exit(error_message)
