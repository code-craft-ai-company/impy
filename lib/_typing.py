"""Type parameters, type aliases and what the runtime needs for `def f[T]`, `class C[T]` and `type X = ...`. The rest is in
typing, which says so here when a program imports it: `_t` is that module then."""
import _rt
_t = None
__c__ = True
def _idfunc(x, /): return x
class NoDefaultType:
    __slots__ = (); __c__ = "NoDefaultType"
    def __new__(cls, *a, **k):
        if a or k: raise TypeError("NoDefaultType takes no arguments")
        return NoDefault
    def __repr__(self): return "typing.NoDefault"
    def __reduce__(self): return "NoDefault"
    def __init_subclass__(cls, **k): raise TypeError("type 'NoDefaultType' is not an acceptable base type")
NoDefault = object.__new__(NoDefaultType)
def _check(x, msg): return type(None) if x is None else _t._type_check(x, msg) if _t else x
class _const:
    """What `evaluate_bound` and the like give for a value that was there from the start."""
    __slots__ = ("_v",)
    def __init__(self, v): self._v = v
    def __call__(self, format, /):
        if format == 4: from annotationlib import type_repr; v = self._v; return "(" + ", ".join(map(type_repr, v)) + ")" if isinstance(v, tuple) else type_repr(v)
        return self._v
    def __repr__(self): return f"<constevaluator {self._v!r}>"
class _Param:
    __slots__ = ("__name__", "__module__", "_b", "_c", "_d", "evaluate_bound", "evaluate_constraints", "evaluate_default", "__covariant__", "__contravariant__", "__infer_variance__", "__dict__", "__weakref__")
    def _set(self, name, bound, default, covariant=False, contravariant=False, infer_variance=False, constraints=()):
        if not isinstance(name, str): raise TypeError(f"{type(self).__name__}() argument 'name' must be str, not {type(name).__name__}")
        if covariant and contravariant: raise ValueError("Bivariant types are not supported.")
        if infer_variance and (covariant or contravariant): raise ValueError("Variance cannot be specified with infer_variance.")
        self.__name__ = name; self._b = bound; self._c = constraints; self._d = default; self.__covariant__ = bool(covariant); self.__contravariant__ = bool(contravariant); self.__infer_variance__ = bool(infer_variance)
        self.evaluate_bound = None if bound is None else _const(bound); self.evaluate_constraints = _const(constraints) if constraints else None; self.evaluate_default = None if default is NoDefault else _const(default)
        self.__module__ = _rt.caller()
    def __init_subclass__(cls, **k):
        if cls.__mro__[1] is not _Param: raise TypeError(f"type 'typing.{cls.__mro__[1].__name__}' is not an acceptable base type")
    @property
    def __default__(self):
        if self._d is _none: self._d = self.evaluate_default(1)
        return self._d
    def has_default(self): return self.evaluate_default is not None
    def __repr__(self): return self.__name__ if self.__infer_variance__ else ("+" if self.__covariant__ else "-" if self.__contravariant__ else "~") + self.__name__
    def __or__(self, o): return _union((self, o))
    def __ror__(self, o): return _union((o, self))
    def __reduce__(self): return self.__name__
    def __mro_entries__(self, bases): raise TypeError(f"Cannot subclass an instance of {type(self).__name__}")
_none = object()
class TypeVar(_Param):
    __slots__ = (); __module__ = "typing"
    def __init__(self, name, *constraints, bound=None, default=NoDefault, covariant=False, contravariant=False, infer_variance=False):
        if covariant and contravariant: raise ValueError("Bivariant types are not supported.")
        if bound is not None: bound = _check(bound, "Bound must be a type.")
        if len(constraints) == 1: raise TypeError("A single constraint is not allowed")
        if constraints and bound is not None: raise TypeError("Constraints cannot be combined with bound=...")
        self._set(name, bound, default, covariant, contravariant, infer_variance, tuple([_check(c, "TypeVar(name, constraint, ...): constraints must be types.") for c in constraints]))
    @property
    def __bound__(self):
        if self._b is _none: self._b = self.evaluate_bound(1)
        return self._b
    @property
    def __constraints__(self):
        if self._c is _none: self._c = self.evaluate_constraints(1)
        return self._c
    def __typing_subst__(self, arg): return _t._typevar_subst(self, arg) if _t else arg
    def __typing_prepare_subst__(self, alias, args):
        i = alias.__parameters__.index(self); n = len(args)
        if i < n: return args
        if i == n and self.__default__ is not NoDefault: return (*args, self.__default__)
        raise TypeError(f"Too few arguments for {alias}; actual {n}, expected at least {i + 1}")
