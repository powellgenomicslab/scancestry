import argparse
import os
from utility_functions import (
    validate_file,
    validate_directory,
    make_outdir,
    run_subprocess,
)
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from timeit import default_timer as timer
import datetime
import subprocess
import sys
import csv
from functools import wraps

sys.path.append("/directflow/SCCGGroupShare/projects/blabow/scancestry/scripts")
from utility_functions import (
    validate_file,
    validate_directory,
    make_outdir,
    run_subprocess,
)

cmd = "/fastNGSadmix/fastNGSadmix -likes /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/admix/merged/cellSNP.cells.phased.filtered.info.pruned.beagle.gl.gzxxx -fname /directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids_updated_freqs_af01.frq -Nname /directflow/SCCGGroupShare/projects/data/reference_data/HGDP_1000G/gnomad_prepared/filtered/phased/unrelated/gnomad.genomes.v3.1.2.hgdp_tgp.phased_rare_snps.ancestry.miss0.05_updated_ids.nInd -out /directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir_singularity_Dataset2_20250206/admix/fastNGSadmix/continental_admixture_no_mideast -whichPops 'all'"
run_subprocess(cmd, step_name="fastNGSadmix")
