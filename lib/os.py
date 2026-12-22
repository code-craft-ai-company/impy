import _rt
name = "posix"; sep = "/"; linesep = "\n"
class _Environ:
    def get(self, k, d=None): v = _rt.env(k); return d if v is None else v
    def __getitem__(self, k):
        v = _rt.env(k)
        if v is None: raise KeyError(k)
        return v
    def __contains__(self, k): return _rt.env(k) is not None
environ = _Environ(); getenv = environ.get
class path:
    @staticmethod
    def exists(p): return _rt.exists(p)
    @staticmethod
    def join(a, *p):
        for b in p: a = b if b.startswith("/") else a + b if not a or a.endswith("/") else a + "/" + b
        return a
    @staticmethod
    def split(p): i = p.rfind("/") + 1; h = p[:i]; return (h.rstrip("/") or h, p[i:])
    @staticmethod
    def basename(p): return p[p.rfind("/") + 1:]
    @staticmethod
    def dirname(p): return path.split(p)[0]
    @staticmethod
    def splitext(p): b = path.basename(p); i = b.rfind("."); return (p, "") if i <= 0 else (p[:len(p) - len(b) + i], b[i:])
def remove(p): _rt.remove(fspath(p))
unlink = remove
def fspath(p): return p if isinstance(p, (str, bytes)) else p.__fspath__()
