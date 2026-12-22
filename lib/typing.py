from _typing import *
from _typing import Generic, TypeVar, TypeVarTuple, ParamSpec, TypeAliasType, NoDefault, _Param, Unpacked
import _rt, collections.abc as _abc
TYPE_CHECKING = False
class _Special:
    def __init__(self, name, origin=None): self._name = name; self.__origin__ = origin
    def __repr__(self): return "typing." + self._name
    def __getitem__(self, a): return _Sub(self, a if isinstance(a, tuple) else (a,))
    def __or__(self, o): return _rt.union(self, o)
    def __ror__(self, o): return _rt.union(o, self)
    def __call__(self, *a, **k):
        if self.__origin__ is None: raise TypeError(f"Cannot instantiate {self!r}")
        return self.__origin__(*a, **k)
    def __instancecheck__(self, x): return isinstance(x, self.__origin__)
    def __mro_entries__(self, b): return (self.__origin__,) if self.__origin__ else ()
def _name(a): return a.__name__ if isinstance(a, type) and a.__module__ == "builtins" else f"{a.__module__}.{a.__qualname__}" if isinstance(a, type) else "..." if a is ... else "[" + ", ".join(map(_name, a)) + "]" if isinstance(a, list) else repr(a)
class _Sub:
    def __init__(self, s, a): self._s = s; self.__args__ = a; self.__origin__ = s.__origin__ or s; self.__parameters__ = tuple(x for x in a if isinstance(x, _Param))
    def __repr__(self): return f"{self._s!r}[{', '.join(map(_name, self.__args__))}]"
    def __or__(self, o): return _rt.union(self, o)
    def __ror__(self, o): return _rt.union(o, self)
    def __getitem__(self, a): return _Sub(self._s, a if isinstance(a, tuple) else (a,))
    def __eq__(self, o): return isinstance(o, _Sub) and o._s is self._s and o.__args__ == self.__args__
    def __hash__(self): return hash((id(self._s), self.__args__))
    def __call__(self, *a, **k): return self.__origin__(*a, **k)
    def __mro_entries__(self, b): return self._s.__mro_entries__(b)
class _Union:
    def __getitem__(self, a):
        a = a if isinstance(a, tuple) else (a,); u = a[0]
        for x in a[1:]: u = _rt.union(u, x)
        return u
class _Optional:
    def __getitem__(self, a): return _rt.union(a, None)
Union = _Union(); Optional = _Optional()
Any = _Special("Any"); NoReturn = _Special("NoReturn"); Never = _Special("Never"); Self = _Special("Self"); LiteralString = _Special("LiteralString"); Literal = _Special("Literal"); Final = _Special("Final"); ClassVar = _Special("ClassVar"); Annotated = _Special("Annotated"); TypeAlias = _Special("TypeAlias"); Concatenate = _Special("Concatenate"); TypeGuard = _Special("TypeGuard"); TypeIs = _Special("TypeIs"); Required = _Special("Required"); NotRequired = _Special("NotRequired"); ReadOnly = _Special("ReadOnly"); Unpack = _Special("Unpack"); TypeForm = _Special("TypeForm")
List = _Special("List", list); Dict = _Special("Dict", dict); Set = _Special("Set", set); FrozenSet = _Special("FrozenSet", frozenset); Tuple = _Special("Tuple", tuple); Type = _Special("Type", type)
Callable = _Special("Callable", _abc.Callable); Iterable = _Special("Iterable", _abc.Iterable); Iterator = _Special("Iterator", _abc.Iterator); Sequence = _Special("Sequence", _abc.Sequence); Mapping = _Special("Mapping", _abc.Mapping); MutableMapping = _Special("MutableMapping", _abc.MutableMapping); MutableSequence = _Special("MutableSequence", _abc.MutableSequence); Generator = _Special("Generator", _abc.Generator); Awaitable = _Special("Awaitable", _abc.Awaitable); Coroutine = _Special("Coroutine", _abc.Coroutine); AsyncIterator = _Special("AsyncIterator", _abc.AsyncIterator); AsyncIterable = _Special("AsyncIterable", _abc.AsyncIterable); AsyncGenerator = _Special("AsyncGenerator", _abc.AsyncGenerator); Hashable = _Special("Hashable", _abc.Hashable); Sized = _Special("Sized", _abc.Sized); Collection = _Special("Collection", _abc.Collection)
Text = str; AnyStr = TypeVar("AnyStr", bytes, str)
def _members(c): return {n for b in c.__mro__ if getattr(b, "_is_protocol", False) and b is not Protocol for n in [*b.__dict__, *b.__dict__.get("__annotations__", {})] if n not in _skip}
_skip = {"__module__", "__qualname__", "__doc__", "__annotations__", "__annotate__", "__orig_bases__", "__parameters__", "_is_protocol", "_is_runtime", "__abstractmethods__", "__type_params__", "__init__", "__hash__", "__dict__", "\0typelike"}
class _ProtoMeta(type):
    def __instancecheck__(cls, x):
        if not cls.__dict__.get("_is_protocol"): return type.__instancecheck__(cls, x)
        if not cls.__dict__.get("_is_runtime"): raise TypeError("Instance and class checks can only be used with @runtime_checkable protocols")
        return type.__instancecheck__(cls, x) or all(hasattr(x, n) for n in _members(cls))
