import _rt
argv = list(_rt.argv()); modules = _rt.modules(); path = [""]; platform = "wasm"; maxsize = 9223372036854775807; byteorder = "little"; maxunicode = 1114111
class _Ver(tuple):
    major = property(lambda s: s[0]); minor = property(lambda s: s[1]); micro = property(lambda s: s[2]); releaselevel = property(lambda s: s[3]); serial = property(lambda s: s[4])
    def __repr__(self): return "sys.version_info(major=%d, minor=%d, micro=%d, releaselevel=%r, serial=%d)" % tuple(self)
version_info = _Ver((3, 15, 3, "final", 0)); version = "3.15.3 (main) [Impy on Loup]"; hexversion = 0x030F03F0
class _Impl: name = "impy"; version = version_info; cache_tag = None
implementation = _Impl()
class _Std:
    encoding = "utf-8"
    def __init__(self, n, f): self.name = n; self._f = f
    def write(self, s): self._f(s); return len(s)
    def flush(self): _rt.flush()
    def isatty(self): return False
    def writable(self): return True
    def fileno(self): return 1 if self.name == "<stdout>" else 2
class _Err(_Std):
    """The host writes whole lines only, so the start of a line waits for its end, or for the end of the program."""
    _b = ""; _hooked = False
    def write(self, s):
        self._b += s; i = self._b.rfind("\n")
        if i >= 0: _rt.eprint(self._b[:i + 1]); self._b = self._b[i + 1:]
        if self._b and not self._hooked: self._hooked = True; self._next = _rt.at_exit(self._finish)
        return len(s)
    def flush(self): pass
    def _finish(self):
        if self._next: self._next()
        if self._b: _rt.eprint(self._b); self._b = ""
class _In:
    name = "<stdin>"
    def readline(self):
        return _rt.readline()
    def __iter__(self): return self
    def __next__(self):
        l = self.readline()
        if not l: raise StopIteration
        return l
    def readlines(self): return list(self)
    def read(self): return "".join(self)
    def isatty(self): return False
stdout = __stdout__ = _Std("<stdout>", _rt.out); stderr = __stderr__ = _Err("<stderr>", None); stdin = __stdin__ = _In()
def exit(code=None): raise SystemExit(code)
def getrecursionlimit(): return _rt.getrecursionlimit()
def setrecursionlimit(n):
    if n < 1: raise ValueError("recursion limit must be greater or equal than 1")
    _rt.setrecursionlimit(n)
def exception(): return _rt.exc_info()
def exc_info(): e = _rt.exc_info(); return (type(e), e, e.__traceback__) if e is not None else (None, None, None)
def intern(s): return _rt.intern(s)
def getsizeof(o, default=NotImplemented):
    t = type(o)
    try:
        n = t.__sizeof__(o)
        if not isinstance(n, int): raise TypeError("an integer is required")
        if n < 0: raise ValueError("__sizeof__() should return >= 0")
    except TypeError:
        if default is NotImplemented: raise
        return default
    if t in _PLAIN or t.__name__ == "memoryview" and t.__module__ == "builtins": return n
    return n + 16 + 16 * (t.__module__ != "builtins" and hasattr(o, "__dict__"))
_PLAIN = (int, float, complex, str, bytes, bytearray, bool, type(None), type(...), type(NotImplemented), range)
def getrefcount(o): return 2
def is_finalizing(): return False
def set_lazy_imports(mode): pass
class _Info(tuple):
    _names = ()
    def __getattr__(self, n):
        try: return self[self._names.index(n)]
        except ValueError: raise AttributeError(f"'{self._title}' object has no attribute {n!r}") from None
    def __repr__(self): return f"{self._title}({', '.join(f'{n}={v!r}' for n, v in zip(self._names, self))})"
