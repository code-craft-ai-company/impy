import _rt
def _f(): yield
async def _c(): pass
async def _a(): yield
FunctionType = LambdaType = type(_f); GeneratorType = type(_f()); _co = _c(); CoroutineType = type(_co); _co.close(); AsyncGeneratorType = type(_a()); BuiltinFunctionType = BuiltinMethodType = type(len); ModuleType = type(_rt); NoneType = type(None); EllipsisType = type(...); NotImplementedType = type(NotImplemented); GenericAlias = type(list[int]); UnionType = type(int | str)
def _cell(): x = 1; return type((lambda: x).__closure__[0])
class _M:
    def m(self): pass
MethodType = type(_M().m)
class SimpleNamespace:
    def __init__(self, m=(), /, **k): self.__dict__.update(dict(m)); [setattr(self, a, b) for a, b in {**dict(m), **k}.items()]
    def __repr__(self): return f"namespace({', '.join(f'{k}={v!r}' for k, v in self.__dict__.items())})"
    def __eq__(self, o): return self.__dict__ == o.__dict__ if isinstance(o, SimpleNamespace) else NotImplemented
    def __replace__(self, /, **k): return SimpleNamespace(**{**self.__dict__, **k})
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
def coroutine(func):
    if not callable(func): raise TypeError("types.coroutine() expects a callable")
    if type(func) is FunctionType: setattr(func, "\0coroutine", True)
    return func
DynamicClassAttribute = property
CodeType = type(_f.__code__); BuiltinMethodType = type(len); MethodWrapperType = WrapperDescriptorType = MethodDescriptorType = ClassMethodDescriptorType = type(str.join)
def _tb():
    try: raise ValueError
    except ValueError as e: return e.__traceback__
TracebackType = type(_tb()); FrameType = type(_tb().tb_frame); GetSetDescriptorType = MemberDescriptorType = type("getset_descriptor", (), {}); CellType = _cell(); CapsuleType = type("PyCapsule", (), {}); AsyncGeneratorType = type(_a())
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
