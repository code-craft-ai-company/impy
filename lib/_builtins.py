"""Builtins written in Python; compiled only when a script uses one."""
import _rt
lazy from _memoryview import memoryview

class _File:
    def __init__(self, name, mode, enc):
        self.name = self._path = name; self.mode = mode; self.closed = False; self.encoding = enc
        self._bin = "b" in mode; m = mode.replace("b", "").replace("t", "") or "?"; self._w = m[0] in "wax" or "+" in m; self._r = m[0] == "r" or "+" in m; self._pos = 0; self._dirty = False
        if m not in ("r", "w", "a", "x", "r+", "w+", "a+", "x+"): raise ValueError(f"invalid mode: {mode!r}")
        if m[0] == "x" and _rt.exists(name): raise FileExistsError(17, "File exists", name)
        if m[0] in "wx": self._buf = ""; self._dirty = True; self.flush()
        elif m[0] == "a" and not _rt.exists(name): self._buf = ""
        else: self._buf = _rt.read_text(name)
        if m[0] == "a": self._pos = len(self._buf)
    def _check(self, ok, what):
        if self.closed: raise ValueError("I/O operation on closed file.")
        if not ok: raise OSError(f"not {what}")
    def _out(self, s): return s.encode() if self._bin else s
    def read(self, n=-1):
        self._check(self._r, "readable"); s = self._buf[self._pos:] if n is None or n < 0 else self._buf[self._pos:self._pos + n]; self._pos += len(s); return self._out(s)
    def readline(self, n=-1):
        self._check(self._r, "readable"); i = self._buf.find("\n", self._pos); e = len(self._buf) if i < 0 else i + 1; e = e if n is None or n < 0 else min(e, self._pos + n); s = self._buf[self._pos:e]; self._pos = e; return self._out(s)
    def readlines(self): return list(self)
    def __iter__(self): return self
    def __next__(self):
        s = self.readline()
        if not s: raise StopIteration
        return s
    def write(self, s):
        self._check(self._w, "writable")
        if self._bin: s = bytes(s).decode()
        elif not isinstance(s, str): raise TypeError(f"write() argument must be str, not {type(s).__name__}")
        self._buf = self._buf[:self._pos] + s + self._buf[self._pos + len(s):]; self._pos += len(s); self._dirty = True; return len(s)
    def writelines(self, l):
        for s in l: self.write(s)
    def seek(self, n, whence=0): self._pos = n if whence == 0 else (self._pos if whence == 1 else len(self._buf)) + n; return self._pos
    def tell(self): return self._pos
    def truncate(self, n=None): n = self._pos if n is None else n; self._buf = self._buf[:n]; self._dirty = True; return n
    def flush(self):
        if self._dirty: _rt.write_text(self._path, self._buf); self._dirty = False
    def close(self):
        if not self.closed: self.flush(); self.closed = True
    def readable(self): return self._r
    def writable(self): return self._w
    def seekable(self): return True
    def __enter__(self): self._check(True, ""); return self
    def __exit__(self, *a): self.close()
    def __repr__(self): return f"<_io.TextIOWrapper name={self.name!r} mode={self.mode!r} encoding='UTF-8'>"

def open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
    if hasattr(file, "__fspath__"): file = file.__fspath__()
    if isinstance(file, bytes): f = _File(file.decode("utf-8", "surrogateescape"), mode, encoding); f.name = file; f._path = file.decode("utf-8", "surrogateescape"); return f
    return _File(file, mode, encoding)

class sentinel:
    def __init__(self, *a, repr=None):
        if len(a) != 1: raise TypeError(f"sentinel() takes exactly 1 positional argument ({len(a)} given)")
        if not isinstance(a[0], str): raise TypeError(f"sentinel() argument 1 must be str, not {type(a[0]).__name__}")
        if repr is not None and not isinstance(repr, str): raise TypeError(f"sentinel() argument 'repr' must be str or None, not {type(repr).__name__}")
        o = object.__setattr__; o(self, "__name__", a[0]); o(self, "_repr", a[0] if repr is None else repr); o(self, "__module__", _rt.caller())
    def __init_subclass__(cls): raise TypeError("type 'sentinel' is not an acceptable base type")
    def __setattr__(self, name, value):
        if name == "__name__": raise AttributeError("readonly attribute")
        if name != "__module__": raise AttributeError(f"'sentinel' object has no attribute {name!r} and no __dict__ for setting new attributes")
        object.__setattr__(self, name, value)
    def __delattr__(self, name):
        if name == "__name__": raise AttributeError("readonly attribute")
        object.__delattr__(self, name)
    def __repr__(self): return self._repr
    def __reduce__(self): return self.__name__
    def __copy__(self): return self
    def __deepcopy__(self, memo): return self
    def __or__(self, o): return _rt.union(self, o) if _in_union(o) else NotImplemented
    def __ror__(self, o): return _rt.union(o, self) if _in_union(o) else NotImplemented
def _in_union(o): return o is None or isinstance(o, (type, type(int | str), type(list[int]), sentinel)) or type(o).__module__ == "typing"
_rt.set_typelike(sentinel)

def breakpoint(*a, **k): raise NotImplementedError("breakpoint() is not supported by Impy")
def help(*a): print(a[0].__doc__ if a and getattr(a[0], "__doc__", None) else "No documentation.")
class BlockingIOError(OSError): pass
class ChildProcessError(OSError): pass
class BrokenPipeError(ConnectionError): pass
class ConnectionAbortedError(ConnectionError): pass
class ConnectionRefusedError(ConnectionError): pass
class ConnectionResetError(ConnectionError): pass
class InterruptedError(OSError): pass
class ProcessLookupError(OSError): pass
class PythonFinalizationError(RuntimeError): pass
class TabError(IndentationError): pass
class UnicodeTranslateError(UnicodeError):
    def __init__(self, object, start, end, reason, /):
        super().__init__(object, start, end, reason)
        if not isinstance(object, str): raise TypeError(f"argument 1 must be str, not {type(object).__name__}")
        self.encoding = None; self.object = object; self.start = start.__index__(); self.end = end.__index__(); self.reason = reason
    def __str__(self):
        if not hasattr(self, "object"): return ""
        s = self.object; n = len(s); i = min(max(self.start, 0), max(n - 1, 0)); j = min(max(self.end, 1), n)
        if i < n and j == i + 1: c = ord(s[i]); return "can't translate character '" + (f"\\x{c:02x}" if c < 256 else f"\\u{c:04x}" if c < 65536 else f"\\U{c:08x}") + f"' in position {i}: {self.reason}"
        return f"can't translate characters in position {i}-{j - 1}: {self.reason}"
class BytesWarning(Warning): pass
class EncodingWarning(Warning): pass
class ImportWarning(Warning): pass
class PendingDeprecationWarning(Warning): pass
class ResourceWarning(Warning): pass
class UnicodeWarning(Warning): pass
for _c in (sentinel, BlockingIOError, ChildProcessError, BrokenPipeError, ConnectionAbortedError, ConnectionRefusedError, ConnectionResetError, InterruptedError, ProcessLookupError, PythonFinalizationError, TabError, UnicodeTranslateError, BytesWarning, EncodingWarning, ImportWarning, PendingDeprecationWarning, ResourceWarning, UnicodeWarning): _c.__module__ = "builtins"
