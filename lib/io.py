from _builtins import open
class StringIO:
    def __init__(self, s="", newline="\n"): self._b = s; self._p = 0; self.closed = False
    def write(self, s):
        if not isinstance(s, str): raise TypeError(f"string argument expected, got {type(s).__name__!r}")
        self._b = self._b[:self._p].ljust(self._p, "\0") + s + self._b[self._p + len(s):]; self._p += len(s); return len(s)
    def writelines(self, l):
        for s in l: self.write(s)
    def getvalue(self): return self._b
    def read(self, n=-1): e = len(self._b) if n is None or n < 0 else self._p + n; s = self._b[self._p:e]; self._p += len(s); return s
    def readline(self): i = self._b.find("\n", self._p); e = len(self._b) if i < 0 else i + 1; s = self._b[self._p:e]; self._p = e; return s
    def readlines(self): return list(self)
    def __iter__(self): return self
    def __next__(self):
        if s := self.readline(): return s
        raise StopIteration
    def seek(self, n, w=0): self._p = n if w == 0 else len(self._b) + n; return self._p
    def tell(self): return self._p
    def truncate(self, n=None): self._b = self._b[:self._p if n is None else n]
    def flush(self): pass
    def close(self): self.closed = True
    def __enter__(self): return self
    def __exit__(self, *a): self.close()
class BytesIO(StringIO):
    def __init__(self, b=b""): self._b = bytes(b); self._p = 0; self.closed = False
    def write(self, s):
        if isinstance(s, str): raise TypeError("a bytes-like object is required, not 'str'")
        s = bytes(s); self._b = self._b[:self._p].ljust(self._p, b"\0") + s + self._b[self._p + len(s):]; self._p += len(s); return len(s)
    def readline(self): i = self._b.find(b"\n", self._p); e = len(self._b) if i < 0 else i + 1; s = self._b[self._p:e]; self._p = e; return s
