"""pytest config: put scripts/ on sys.path; enable caplog capture on the
scancestry logger (which has propagate=False by default).
"""
import logging
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))


@pytest.fixture
def caplog_scancestry(caplog):
    from logger import logger

    prev_propagate = logger.propagate
    prev_level = logger.level
    logger.propagate = True
    logger.setLevel(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="scancestry")
    try:
        yield caplog
    finally:
        logger.propagate = prev_propagate
        logger.setLevel(prev_level)
