import os
import argparse

# Argument validations ----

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

