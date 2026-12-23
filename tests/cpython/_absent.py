"""For the modules that a test file imports and Impy does not have: whatever a test asks them for skips it."""
import unittest
def module(name, **have):
    def __getattr__(n):
        if n[:2] == "__": raise AttributeError(n)
        def f(*a, **k): raise unittest.SkipTest(f"no module {name}")
        f.__name__ = n; return f
    return __getattr__
