"""What a sandboxed program can see of an operating system: files by name, and environment variables."""
import _rt, abc
import posixpath as path
import stat as st
from errno import ENOENT, EINVAL
from posixpath import curdir, pardir, sep, pathsep, defpath, extsep, altsep, devnull
name = "posix"; linesep = "\n"; error = OSError; supports_bytes_environ = False
SEEK_SET = 0; SEEK_CUR = 1; SEEK_END = 2; F_OK = 0; X_OK = 1; W_OK = 2; R_OK = 4; O_RDONLY = 0; O_WRONLY = 1; O_RDWR = 2; O_CREAT = 64; O_EXCL = 128; O_TRUNC = 512; O_APPEND = 1024
supports_dir_fd = supports_effective_ids = supports_fd = supports_follow_symlinks = frozenset()
from _collections_abc import MutableMapping
class _Environ(MutableMapping):
    """Variables are looked up as they are asked for; only those a program has set itself can be listed."""
    def __init__(self): self._set = {}
    def _key(self, k):
        if not isinstance(k, str): raise TypeError(f"str expected, not {type(k).__name__}")
        return k
    def __getitem__(self, k):
        k = self._key(k); v = self._set[k] if k in self._set else _rt.env(k)
        if v is None: raise KeyError(k)
        return v
    def __setitem__(self, k, v): self._set[self._key(k)] = self._key(v)
    def __delitem__(self, k): self[k]; self._set[k] = None
    def __iter__(self): return iter([k for k, v in self._set.items() if v is not None])
    def __len__(self): return sum(1 for _ in self)
    def __contains__(self, k):
        try: self[k]; return True
        except KeyError: return False
    def __repr__(self): return "environ({" + ", ".join(f"{k!r}: {v!r}" for k, v in self.items()) + "})"
    def copy(self): return dict(self)
    def __or__(self, o): return {**self, **o}
    def __ror__(self, o): return {**o, **self}
    def __ior__(self, o): self.update(o); return self
environ = _Environ()
def getenv(key, default=None): return environ.get(key, default)
def putenv(key, value): environ[key] = value
def unsetenv(key): environ.pop(key, None)
def fspath(path):
    if isinstance(path, (str, bytes)): return path
    t = type(path)
    try: p = t.__fspath__(path)
    except AttributeError:
        if hasattr(t, "__fspath__"): raise
        raise TypeError("expected str, bytes or os.PathLike object, not " + t.__name__) from None
    except TypeError:
        if t.__fspath__ is None: raise TypeError("expected str, bytes or os.PathLike object, not " + t.__name__) from None
        raise
    if isinstance(p, (str, bytes)): return p
    raise TypeError(f"expected {t.__name__}.__fspath__() to return str or bytes, not {type(p).__name__}")
class PathLike(abc.ABC):
    __slots__ = ()
    @abc.abstractmethod
    def __fspath__(self): raise NotImplementedError
    @classmethod
    def __subclasshook__(cls, sub): return hasattr(sub, "__fspath__") and sub.__fspath__ is not None or NotImplemented if cls is PathLike else NotImplemented
    def __class_getitem__(cls, i): import types; return types.GenericAlias(cls, i)
def fsencode(filename): f = fspath(filename); return f.encode("utf-8", "surrogateescape") if isinstance(f, str) else f
def fsdecode(filename): f = fspath(filename); return f.decode("utf-8", "surrogateescape") if isinstance(f, bytes) else f
def getcwd(): return _rt.env("PWD") or "/"
def getcwdb(): return getcwd().encode()
def getpid(): return 1
getppid = getpid
def getuid(): return 0
geteuid = getgid = getegid = getuid
def umask(mask): return 0o22
def cpu_count(): return 1
process_cpu_count = cpu_count
def strerror(code): from errno import errorcode; return {1: "Operation not permitted", 2: "No such file or directory", 13: "Permission denied", 17: "File exists", 20: "Not a directory", 21: "Is a directory", 22: "Invalid argument"}.get(code, errorcode.get(code, f"Unknown error {code}"))
def remove(path, *, dir_fd=None): _rt.remove(fsdecode(path))
unlink = remove
class stat_result(tuple):
    st_mode = property(lambda s: s[0]); st_ino = property(lambda s: s[1]); st_dev = property(lambda s: s[2]); st_nlink = property(lambda s: s[3]); st_uid = property(lambda s: s[4]); st_gid = property(lambda s: s[5])
    st_size = property(lambda s: s[6]); st_atime = property(lambda s: s[7]); st_mtime = property(lambda s: s[8]); st_ctime = property(lambda s: s[9])
def stat(path, *, dir_fd=None, follow_symlinks=True):
    p = fsdecode(path)
    if "\0" in p: raise ValueError("embedded null character")
    if not _rt.exists(p): raise FileNotFoundError(ENOENT, "No such file or directory", path)
    try: n = len(_rt.read_text(p).encode()); mode = st.S_IFREG | 0o644
    except IsADirectoryError: n = 0; mode = st.S_IFDIR | 0o755
    except (OSError, UnicodeError): n = 0; mode = st.S_IFREG | 0o644
    return stat_result((mode, 0, 0, 1, 0, 0, n, 0, 0, 0))
lstat = stat
def access(path, mode, **k): return _rt.exists(fsdecode(path))
def _no(what):
    def f(*a, **k): raise NotImplementedError(f"os.{what}() is not supported by Impy")
    f.__name__ = what; return f
listdir = _no("listdir"); scandir = _no("scandir"); walk = _no("walk"); mkdir = _no("mkdir"); makedirs = _no("makedirs"); rmdir = _no("rmdir"); rename = _no("rename"); replace = _no("replace"); chdir = _no("chdir"); chmod = _no("chmod")
system = _no("system"); popen = _no("popen"); fork = _no("fork"); kill = _no("kill"); utime = _no("utime"); readlink = _no("readlink")
def urandom(size, /):
    """Bytes that a program cannot foresee, but no more than that: they come from the clock. Not for secrets."""
    global _pool, _ready
    if size < 0: raise ValueError("negative argument not allowed")
    if size > 0x7fffffffffffffff: raise OverflowError("Python int too large to convert to C int")
    if len(_ready) < size:
        from _sha2 import sha512
        _pool += _rt.clock(0).to_bytes(16) + _rt.clock(1).to_bytes(16); l = [_ready]; n = size - len(_ready)
        while n > 0 or len(l) < 9: _pool = sha512(_pool + b"p").digest(); l.append(sha512(_pool + b"o").digest()); n -= 64
        _ready = b"".join(l)
    r = _ready[:size]; _ready = _ready[size:]; return r
_pool = _ready = b""
def _exit(status): raise SystemExit(status)
def fdopen(*a, **k): raise NotImplementedError("os.fdopen() is not supported by Impy")
def get_terminal_size(fd=1): raise OSError(25, "Inappropriate ioctl for device")
def isatty(fd): return False
def register_at_fork(**k): pass
def times(): t = _rt.clock(1) / 1e9; return (t, 0.0, 0.0, 0.0, t)
class terminal_size(tuple):
    columns = property(lambda s: s[0]); lines = property(lambda s: s[1])
    def __repr__(self): return f"os.terminal_size(columns={self[0]}, lines={self[1]})"
class DirEntry:
    def __new__(cls, *a): raise TypeError("cannot create 'posix.DirEntry' instances")
    __class_getitem__ = classmethod(lambda c, i: __import__("types").GenericAlias(c, i))