class _Attr:
    __slots__ = ("__origin__", "__weakref__"); __hash__ = None
    def __init__(self, o): self.__origin__ = o
    def __eq__(self, o): return self.__origin__ == o.__origin__ if type(o) is type(self) else NotImplemented
    def __mro_entries__(self, bases): raise TypeError(f"Cannot subclass an instance of {type(self).__name__}")
    def __init_subclass__(cls, **k):
        if cls.__mro__[1] is not _Attr: raise TypeError(f"type 'typing.{cls.__mro__[1].__name__}' is not an acceptable base type")
class ParamSpecArgs(_Attr):
    __slots__ = (); __module__ = "typing"
    def __repr__(self): o = self.__origin__; return f"{o.__name__}.args" if isinstance(o, ParamSpec) else f"{o!r}.args"
class ParamSpecKwargs(_Attr):
    __slots__ = (); __module__ = "typing"
    def __repr__(self): o = self.__origin__; return f"{o.__name__}.kwargs" if isinstance(o, ParamSpec) else f"{o!r}.kwargs"
class ParamSpec(_Param):
    __slots__ = (); __module__ = "typing"
    def __init__(self, name, *, bound=None, default=NoDefault, covariant=False, contravariant=False, infer_variance=False): self._set(name, bound, default, covariant, contravariant, infer_variance)
    @property
    def __bound__(self): return self._b
    @property
    def args(self): return ParamSpecArgs(self)
    @property
    def kwargs(self): return ParamSpecKwargs(self)
    def __typing_subst__(self, arg): return _t._paramspec_subst(self, arg) if _t else tuple(arg) if isinstance(arg, list) else arg
    def __typing_prepare_subst__(self, alias, args): return _t._paramspec_prepare_subst(self, alias, args) if _t else args
class TypeVarTuple(_Param):
    __slots__ = (); __module__ = "typing"
    def __init__(self, name, *, default=NoDefault, bound=None, covariant=False, contravariant=False, infer_variance=False): self._set(name, bound, default, covariant, contravariant, infer_variance)
    @property
    def __bound__(self): return self._b
    def __iter__(self): yield _t.Unpack[self] if _t else Unpacked(self)
    def __typing_subst__(self, arg): raise TypeError("Substitution of bare TypeVarTuple is not supported")
    def __typing_prepare_subst__(self, alias, args): return _t._typevartuple_prepare_subst(self, alias, args) if _t else args
class Unpacked:
    """`*Ts`, for as long as typing is not there."""
    __typing_is_unpacked_typevartuple__ = True
    def __init__(self, o): self.__origin__ = o; self.__args__ = self.__parameters__ = (o,)
    def __repr__(self): return f"typing.Unpack[{self.__origin__!r}]"
    def __eq__(self, o): return isinstance(o, Unpacked) and o.__origin__ == self.__origin__
    def __hash__(self): return hash(self.__origin__)
def _mk(cls, name, bound, constrained, default):
    t = cls(name, infer_variance=True); t.__module__ = _rt.caller() or "__main__"
    if bound is not None:
        if constrained: t.evaluate_constraints = bound; t._c = _none
        else: t.evaluate_bound = bound; t._b = _none
    if default is not None: t.evaluate_default = default; t._d = _none
    return t
