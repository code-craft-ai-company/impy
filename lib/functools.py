WRAPPER_ASSIGNMENTS = ("__module__", "__name__", "__qualname__", "__doc__", "__annotate__", "__type_params__"); WRAPPER_UPDATES = ("__dict__",)
def update_wrapper(w, f, assigned=WRAPPER_ASSIGNMENTS, updated=WRAPPER_UPDATES):
    for a in assigned:
        try: setattr(w, a, getattr(f, a))
        except AttributeError: pass
    for k, v in getattr(f, "__dict__", {}).items(): setattr(w, k, v)
    w.__wrapped__ = f; return w
def wraps(f, assigned=WRAPPER_ASSIGNMENTS, updated=WRAPPER_UPDATES): return lambda w: update_wrapper(w, f, assigned, updated)
_missing = object()
def reduce(f, it, initial=_missing, /):
    it = iter(it)
    if initial is _missing:
        try: initial = next(it)
        except StopIteration: raise TypeError("reduce() of empty iterable with no initial value") from None
    for x in it: initial = f(initial, x)
    return initial
class _PH:
    def __repr__(self): return "functools.Placeholder"
Placeholder = _PH()
class partial:
    def __new__(cls, func, /, *a, **k):
        if not callable(func): raise TypeError("the first argument must be callable")
        s = super().__new__(cls)
        if isinstance(func, partial): a = _fill(func.args, a); k = {**func.keywords, **k}; func = func.func
        s.func = func; s.args = tuple(a); s.keywords = k; return s
    def __call__(self, /, *a, **k): return self.func(*_fill(self.args, a), **{**self.keywords, **k})
    def __repr__(self): return "functools.partial(" + ", ".join([repr(self.func), *map(repr, self.args), *(f"{k}={v!r}" for k, v in self.keywords.items())]) + ")"
    def __get__(self, o, t=None): return self if o is None else lambda *a, **k: self(o, *a, **k)
def _fill(have, a):
    if Placeholder not in have: return (*have, *a)
    a = list(a); n = have.count(Placeholder)
    if len(a) < n: raise TypeError("missing positional arguments in 'partial' call; expected at least %d, got %d" % (n, len(a)))
    return (*[a.pop(0) if x is Placeholder else x for x in have], *a)
class partialmethod:
    def __init__(self, func, /, *a, **k): self.func = func; self.args = a; self.keywords = k
    def __get__(self, o, t=None): f = self.func.__get__(o, t); return partial(f, *self.args, **self.keywords)
class _CacheInfo(tuple):
    hits = property(lambda s: s[0]); misses = property(lambda s: s[1]); maxsize = property(lambda s: s[2]); currsize = property(lambda s: s[3])
    def __repr__(self): return "CacheInfo(hits=%r, misses=%r, maxsize=%r, currsize=%r)" % tuple(self)
def lru_cache(maxsize=128, typed=False):
    if callable(maxsize): return lru_cache(128)(maxsize)
    def deco(f):
        d = {}; hits = misses = 0
        def w(*a, **k):
            nonlocal hits, misses
            key = a if not k else (*a, _missing, *k.items())
            if typed: key = (key, *map(type, a))
            r = d.get(key, _missing)
            if r is not _missing:
                hits += 1
                if maxsize is not None: del d[key]; d[key] = r
                return r
            misses += 1; r = f(*a, **k)
            if maxsize != 0:
                if maxsize is not None and len(d) >= maxsize: del d[next(iter(d))]
                d[key] = r
            return r
        def clear(): nonlocal hits, misses; d.clear(); hits = misses = 0
        w.cache_info = lambda: _CacheInfo((hits, misses, maxsize, len(d))); w.cache_clear = clear; w.cache_parameters = lambda: {"maxsize": maxsize, "typed": typed}
        return update_wrapper(w, f)
    return deco
def cache(f): return lru_cache(None)(f)
class cached_property:
    def __init__(self, f): self.func = f; self.__doc__ = f.__doc__; self.attrname = None
    def __set_name__(self, o, n): self.attrname = n
    def __get__(self, o, t=None):
        if o is None: return self
        v = self.func(o); setattr(o, self.attrname, v); return v
def total_ordering(c):
    d = c.__dict__
    def neg(f): return lambda a, b: r if (r := f(a, b)) is NotImplemented else not r
    if "__lt__" in d: lt = c.__lt__; t = {"__gt__": lambda a, b: r if (r := lt(a, b)) is NotImplemented else not r and a != b, "__le__": lambda a, b: r if (r := lt(a, b)) is NotImplemented else r or a == b, "__ge__": neg(lt)}
    elif "__le__" in d: le = c.__le__; t = {"__ge__": lambda a, b: r if (r := le(a, b)) is NotImplemented else not r or a == b, "__lt__": lambda a, b: r if (r := le(a, b)) is NotImplemented else r and a != b, "__gt__": neg(le)}
    elif "__gt__" in d: gt = c.__gt__; t = {"__lt__": lambda a, b: r if (r := gt(a, b)) is NotImplemented else not r and a != b, "__ge__": lambda a, b: r if (r := gt(a, b)) is NotImplemented else r or a == b, "__le__": neg(gt)}
    elif "__ge__" in d: ge = c.__ge__; t = {"__le__": lambda a, b: r if (r := ge(a, b)) is NotImplemented else not r or a == b, "__gt__": lambda a, b: r if (r := ge(a, b)) is NotImplemented else r and a != b, "__lt__": neg(ge)}
    else: raise ValueError("must define at least one ordering operation: < > <= >=")
    for k, v in t.items():
        if k not in d: setattr(c, k, v)
    return c
def cmp_to_key(f):
    class K:
        def __init__(self, o): self.obj = o
        def __lt__(self, o): return f(self.obj, o.obj) < 0
        def __gt__(self, o): return f(self.obj, o.obj) > 0
        def __eq__(self, o): return f(self.obj, o.obj) == 0
        def __le__(self, o): return f(self.obj, o.obj) <= 0
        def __ge__(self, o): return f(self.obj, o.obj) >= 0
    return K
def singledispatch(f):
    reg = {object: f}
    def dispatch(t):
        for c in t.__mro__:
            if c in reg: return reg[c]
        for c in reg:
            if c is not object and issubclass(t, c): return reg[c]
        return f
    def register(c, g=None):
        if g is None:
            if not isinstance(c, type) and callable(c): g = c; c = next(iter(g.__annotations__.values()))
            else: return lambda g: register(c, g)
        for x in getattr(c, "__args__", (c,)): reg[x] = g
        return g
    def w(*a, **k):
        if not a: raise TypeError(f"{f.__name__} requires at least 1 positional argument")
        return dispatch(type(a[0]))(*a, **k)
    w.register = register; w.dispatch = dispatch; w.registry = reg
    return update_wrapper(w, f)
class singledispatchmethod:
    def __init__(self, f): self.dispatcher = singledispatch(f); self.func = f
    def register(self, c, m=None): return self.dispatcher.register(c, m)
    def __get__(self, o, t=None): return lambda *a, **k: self.dispatcher.dispatch(type(a[0])).__get__(o, t)(*a, **k)
