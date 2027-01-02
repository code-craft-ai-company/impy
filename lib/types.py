import _rt
def _f(): yield
async def _c(): pass
async def _a(): yield
FunctionType = LambdaType = type(_f); GeneratorType = type(_f()); _co = _c(); CoroutineType = type(_co); _co.close(); AsyncGeneratorType = type(_a()); BuiltinFunctionType = BuiltinMethodType = type(len); ModuleType = type(_rt); NoneType = type(None); EllipsisType = type(...); NotImplementedType = type(NotImplemented); GenericAlias = type(list[int]); UnionType = type(int | str)
class _Slotted: __slots__ = ("x",)
def _cell(): x = 1; return type((lambda: x).__closure__[0])
class _M:
    def m(self): pass
MethodType = type(_M().m)
class SimpleNamespace:
    def __init__(self, /, *a, **k):
        d = self.__dict__
        if a:
            if len(a) > 1: raise TypeError(f"{type(self).__name__} expected at most 1 argument, got {len(a)}")
            m = dict(a[0])
            for x in m:
                if not isinstance(x, str): raise TypeError("keywords must be strings")
            d.update(m)
        d.update(k)
    def __repr__(self):
        c = type(self); n = "namespace" if c is SimpleNamespace else c.__name__
        if id(self) in _shown: return n + "(...)"
        _shown.add(id(self))
        try: return f"{n}({', '.join([f'{k}={v!r}' for k, v in self.__dict__.items()])})"
        finally: _shown.discard(id(self))
    def __eq__(self, o): return self.__dict__ == o.__dict__ if issubclass(type(o), SimpleNamespace) else NotImplemented
    __hash__ = None
    def __reduce__(self): return type(self), (), self.__dict__
    def __replace__(self, /, **k):
        r = type(self)()
        if not issubclass(type(r), SimpleNamespace): raise TypeError(f"expect types.SimpleNamespace type, but {type(self).__module__}.{type(self).__qualname__}() returned '{type(r).__name__}' object")
        r.__dict__.update(self.__dict__); r.__dict__.update(k); return r
_shown = set()
class mappingproxy:
    def __init__(self, mapping):
        if not hasattr(mapping, "__getitem__") or isinstance(mapping, (list, tuple, str, bytes, bytearray)): raise TypeError(f"mappingproxy() argument must be a mapping, not {type(mapping).__name__}")
        self._m = mapping
    def __getitem__(self, k): return self._m[k]
    def __iter__(self): return iter(self._m)
    def __len__(self): return len(self._m)
    def __contains__(self, k): return k in self._m
    def get(self, k, d=None): return self._m.get(k, d)
    def keys(self): return self._m.keys()
    def values(self): return self._m.values()
    def items(self): return self._m.items()
    def copy(self): return self._m.copy()
    def __eq__(self, o): return self._m == (o._m if isinstance(o, mappingproxy) else o)
    def __or__(self, o): return self._m | o
    def __ror__(self, o): return o | self._m
    def __reversed__(self): return reversed(self._m)
    def __hash__(self): return hash(self._m)
    def __repr__(self): return f"mappingproxy({self._m!r})"
    def __class_getitem__(cls, i): return GenericAlias(cls, i)
mappingproxy.__module__ = "builtins"; MappingProxyType = mappingproxy
class LazyImportType: pass
class CapsuleType: pass
class FrameLocalsProxyType: pass
class _GeneratorWrapper:
    def __init__(self, gen):
        self.__wrapped = gen
        self.__isgen = gen.__class__ is GeneratorType
        self.__name__ = getattr(gen, '__name__', None)
        self.__qualname__ = getattr(gen, '__qualname__', None)
    def send(self, val):
        return self.__wrapped.send(val)
    def throw(self, tp, *rest):
        return self.__wrapped.throw(tp, *rest)
    def close(self):
        return self.__wrapped.close()
    @property
    def gi_code(self):
        return self.__wrapped.gi_code
    @property
    def gi_frame(self):
        return self.__wrapped.gi_frame
    @property
    def gi_running(self):
        return self.__wrapped.gi_running
    @property
    def gi_yieldfrom(self):
        return self.__wrapped.gi_yieldfrom
    @property
    def gi_suspended(self):
        return self.__wrapped.gi_suspended
    @property
    def gi_state(self):
        return self.__wrapped.gi_state
    @property
    def cr_state(self):
        return self.__wrapped.gi_state.replace('GEN_', 'CORO_')
    cr_code = gi_code
    cr_frame = gi_frame
    cr_running = gi_running
    cr_await = gi_yieldfrom
    cr_suspended = gi_suspended
    def __next__(self):
        return next(self.__wrapped)
    def __iter__(self):
        if self.__isgen:
            return self.__wrapped
        return self
    __await__ = __iter__

