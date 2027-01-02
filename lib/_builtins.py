"""Builtins written in Python; compiled only when a script uses one."""
import _rt
lazy from _memoryview import memoryview

class UnsupportedOperation(OSError, ValueError): __module__ = "io"
# A file is read whole when it is opened, and written whole: the host can do no more. What is not written yet is so before any
# file is opened or looked at, and when the program ends. Descriptors are numbers of files that are open here.
_pending = {}; _fds = {}; _next_exit = None; _hooked = False
def _sync():
    while _pending: next(iter(_pending)).flush()
def _at_exit():
    _sync()
    if _next_exit: _next_exit()
class _Binary:
    def __init__(self, path, mode, name=None):
        global _hooked, _next_exit
        self.name = path if name is None else name; self.mode = mode; self._path = path; self.closed = False; self._fd = None; self._p = 0; self._own = True
        m = mode[0]; self._r = m == "r" or "+" in mode; self._w = m != "r" or "+" in mode; self._a = m == "a"; self._b = b""
        if self._w and not _hooked: _hooked = True; _next_exit = _rt.at_exit(_at_exit)
        if m in "wx" or m == "a" and not _rt.exists(path):
            if m == "x" and _rt.exists(path): raise FileExistsError(17, "File exists", path)
            _rt.write_file(path, b"")
        else: self._b = _rt.read_bytes(path)
        if self._w: self._b = bytearray(self._b)
        if self._a: self._p = len(self._b)
    def _open(self):
        if self.closed: raise ValueError("I/O operation on closed file.")
    def _reads(self):
        self._open()
        if not self._r: raise UnsupportedOperation("not readable" if self._own else "read")
    def _writes(self):
        self._open()
        if not self._w: raise UnsupportedOperation("not writable" if self._own else "write")
    def read(self, size=-1, /):
        self._reads(); p = self._p; b = bytes(self._b[p:] if size is None or size < 0 else self._b[p:p + size]); self._p += len(b); return b
    read1 = read
    def readall(self): return self.read()
    def peek(self, size=0, /): self._reads(); return bytes(self._b[self._p:self._p + 8192])
    def readinto(self, b, /):
        with memoryview(b) as m, m.cast("B") as v: d = self.read(len(v)); v[:len(d)] = d; return len(d)
    readinto1 = readinto
    def readline(self, size=-1, /):
        self._reads(); p = self._p; i = self._b.find(b"\n", p); e = len(self._b) if i < 0 else i + 1
        if size is not None and size >= 0 and e > p + size: e = p + size
        b = bytes(self._b[p:e]); self._p = e if e > p else p; return b
    def readlines(self, hint=-1, /): return _lines(self, hint)
    def __iter__(self): self._open(); return self
    def __next__(self):
        b = self.readline()
        if not b: raise StopIteration
        return b
    def write(self, b, /):
        self._writes()
        if isinstance(b, str): raise TypeError("a bytes-like object is required, not 'str'")
        if type(b) is not bytes: b = bytes(memoryview(b))
        n = len(b); k = len(self._b); p = k if self._a else self._p
        if p == k: self._b += b
        else:
            if p > k: self._b.extend(bytes(p - k))
            self._b[p:p + n] = b
        self._p = p + n; _pending[self] = None; return n
    def writelines(self, lines, /):
        for b in lines: self.write(b)
    def seek(self, pos, whence=0, /):
        self._open(); pos = pos.__index__()
        if whence == 1: pos += self._p
        elif whence == 2: pos += len(self._b)
        elif whence: raise ValueError(f"whence value {whence} unsupported")
        if pos < 0: raise OSError(22, "Invalid argument")
        self._p = pos; return pos
    def tell(self): self._open(); return self._p
    def truncate(self, size=None, /):
        self._open()
        if not self._w: raise UnsupportedOperation("truncate")
        n = self._p if size is None else size; k = len(self._b)
        if n < 0: raise OSError(22, "Invalid argument")
        if n < k: del self._b[n:]
        else: self._b.extend(bytes(n - k))
        _pending[self] = None; return n
    def flush(self):
        self._open()
        if self in _pending:
            del _pending[self]
            if _rt.exists(self._path): _rt.write_file(self._path, self._b) # one that is gone by now stays gone
    def close(self):
        if not self.closed:
            try:
                if self._w: self.flush()
            finally:
                if self._own:
                    self.closed = True
                    if self._fd is not None: _fds.pop(self._fd, None)
    def detach(self): raise UnsupportedOperation("detach")
    def fileno(self):
        self._open()
        if self._fd is None:
            self._fd = 5
            while self._fd in _fds: self._fd += 1
            _fds[self._fd] = self
        return self._fd
    def isatty(self): self._open(); return False
    def readable(self): self._open(); return self._r
    def writable(self): self._open(); return self._w
    def seekable(self): self._open(); return True
    @property
    def raw(self): return self
    def __enter__(self): self._open(); return self
    def __exit__(self, *a): self.close()
    def __reduce_ex__(self, p): raise TypeError(f"cannot pickle '{type(self).__name__}' instances")
    def __repr__(self): return f"<_io.{type(self).__name__} name={self.name!r}>"
