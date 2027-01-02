"""Streams. Those over bytes and text in memory are written for speed here; the classes that go on top of others are CPython's."""
import abc
from _collections_abc import _check_methods
from _builtins import open, UnsupportedOperation, FileIO, _Text, _Binary
from _pyio import DEFAULT_BUFFER_SIZE, SEEK_SET, SEEK_CUR, SEEK_END, text_encoding, IOBase, RawIOBase, BufferedIOBase, TextIOBase
lazy from _pyio import BufferedReader, BufferedWriter, BufferedRWPair, BufferedRandom, IncrementalNewlineDecoder, TextIOWrapper
from _buffer import as_bytes
import _rt; _rt.modules()["_io"] = _rt.modules()["io"]
BlockingIOError = BlockingIOError
TextIOBase.register(_Text); BufferedIOBase.register(_Binary)
def open_code(path): return open(path, "rb")
class BytesIO(BufferedIOBase):
    __module__ = "_io"
    def __init__(self, initial_bytes=b""):
        if hasattr(self, "_b"): _rt.held(self._b)
        self._b = bytearray(as_bytes(initial_bytes)) if initial_bytes is not None else bytearray(); self._p = 0
    def _open(self):
        if self.closed: raise ValueError("I/O operation on closed file.")
    def __getstate__(self): self._open(); d = dict(self.__dict__); d.pop("_b"); d.pop("_p"); return bytes(self._b), self._p, d or None
    def __setstate__(self, s):
        if not isinstance(s, tuple): raise TypeError(f"{type(self).__name__}.__setstate__ argument should be 3-tuple, got {type(s).__name__}")
        if len(s) < 3: raise TypeError("BytesIO.__setstate__ argument should be 3-tuple, got tuple")
        if not isinstance(s[1], int): raise TypeError(f"second item of state must be an integer, not {type(s[1]).__name__}")
        if s[1] < 0: raise ValueError("position value cannot be negative")
        if s[2] is not None and not isinstance(s[2], dict): raise TypeError(f"third item of state should be a dict, got a {type(s[2]).__name__}")
        self._open(); self._b = bytearray(s[0]); self._p = s[1]; self.__dict__.update(s[2] or {})
    def getvalue(self): self._open(); return bytes(self._b)
    def getbuffer(self): self._open(); return memoryview(self._b)
    def read(self, size=-1, /):
        self._open(); n = -1 if size is None else _index(size); p = self._p; b = bytes(self._b[p:] if n < 0 else self._b[p:p + n]); self._p += len(b); return b
    read1 = read
    def readline(self, size=-1, /):
        self._open(); n = -1 if size is None else _index(size); p = self._p; i = self._b.find(b"\n", p); e = len(self._b) if i < 0 else i + 1
        if n >= 0 and e > p + n: e = p + n
        b = bytes(self._b[p:e]); self._p += len(b); return b
    def __next__(self):
        b = self.readline()
        if not b: raise StopIteration
        return b
    def readinto(self, b, /):
        with memoryview(b) as m, m.cast("B") as v: d = self.read(len(v)); v[:len(d)] = d; return len(d)
    def close(self):
        if not self.closed: _rt.held(self._b)
        super().close()
    def write(self, b, /):
        self._open()
        if isinstance(b, str): raise TypeError("a bytes-like object is required, not 'str'")
        if type(b) is not bytes: b = as_bytes(b); self._open()
        n = len(b); p = self._p
        if n == 0: return 0
        _rt.held(self._b)
        if p + n > 0x7fffffffffffffff: raise OverflowError("new buffer size too large")
        if p > len(self._b): self._b.extend(bytes(p - len(self._b)))
        if p == len(self._b): self._b += b
        else: self._b[p:p + n] = b
        self._p = p + n; return n
    def seek(self, pos, whence=0, /):
        self._open(); pos = _index(pos)
        if whence == 0:
            if pos < 0: raise ValueError(f"negative seek value {pos}")
            self._p = pos
        elif whence == 1: self._p = max(0, self._p + pos)
        elif whence == 2: self._p = max(0, len(self._b) + pos)
        else: raise ValueError(f"invalid whence ({whence}, should be 0, 1 or 2)")
        return self._p
    def tell(self): self._open(); return self._p
    def truncate(self, size=None, /):
        self._open(); n = self._p if size is None else _index(size); self._open()
        if n < 0: raise ValueError(f"negative size value {n}")
        del self._b[n:]; return n
    def readable(self): self._open(); return True
    writable = seekable = readable
    def isatty(self): self._open(); return False
def _index(n):
    if not hasattr(n, "__index__"): raise TypeError(f"argument should be integer or None, not '{type(n).__name__}'")
    return n.__index__()
