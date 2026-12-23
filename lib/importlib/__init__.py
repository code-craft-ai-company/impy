"""importlib for programs whose modules are compiled with them: a module is there only if the program imports it somewhere or
`impy -m` names it."""
import sys
_import = __import__
def import_module(name, package=None):
    if name[:1] == ".":
        if not package: raise TypeError(f"the 'package' argument is required to perform a relative import for {name!r}")
        n = len(name) - len(name.lstrip(".")); p = package.split(".")
        if n > len(p): raise ImportError("attempted relative import beyond top-level package")
        name = ".".join(p[:len(p) - n + 1] + ([name[n:]] if name[n:] else []))
    return _import(name)
def __import__(name, globals=None, locals=None, fromlist=(), level=0):
    if level: name = "." * level + name
    m = import_module(name, (globals or {}).get("__package__")); return m if fromlist else sys.modules[m.__name__.partition(".")[0]]
def reload(module): raise NotImplementedError("Impy cannot import a module again")
def invalidate_caches(): pass