def _mk_TypeVar(n, b, c, d): return _mk(TypeVar, n, b, c, d)
def _mk_TypeVarTuple(n, b, c, d): return _mk(TypeVarTuple, n, b, c, d)
def _mk_ParamSpec(n, b, c, d): return _mk(ParamSpec, n, b, c, d)
class TypeAliasType:
    __slots__ = ("__name__", "__qualname__", "__module__", "__type_params__", "evaluate_value", "_v", "__weakref__"); __module__ = "typing"
    def __init__(self, name, value, *, type_params=(), qualname=None):
        if not isinstance(name, str): raise TypeError(f"typealias() argument 'name' must be str, not {type(name).__name__}")
        if not isinstance(type_params, tuple): raise TypeError("type_params must be a tuple")
        if qualname is not None and not isinstance(qualname, str): raise TypeError("qualname must be a string")
        seen = False
        for p in type_params:
            if getattr(p, "__default__", NoDefault) is not NoDefault: seen = True
            elif seen: raise TypeError(f"non-default type parameter '{p!r}' follows default type parameter")
        o = object.__setattr__; o(self, "__name__", name); o(self, "__qualname__", qualname or name); o(self, "_v", value); o(self, "evaluate_value", _const(value)); o(self, "__type_params__", type_params); o(self, "__module__", _rt.caller())
    def __setattr__(self, n, v):
        if n != "__module__": raise AttributeError(f"attribute '{n}' of 'typing.TypeAliasType' objects is not writable" if n in ("__value__", "__parameters__", "evaluate_value") else "readonly attribute")
        object.__setattr__(self, n, v)
    def __init_subclass__(cls, **k): raise TypeError("type 'typing.TypeAliasType' is not an acceptable base type")
    @property
    def __value__(self):
        if self._v is _none: object.__setattr__(self, "_v", self.evaluate_value(1))
        return self._v
    @property
    def __parameters__(self): return tuple([x for p in self.__type_params__ for x in (p if isinstance(p, TypeVarTuple) else (p,))])
    def __repr__(self): return self.__qualname__
    def __reduce__(self): return self.__qualname__
    def __getitem__(self, a):
        if not self.__type_params__: raise TypeError("Only generic type aliases are subscriptable")
        return _Alias(self, a)
    def __iter__(self): yield _t.Unpack[self] if _t else next(iter(_Alias(self, ())))
    def __or__(self, o): return _union((self, o))
    def __ror__(self, o): return _union((o, self))
    def __call__(self, *a, **k): raise TypeError("'typing.TypeAliasType' object is not callable")
def _mk_alias(name, thunk, params, module, qualname): t = TypeAliasType(name, None, type_params=params, qualname=qualname); o = object.__setattr__; o(t, "_v", _none); o(t, "evaluate_value", thunk); o(t, "__module__", module); return t
class Generic:
    __slots__ = (); __module__ = "typing"; _is_protocol = False
    def __class_getitem__(cls, a):
        if _t: return _t._generic_class_getitem(cls, a)
        if cls is Generic:
            for x in a if isinstance(a, tuple) else (a,):
                if not isinstance(x, (_Param, Unpacked)): raise TypeError("Parameters to Generic[...] must all be type variables or parameter specification variables.")
        return _Alias(cls, a)
    def __init_subclass__(cls, *a, **k):
        if _t: return _t._generic_init_subclass(cls, *a, **k)
        super().__init_subclass__(*a, **k); cls.__parameters__ = _parameters(cls.__dict__.get("__orig_bases__", ()))
def _generic(params):
    params = tuple([next(iter(p)) if isinstance(p, TypeVarTuple) else p for p in params]); return _t._GenericAlias(Generic, params) if _t else _Alias(Generic, params)
# ---- what a generic alias and a union do
_Alias = type(list[int]); Union = type(int | str)
def _parameters(args):
    p = []
    for t in args:
        if isinstance(t, type): continue
        if hasattr(t, "__typing_subst__"): new = (t,)
        else:
            new = getattr(t, "__parameters__", None)
            if new is None and isinstance(t, (tuple, list)): new = _parameters(t)
            if not isinstance(new, tuple): continue
        for x in new:
            if not any([x is y for y in p]): p.append(x)
    return tuple(p)
def _unpack(args):
    r = []
    for x in args if isinstance(args, tuple) else (args,):
        u = None if isinstance(x, type) else getattr(x, "__typing_unpacked_tuple_args__", None)
        if u is not None and not (u and u[-1] is ...): r.extend(u)
        else: r.append(x)
    return tuple(r)
def _subs(self, args, params, item, ready=False):
    n = len(params)
    if not n: raise TypeError(f"{self!r} is not a generic class")
    if not ready:
        item = _unpack(item)
        for p in params:
            f = getattr(p, "__typing_prepare_subst__", None)
            if f is not None: item = f(self, item); item = item if isinstance(item, tuple) else (item,)
        if len(item) != n: raise TypeError(f"Too {'many' if len(item) > n else 'few'} arguments for {self!r}; actual {len(item)}, expected {n}")
    def value(p):
        for i, q in enumerate(params):
            if q is p: return item[i]
        raise TypeError(f"argument {p!r} with __typing_subst__ was not found in __parameters__")
    out = []
    for a in args:
        if isinstance(a, type): out.append(a); continue
        if isinstance(a, (tuple, list)): r = _subs(self, a, params, item, True); out.append(list(r) if isinstance(a, list) else r); continue
        star = getattr(a, "__typing_is_unpacked_typevartuple__", False) is True; f = getattr(a, "__typing_subst__", None)
        if f is not None: r = f(value(a))
        else:
            r = a; sub = getattr(a, "__parameters__", None)
            if isinstance(sub, tuple) and sub:
                l = []
                for p in sub: v = value(p); l.extend(v) if isinstance(v, tuple) and isinstance(p, TypeVarTuple) else l.append(v)
                r = a[tuple(l)]
        if star:
            if not isinstance(r, tuple): raise TypeError(f"expected __typing_subst__ of {type(a).__name__} objects to return a tuple, not {type(r).__name__}")
            out.extend(r)
        else: out.append(r)
    return tuple(out)
