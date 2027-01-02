"""What a sandboxed program can see of an operating system: files and directories by name, and environment variables."""
import _rt, abc
lazy import _builtins as _b
import posixpath as path
import stat as st
from errno import EBADF, EEXIST, EINVAL, EISDIR, ENOENT, ENOTDIR, ENOTEMPTY
from posixpath import join, curdir, pardir, sep, pathsep, defpath, extsep, altsep, devnull
name = "posix"; linesep = "\n"; error = OSError; supports_bytes_environ = False
SEEK_SET = 0; SEEK_CUR = 1; SEEK_END = 2; F_OK = 0; X_OK = 1; W_OK = 2; R_OK = 4; O_RDONLY = 0; O_WRONLY = 1; O_RDWR = 2; O_CREAT = 64; O_EXCL = 128; O_TRUNC = 512; O_APPEND = 1024; O_NONBLOCK = 2048; O_CLOEXEC = 524288; O_NOFOLLOW = 131072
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
_cwd = None
def getcwd(): return _cwd or _rt.directory(".", 4)
def chdir(path):
    """For this program's own file names; the host stays where it is."""
    global _cwd
    p = _dir(path); _cwd = globals()["path"].normpath(join(getcwd(), p)); _rt.set_cwd(_cwd.rstrip("/") + "/")
def getcwdb(): return getcwd().encode()
def getpid(): return 1
getppid = getpid
def getuid(): return 0
geteuid = getgid = getegid = getuid
def umask(mask): return 0o22
def cpu_count(): return 1
process_cpu_count = cpu_count
def strerror(code): from errno import errorcode; return {1: "Operation not permitted", 2: "No such file or directory", 13: "Permission denied", 17: "File exists", 20: "Not a directory", 21: "Is a directory", 9: "Bad file descriptor", 39: "Directory not empty", 22: "Invalid argument"}.get(code, errorcode.get(code, f"Unknown error {code}"))
def _error(code, *names): return OSError(code, strerror(code), *names)
def _name(path):
    """The name that the host knows a file by; a descriptor stands for the file it was opened as."""
    p = fsdecode(path) if not isinstance(path, int) else _file(path)._path
    if "\0" in p: raise ValueError("embedded null character")
    return p
def _kind(path): p = _name(path); return 0 if not _rt.exists(p) else 2 if _rt.directory(p, 0) else 1
def _dir(path):
    p = _name(path)
    if not _rt.directory(p, 0): raise _error(ENOTDIR if _rt.exists(p) else ENOENT, path)
    return p
def remove(path, *, dir_fd=None): _rt.remove(_name(path))
unlink = remove
class stat_result(tuple):
    st_mode = property(lambda s: s[0]); st_ino = property(lambda s: s[1]); st_dev = property(lambda s: s[2]); st_nlink = property(lambda s: s[3]); st_uid = property(lambda s: s[4]); st_gid = property(lambda s: s[5])
    st_size = property(lambda s: s[6]); st_atime = property(lambda s: s[7]); st_mtime = property(lambda s: s[8]); st_ctime = property(lambda s: s[9])
    st_atime_ns = property(lambda s: s[7] * 10 ** 9); st_mtime_ns = property(lambda s: s[8] * 10 ** 9); st_ctime_ns = property(lambda s: s[9] * 10 ** 9)
def stat(path, *, dir_fd=None, follow_symlinks=True):
    """The kind of a file and its size. The host tells no times, owners or links, and the number is made from the name."""
    p = _name(path); k = _kind(p)
    if not k: raise _error(ENOENT, path)
    if _b._pending: _b._sync()
    return stat_result((st.S_IFDIR | 0o755 if k == 2 else st.S_IFREG | 0o644, hash(globals()["path"].normpath(join(getcwd(), p))) & 0xffffffffffffffff, 1, 1, 0, 0, 0 if k == 2 else _rt.file_size(p), 0, 0, 0))
lstat = fstat = stat
def access(path, mode, **k): return _rt.exists(_name(path))
def utime(path, times=None, *, ns=None, dir_fd=None, follow_symlinks=True): stat(path)
def listdir(path=None):
    path = "." if path is None else path; s = _rt.directory(_dir(path), 3); l = s.split("/") if s else []
    return [fsencode(n) for n in l] if isinstance(path, bytes) or not isinstance(path, (str, int)) and isinstance(fspath(path), bytes) else l
class DirEntry:
    def __new__(cls, *a): raise TypeError("cannot create 'posix.DirEntry' instances")
    def is_dir(self, *, follow_symlinks=True): return _kind(self.path) == 2
    def is_file(self, *, follow_symlinks=True): return _kind(self.path) == 1
    def is_symlink(self): return False
    def is_junction(self): return False
    def stat(self, *, follow_symlinks=True): return stat(self.path)
    def inode(self): return stat(self.path).st_ino
    def __fspath__(self): return self.path
    def __repr__(self): return f"<DirEntry {self.name!r}>"
    __class_getitem__ = classmethod(lambda c, i: __import__("types").GenericAlias(c, i))
class _Scan:
    def __init__(self, l): self._l = iter(l)
    def __iter__(self): return self
    def __next__(self): return next(self._l)
    def close(self): self._l = iter(())
    def __enter__(self): return self
    def __exit__(self, *a): self.close()
_Scan.__name__ = _Scan.__qualname__ = "ScandirIterator"; _Scan.__module__ = "posix"
def scandir(path=None):
    l = []; p = "." if path is None else fspath(path) if not isinstance(path, int) else ""
    for n in listdir(path): e = object.__new__(DirEntry); e.name = n; e.path = join(p, n) if p else n; l.append(e)
    return _Scan(l)
