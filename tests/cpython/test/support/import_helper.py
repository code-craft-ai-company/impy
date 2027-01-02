"""The part of CPython's test.support.import_helper that makes sense where every module is there from the start. The runner puts the
modules that a test names in these calls into the program."""
import contextlib, sys, unittest

def import_module(name, deprecated=False, *, required_on=()):
    if name in sys.modules: return sys.modules[name]
    raise unittest.SkipTest(f"no module {name}")
def import_fresh_module(name, fresh=(), blocked=(), *, deprecated=False, usefrozen=False, eager_imports=True):
    """The one module there is. Where CPython has an implementation in C and one in Python, the tests of both run with ours."""
    return sys.modules.get("warnings" if name == "_py_warnings" else name)  # the two share one state here
def ensure_lazy_imports(imported_module, modules_to_block, *, additional_code=None): raise unittest.SkipTest("needs a new process")
def unload(name): sys.modules.pop(name, None)
forget = unload
def make_legacy_pyc(source, allow_compile=False): raise unittest.SkipTest("no .pyc files")
def modules_setup(): return dict(sys.modules),
def modules_cleanup(oldmodules): pass
@contextlib.contextmanager
def _skips(*a, **k): raise unittest.SkipTest("cannot import a module anew"); yield
CleanImport = DirsOnSysPath = isolated_modules = ready_to_import = frozen_modules = multi_interp_extensions_check = module_restored = _skips
def mock_register_at_fork(func): return func
