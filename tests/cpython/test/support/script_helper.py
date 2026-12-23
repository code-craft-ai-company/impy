"""Impy cannot start another interpreter, so tests that do are skipped."""
import unittest
def _no(*a, **k): raise unittest.SkipTest("needs a new process")
assert_python_ok = assert_python_failure = spawn_python = kill_python = make_script = make_pkg = make_zip_pkg = make_zip_script = run_python_until_end = run_test_script = interpreter_requires_environment = _no
