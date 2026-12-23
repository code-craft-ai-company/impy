"""Doctests need `exec`, so there are none to run."""
import unittest
def DocTestSuite(*a, **k): return unittest.TestSuite()
DocFileSuite = DocTestSuite
def testmod(*a, **k): return (0, 0)
def run_docstring_examples(*a, **k): pass
ELLIPSIS = NORMALIZE_WHITESPACE = IGNORE_EXCEPTION_DETAIL = 0
