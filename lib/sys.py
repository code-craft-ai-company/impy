import _rt
argv = list(_rt.argv()); modules = _rt.modules(); path = [""]; platform = "wasm"; maxsize = 9223372036854775807; byteorder = "little"; maxunicode = 1114111
class _Ver(tuple):
    major = property(lambda s: s[0]); minor = property(lambda s: s[1]); micro = property(lambda s: s[2]); releaselevel = property(lambda s: s[3]); serial = property(lambda s: s[4])
    def __repr__(self): return "sys.version_info(major=%d, minor=%d, micro=%d, releaselevel=%r, serial=%d)" % tuple(self)
version_info = _Ver((3, 15, 0, "final", 0)); version = "3.15.0 (Impy on Loup)"; hexversion = 0x030F00F0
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
    _b = ""
    def write(self, s):
        self._b += s; i = self._b.rfind("\n")
        if i >= 0: _rt.eprint(self._b[:i + 1]); self._b = self._b[i + 1:]
        return len(s)
    def flush(self):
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
def getsizeof(o, d=0): return 16
def getrefcount(o): return 2
def is_finalizing(): return False
def set_lazy_imports(mode): pass