_walk_symlinks_as_files = object()
def walk(top, topdown=True, onerror=None, followlinks=False):
    top = fspath(top); todo = [top]
    while todo:
        top = todo.pop()
        if isinstance(top, tuple): yield top; continue
        dirs = []; files = []
        try:
            for e in scandir(top): (dirs if e.is_dir() else files).append(e.name)
        except OSError as e:
            if onerror is not None: onerror(e)
            continue
        if topdown: yield top, dirs, files
        else: todo.append((top, dirs, files))
        for d in reversed(dirs): todo.append(join(top, d))
def mkdir(path, mode=0o777, *, dir_fd=None):
    p = _name(path)
    if _rt.exists(p): raise _error(EEXIST, path)
    d = globals()["path"].dirname(p.rstrip("/"))
    if d and not _rt.directory(d, 0): raise _error(ENOTDIR if _rt.exists(d) else ENOENT, path)
    if not p: raise _error(ENOENT, path)
    _rt.directory(p, 1)
def makedirs(name, mode=0o777, exist_ok=False, *, parent_mode=None):
    p = _name(name)
    if _rt.exists(p):
        if not exist_ok or not _rt.directory(p, 0): raise _error(EEXIST, name)
    elif not p: raise _error(ENOENT, name)
    else: _rt.directory(p, 1)
def rmdir(path, *, dir_fd=None):
    p = _dir(path)
    if _rt.directory(p, 3): raise _error(ENOTEMPTY, path)
    _rt.directory(p, 2)
def removedirs(name):
    rmdir(name); d = globals()["path"].dirname(name.rstrip("/"))
    while d:
        try: rmdir(d)
        except OSError: break
        d = globals()["path"].dirname(d)
def rename(src, dst, *, src_dir_fd=None, dst_dir_fd=None):
    """The host cannot rename: this copies and removes, so it is not done in one step."""
    a = _name(src); b = _name(dst); i = _kind(a); j = _kind(b); full = lambda p: globals()["path"].normpath(join(getcwd(), p)) + "/"
    if _b._pending: _b._sync()
    if not i: raise _error(ENOENT, src, None, dst)
    if full(a) == full(b): return
    if i == 1:
        if j == 2: raise _error(EISDIR, src, None, dst)
        _rt.write_file(b, _rt.read_bytes(a)); _rt.remove(a); return
    if j == 1: raise _error(ENOTDIR, src, None, dst)
    if j and _rt.directory(b, 3): raise _error(ENOTEMPTY, src, None, dst)
    if full(b).startswith(full(a)): raise _error(EINVAL, src, None, dst)
    if not j: mkdir(b)
    for n in listdir(a): rename(join(a, n), join(b, n))
    _rt.directory(a, 2)
replace = rename
def renames(old, new):
    d, n = globals()["path"].split(new)
    if d and n and not _rt.exists(_name(d)): makedirs(d)
    rename(old, new); d, n = globals()["path"].split(old)
    if d and n:
        try: removedirs(d)
        except OSError: pass
def _file(fd):
    f = _b._fds.get(fd)
    if f is None: raise _error(EBADF)
    return f
def open(path, flags, mode=0o777, *, dir_fd=None):
    p = _name(path); k = _kind(p); w = flags & 3
    if k and flags & O_CREAT and flags & O_EXCL: raise _error(EEXIST, path)
    if not k and not flags & O_CREAT: raise _error(ENOENT, path)
    if k == 2: raise _error(EISDIR, path)
    f = _b.open(p, "rb" if k and not w else "wb+" if not k or flags & O_TRUNC else "rb+", 0); f._r = w != 1; f._w = w != 0; f._a = flags & O_APPEND != 0; return f.fileno()
def close(fd): f = _file(fd); f._own = True; f.close()
def read(fd, n, /): return _file(fd).read(n)
def write(fd, data, /):
    if fd in (1, 2): import sys; (sys.__stdout__ if fd == 1 else sys.__stderr__).write(bytes(data).decode("utf-8", "replace")); return len(data)
    return _file(fd).write(data)
def lseek(fd, pos, how, /): return _file(fd).seek(pos, how)
def ftruncate(fd, length, /): _file(fd).truncate(length); _b._sync()
def truncate(path, length):
    with _b.open(path, "rb+") as f: f.truncate(length)
def fsync(fd): _file(fd); _b._sync()
def fdopen(fd, mode="r", buffering=-1, encoding=None, *args, **kwargs):
    if not isinstance(fd, int): raise TypeError(f"invalid fd type ({type(fd)}, expected integer)")
    return _b.open(fd, mode, buffering, encoding, *args, **kwargs)
def _no(what):
    def f(*a, **k): raise NotImplementedError(f"os.{what}() is not supported by Impy")
    f.__name__ = what; return f
chmod = _no("chmod")
system = _no("system"); popen = _no("popen"); fork = _no("fork"); kill = _no("kill"); readlink = _no("readlink")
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
def get_terminal_size(fd=1): raise OSError(25, "Inappropriate ioctl for device")
def isatty(fd): return False
def register_at_fork(**k): pass
def times(): t = _rt.clock(1) / 1e9; return (t, 0.0, 0.0, 0.0, t)
class terminal_size(tuple):
    columns = property(lambda s: s[0]); lines = property(lambda s: s[1])
    def __repr__(self): return f"os.terminal_size(columns={self[0]}, lines={self[1]})"
