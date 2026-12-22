from abc import ABCMeta, abstractmethod
import _rt
def _has(*names):
    def h(cls):
        def hook(sub):
            for n in names:
                f = _rt.getattr_static(sub, n)
                if f is NotImplemented or f is None: return NotImplemented
            return True
        cls.__subclasshook__ = staticmethod(lambda sub, c=cls: hook(sub)); cls._own = cls; return cls
    return h
class _Base(metaclass=ABCMeta):
    __slots__ = ()
    def __class_getitem__(cls, a): return _rt.alias(cls, a)
def _mk(name, *methods):
    def stub(self, *a): raise NotImplementedError
    ns = {"__slots__": (), "__module__": "collections.abc"}
    for m in methods:
        def f(self, *a): raise NotImplementedError
        ns[m] = abstractmethod(f)
    c = ABCMeta(name, (_Base,), ns); return _has(*methods)(c)
Hashable = _mk("Hashable", "__hash__"); Sized = _mk("Sized", "__len__"); Container = _mk("Container", "__contains__"); Iterable = _mk("Iterable", "__iter__"); Callable = _mk("Callable", "__call__"); Awaitable = _mk("Awaitable", "__await__"); AsyncIterable = _mk("AsyncIterable", "__aiter__"); Buffer = _mk("Buffer", "__buffer__")
@_has("__iter__", "__next__")
class Iterator(Iterable):
    __slots__ = ()
    @abstractmethod
    def __next__(self): raise StopIteration
    def __iter__(self): return self
@_has("__iter__", "__reversed__")
class Reversible(Iterable):
    __slots__ = ()
    @abstractmethod
    def __reversed__(self): ...
@_has("__iter__", "__next__", "send", "throw", "close")
class Generator(Iterator):
    __slots__ = ()
    def __next__(self): return self.send(None)
    @abstractmethod
    def send(self, v): raise StopIteration
    @abstractmethod
    def throw(self, t, v=None, tb=None): raise t
    def close(self):
        try: self.throw(GeneratorExit)
        except (GeneratorExit, StopIteration): pass
        else: raise RuntimeError("generator ignored GeneratorExit")
@_has("__await__", "send", "throw", "close")
class Coroutine(Awaitable):
    __slots__ = ()
@_has("__aiter__", "__anext__")
class AsyncIterator(AsyncIterable):
    __slots__ = ()
    def __aiter__(self): return self
@_has("__aiter__", "__anext__", "asend", "athrow", "aclose")
class AsyncGenerator(AsyncIterator): __slots__ = ()
@_has("__len__", "__iter__", "__contains__")
class Collection(Sized, Iterable, Container): __slots__ = ()
def _nohook(c): c.__subclasshook__ = staticmethod(lambda s: NotImplemented); return c
@_nohook
class Sequence(Reversible, Collection):
    __slots__ = ()
    @abstractmethod
    def __getitem__(self, i): raise IndexError
    def __iter__(self):
        i = 0
        try:
            while True: yield self[i]; i += 1
        except IndexError: return
    def __contains__(self, v): return any(x is v or x == v for x in self)
    def __reversed__(self):
        for i in reversed(range(len(self))): yield self[i]
    def index(self, v, start=0, stop=None):
        for i in range(start, len(self) if stop is None else stop):
            if self[i] is v or self[i] == v: return i
        raise ValueError
    def count(self, v): return sum(1 for x in self if x is v or x == v)
