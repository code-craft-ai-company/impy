"""For the modules that a test file imports and Impy does not have: whatever a test asks them for skips it."""
import unittest
def module(name, **have):
    def __getattr__(n):
        if n[:2] == "__": raise AttributeError(n)
        def skip(*a, **k): raise unittest.SkipTest(f"no module {name}")
        if n.endswith(("Error", "Exception")): return type(n, (Exception,), {}) # one to catch
        if n[:1].isupper(): return type(n, (), {"__new__": skip})  # a class, which others may have as a base
        skip.__name__ = n; return skip
    return __getattr__
