import _rt
def _f(): yield
async def _c(): pass
async def _a(): yield
FunctionType = LambdaType = type(_f); GeneratorType = type(_f()); _co = _c(); CoroutineType = type(_co); _co.close(); AsyncGeneratorType = type(_a()); BuiltinFunctionType = BuiltinMethodType = type(len); ModuleType = type(_rt); NoneType = type(None); EllipsisType = type(...); NotImplementedType = type(NotImplemented); GenericAlias = type(list[int]); UnionType = type(int | str)
class _M:
    def m(self): pass
MethodType = type(_M().m)
class SimpleNamespace:
    def __init__(self, m=(), /, **k): self.__dict__.update(dict(m)); [setattr(self, a, b) for a, b in {**dict(m), **k}.items()]
    def __repr__(self): return f"namespace({', '.join(f'{k}={v!r}' for k, v in self.__dict__.items())})"
    def __eq__(self, o): return self.__dict__ == o.__dict__ if isinstance(o, SimpleNamespace) else NotImplemented
    def __replace__(self, /, **k): return SimpleNamespace(**{**self.__dict__, **k})
class MappingProxyType:
    def __init__(self, m): self._m = m
    def __getitem__(self, k): return self._m[k]
    def __iter__(self): return iter(self._m)
    def __len__(self): return len(self._m)
    def __contains__(self, k): return k in self._m
    def get(self, k, d=None): return self._m.get(k, d)
    def keys(self): return self._m.keys()
    def values(self): return self._m.values()
    def items(self): return self._m.items()
    def copy(self): return self._m.copy()
    def __eq__(self, o): return self._m == (o._m if isinstance(o, MappingProxyType) else o)
    def __or__(self, o): return self._m | o
    def __repr__(self): return f"mappingproxy({self._m!r})"
def new_class(name, bases=(), kwds=None, exec_body=None):
    ns = {}; k = dict(kwds or {}); m = k.pop("metaclass", type)
    if exec_body: exec_body(ns)
    return m(name, bases, ns, **k)
def coroutine(f): return f
DynamicClassAttribute = property
