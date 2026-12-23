"""The part of shutil that works with files by name; there are no directories to walk."""
import os
class Error(OSError): pass
class SameFileError(Error): pass
class SpecialFileError(OSError): pass
class ReadError(OSError): pass
COPY_BUFSIZE = 65536
def copyfileobj(fsrc, fdst, length=0):
    while b := fsrc.read(length or COPY_BUFSIZE): fdst.write(b)
def copyfile(src, dst, *, follow_symlinks=True):
    if os.path.normpath(src) == os.path.normpath(dst): raise SameFileError(f"{src!r} and {dst!r} are the same file")
    with open(src, "rb") as a, open(dst, "wb") as b: copyfileobj(a, b)
    return dst
def copy(src, dst, *, follow_symlinks=True): return copyfile(src, os.path.join(dst, os.path.basename(src)) if os.path.isdir(dst) else dst)
copy2 = copy
def copymode(src, dst, *, follow_symlinks=True): pass
copystat = copymode
def move(src, dst, copy_function=copy2): d = copy(src, dst); os.remove(src); return d
def which(cmd, mode=1, path=None): return None
def get_terminal_size(fallback=(80, 24)):
    r = []
    for n, d in zip(("COLUMNS", "LINES"), fallback):
        try: v = int(os.environ[n])
        except (KeyError, ValueError): v = 0
        r.append(v if v > 0 else d)
    return os.terminal_size(r)