class BufferedReader(_Binary): __module__ = "_io"
class BufferedWriter(_Binary): __module__ = "_io"
class BufferedRandom(_Binary): __module__ = "_io"
class FileIO(_Binary):
    __module__ = "_io"
    def __init__(self, file, mode="r", closefd=True, opener=None): self._become(open(file, mode.replace("b", "") + "b", 0, closefd=closefd, opener=opener))
    def _become(self, f):
        self.__dict__.update(f.__dict__)
        if self._fd is not None: _fds[self._fd] = self
    def write(self, b, /): n = _Binary.write(self, b); self.flush(); return n
    def __repr__(self): return f"<_io.FileIO name={self.name!r} mode={self.mode!r} closefd={self._own}>" if not self.closed else "<_io.FileIO [closed]>"
def _lines(f, hint):
    if hint is None or hint <= 0: return list(f)
    l = []; n = 0
    for s in f:
        l.append(s); n += len(s)
        if n >= hint: break
    return l
class _Text:
    """Text over a file above. What is read is decoded up to the end at once: `_s`, of which `_i` is the next to be read."""
    __module__ = "_io"; __qualname__ = "TextIOWrapper"; newlines = None; line_buffering = write_through = False
    def __init__(self, buffer, mode, encoding, errors, newline):
        self.buffer = buffer; self.mode = mode; self.encoding = encoding or "utf-8"; self.errors = errors or "strict"; self._nl = newline; self._s = None; self._i = self._at = 0
    name = property(lambda s: s.buffer.name); closed = property(lambda s: s.buffer.closed)
    def _text(self):
        f = self.buffer
        if f.closed: raise ValueError("I/O operation on closed file.")
        if not f._r: raise UnsupportedOperation("not readable")
        self._at = f._p; self._i = 0; b = f.read(); s = b.decode(self._enc(self._at), self.errors); self._cr = "\r" in s; self._ascii = len(b) == len(s)
        if self._cr:
            self._raw = s; c = s.count("\r\n"); k = (4 if c else 0) | (1 if s.count("\r") > c else 0) | (2 if s.count("\n") > c else 0)
            self.newlines = (None, "\r", "\n", ("\r", "\n"), "\r\n", ("\r", "\r\n"), ("\n", "\r\n"), ("\r", "\n", "\r\n"))[k]
            if self._nl is None: s = s.replace("\r\n", "\n").replace("\r", "\n")
        elif "\n" in s: self.newlines = "\n"
        self._s = s; return s
    def _enc(self, at):
        """Only the start of a file has a mark of its byte order."""
        e = self.encoding
        if at:
            n = e.lower().replace("_", "-")
            if n == "utf-8-sig": return "utf-8"
            if n in ("utf-16", "utf-32"): return n + ("-be" if bytes(self.buffer._b[:4]) in (b"\0\0\xfe\xff",) or n == "utf-16" and self.buffer._b[:2] == b"\xfe\xff" else "-le")
        return e
    def read(self, size=-1, /):
        if (s := self._s) is None or self.buffer.closed: s = self._text()
        i = self._i; r = s[i:] if size is None or size < 0 else s[i:i + size]; self._i = i + len(r); return r
    def readline(self, size=-1, /):
        if (s := self._s) is None or self.buffer.closed: s = self._text()
        p = self._i; nl = self._nl
        if nl == "" and self._cr: i = min([i for i in (s.find("\n", p), s.find("\r", p)) if i >= 0], default=-1); e = len(s) if i < 0 else i + (2 if s[i:i + 2] == "\r\n" else 1)
        else: nl = nl or "\n"; i = s.find(nl, p); e = len(s) if i < 0 else i + len(nl)
        if size is not None and size >= 0 and e > p + size: e = p + size
        self._i = e; return s[p:e]
    def readlines(self, hint=-1, /): return _lines(self, hint)
    def __iter__(self): self.buffer._open(); return self
    def __next__(self):
        s = self.readline()
        if not s: raise StopIteration
        return s
    def write(self, s, /):
        if not isinstance(s, str): raise TypeError(f"write() argument must be str, not {type(s).__name__}")
        f = self.buffer
        if not f._w or f.closed: f._writes()
        self._s = None # as in CPython, this goes behind what was read from the file, not what was read from here
        t = s.replace("\n", self._nl) if self._nl and self._nl != "\n" else s
        f.write(t.encode(self._enc(len(f._b) if f._a else f._p), self.errors)); return len(s)
    def writelines(self, lines, /):
        for s in lines: self.write(s)
    def tell(self):
        f = self.buffer; f._open(); s = self._s
        if s is None: return f._p
        i = self._i
        if self._cr and self._nl is None:
            n = s.count("\n", 0, i); t = self._raw; left = i; i = 0
            while left: i += 2 if t[i] == "\r" and t[i:i + 2] == "\r\n" else 1; left -= 1
            s = t
        return self._at + (i if self._ascii else len(s[:i].encode(self._enc(self._at), self.errors)))
    def seek(self, pos, whence=0, /):
        f = self.buffer; f._open()
        if whence == 1:
            if pos: raise UnsupportedOperation("can't do nonzero cur-relative seeks")
            pos = self.tell()
        elif whence == 2:
            if pos: raise UnsupportedOperation("can't do nonzero end-relative seeks")
            pos = len(f._b)
        elif whence: raise ValueError(f"invalid whence ({whence}, should be 0, 1 or 2)")
        if pos < 0: raise ValueError(f"negative seek position {pos}")
        self._s = None; return f.seek(pos)
    def truncate(self, pos=None, /): return self.buffer.truncate(self.tell() if pos is None else pos)
    def reconfigure(self, *, encoding=None, errors=None, newline=-1, line_buffering=None, write_through=None):
        if encoding is not None: self.encoding = encoding; self.errors = errors or "strict"
        elif errors is not None: self.errors = errors
        if newline != -1: self._nl = newline
    def detach(self): self.flush(); return self.buffer
    def flush(self): self.buffer.flush()
    def close(self): self.buffer.close()
    def fileno(self): return self.buffer.fileno()
    def isatty(self): return self.buffer.isatty()
    def readable(self): return self.buffer.readable()
    def writable(self): return self.buffer.writable()
    def seekable(self): return self.buffer.seekable()
    def __enter__(self): self.buffer._open(); return self
    def __exit__(self, *a): self.buffer.close()
    def __reduce_ex__(self, p): raise TypeError("cannot pickle '_io.TextIOWrapper' instances")
    def __repr__(self): return f"<_io.TextIOWrapper name={self.name!r} mode={self.mode!r} encoding={self.encoding!r}>"
