"""Abstract base classes. The runtime works out which methods of a class are abstract as it makes the class."""
import _rt
_token = 0; _busy = 0 # whether a check here is under way: typing asks that
def abstractmethod(funcobj, /): funcobj.__isabstractmethod__ = True; return funcobj
_SEQ = "\0sequence"; _MAP = "\0mapping"
class abstractclassmethod(classmethod):
    __isabstractmethod__ = True
    def __init__(self, callable, /): callable.__isabstractmethod__ = True; super().__init__(callable)
class abstractstaticmethod(staticmethod):
    __isabstractmethod__ = True
    def __init__(self, callable, /): callable.__isabstractmethod__ = True; super().__init__(callable)
class abstractproperty(property): __isabstractmethod__ = True
class ABCMeta(type):
    def __new__(mcls, name, bases, namespace, /, **kwargs):
        # what `match` takes the instances for
        f = namespace.pop("__abc_tpflags__", 0) if "__abc_tpflags__" in namespace else 0
        if f & 96 == 96: raise TypeError("__abc_tpflags__ cannot be both Py_TPFLAGS_SEQUENCE and Py_TPFLAGS_MAPPING")
        c = type.__new__(mcls, name, bases, namespace, **kwargs)
        if f: type.__setattr__(c, _SEQ if f & 32 else _MAP, True)
        c._abc_reg = c._abc_yes = c._abc_no = (); c._abc_at = 0; return c
    def register(cls, subclass):
        global _token
        if not isinstance(subclass, type): raise TypeError("Can only register classes")
        global _busy; _busy += 1
        try:
            if issubclass(subclass, cls): return subclass
            if issubclass(cls, subclass): raise RuntimeError("Refusing to create an inheritance cycle")
        finally: _busy -= 1
        cls._abc_reg += (_weak(subclass),); _token += 1
        if (f := cls.__flags__ & 96) and subclass.__module__ != "builtins": type.__setattr__(subclass, _SEQ if f == 32 else _MAP, True)
        return subclass
    def __instancecheck__(cls, instance, /):
        t = type(instance)
        try: c = instance.__class__
        except AttributeError: c = t
        global _busy; _busy += 1
        try: return cls.__subclasscheck__(c) or c is not t and cls.__subclasscheck__(t)
        finally: _busy -= 1
    def __subclasscheck__(cls, subclass, /):
        # what is known already: tables from the id of a class to a reference that does not keep it alive
        yes = cls._abc_yes
        if yes and (r := yes.get(id(subclass))) is not None and _of(r) is subclass: return True
        if cls._abc_at != _token: cls._abc_no = (); cls._abc_at = _token
        no = cls._abc_no
        if no and (r := no.get(id(subclass))) is not None and _of(r) is subclass: return False
        if not isinstance(subclass, type): raise TypeError("issubclass() arg 1 must be a class")
        global _busy; at = _token; _busy += 1
        try: ok = _check(cls, subclass)
        finally: _busy -= 1
        if ok:
            if cls._abc_yes == (): cls._abc_yes = {}
            cls._abc_yes[id(subclass)] = _weak(subclass)
        elif at == _token:
            if cls._abc_no == (): cls._abc_no = {}
            cls._abc_no[id(subclass)] = _weak(subclass)
        return ok
    def _dump_registry(cls, file=None):
        print(f"Class: {cls.__module__}.{cls.__qualname__}", file=file); print(f"Inv. counter: {_token}", file=file)
        print(f"_abc_registry: {set(map(_of, cls._abc_reg))!r}", file=file)
    def _abc_registry_clear(cls): cls._abc_reg = ()
    def _abc_caches_clear(cls): cls._abc_yes = cls._abc_no = ()
_weak = _rt.weak_new; _of = _rt.weak_get
def _check(cls, sub):
    r = cls.__subclasshook__(sub)
    if r is not NotImplemented:
        if r is not True and r is not False: raise AssertionError("__subclasshook__ must return either False, True, or NotImplemented")
        return r
    if type.__subclasscheck__(cls, sub): return True
    for r in cls._abc_reg:
        if (r := _of(r)) is not None and issubclass(sub, r): return True
    for c in type.__subclasses__(cls) if cls.__subclasses__ is type.__subclasses__ else cls.__subclasses__():
        if issubclass(sub, c): return True
    return False
class ABC(metaclass=ABCMeta): __slots__ = ()
def get_cache_token(): return _token
def update_abstractmethods(cls):
    if not hasattr(cls, "__abstractmethods__"): return cls
    a = [n for b in cls.__bases__ for n in getattr(b, "__abstractmethods__", ()) if getattr(getattr(cls, n, None), "__isabstractmethod__", False)]
    cls.__abstractmethods__ = frozenset(a + [n for n, v in cls.__dict__.items() if getattr(v, "__isabstractmethod__", False)]); return cls
