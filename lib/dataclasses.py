import _rt
class _MT:
    def __repr__(self): return "<dataclasses._MISSING_TYPE object>"
MISSING = _MT()
class _KW: pass
KW_ONLY = _KW
class _DataclassParams:
    __slots__ = ("init", "repr", "eq", "order", "unsafe_hash", "frozen", "match_args", "kw_only", "slots", "weakref_slot")
    def __init__(self, *a):
        for n, v in zip(self.__slots__, a): setattr(self, n, v)
    def __repr__(self): return f"_DataclassParams({','.join([f'{n}={getattr(self, n)!r}' for n in self.__slots__])})"
class FrozenInstanceError(AttributeError): pass
class Field:
    def __init__(self, default, default_factory, init, repr, hash, compare, metadata, kw_only, doc):
        self.name = self.type = None; self.default = default; self.default_factory = default_factory; self.init = init; self.repr = repr; self.hash = hash; self.compare = compare; self.metadata = metadata or {}; self.kw_only = kw_only; self.doc = doc; self._kind = 0
    def __repr__(self): return f"Field(name={self.name!r},type={self.type!r},default={self.default!r},default_factory={self.default_factory!r},init={self.init!r},repr={self.repr!r},hash={self.hash!r},compare={self.compare!r},metadata={self.metadata!r},kw_only={self.kw_only!r})"
def field(*, default=MISSING, default_factory=MISSING, init=True, repr=True, hash=None, compare=True, metadata=None, kw_only=MISSING, doc=None):
    if default is not MISSING and default_factory is not MISSING: raise ValueError("cannot specify both default and default_factory")
    return Field(default, default_factory, init, repr, hash, compare, metadata, kw_only, doc)
class InitVar:
    def __init__(self, t): self.type = t
    def __class_getitem__(cls, t): return InitVar(t)
def dataclass(cls=None, /, *, init=True, repr=True, eq=True, order=False, unsafe_hash=False, frozen=False, match_args=True, kw_only=False, slots=False, weakref_slot=False):
    def wrap(c): return _process(c, init, repr, eq, order, unsafe_hash, frozen, match_args, kw_only, slots, weakref_slot)
    return wrap if cls is None else wrap(cls)