class StringIO(TextIOBase):
    """The text is `_b` and then the parts in `_l`, which wait until something other than writing at the end is done."""
    __module__ = "_io"
    def __init__(self, initial_value="", newline="\n"):
        if newline is not None and not isinstance(newline, str): raise TypeError(f"newline must be str or None, not {type(newline).__name__}")
        if newline not in (None, "", "\n", "\r", "\r\n"): raise ValueError(f"illegal newline value: {newline!r}")
        if initial_value is not None and not isinstance(initial_value, str): raise TypeError(f"initial_value must be str or None, not {type(initial_value).__name__}")
        self._nl = newline; self._b = ""; self._l = []; self._p = self._n = 0; self._seen = 0
        if initial_value: self.write(initial_value); self._p = 0
    def _all(self):
        if self.closed: raise ValueError("I/O operation on closed file")
        if self._l: self._b += "".join(self._l); self._l = []
        return self._b
    def __getstate__(self): d = {k: v for k, v in self.__dict__.items() if k not in ("_nl", "_b", "_l", "_p", "_n", "_seen")}; return self._all(), self._nl, self._p, d or None
    def __setstate__(self, s):
        if not isinstance(s, tuple) or len(s) < 4: raise TypeError(f"{type(self).__name__}.__setstate__ argument should be 4-tuple, got {type(s).__name__}")
        if self.closed: raise ValueError("I/O operation on closed file")
        if not isinstance(s[0], str): raise TypeError(f"first item of state must be a string, got {type(s[0]).__name__}")
        if not isinstance(s[2], int): raise TypeError(f"third item of state must be an integer, got {type(s[2]).__name__}")
        if s[2] < 0: raise ValueError("position value cannot be negative")
        if s[3] is not None and not isinstance(s[3], dict): raise TypeError(f"fourth item of state should be a dict, got a {type(s[3]).__name__}")
        self.__init__("", s[1]); self._b = s[0]; self._n = len(s[0]); self._p = s[2]; self.__dict__.update(s[3] or {})
    def getvalue(self): return self._all()
    def write(self, s, /):
        if self.closed: raise ValueError("I/O operation on closed file")
        if not isinstance(s, str): raise TypeError(f"string argument expected, got '{type(s).__name__}'")
        k = len(s); nl = self._nl
        if nl != "\n":
            if not nl:
                if "\r" in s:
                    c = s.count("\r\n"); self._seen |= (4 if c else 0) | (1 if s.count("\r") > c else 0) | (2 if s.count("\n") > c else 0)
                    if nl is None: s = s.replace("\r\n", "\n").replace("\r", "\n")
                elif "\n" in s: self._seen |= 2
            else: s = s.replace("\n", nl)
        n = len(s); p = self._p
        if p == self._n: self._l.append(s); self._p = self._n = p + n
        elif n: b = self._all(); self._b = b[:p].ljust(p, "\0") + s + b[p + n:]; self._n = len(self._b); self._p = p + n
        return k
    def read(self, size=-1, /): b = self._all(); n = -1 if size is None else _index(size); p = self._p; s = b[p:] if n < 0 else b[p:p + n]; self._p += len(s); return s
    def readline(self, size=-1, /):
        b = self._all(); n = -1 if size is None else _index(size); p = self._p; nl = self._nl
        if nl == "": i = min([i for i in (b.find("\n", p), b.find("\r", p)) if i >= 0], default=-1); e = len(b) if i < 0 else i + (2 if b[i:i + 2] == "\r\n" else 1)
        else: nl = nl or "\n"; i = b.find(nl, p); e = len(b) if i < 0 else i + len(nl)
        if n >= 0 and e > p + n: e = p + n
        s = b[p:e]; self._p += len(s); return s
    def __next__(self):
        s = self.readline()
        if not s: raise StopIteration
        return s
    def seek(self, pos, whence=0, /):
        self._all(); pos = _index(pos)
        if whence not in (0, 1, 2): raise ValueError(f"Invalid whence ({whence}, should be 0, 1 or 2)")
        if whence == 0 and pos < 0: raise ValueError(f"Negative seek position {pos}")
        if whence and pos: raise OSError("Can't do nonzero cur-relative seeks")
        if whence == 0: self._p = pos
        elif whence == 2: self._p = self._n
        return self._p
    def tell(self): self._all(); return self._p
    def truncate(self, pos=None, /):
        b = self._all(); n = self._p if pos is None else _index(pos); self._all()
        if n < 0: raise ValueError(f"Negative size value {n}")
        self._b = b[:n]; self._n = len(self._b); return n
    def readable(self): self._all(); return True
    writable = seekable = readable
    def isatty(self): self._all(); return False
    line_buffering = property(lambda s: s._all() and False or False); encoding = errors = None
    @property
    def newlines(self): self._all(); return (None, "\r", "\n", ("\r", "\n"), "\r\n", ("\r", "\r\n"), ("\n", "\r\n"), ("\r", "\n", "\r\n"))[self._seen]
    def __repr__(self): return f"<_io.StringIO object at {id(self):#x}>"
class Reader(metaclass=abc.ABCMeta):
    __slots__ = ()
    @abc.abstractmethod
    def read(self, size=..., /): ...
    @classmethod
    def __subclasshook__(cls, C): return _check_methods(C, "read") if cls is Reader else NotImplemented
    __class_getitem__ = classmethod(type(list[int]))
class Writer(metaclass=abc.ABCMeta):
    __slots__ = ()
    @abc.abstractmethod
    def write(self, data, /): ...
    @classmethod
    def __subclasshook__(cls, C): return _check_methods(C, "write") if cls is Writer else NotImplemented
    __class_getitem__ = classmethod(type(list[int]))
