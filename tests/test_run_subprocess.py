"""Tests for `run_subprocess`. Uses shell primitives (`true`, `false`,
`sh -c`) so these run without any bioinformatics tools.
"""
import pytest

from utility_functions import run_subprocess


def test_zero_exit_returns_without_error(caplog_scancestry):
    run_subprocess("true", "true-command")


def test_stdout_captured_at_debug(caplog_scancestry):
    run_subprocess("echo hello-from-echo", "echo-command")
    assert "hello-from-echo" in caplog_scancestry.text


def test_nonzero_exit_raises_systemexit(caplog_scancestry):
    with pytest.raises(SystemExit) as excinfo:
        run_subprocess("false", "false-command")
    assert excinfo.value.code == 1


def test_missing_command_exits_127(caplog_scancestry):
    with pytest.raises(SystemExit) as excinfo:
        run_subprocess("this-command-does-not-exist-xyz-12345", "missing-cmd")
    assert excinfo.value.code == 127


def test_failure_log_contains_step_name_and_return_code(caplog_scancestry):
    with pytest.raises(SystemExit):
        run_subprocess("sh -c 'exit 42'", "my-step-label")
    text = caplog_scancestry.text
    assert "my-step-label" in text
    assert "failed" in text.lower()
    assert "42" in text


def test_failure_log_embeds_tool_stderr(caplog_scancestry):
    with pytest.raises(SystemExit):
        run_subprocess("sh -c 'echo something-bad-happened-here >&2; exit 3'",
                       "step-with-stderr")
    assert "something-bad-happened-here" in caplog_scancestry.text
