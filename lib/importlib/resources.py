"""importlib.resources for packages of the program itself, whose other files are read from where the package is."""
import contextlib, pathlib, sys
def files(anchor=None):
    if anchor is None: anchor = sys._getframe(1).f_globals["__name__"]
    if isinstance(anchor, str): from . import import_module; anchor = import_module(anchor)
    return pathlib.Path(anchor.__file__).parent
@contextlib.contextmanager
def as_file(path): yield path
def _at(anchor, names): return files(anchor).joinpath(*names)
def open_binary(anchor, *path_names): return _at(anchor, path_names).open("rb")
def open_text(anchor, *path_names, encoding="utf-8", errors="strict"): return _at(anchor, path_names).open("r", encoding=encoding, errors=errors)
def read_binary(anchor, *path_names): return _at(anchor, path_names).read_bytes()
def read_text(anchor, *path_names, encoding="utf-8", errors="strict"): return _at(anchor, path_names).read_text(encoding, errors)
def path(anchor, *path_names): return as_file(_at(anchor, path_names))
def is_resource(anchor, *path_names): return _at(anchor, path_names).is_file()
def contents(anchor, *path_names): return (p.name for p in _at(anchor, path_names).iterdir())
