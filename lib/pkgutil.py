"""The part of pkgutil that has a use where every module is compiled with the program."""
import sys, importlib
def resolve_name(name):
    if not isinstance(name, str): raise TypeError(f"expected str, not {type(name).__name__}")
    p, c, q = name.partition(":")
    ok = all(x.isidentifier() for x in p.split(".")) and all(x.isidentifier() for x in q.split(".") if q)
    if not ok: raise ValueError(f"invalid format: {name!r}")
    if c: r = importlib.import_module(p); parts = q.split(".") if q else []
    else:
        parts = p.split("."); n = parts.pop(0); r = importlib.import_module(n)
        while parts:
            try: r = importlib.import_module(f"{n}.{parts[0]}"); n = f"{n}.{parts.pop(0)}"
            except ImportError: break
    for x in parts: r = getattr(r, x)
    return r
def extend_path(path, name): return path
def get_data(package, resource): raise NotImplementedError("pkgutil.get_data() is not supported by Impy")
def iter_modules(path=None, prefix=""): return iter(())
walk_packages = iter_modules
