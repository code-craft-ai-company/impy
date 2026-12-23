"""Temporary files, in the directory that TMPDIR names. There are no temporary directories, since Impy cannot make directories."""
import os, io, random
tempdir = None; template = "tmp"; TMP_MAX = 10000; _chars = "abcdefghijklmnopqrstuvwxyz0123456789_"
def gettempdir(): return os.path.abspath(tempdir or os.environ.get("TMPDIR") or os.environ.get("TEMP") or "/tmp")
def gettempdirb(): return gettempdir().encode()
def gettempprefix(): return template
def gettempprefixb(): return template.encode()
def _name(suffix, prefix, dir): return os.path.join(os.path.abspath(dir or gettempdir()), (template if prefix is None else prefix) + "".join(random.SystemRandom().choices(_chars, k=8)) + (suffix or ""))
def mktemp(suffix="", prefix=template, dir=None):
    while os.path.exists(n := _name(suffix, prefix, dir)): pass
    return n
class _TemporaryFileWrapper:
    def __init__(self, file, name, delete=True): self.file = file; self.name = name; self.delete = delete
    def __getattr__(self, n): return getattr(self.__dict__["file"], n)
    def __enter__(self): self.file.__enter__(); return self
    def __exit__(self, *a): self.close()
    def __iter__(self): return iter(self.file)
    def __del__(self): self.close()
    def close(self):
        if not self.file.closed:
            self.file.close()
            if self.delete:
                try: os.unlink(self.name)
                except FileNotFoundError: pass
    def __repr__(self): return f"<{type(self).__name__} {self.file!r}>"
def NamedTemporaryFile(mode="w+b", buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, delete=True, *, errors=None, delete_on_close=True):
    n = mktemp(suffix, prefix, dir); open(n, "x").close(); return _TemporaryFileWrapper(open(n, mode, buffering, encoding, errors, newline), n, delete)
def TemporaryFile(mode="w+b", buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, *, errors=None):
    return io.BytesIO() if "b" in mode else io.StringIO("", "\n" if newline is None else newline)
class SpooledTemporaryFile(io.IOBase):
    def __init__(self, max_size=0, mode="w+b", buffering=-1, encoding=None, newline=None, suffix=None, prefix=None, dir=None, *, errors=None): self._file = TemporaryFile(mode, newline=newline); self.mode = mode
    def __getattr__(self, n): return getattr(self.__dict__["_file"], n)
    def rollover(self): pass
    def read(self, *a): return self._file.read(*a)
    def write(self, s): return self._file.write(s)
    def seek(self, *a): return self._file.seek(*a)
    def tell(self): return self._file.tell()
    def readline(self, *a): return self._file.readline(*a)
    def __next__(self): return next(self._file)
def mkstemp(suffix=None, prefix=None, dir=None, text=False): raise NotImplementedError("tempfile.mkstemp() is not supported by Impy: there are no file descriptors")
def mkdtemp(suffix=None, prefix=None, dir=None): raise NotImplementedError("tempfile.mkdtemp() is not supported by Impy: it cannot make directories")
class TemporaryDirectory:
    def __init__(self, *a, **k): mkdtemp()
