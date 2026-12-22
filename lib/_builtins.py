"""Builtins written in Python; compiled only when a script uses one."""
import _rt

class _File:
    def __init__(self, name, mode, enc):
        self.name = name; self.mode = mode; self.closed = False; self.encoding = enc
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
    def readline(self):
        self._check(self._r, "readable"); i = self._buf.find("\n", self._pos); e = len(self._buf) if i < 0 else i + 1; s = self._buf[self._pos:e]; self._pos = e; return self._out(s)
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
        if self._dirty: _rt.write_text(self.name, self._buf); self._dirty = False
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
    return _File(file, mode, encoding)

class sentinel:
    def __init__(self, name, /, *, repr=None):
        if type(name) is not str: raise TypeError(f"sentinel() argument 1 must be str, not {type(name).__name__}")
        self.__name__ = name; self._repr = repr
    def __repr__(self): return self._repr if self._repr is not None else self.__name__
    def __copy__(self): return self
    def __deepcopy__(self, memo): return self
    def __or__(self, o): return _rt.union(self, o)
    def __ror__(self, o): return _rt.union(o, self)

class memoryview:
    def __init__(self, obj):
        if isinstance(obj, memoryview): obj = obj.obj
        if not isinstance(obj, (bytes, bytearray)): raise TypeError(f"memoryview: a bytes-like object is required, not '{type(obj).__name__}'")
        self.obj = obj; self.readonly = isinstance(obj, bytes); self._r = range(len(obj))
    @property
    def nbytes(self): return len(self._r)
    def __len__(self): return len(self._r)
    def __iter__(self): return (self.obj[i] for i in self._r)
    def __getitem__(self, i):
        if isinstance(i, slice): m = memoryview(self.obj); m._r = self._r[i]; return m
        return self.obj[self._r[i]]
    def __setitem__(self, i, v):
        if self.readonly: raise TypeError("cannot modify read-only memory")
        if isinstance(i, slice):
            r = self._r[i]
            if len(r) != len(v): raise ValueError("memoryview assignment: lvalue and rvalue have different structures")
            for k, x in zip(r, v): self.obj[k] = x
        else: self.obj[self._r[i]] = v
    def tobytes(self): return bytes(list(self))
    def tolist(self): return list(self)
    def release(self): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def __eq__(self, o): return self.tobytes() == (o.tobytes() if isinstance(o, memoryview) else o) if isinstance(o, (bytes, bytearray, memoryview)) else NotImplemented
    def __hash__(self): return hash(self.tobytes())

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
class UnicodeTranslateError(UnicodeError): pass
class BytesWarning(Warning): pass
class EncodingWarning(Warning): pass
class ImportWarning(Warning): pass
class PendingDeprecationWarning(Warning): pass
class ResourceWarning(Warning): pass
class UnicodeWarning(Warning): pass
for _c in (sentinel, memoryview, BlockingIOError, ChildProcessError, BrokenPipeError, ConnectionAbortedError, ConnectionRefusedError, ConnectionResetError, InterruptedError, ProcessLookupError, PythonFinalizationError, TabError, UnicodeTranslateError, BytesWarning, EncodingWarning, ImportWarning, PendingDeprecationWarning, ResourceWarning, UnicodeWarning): _c.__module__ = "builtins"