_Text.__name__ = "TextIOWrapper"

def open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
    if not isinstance(file, (str, int)):
        if hasattr(type(file), "__fspath__"): file = file.__fspath__()
        if not isinstance(file, (str, bytes)): raise TypeError(f"expected str, bytes or os.PathLike object, not {type(file).__name__}")
    for n, v in (("mode", mode), ("encoding", encoding), ("errors", errors), ("newline", newline)):
        if v is not None and not isinstance(v, str) or v is None and n == "mode": raise TypeError(f"open() argument '{n}' must be str{'' if n == 'mode' else ' or None'}, not {type(v).__name__}")
    binary = "b" in mode; m = mode.replace("b", "", 1).replace("t", "", 1)
    if binary and "t" in mode: raise ValueError("can't have text and binary mode at once")
    if len(m) - ("+" in m) != 1 or m.replace("+", "") not in ("r", "w", "a", "x"):
        if any(c not in "rwaxbt+" for c in mode) or len(set(mode)) != len(mode): raise ValueError(f"invalid mode: {mode!r}")
        raise ValueError("must have exactly one of create/read/write/append mode")
    m = m.replace("+", "") + ("+" if "+" in m else "")
    if binary:
        for n, v in (("encoding", encoding), ("errors", errors), ("newline", newline)):
            if v is not None: raise ValueError(f"binary mode doesn't take {'an ' if n[0] == 'e' else 'a '}{n} argument")
    elif buffering == 0: raise ValueError("can't have unbuffered text I/O")
    elif newline not in (None, "", "\n", "\r", "\r\n"): raise ValueError(f"illegal newline value: {newline}")
    elif encoding is not None: "".encode(encoding)
    if _pending: _sync()
    name = file
    if opener is not None:
        import os
        file = opener(file, {"r": os.O_RDONLY, "w": os.O_WRONLY | os.O_CREAT | os.O_TRUNC, "a": os.O_WRONLY | os.O_CREAT | os.O_APPEND, "x": os.O_WRONLY | os.O_CREAT | os.O_EXCL}[m[0]] ^ (os.O_RDWR | (0 if m[0] == "r" else os.O_WRONLY) if "+" in m else 0))
        if not isinstance(file, int): raise TypeError("expected integer from opener")
        if file < 0: raise ValueError(f"opener returned {file}")
    elif not closefd and not isinstance(file, int): raise ValueError("Cannot use closefd=False with file name")
    if isinstance(file, int):
        if file < 0: raise ValueError("negative file descriptor")
        if file not in _fds: raise OSError(9, "Bad file descriptor")
        f = _kind(m, buffering); f.__dict__.update(_fds[file].__dict__); f.name = name; f._own = closefd
        if closefd: _fds[file] = f
        if m[0] == "a": f._a = True
    else:
        p = file.decode("utf-8", "surrogateescape") if isinstance(file, bytes) else file
        if "\0" in p: raise ValueError("embedded null byte")
        f = _kind(m, buffering); _Binary.__init__(f, p, m, name)
    f.mode = m[0] + "b" + m[1:]
    return f if binary else _Text(f, mode, encoding, errors, newline)