class Protocol(metaclass=_ProtoMeta):
    _is_protocol = True
    def __init_subclass__(cls, **k): super().__init_subclass__(**k); cls._is_protocol = Protocol in cls.__bases__ or any(getattr(b, "__origin__", None) is Protocol for b in cls.__dict__.get("__orig_bases__", ()))
    def __class_getitem__(cls, a): return _rt.alias(cls, a)
def runtime_checkable(c): c._is_runtime = True; return c
def cast(t, v): return v
def overload(f): return f
def final(f): f.__final__ = True; return f
def override(f): f.__override__ = True; return f
def no_type_check(f): return f
def dataclass_transform(**k): return lambda f: f
def disjoint_base(c): return c
def assert_never(x): raise AssertionError(f"Expected code to be unreachable, but got: {x!r}")
def assert_type(v, t): return v
def reveal_type(v): print("Runtime type is", repr(type(v).__name__)); return v
def get_origin(t): return getattr(t, "__origin__", None)
def get_args(t): return getattr(t, "__args__", ())
def get_type_hints(o, *a, **k):
    if isinstance(o, type):
        d = {}
        for c in reversed(o.__mro__): d.update(c.__dict__.get("__annotations__", None) or getattr(c, "__annotations__", {}) if c is not object else {})
        return d
    return dict(o.__annotations__)
def NewType(n, t):
    class _N:
        __supertype__ = t; __name__ = n
        def __call__(self, x): return x
        def __repr__(self): return "__main__." + n
        def __or__(self, o): return _rt.union(self, o)
    return _N()
def NamedTuple(name, fields): from collections import namedtuple; c = namedtuple(name, [f for f, _ in fields]); c.__annotations__ = dict(fields); return c
class _NTMeta(type):
    def __new__(m, name, bases, ns, **k):
        if "_root" in ns: return type.__new__(m, name, (), {})
        from collections import namedtuple
        f = ns.pop("__annotate__", None); an = f(1) if f else {}; d = [ns.pop(n) for n in an if n in ns]
        c = namedtuple(name, list(an), defaults=d); c.__annotations__ = an
        for a, b in ns.items():
            if a not in ("__qualname__",): setattr(c, a, b)
        return c
class _NT(metaclass=_NTMeta): _root = True
NamedTuple.__mro_entries__ = lambda b: (_NT,)
class _TDMeta(type):
    def __new__(m, name, bases, ns, total=True, **k):
        f = ns.pop("__annotate__", None); ns["__annotations__"] = {}
        for b in bases: ns["__annotations__"].update(getattr(b, "__annotations__", {}))
        if f: ns["__annotations__"].update(f(1))
        ns["__total__"] = total; r = [a for a, t in ns["__annotations__"].items() if get_origin(t) is not NotRequired and total or get_origin(t) is Required]; ns["__required_keys__"] = frozenset(r); ns["__optional_keys__"] = frozenset(ns["__annotations__"]) - frozenset(r)
        return type.__new__(m, name, (dict,), ns)
class _TD(metaclass=_TDMeta): pass
def TypedDict(name, fields, *, total=True): return _TDMeta(name, (), {"__annotate__": lambda f: fields, "__module__": "__main__"}, total=total)
TypedDict.__mro_entries__ = lambda b: (_TD,)
