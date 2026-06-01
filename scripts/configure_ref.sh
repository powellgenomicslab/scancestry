#!/bin/bash

# Post-download configuration for the scAncestry reference data directory.
# Run automatically at the end of download_ref.sh, or by hand if the ref data
# dir has been moved/copied and the bundled CSVs need re-pointing.
#
# Steps:
#   1. md5 checksum validation against <ref_data_dir>/checksums.md5
#   2. Decompress the .geno.gz file (skipped if already decompressed)
#   3. Rewrite the placeholder path "/path/to/ref_data/" in the bundled CSVs
#      to point at the actual ref_data_dir absolute path
#   4. `touch` the GLIMPSE .vcf.gz.tbi index files so they're newer than their
#      VCFs (some filesystems alter mtime on transfer, breaking GLIMPSE)

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') scancestry [$1] : ${*:2}"; }

main() {
    # NOTE: do NOT add `set -e` here — see comment in scancestry.sh main().

    local ref_data_dir="$1"

    [[ -n "$ref_data_dir" ]] \
        || { log ERROR "Usage: $0 <reference_data_directory>"; return 1; }
    [[ -d "$ref_data_dir" ]] \
        || { log ERROR "Not a directory: $ref_data_dir"; return 1; }

    log INFO "ref_data_dir     : $ref_data_dir"

    # 1. Validate checksums
    [[ -f "$ref_data_dir/checksums.md5" ]] \
        || { log ERROR "checksums.md5 not found in $ref_data_dir"; return 1; }

    log INFO "Validating checksums for downloaded files..."
    (
        cd "$ref_data_dir"
        md5sum -c checksums.md5 > "$ref_data_dir/md5_check_results.txt"
    ) || { log ERROR "md5sum -c failed"; return 1; }

    if (( $(grep -c "FAILED" "$ref_data_dir/md5_check_results.txt") > 0 )); then
        log ERROR "The following files failed md5 checksums:"
        grep "FAILED" "$ref_data_dir/md5_check_results.txt" >&2
        return 1
    fi

    # 2. Decompress the .geno.gz (idempotent: skip if .geno already there)
    local geno_gz="$ref_data_dir/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno.gz"
    local geno="$ref_data_dir/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.geno"
    if [[ -f "$geno" ]]; then
        log INFO "Geno file already decompressed: $geno"
    elif [[ -f "$geno_gz" ]]; then
        log INFO "Decompressing $geno_gz ..."
        gunzip "$geno_gz" \
            || { log ERROR "gunzip failed for $geno_gz"; return 1; }
    else
        log ERROR "Neither $geno nor $geno_gz present in $ref_data_dir"
        return 1
    fi

    # 3. Rewrite placeholder paths in CSVs to the actual ref_data_dir
    local csv
    for csv in \
            "$ref_data_dir/chr_vcf_locations_cellsnplite_chr.csv" \
            "$ref_data_dir/chr_vcf_locations_cellsnplite_non_chr.csv" \
            "$ref_data_dir/chr_vcf_locations_glimpse.csv" \
            "$ref_data_dir/glimpse_chunks.csv"; do
        [[ -f "$csv" ]] \
            || { log ERROR "Expected CSV not found: $csv"; return 1; }
        sed -i "s|/path/to/ref_data/|${ref_data_dir}/|g" "$csv" \
            || { log ERROR "sed path-rewrite failed for $csv"; return 1; }
    done

    # 4. Touch GLIMPSE VCF index files so they are newer than the VCFs
    log INFO "Touching GLIMPSE VCF index files..."
    local tbi
    for tbi in "$ref_data_dir"/ref_vcfs_glimpse/*.vcf.gz.tbi; do
        [[ -f "$tbi" ]] && touch "$tbi"
    done

    log INFO "✅ Reference post-processing complete."
}

main "$@"