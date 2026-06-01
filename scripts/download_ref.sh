#!/bin/bash

# Downloads the scAncestry reference dataset and runs the post-download
# configuration (checksum validation, .geno decompression, CSV path rewrites,
# .tbi mtime fix).
#
# Default source is HuggingFace; pass --source rclone to fall back to the
# legacy Google Drive download.
#
# Usage:
#   download_ref.sh [--source hf|rclone] [--repo <hf_repo_id>] \
#                   [--parallel N] [--gdrive <remote>] <ref_data_dir>
#
# Defaults:
#   --source   hf
#   --repo     powellgenomicslab/scancestry-reference-data
#   --parallel 4
#   --gdrive   gdrive  (only used for --source rclone)

# Single-line logger matching the python logger format:
#   "YYYY-MM-DD HH:MM:SS scancestry [LEVEL] : message"
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') scancestry [$1] : ${*:2}"; }

show_usage() {
    cat <<EOF
Usage: $(basename "$0") [--source hf|rclone] [--repo <hf_repo_id>] [--parallel N] [--gdrive <remote>] <ref_data_dir>

Downloads the scAncestry reference dataset (~185 GiB).

Options:
  --source SRC      Download source: 'hf' (default) or 'rclone' (fallback)
  --repo REPO_ID    HuggingFace dataset repo id (default: powellgenomicslab/scancestry-reference-data)
  --parallel N      Number of parallel transfers (default: 4)
  --gdrive REMOTE   rclone remote name (default: gdrive, only used with --source rclone)
  -h, --help        Show this help and exit

Example:
  $(basename "$0") /path/to/ref_data                              # HuggingFace (default)
  $(basename "$0") --source rclone --gdrive my-drive /path/to/ref_data
EOF
}

main() {
    # NOTE: do NOT add `set -e` here. set -e set inside a function persists
    # in the calling shell — when sourced (`. download_ref.sh`), a non-zero
    # return from main triggers `set -e` in the user's interactive shell and
    # kills their terminal. Every command below has an explicit
    # `|| { log ERROR ...; return 1; }` guard instead.

    local SOURCE="hf"
    local HF_REPO="powellgenomicslab/scancestry-reference-data"
    local parallel=4
    local gdrive="gdrive"
    local ref_data_dir=""

    # Arg parsing
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --source)   SOURCE="$2";        shift 2 ;;
            --repo)     HF_REPO="$2";       shift 2 ;;
            --parallel) parallel="$2";      shift 2 ;;
            --gdrive)   gdrive="$2";        shift 2 ;;
            -h|--help)  show_usage; return 0 ;;
            --) shift; break ;;
            -*)
                log ERROR "Unknown option: $1"
                show_usage
                return 1
                ;;
            *)
                if [[ -z "$ref_data_dir" ]]; then
                    ref_data_dir="$1"
                else
                    log ERROR "Unexpected positional argument: $1"
                    show_usage
                    return 1
                fi
                shift
                ;;
        esac
    done

    [[ -n "$ref_data_dir" ]] || { log ERROR "<ref_data_dir> is required"; show_usage; return 1; }

    case "$SOURCE" in
        hf|rclone) ;;
        *) log ERROR "--source must be 'hf' or 'rclone' (got: $SOURCE)"; return 1 ;;
    esac

    log INFO "source           : $SOURCE"
    log INFO "ref_data_dir     : $ref_data_dir"
    log INFO "parallel         : $parallel"
    if [[ "$SOURCE" == "hf" ]]; then
        log INFO "hf_repo          : $HF_REPO"
    else
        log INFO "rclone remote    : $gdrive"
    fi

    # Output directory setup
    if [[ -f "$ref_data_dir" ]]; then
        log ERROR "Specified path is a file, should be an existing or new directory: $ref_data_dir"
        return 1
    elif [[ -d "$ref_data_dir" ]]; then
        log INFO "Using existing directory: $ref_data_dir"
    else
        log INFO "Creating directory: $ref_data_dir"
        mkdir -p "$ref_data_dir" \
            || { log ERROR "Failed to create directory: $ref_data_dir"; return 1; }
    fi

    # Download
    if [[ "$SOURCE" == "hf" ]]; then
        command -v hf &>/dev/null \
            || { log ERROR "hf CLI not found in PATH. Install with: pip install huggingface_hub. Or rerun with --source rclone."; return 1; }

        log INFO "Downloading from HuggingFace dataset: $HF_REPO"
        hf download "$HF_REPO" \
            --repo-type dataset \
            --local-dir "$ref_data_dir" \
            --max-workers "$parallel" \
            || { log ERROR "HuggingFace download failed. Rerun with --source rclone to use the rclone fallback."; return 1; }
    else
        command -v rclone &>/dev/null \
            || { log ERROR "rclone not found in PATH. Install per https://rclone.org/install/ (or 'conda install rclone')."; return 1; }

        log INFO "Downloading using rclone copy..."
        rclone copy --progress --transfers "$parallel" --checksum \
            --drive-root-folder-id 1DRB8jWNDEeIVJCs4OpDplmFhm5WVEVG_ \
            "${gdrive}:" "$ref_data_dir" \
            || { log ERROR "rclone download failed."; return 1; }
    fi

    # Post-download configuration — delegate to configure_ref.sh, the same
    # script users would re-run by hand after moving the ref data dir.
    local script_dir
    script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    bash "${script_dir}/configure_ref.sh" "$ref_data_dir" \
        || { log ERROR "Reference post-processing failed."; return 1; }
}

main "$@"