def _process(cls, init, repr_, eq, order, uhash, frozen, match_args, kw_only, slots, weakref_slot=False):
    fs = {}
    for b in reversed(cls.__mro__[1:]):
        if "__dataclass_fields__" in b.__dict__:
            fs.update(b.__dict__["__dataclass_fields__"]); p = b.__dict__["__dataclass_params__"]
            if frozen and not p.frozen: raise TypeError("cannot inherit frozen dataclass from a non-frozen one")
            if p.frozen and not frozen: raise TypeError("cannot inherit non-frozen dataclass from a frozen one")
    kwo = kw_only
    for n, t in cls.__annotations__.items():
        if t is KW_ONLY or t == "KW_ONLY": kwo = True; continue
        d = cls.__dict__.get(n, MISSING)
        if isinstance(d, Field):
            f = d
            if f.default is MISSING: delattr(cls, n)
            else: setattr(cls, n, f.default)
        else:
            f = field(default=d)
        if type(f.default) in (list, dict, set): raise ValueError(f"mutable default {type(f.default)} for field {n} is not allowed: use default_factory")
        f.name = n; f.type = t
        if f.kw_only is MISSING: f.kw_only = kwo
        if repr(getattr(t, "__origin__", t)) == "typing.ClassVar" or isinstance(t, str) and t.split("[")[0].endswith("ClassVar"): f._kind = 1
        elif isinstance(t, InitVar) or t is InitVar: f._kind = 2
        fs[n] = f
    cls.__dataclass_fields__ = fs; cls.__dataclass_params__ = _DataclassParams(init, repr_, eq, order, uhash, frozen, match_args, kw_only, slots, weakref_slot)
    allf = [f for f in fs.values() if f._kind != 1]; real = [f for f in allf if f._kind == 0]; ini = [f for f in allf if f.init]
    pos = [f for f in ini if not f.kw_only]; kws = [f for f in ini if f.kw_only]; seen = None
    for f in pos:
        if f.default is not MISSING or f.default_factory is not MISSING: seen = f.name
        elif seen: raise TypeError(f"non-default argument {f.name!r} follows default argument {seen!r}")
    if "__slots__" in cls.__dict__ and slots: raise TypeError(f"{cls.__name__} already specifies __slots__")
    own = cls.__dict__; name = cls.__name__; np = len(pos); setter = object.__setattr__ if frozen else setattr; ord_ = [(f, f.name, f._kind == 0) for f in allf]; post = hasattr(cls, "__post_init__"); simple = not kws and all(f._kind == 0 and f.init for f in allf)
    names = tuple([f.name for f in pos]); tail = [f for f in pos if f.default is not MISSING or f.default_factory is not MISSING]
    spec = names, tuple([f.default_factory if f.default is MISSING else f.default for f in tail]), frozen, tuple([f.default is MISSING for f in tail]), post
    if init:
        def __init__(self, /, *a, **k):
            if simple and _rt.fields_set(self, spec, *a, **k) is None: return
            v = dict(zip(names, a)); extra = []; todo = []; miss = []
            for n in k:
                if n in v: raise TypeError(f"{cls.__qualname__}.__init__() got multiple values for argument {n!r}")
                if n not in fs or not fs[n].init or fs[n]._kind == 1: raise TypeError(f"{cls.__qualname__}.__init__() got an unexpected keyword argument {n!r}")
            if len(a) > np:
                least = np - len(tail) + 1; many = f"from {least} to {np + 1}" if tail else np + 1
                raise TypeError(f"{cls.__qualname__}.__init__() takes {many} positional argument{'s' if np else ''} but {len(a) + 1} were given")
            for f, n, r in ord_:
                if n in v: x = v[n]
                elif n in k: x = k[n]
                elif f.default is not MISSING: x = f.default
                elif f.default_factory is not MISSING: x = MISSING
                else:
                    if f.init: miss.append(f)
                    continue
                todo.append((f, n, r, x))
            if miss:
                m = [f.name for f in miss if not f.kw_only]; kind = "positional" if m else "keyword-only"; m = m or [f.name for f in miss]
                raise TypeError(f"{cls.__qualname__}.__init__() missing {len(m)} required {kind} argument{'s' if len(m) > 1 else ''}: " + (" and ".join(map(repr, m)) if len(m) < 3 else ", ".join(map(repr, m[:-1])) + f", and {m[-1]!r}"))
            for f, n, r, x in todo:
                if x is MISSING: x = f.default_factory()
                if r: setter(self, n, x)
                else: extra.append(x)
            if post: self.__post_init__(*extra)
        if simple: _rt.fields_mark(__init__, 1, spec)
        cls.__init__ = __init__
    if repr_ and "__repr__" not in own:
        rs = [f.name for f in real if f.repr]
        def __repr__(self):
            if id(self) in _active: return "..."
            _active.add(id(self))
            try: return f"{type(self).__qualname__}({', '.join([f'{n}={getattr(self, n)!r}' for n in rs])})"
            finally: _active.discard(id(self))
        cls.__repr__ = __repr__
    cs = tuple([f.name for f in real if f.compare])
    def key(s): return _rt.fields_get(s, cs)
    if eq and "__eq__" not in own:
        def __eq__(self, o): return _rt.fields_eq(self, o, cs) if type(o) is type(self) else NotImplemented
        _rt.fields_mark(__eq__, 2, cs); cls.__eq__ = __eq__
    if order:
        def mk(op): return lambda self, o: op(key(self), key(o)) if type(o) is type(self) else NotImplemented
        for n, op in (("__lt__", lambda a, b: a < b), ("__le__", lambda a, b: a <= b), ("__gt__", lambda a, b: a > b), ("__ge__", lambda a, b: a >= b)):
            if n in own: raise TypeError(f"Cannot overwrite attribute {n} in class {name}. Consider using functools.total_ordering")
            setattr(cls, n, mk(op))
    hs = [f.name for f in real if (f.compare if f.hash is None else f.hash)]
    if uhash or eq and frozen and own.get("__hash__") is None: hs = tuple(hs); cls.__hash__ = lambda self: hash(_rt.fields_get(self, hs))
    elif eq and "__hash__" not in own: cls.__hash__ = None
    if frozen:
        def __setattr__(self, n, v): raise FrozenInstanceError(f"cannot assign to field {n!r}")
        def __delattr__(self, n): raise FrozenInstanceError(f"cannot delete field {n!r}")
        cls.__setattr__ = __setattr__; cls.__delattr__ = __delattr__
    if match_args and "__match_args__" not in own: cls.__match_args__ = names
    cls.__replace__ = lambda self, /, **ch: replace(self, **ch)
    if slots:
        ns = {k: v for k, v in cls.__dict__.items() if k not in fs and k not in ("__dict__", "__weakref__", "__abstractmethods__")}; inh = {s for b in cls.__mro__[1:] for s in b.__dict__.get("__slots__", ())}
        ns["__slots__"] = tuple([f.name for f in real if f.name not in inh]); ns["__qualname__"] = cls.__qualname__; cls = type(cls)(name, cls.__bases__, ns)
    return cls
_active = set()
def fields(c):
    try: return tuple([f for f in c.__dataclass_fields__.values() if f._kind == 0])
    except AttributeError: raise TypeError("must be called with a dataclass type or instance") from None
def is_dataclass(o): return hasattr(o if isinstance(o, type) else type(o), "__dataclass_fields__")
def _conv(v, f, df):
    if is_dataclass(v) and not isinstance(v, type): return df(v)
    if isinstance(v, tuple) and hasattr(v, "_fields"): return type(v)(*[_conv(x, f, df) for x in v])
    if isinstance(v, (list, tuple)): return type(v)([_conv(x, f, df) for x in v])
    if isinstance(v, dict): return {_conv(a, f, df): _conv(b, f, df) for a, b in v.items()}
    from copy import deepcopy
    return deepcopy(v)
def asdict(o, *, dict_factory=dict):
    if not is_dataclass(o) or isinstance(o, type): raise TypeError("asdict() should be called on dataclass instances")
    def go(x): return dict_factory([(f.name, _conv(getattr(x, f.name), None, go)) for f in fields(x)])
    return go(o)
def astuple(o, *, tuple_factory=tuple):
    def go(x): return tuple_factory([_conv(getattr(x, f.name), None, go) for f in fields(x)])
    return go(o)
def replace(o, /, **ch):
    for f in o.__dataclass_fields__.values():
        if f._kind == 1: continue
        if not f.init:
            if f.name in ch: raise TypeError(f"field {f.name} is declared with init=False, it cannot be specified with replace()")
            continue
        if f.name not in ch:
            if f._kind == 2 and f.default is MISSING: raise TypeError(f"InitVar {f.name!r} must be specified with replace()")
            ch[f.name] = getattr(o, f.name)
    return type(o)(**ch)
def make_dataclass(name, flds, *, bases=(), namespace=None, **k):
    ns = dict(namespace or {}); an = {}
    for f in flds:
        if isinstance(f, str): an[f] = object
        else:
            an[f[0]] = f[1]
            if len(f) > 2: ns[f[0]] = f[2]
    ns["__annotate__"] = lambda fmt: an
    return dataclass(type(name, bases, ns), **k)