def _info(title, **k): return type(title.rpartition(".")[2], (_Info,), {"_names": tuple(k), "_title": title, "__match_args__": tuple(k), "n_fields": len(k), "n_sequence_fields": len(k), "n_unnamed_fields": 0})(k.values())
float_info = _info("sys.float_info", max=1.7976931348623157e+308, max_exp=1024, max_10_exp=308, min=2.2250738585072014e-308, min_exp=-1021, min_10_exp=-307, dig=15, mant_dig=53, epsilon=2.220446049250313e-16, radix=2, rounds=1)
int_info = _info("sys.int_info", bits_per_digit=30, sizeof_digit=4, default_max_str_digits=4300, str_digits_check_threshold=640)
hash_info = _info("sys.hash_info", width=64, modulus=2305843009213693951, inf=314159, nan=0, imag=1000003, algorithm="siphash13", hash_bits=64, seed_bits=128, cutoff=0)
thread_info = _info("sys.thread_info", name=None, lock=None, version=None)
flags = _info("sys.flags", debug=0, inspect=0, interactive=0, optimize=0, dont_write_bytecode=1, no_user_site=0, no_site=0, ignore_environment=0, verbose=0, bytes_warning=0, quiet=0, hash_randomization=0, isolated=0, dev_mode=False, utf8_mode=1, warn_default_encoding=0, safe_path=False, int_max_str_digits=4300, gil=1, thread_inherit_context=0, context_aware_warnings=0)
float_repr_style = "short"; api_version = 1013; abiflags = ""; copyright = "Copyright (c) 2001 Python Software Foundation.\nAll Rights Reserved."; dont_write_bytecode = True; platlibdir = "lib"; pycache_prefix = None
prefix = exec_prefix = base_prefix = base_exec_prefix = ""; executable = ""; orig_argv = list(argv); warnoptions = []; _xoptions = {}; meta_path = []; path_hooks = []; path_importer_cache = {}; builtin_module_names = ("_rt", "builtins"); ps1 = ">>> "; ps2 = "... "
def getdefaultencoding(): return "utf-8"
getfilesystemencoding = getdefaultencoding
def getfilesystemencodeerrors(): return "surrogateescape"
def getswitchinterval(): return 0.005
def setswitchinterval(n): pass
def gettrace(): return None
getprofile = gettrace
def settrace(f): pass
setprofile = settrace
def audit(event, *args): pass
def addaudithook(hook): pass
_digits = 4300
def get_int_max_str_digits(): return _digits
def set_int_max_str_digits(maxdigits):
    global _digits
    if maxdigits and maxdigits < 640: raise ValueError("maxdigits must be >= 640 or 0 for unlimited")
    _digits = maxdigits; _rt.max_digits(maxdigits)
def displayhook(value):
    if value is not None: import builtins; builtins._ = None; stdout.write(repr(value) + "\n"); builtins._ = value
def excepthook(t, value, tb): stderr.write(_rt.tb_lines(value) if value is not None else "NoneType: None\n")
def unraisablehook(u): stderr.write(f"{getattr(u, 'err_msg', None) or 'Exception ignored in'}: {getattr(u, 'object', None)!r}\n{_rt.tb_lines(getattr(u, 'exc_value', None) or u)}")
__displayhook__ = displayhook; __excepthook__ = excepthook; __unraisablehook__ = unraisablehook
def _clear_type_cache(): pass
_clear_internal_caches = _clear_type_cache
def _is_gil_enabled(): return True
def _is_interned(s): return _rt.intern(s) is s
def _getframe(depth=0, /):
    f = _rt.frames(1 + depth if depth > 0 else 1)
    if f is None: raise ValueError("call stack is not deep enough")
    return f
def _getframemodulename(depth=0):
    f = _rt.frames(1 + depth if depth > 0 else 1)
    return None if f is None else f.f_globals.get("__name__")
def is_stack_trampoline_active(): return False
def get_lazy_imports(): return "normal"
_git = ("Impy", "", "")
def breakpointhook(*args, **kwargs):
    """PYTHONBREAKPOINT names the function; the one it stands for without that, pdb.set_trace, is not here."""
    import os, builtins
    n = os.environ.get("PYTHONBREAKPOINT")
    if n == "0": return None
    if not n: raise NotImplementedError("breakpoint() is not supported by Impy without PYTHONBREAKPOINT")
    m, _, f = n.rpartition(".")
    try: f = getattr(modules[m or "builtins"] if m in modules or not m else __import__(m, fromlist=["x"]), f)
    except (ImportError, AttributeError, KeyError, ValueError): import warnings; warnings.warn(f'Ignoring unimportable $PYTHONBREAKPOINT: "{n}"', RuntimeWarning); return None
    return f(*args, **kwargs)
__breakpointhook__ = breakpointhook