def coroutine(func):
    if not callable(func): raise TypeError("types.coroutine() expects a callable")
    if type(func) is FunctionType:
        f = func.__code__.co_flags
        if f & 0x180: return func
        if f & 0x20: setattr(func, "\0coroutine", True); return func
    import functools, _collections_abc
    @functools.wraps(func)
    def wrapped(*args, **kwargs):
        c = func(*args, **kwargs)
        if type(c) is GeneratorType:
            try: return _rt.awaitable(c)
            except TypeError: pass
        return _GeneratorWrapper(c) if type(c) is not CoroutineType and isinstance(c, _collections_abc.Generator) and not isinstance(c, _collections_abc.Coroutine) else c
    return wrapped
    return func
class DynamicClassAttribute:
    """Route attribute access on a class to __getattr__."""
    def __init__(self, fget=None, fset=None, fdel=None, doc=None):
        self.fget = fget
        self.fset = fset
        self.fdel = fdel
        # next two lines make DynamicClassAttribute act the same as property
        self.__doc__ = doc or fget.__doc__
        self.overwrite_doc = doc is None
        # support for abstract methods
        self.__isabstractmethod__ = bool(getattr(fget, '__isabstractmethod__', False))

    def __get__(self, instance, ownerclass=None):
        if instance is None:
            if self.__isabstractmethod__:
                return self
            raise AttributeError()
        elif self.fget is None:
            raise AttributeError("unreadable attribute")
        return self.fget(instance)

    def __set__(self, instance, value):
        if self.fset is None:
            raise AttributeError("can't set attribute")
        self.fset(instance, value)

    def __delete__(self, instance):
        if self.fdel is None:
            raise AttributeError("can't delete attribute")
        self.fdel(instance)

    def getter(self, fget):
        fdoc = fget.__doc__ if self.overwrite_doc else None
        result = type(self)(fget, self.fset, self.fdel, fdoc or self.__doc__)
        result.overwrite_doc = self.overwrite_doc
        return result

    def setter(self, fset):
        result = type(self)(self.fget, fset, self.fdel, self.__doc__)
        result.overwrite_doc = self.overwrite_doc
        return result

    def deleter(self, fdel):
        result = type(self)(self.fget, self.fset, fdel, self.__doc__)
        result.overwrite_doc = self.overwrite_doc
        return result
CodeType = type(_f.__code__); BuiltinMethodType = type(len); MethodWrapperType = WrapperDescriptorType = MethodDescriptorType = ClassMethodDescriptorType = type(str.join)
def _tb():
    try: raise ValueError
    except ValueError as e: return e.__traceback__
TracebackType = type(_tb()); FrameType = type(_tb().tb_frame); GetSetDescriptorType = type("getset_descriptor", (), {}); MemberDescriptorType = type(_Slotted.x); CellType = _cell(); CapsuleType = type("PyCapsule", (), {}); AsyncGeneratorType = type(_a())
def prepare_class(name, bases=(), kwds=None):
    k = dict(kwds or {}); m = k.pop("metaclass") if "metaclass" in k else type(bases[0]) if bases else type
    if isinstance(m, type):
        for b in bases:
            t = type(b)
            if issubclass(m, t): continue
            if issubclass(t, m): m = t; continue
            raise TypeError("metaclass conflict: the metaclass of a derived class must be a (non-strict) subclass of the metaclasses of all its bases")
    return m, m.__prepare__(name, bases, **k) if hasattr(m, "__prepare__") else {}, k
def resolve_bases(bases):
    new = list(bases); changed = False; shift = 0
    for i, b in enumerate(bases):
        if isinstance(b, type) or not hasattr(b, "__mro_entries__"): continue
        e = b.__mro_entries__(bases); changed = True
        if not isinstance(e, tuple): raise TypeError("__mro_entries__ must return a tuple")
        new[i + shift:i + shift + 1] = e; shift += len(e) - 1
    return tuple(new) if changed else bases
def new_class(name, bases=(), kwds=None, exec_body=None):
    r = resolve_bases(bases); m, ns, k = prepare_class(name, r, kwds)
    if exec_body is not None: exec_body(ns)
    if r is not bases: ns["__orig_bases__"] = bases
    return m(name, r, ns, **k)
def get_original_bases(cls, /):
    try: return cls.__dict__.get("__orig_bases__", cls.__bases__)
    except AttributeError: raise TypeError(f"Expected an instance of type, not {type(cls).__name__!r}") from None