setattr(Sequence, "\0sequence", True)
class MutableSequence(Sequence):
    __slots__ = ()
    @abstractmethod
    def __setitem__(self, i, v): raise IndexError
    @abstractmethod
    def __delitem__(self, i): raise IndexError
    @abstractmethod
    def insert(self, i, v): raise IndexError
    def append(self, v): self.insert(len(self), v)
    def clear(self):
        while len(self): self.pop()
    def reverse(self):
        n = len(self)
        for i in range(n // 2): self[i], self[n-i-1] = self[n-i-1], self[i]
    def extend(self, it):
        for x in (list(it) if it is self else it): self.append(x)
    def pop(self, i=-1): v = self[i]; del self[i]; return v
    def remove(self, v): del self[self.index(v)]
    def __iadd__(self, it): self.extend(it); return self
@_nohook
class Set(Collection):
    __slots__ = ()
    @classmethod
    def _from_iterable(cls, it): return cls(it)
    def __le__(self, o): return len(self) <= len(o) and all(x in o for x in self) if isinstance(o, Set) else NotImplemented
    def __lt__(self, o): return len(self) < len(o) and self <= o if isinstance(o, Set) else NotImplemented
    def __ge__(self, o): return len(self) >= len(o) and all(x in self for x in o) if isinstance(o, Set) else NotImplemented
    def __gt__(self, o): return len(self) > len(o) and self >= o if isinstance(o, Set) else NotImplemented
    def __eq__(self, o): return len(self) == len(o) and self <= o if isinstance(o, Set) else NotImplemented
    def __and__(self, o): return self._from_iterable(x for x in o if x in self)
    __rand__ = __and__
    def __or__(self, o): return self._from_iterable(e for s in (self, o) for e in s)
    __ror__ = __or__
    def __sub__(self, o): return self._from_iterable(x for x in self if x not in o)
    def __xor__(self, o): return (self - o) | self._from_iterable(x for x in o if x not in self)
    def isdisjoint(self, o): return not any(x in self for x in o)
class MutableSet(Set):
    __slots__ = ()
    @abstractmethod
    def add(self, v): ...
    @abstractmethod
    def discard(self, v): ...
    def remove(self, v):
        if v not in self: raise KeyError(v)
        self.discard(v)
    def pop(self): v = next(iter(self)); self.discard(v); return v
    def clear(self):
        while len(self): self.pop()
    def __ior__(self, it):
        for v in it: self.add(v)
        return self
    def __isub__(self, it):
        for v in list(it): self.discard(v)
        return self
@_nohook
class Mapping(Collection):
    __slots__ = ()
    @abstractmethod
    def __getitem__(self, k): raise KeyError
    def get(self, k, d=None):
        try: return self[k]
        except KeyError: return d
    def __contains__(self, k):
        try: self[k]
        except KeyError: return False
        return True
    def keys(self): return KeysView(self)
    def items(self): return ItemsView(self)
    def values(self): return ValuesView(self)
    def __eq__(self, o): return dict(self.items()) == dict(o.items()) if isinstance(o, Mapping) else NotImplemented
    __hash__ = None
setattr(Mapping, "\0mapping", True)
class MappingView(Sized):
    __slots__ = ("_mapping",)
    def __init__(self, m): self._mapping = m
    def __len__(self): return len(self._mapping)
    def __repr__(self): return f"{type(self).__name__}({self._mapping!r})"
class KeysView(MappingView, Set):
    __slots__ = ()
    def __contains__(self, k): return k in self._mapping
    def __iter__(self): yield from self._mapping
class ItemsView(MappingView, Set):
    __slots__ = ()
    def __contains__(self, t): return t[0] in self._mapping and self._mapping[t[0]] == t[1]
    def __iter__(self):
        for k in self._mapping: yield (k, self._mapping[k])
class ValuesView(MappingView, Collection):
    __slots__ = ()
    def __contains__(self, v): return any(self._mapping[k] == v for k in self._mapping)
    def __iter__(self):
        for k in self._mapping: yield self._mapping[k]
class MutableMapping(Mapping):
    __slots__ = ()
    @abstractmethod
    def __setitem__(self, k, v): raise KeyError
    @abstractmethod
    def __delitem__(self, k): raise KeyError
    def pop(self, k, *d):
        try: v = self[k]
        except KeyError:
            if d: return d[0]
            raise
        del self[k]; return v
    def popitem(self):
        for k in self: v = self[k]; del self[k]; return (k, v)
        raise KeyError
    def clear(self):
        while len(self): self.popitem()
    def update(self, o=(), /, **k):
        for a, b in (o.items() if hasattr(o, "items") else o): self[a] = b
        for a, b in k.items(): self[a] = b
    def setdefault(self, k, d=None):
        if k not in self: self[k] = d
        return self[k]
for _t in (list, tuple, str, bytes, bytearray, range): Sequence.register(_t)
for _t in (list, bytearray): MutableSequence.register(_t)
Mapping.register(dict); Mapping.register(frozendict); MutableMapping.register(dict); Set.register(set); Set.register(frozenset); MutableSet.register(set)
KeysView.register(type({}.keys())); ValuesView.register(type({}.values())); ItemsView.register(type({}.items()))
