_subs = {}
def abstractmethod(f): f.__isabstractmethod__ = True; return f
class abstractproperty(property): pass
class ABCMeta(type):
    def __new__(m, name, bases, ns, /, **k): c = type.__new__(m, name, bases, ns, **k); c._abc_reg = []; [_subs.setdefault(b, []).append(c) for b in c.__mro__[1:]]; return c
    def register(cls, sub): cls._abc_reg.append(sub); return sub
    def __instancecheck__(cls, x): return type.__instancecheck__(cls, x) or cls.__subclasscheck__(type(x))
    def __subclasscheck__(cls, sub):
        if type.__subclasscheck__(cls, sub): return True
        h = getattr(cls, "__subclasshook__", None)
        if h is not None and (r := h(sub)) is not NotImplemented: return r
        for c in (cls, *_subs.get(cls, ())):
            for r in c.__dict__.get("_abc_reg", ()):
                if issubclass(sub, r): return True
        return False
class ABC(metaclass=ABCMeta): __slots__ = ()
def get_cache_token(): return 0
def update_abstractmethods(c): return c