def _union(args):
    msg = "Union[arg, ...]: each arg must be a type."; u = no = _none
    for x in args if isinstance(args, tuple) else (args,):
        if x is None: x = type(None)
        elif not isinstance(x, (type, _Alias, Union)) and _t: x = _t._type_check(x, msg)
        u = x if u is no else _rt.union(u, x)
    if u is no: raise TypeError("Cannot take a Union of no types.")
    return u
def _either(a, b):
    if not _t and any([isinstance(x, str) for x in (a, b)]): import typing
    try: return _union((a, b))
    except TypeError: return NotImplemented
def _define():
    put = _rt.class_put; A = _Alias; own = _rt.inst_dict
    def params(self):
        if type(self) is not _Alias and type(self) is not Union: return _parameters(self.__args__)
        d = own(self); p = d.get("__parameters__") # as they were at first
        if p is None: p = d["__parameters__"] = _parameters(self.__args__)
        return p
    def getitem(self, item):
        r = _Alias(self.__origin__, _subs(self, self.__args__, self.__parameters__, item))
        if self.__unpacked__: own(r)["__unpacked__"] = True
        return r
    def fetch(self, n):
        if n == "__unpacked__": return False
        if n in ("__bases__", "__copy__", "__deepcopy__", "__origin__", "__args__"): raise AttributeError(f"'types.GenericAlias' object has no attribute '{n}'")
        return getattr(self.__origin__, n)
    def each(self): r = _Alias(self.__origin__, self.__args__); own(r)["__unpacked__"] = True; yield r
    def unpacked(self): return self.__args__ if self.__unpacked__ and self.__origin__ is tuple else None
    def entries(self, bases): return (self.__origin__,)
    def inst(self, x): raise TypeError("isinstance() argument 2 cannot be a parameterized generic")
    def sub(self, x): raise TypeError("issubclass() argument 2 cannot be a parameterized generic")
    def reduce(self): return (next, (iter(_Alias(self.__origin__, self.__args__)),)) if self.__unpacked__ else (type(self), (self.__origin__, self.__args__))
    def alldir(self): return sorted({*dir(self.__origin__), "__origin__", "__args__", "__parameters__", "__mro_entries__", "__reduce_ex__", "__reduce__", "__unpacked__", "__typing_unpacked_tuple_args__"})
    for n, f in (("__parameters__", property(params)), ("__getitem__", getitem), ("__getattr__", fetch), ("__iter__", each), ("__typing_unpacked_tuple_args__", property(unpacked)), ("__mro_entries__", entries), ("__instancecheck__", inst), ("__subclasscheck__", sub), ("__reduce__", reduce), ("__dir__", alldir), ("__module__", "types")): put(A, n, f)
    def ugetitem(self, item): return _union(_subs(self, self.__args__, self.__parameters__, item))
    def uor(self, o): return _either(self, o)
    def uror(self, o): return _either(o, self)
    def uentries(self, bases): raise TypeError(f"Cannot subclass {self!r}")
    def name(self): return "Union"
    def final(cls, **k): raise TypeError("type 'typing.Union' is not an acceptable base type")
    for n, f in (("__parameters__", property(params)), ("__getitem__", ugetitem), ("__mro_entries__", uentries), ("__module__", "typing"), ("__c__", "typing.Union"), ("__iter__", None), ("__or__", uor), ("__ror__", uror), ("__init_subclass__", classmethod(final)), ("__origin__", property(lambda self: Union)), ("__name__", property(name)), ("__qualname__", property(name)), ("__class_getitem__", classmethod(lambda cls, a: _union(a)))): put(Union, n, f)
_define()
