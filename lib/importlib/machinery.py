"""The part of importlib.machinery that has a meaning where every module is compiled with the program."""
SOURCE_SUFFIXES = [".py"]; BYTECODE_SUFFIXES = []; EXTENSION_SUFFIXES = []
def all_suffixes(): return SOURCE_SUFFIXES + BYTECODE_SUFFIXES + EXTENSION_SUFFIXES
class ModuleSpec:
    """The specification for a module, used for loading."""
    def __init__(self, name, loader, *, origin=None, loader_state=None, is_package=None):
        self.name = name; self.loader = loader; self.origin = origin; self.loader_state = loader_state; self.submodule_search_locations = [] if is_package else None
        self._set_fileattr = False; self._cached = None; self._uninitialized_submodules = []
    def __repr__(self):
        a = [f"name={self.name!r}", f"loader={self.loader!r}"]
        if self.origin is not None: a.append(f"origin={self.origin!r}")
        if self.submodule_search_locations is not None: a.append(f"submodule_search_locations={self.submodule_search_locations}")
        return f"{self.__class__.__name__}({', '.join(a)})"
    def __eq__(self, other):
        try: return self.name == other.name and self.loader == other.loader and self.origin == other.origin and self.submodule_search_locations == other.submodule_search_locations and self.cached == other.cached and self.has_location == other.has_location
        except AttributeError: return NotImplemented
    __hash__ = None
    @property
    def cached(self): return self._cached
    @cached.setter
    def cached(self, v): self._cached = v
    @property
    def parent(self): return self.name.rpartition(".")[0] if self.submodule_search_locations is None else self.name
    @property
    def has_location(self): return self._set_fileattr
    @has_location.setter
    def has_location(self, v): self._set_fileattr = bool(v)
