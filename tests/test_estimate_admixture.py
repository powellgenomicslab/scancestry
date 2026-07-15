"""Integration test for estimate_admixture with real fastNGSadmix bad input."""
import importlib.util
import os
from pathlib import Path

import pytest


SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def _load_stage5():
    spec = importlib.util.spec_from_file_location(
        "stage5_estimate_admixture", SCRIPTS / "05_estimate_admixture.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_estimate_admixture_bad_input_exits_and_surfaces_diagnostic(tmp_path, caplog_scancestry):
    fastngsadmix = "/fastNGSadmix/fastNGSadmix"
    assert os.access(fastngsadmix, os.X_OK), f"{fastngsadmix} not found"

    stage5 = _load_stage5()

    with pytest.raises(SystemExit) as excinfo:
        stage5.estimate_admixture(
            outdir=str(tmp_path),
            ref_freq="/nonexistent.frq",
            n_ind="/nonexistent.nInd",
        )

    assert excinfo.value.code == 1
    text = caplog_scancestry.text
    assert "produced no output" in text
    assert "continental_admixture_no_mideast.qopt" in text
    assert "Tool output:" in text
