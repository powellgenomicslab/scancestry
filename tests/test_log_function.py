"""Tests for `@log_function`. Contract: any Exception → log + sys.exit(1).
Documents the in-process behaviour; H2 in handover.md tracks the fact that
this mechanism breaks across ProcessPoolExecutor boundaries.
"""
import sys

import pytest

from utility_functions import log_function


def test_success_return_value_is_passed_through(caplog_scancestry):
    @log_function
    def add(a, b):
        return a + b

    assert add(2, 3) == 5


def test_exception_triggers_systemexit_1(caplog_scancestry):
    @log_function
    def kaboom():
        raise ValueError("something broke")

    with pytest.raises(SystemExit) as excinfo:
        kaboom()
    assert excinfo.value.code == 1


def test_exception_log_contains_function_name_and_args(caplog_scancestry):
    @log_function
    def kaboom(x, keyword=None):
        raise RuntimeError("wrong-value")

    with pytest.raises(SystemExit):
        kaboom(42, keyword="marker-kw")

    text = caplog_scancestry.text
    assert "kaboom" in text
    assert "42" in text
    assert "marker-kw" in text
    assert "RuntimeError" in text or "wrong-value" in text


def test_nested_sys_exit_propagates_original_code(caplog_scancestry):
    # SystemExit inherits from BaseException, so `except Exception` in the
    # decorator must NOT swallow an explicit sys.exit — the code must pass through.
    @log_function
    def explicit_exit():
        sys.exit(5)

    with pytest.raises(SystemExit) as excinfo:
        explicit_exit()
    assert excinfo.value.code == 5
