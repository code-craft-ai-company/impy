"""Type-parameter objects behind `def f[T]`, `class C[T]` and `type X = ...`."""
import _rt
class NoDefaultType:
    def __repr__(self): return "typing.NoDefault"
NoDefault = NoDefaultType()
class _Param:
    def __init__(self, name, *constraints, bound=None, default=NoDefault, covariant=False, contravariant=False, infer_variance=False):
        self.__name__ = name; self._c = constraints; self._b = bound; self._d = default
        self.__covariant__ = covariant; self.__contravariant__ = contravariant; self.__infer_variance__ = infer_variance
        self.evaluate_bound = self.evaluate_constraints = self.evaluate_default = None; self.__module__ = "__main__"
    @property
    def __bound__(self):
        if self.evaluate_bound: self._b = self.evaluate_bound(1); self.evaluate_bound = None
        return self._b
    @property
    def __constraints__(self):
        if self.evaluate_constraints: self._c = self.evaluate_constraints(1); self.evaluate_constraints = None
        return self._c
    @property
    def __default__(self):
        if self.evaluate_default: self._d = self.evaluate_default(1); self.evaluate_default = None
        return self._d
    def has_default(self): return self.evaluate_default is not None or self._d is not NoDefault
    def __repr__(self): return self.__name__ if self.__infer_variance__ else ("+" if self.__covariant__ else "-" if self.__contravariant__ else "~") + self.__name__
    def __or__(self, o): return _rt.union(self, o)
    def __ror__(self, o): return _rt.union(o, self)
    def __hash__(self): return id(self)
class TypeVar(_Param): pass
class ParamSpec(_Param):
    @property
    def args(self): return _PSAttr(self, "args")
    @property
    def kwargs(self): return _PSAttr(self, "kwargs")
class _PSAttr:
    def __init__(self, o, k): self.__origin__ = o; self._k = k
    def __repr__(self): return f"{self.__origin__.__name__}.{self._k}"
class TypeVarTuple(_Param):
    def __repr__(self): return self.__name__
    def __iter__(self): yield Unpacked(self)
class Unpacked:
    def __init__(self, o): self.__origin__ = o
    def __repr__(self): return f"typing.Unpack[{self.__origin__!r}]"
    def __eq__(self, o): return isinstance(o, Unpacked) and o.__origin__ == self.__origin__
    def __hash__(self): return hash(self.__origin__)
def _mk(cls, name, bound, constrained, default):
    t = cls(name, infer_variance=True)
    if bound is not None:
        if constrained: t.evaluate_constraints = bound
        else: t.evaluate_bound = bound
    t.evaluate_default = default
    return t
def _mk_TypeVar(n, b, c, d): return _mk(TypeVar, n, b, c, d)
def _mk_TypeVarTuple(n, b, c, d): return _mk(TypeVarTuple, n, b, c, d)
def _mk_ParamSpec(n, b, c, d): return _mk(ParamSpec, n, b, c, d)
class TypeAliasType:
    def __init__(self, name, value, *, type_params=()): self.__name__ = name; self._v = value; self.evaluate_value = None; self.__type_params__ = type_params; self.__module__ = "__main__"
    @property
    def __value__(self):
        if self.evaluate_value: self._v = self.evaluate_value(1); self.evaluate_value = None
        return self._v
    @property
    def __parameters__(self): return self.__type_params__
    def __repr__(self): return self.__name__
    def __getitem__(self, a):
        if not self.__type_params__: raise TypeError("Only generic type aliases are subscriptable")
        return _rt.alias(self, a)
    def __or__(self, o): return _rt.union(self, o)
    def __ror__(self, o): return _rt.union(o, self)
def _mk_alias(name, thunk, params, module): t = TypeAliasType(name, None, type_params=params); t.evaluate_value = thunk; t.__module__ = module; return t
class Generic:
    def __class_getitem__(cls, a):
        if cls is Generic:
            a = a if isinstance(a, tuple) else (a,)
            for x in a:
                if not isinstance(x, (_Param, Unpacked)): raise TypeError("Parameters to Generic[...] must all be type variables or parameter specification variables.")
        return _rt.alias(cls, a)
    def __init_subclass__(cls, **k):
        super().__init_subclass__(**k); p = []
        for b in getattr(cls, "__orig_bases__", ()):
            for x in getattr(b, "__parameters__", ()):
                if x not in p: p.append(x)
        cls.__parameters__ = tuple(p)
Generic.__module__ = "typing"
def _generic(params): return Generic[tuple(Unpacked(p) if isinstance(p, TypeVarTuple) else p for p in params)]