def _kind(m, buffering): c = FileIO if buffering == 0 else BufferedRandom if "+" in m else BufferedReader if m == "r" else BufferedWriter; return c.__new__(c)

class _WithDefault:
    """What anext(it, default) gives."""
    def __init__(self, it, default): self._a = it; self._i = None; self._d = default
    def __await__(self): return self
    def __iter__(self): return self
    def _it(self):
        if self._i is None: self._i = self._a.__await__() if hasattr(self._a, "__await__") else self._a
        return self._i
    def __next__(self): return self.send(None)
    def send(self, v):
        try: i = self._it(); return i.send(v) if hasattr(i, "send") else next(i)
        except StopAsyncIteration: pass
        raise StopIteration(self._d)
    def throw(self, *a):
        try: return self._it().throw(*a)
        except StopAsyncIteration: pass
        raise StopIteration(self._d)
    def close(self):
        i = self._it()
        if hasattr(i, "close"): i.close()
def anext(async_iterator, default=_kind, /):
    f = getattr(type(async_iterator), "__anext__", None)
    if f is None: raise TypeError(f"'{type(async_iterator).__name__}' object is not an async iterator")
    return f(async_iterator) if default is _kind else _WithDefault(f(async_iterator), default)
class sentinel:
    __c__ = "sentinel"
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

def breakpoint(*args, **kwargs):
    import sys
    try: f = sys.breakpointhook
    except AttributeError: raise RuntimeError("lost sys.breakpointhook") from None
    return f(*args, **kwargs)
def help(*a): print(a[0].__doc__ if a and getattr(a[0], "__doc__", None) else "No documentation.")
class BlockingIOError(OSError):
    def __init__(self, *a):
        super().__init__(*a)
        if len(a) == 3 and hasattr(a[2], "__index__"): self.characters_written = a[2].__index__(); self.filename = None; self.args = a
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
        if not isinstance(reason, str): raise TypeError(f"argument 4 must be str, not {type(reason).__name__}")
        for i in start, end:
            if not hasattr(i, "__index__"): raise TypeError(f"'{type(i).__name__}' object cannot be interpreted as an integer")
        self.encoding = None; self.object = object; self.start = start.__index__(); self.end = end.__index__(); self.reason = reason
    def __str__(self):
        if not hasattr(self, "object"): return ""
        s = self.object; n = len(s); i = max(self.start, 0); j = max(self.end, 1)
        if i < n and j == i + 1: c = ord(s[i]); return "can't translate character '" + (f"\\x{c:02x}" if c < 256 else f"\\u{c:04x}" if c < 65536 else f"\\U{c:08x}") + f"' in position {i}: {self.reason}"
        return f"can't translate characters in position {i}-{j - 1}: {self.reason}"
class BytesWarning(Warning): pass
class EncodingWarning(Warning): pass
class ImportWarning(Warning): pass
class PendingDeprecationWarning(Warning): pass
class ResourceWarning(Warning): pass
class UnicodeWarning(Warning): pass
for _c in (sentinel, anext, BlockingIOError, ChildProcessError, BrokenPipeError, ConnectionAbortedError, ConnectionRefusedError, ConnectionResetError, InterruptedError, ProcessLookupError, PythonFinalizationError, TabError, UnicodeTranslateError, BytesWarning, EncodingWarning, ImportWarning, PendingDeprecationWarning, ResourceWarning, UnicodeWarning): _c.__module__ = "builtins"
