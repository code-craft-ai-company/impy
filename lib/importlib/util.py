"""What importlib.util can do where every module is compiled with the program."""
import sys
MAGIC_NUMBER = b"Impy"
def cache_from_source(path, debug_override=None, *, optimization=None): raise NotImplementedError("sys.implementation.cache_tag is None")
source_from_cache = cache_from_source
def resolve_name(name, package):
    if not name.startswith("."): return name
    if not package: raise ImportError(f"no package specified for {name!r} (required for relative module names)")
    n = len(name) - len(name.lstrip(".")); p = package.rsplit(".", n - 1)
    if len(p) < n: raise ImportError("attempted relative import beyond top-level package")
    return f"{p[0]}.{name[n:]}" if name[n:] else p[0]
def find_spec(name, package=None):
    m = sys.modules.get(resolve_name(name, package)); return m and getattr(m, "__spec__", None)
def module_from_spec(spec): raise NotImplementedError("importlib.util.module_from_spec() is not supported by Impy")
spec_from_file_location = spec_from_loader = module_from_spec
