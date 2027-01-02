"""What `collections` has in C in CPython."""
import _rt
def _index(i, /):
    if type(i) is int: return i
    if not hasattr(type(i), "__index__"): raise TypeError(f"'{type(i).__name__}' object cannot be interpreted as an integer")
    return i.__index__()
_maxsize = 9223372036854775807
def _once(fill="..."):
    busy = set()
    def deco(f):
        def __repr__(self):
            k = id(self)
            if k in busy: return fill
            busy.add(k)
            try: return f(self)
            finally: busy.discard(k)
        return __repr__
    return deco
_alias = type(list[int])
class deque:
    """A list-like sequence optimized for data accesses near its endpoints."""
    __c__ = "collections.deque"  # Impy: what messages call it; and its `__dict__` and weak references are its own affair
    __module__ = "collections"
    # A list with unused places in front, how many there are, and how often the length changed.
    def __new__(cls, *a, **k): self = object.__new__(cls); self._l = []; self._h = self._s = 0; self._m = None; return self
    def __init__(self, iterable=(), maxlen=None):
        if maxlen is not None:
            if not isinstance(maxlen, int): raise TypeError("an integer is required")
            if maxlen < 0: raise ValueError("maxlen must be non-negative")
        self._m = maxlen
        if self._l: self._l = []; self._h = 0
        if type(iterable) in (list, tuple) and maxlen is None: self._l = list(iterable); self._s += 1
        else: self.extend(iterable)
    @property
    def maxlen(self): return self._m
    def _norm(self):
        if self._h: del self._l[:self._h]; self._h = 0
        return self._l
    def append(self, x, /):
        self._l.append(x); self._s += 1
        if self._m is not None and len(self._l) - self._h > self._m: self._l[self._h] = None; self._h += 1; self._tidy()
    def appendleft(self, x, /):
        self._s += 1
        if self._m is not None and len(self._l) - self._h >= self._m:
            if not self._m: return
            self._l.pop()
        if not self._h: n = len(self._l) + 8; self._l[:0] = [None] * n; self._h = n
        self._h -= 1; self._l[self._h] = x
    def extend(self, iterable, /):
        for x in (list(iterable) if iterable is self else iterable): deque.append(self, x)
    def extendleft(self, iterable, /):
        for x in (list(iterable) if iterable is self else iterable): deque.appendleft(self, x)
    def pop(self):
        if len(self._l) == self._h: raise IndexError("pop from an empty deque")
        self._s += 1; return self._l.pop()
    def popleft(self):
        h = self._h
        if len(self._l) == h: raise IndexError("pop from an empty deque")
        x = self._l[h]; self._l[h] = None; self._h = h + 1; self._s += 1
        if h > 32: self._tidy()
        return x
    def _tidy(self):
        if self._h > 32 and self._h * 2 > len(self._l): self._norm()
    def rotate(self, n=1, /):
        n = _index(n); l = self._norm(); k = len(l); self._s += 1
        if k > 1 and (n := n % k): self._l = l[-n:] + l[:-n]
    def clear(self): self._l = []; self._h = 0; self._s += 1
    def copy(self):
        if type(self) is deque: return deque(self, self._m)
        r = type(self)(self) if self._m is None else type(self)(self, self._m)
        if not isinstance(r, deque): raise TypeError(f"{type(self).__name__}() must return a deque, not {type(r).__name__}")
        return r
    __copy__ = copy
    def _find(self, x, start, stop):
        l = self._norm(); s = self._s
        for i in range(start, stop):
            y = l[i]; e = y is x or y == x
            if self._s != s: raise RuntimeError("deque mutated during iteration")
            if e: yield i
    def count(self, x, /): return sum(1 for _ in self._find(x, 0, len(self)))
    def index(self, x, start=0, stop=_maxsize, /):
        start, stop, _ = slice(start, stop).indices(len(self))
        for i in self._find(x, start, stop): return i
        raise ValueError("deque.index(x): x not in deque")
    def __contains__(self, x):
        for _ in self._find(x, 0, len(self)): return True
        return False
    def insert(self, i, x, /):
        if self._m is not None and len(self) >= self._m: raise IndexError("deque already at its maximum size")
        self._norm().insert(i, x); self._s += 1
    def remove(self, x, /):
        l = self._norm(); s = self._s
        for i in range(len(l)):
            y = l[i]; e = y is x or y == x
            if self._s != s: raise IndexError("deque mutated during iteration")
            if e: del l[i]; self._s += 1; return
        raise ValueError("deque.remove(x): x not in deque")
    def reverse(self): self._norm().reverse()
    def _ix(self, i):
        if isinstance(i, slice): raise TypeError("sequence index must be integer, not 'slice'")
        i = _index(i); n = len(self._l) - self._h
        if not -n <= i < n: raise IndexError("deque index out of range")
        return self._h + (i if i >= 0 else i + n)
    def __getitem__(self, i, /): return self._l[self._ix(i)]
    def __setitem__(self, i, v, /): self._l[self._ix(i)] = v
    def __delitem__(self, i, /): del self._l[self._ix(i)]; self._s += 1
    def __len__(self): return len(self._l) - self._h
    def __bool__(self): return len(self._l) > self._h
    def __iter__(self): return _deque_iterator(self)
    def __reversed__(self): return _deque_reverse_iterator(self)
    def __add__(self, o):
        if not isinstance(o, deque): raise TypeError(f'can only concatenate deque (not "{type(o).__name__}") to deque')
        r = self.copy(); r.extend(o); return r
    def __iadd__(self, o): self.extend(o); return self
    def __mul__(self, n): n = _index(n); r = self.copy(); r.__imul__(n); return r
    __rmul__ = __mul__
    def __imul__(self, n):
        n = _index(n); l = self._norm()
        if self._m is not None and n > 0 and l: n = min(n, self._m // len(l) + 2)
        l = l * n; self._l = l if self._m is None or len(l) <= self._m else l[len(l) - self._m:]; self._s += 1; return self
    def __eq__(self, o): return self._norm() == o._norm() if isinstance(o, deque) else NotImplemented
    def __ne__(self, o): return self._norm() != o._norm() if isinstance(o, deque) else NotImplemented
    def __lt__(self, o): return self._norm() < o._norm() if isinstance(o, deque) else NotImplemented
    def __le__(self, o): return self._norm() <= o._norm() if isinstance(o, deque) else NotImplemented
    def __gt__(self, o): return self._norm() > o._norm() if isinstance(o, deque) else NotImplemented
    def __ge__(self, o): return self._norm() >= o._norm() if isinstance(o, deque) else NotImplemented
    __hash__ = None
    @_once("[...]")
    def __repr__(self): return f"{type(self).__name__}({list(self)!r})" if self._m is None else f"{type(self).__name__}({list(self)!r}, maxlen={self._m})"
    def __reduce__(self):
        s = self.__getstate__(); d, slots = s if isinstance(s, tuple) else (s, None)
        d = {k: v for k, v in (d or {}).items() if k not in ("_l", "_h", "_s", "_m")} or None
        return type(self), () if self._m is None else ((), self._m), (d, slots) if slots else d, iter(self)
    __class_getitem__ = classmethod(_alias)
setattr(deque, "\0sequence", True)
class _deque_iterator:
    __slots__ = ("_d", "_s", "_i")
    def __init__(self, d, i=0, /):
        if not isinstance(d, deque): raise TypeError(f"expected deque, not {type(d).__name__}")
        self._d = d; self._s = d._s; self._i = min(max(i, 0), len(d))
    def __iter__(self): return self
    def __next__(self):
        d = self._d; i = self._i
        if d is None: raise StopIteration
        if d._s != self._s: self._d = None; raise RuntimeError("deque mutated during iteration")
        i += d._h
        if i >= len(d._l): self._d = None; raise StopIteration
        self._i += 1; return d._l[i]
    def __length_hint__(self): return 0 if self._d is None else len(self._d) - self._i
    def __reduce__(self): return type(self), (self._d or deque(), self._i)
class _deque_reverse_iterator(_deque_iterator):
    __slots__ = ()
    def __next__(self):
        d = self._d; i = self._i
        if d is None: raise StopIteration
        if d._s != self._s: self._d = None; raise RuntimeError("deque mutated during iteration")
        if i >= len(d._l) - d._h: self._d = None; raise StopIteration
        self._i += 1; return d._l[-1 - i]
class defaultdict(dict):
    """dict subclass that calls a factory function to supply missing values."""
    __c__ = "collections.defaultdict"; __module__ = "collections"
    default_factory = None
    def __init__(self, default_factory=None, /, *a, **k):
        if default_factory is not None and not callable(default_factory): raise TypeError("first argument must be callable or None")
        self.default_factory = default_factory; super().__init__(*a, **k)
    def __missing__(self, k, /):
        if self.default_factory is None: raise KeyError(k)
        v = self.default_factory()
        return self.setdefault(k, v)
    def copy(self): return type(self)(self.default_factory, self)
    __copy__ = copy
    def __or__(self, o):
        if not isinstance(o, (dict, frozendict)): return NotImplemented
        r = type(self)(self.default_factory, self); r.update(o); return r
    def __ror__(self, o):
        if not isinstance(o, (dict, frozendict)): return NotImplemented
        r = type(self)(self.default_factory, o); r.update(self); return r
    def __ior__(self, o): self.update(o); return self
    def __repr__(self): return f"{type(self).__name__}({_factory(self)}, {dict(self)!r})"
    def __reduce__(self): return type(self), () if self.default_factory is None else (self.default_factory,), None, None, iter(self.items())
@_once()
def _factory(self): return repr(self.default_factory)
class OrderedDict(dict):
    """Dictionary that remembers insertion order"""
    __c__ = "collections.OrderedDict"; __module__ = "collections"
    def __init__(self, other=(), /, **k): OrderedDict.update(self, other, **k)
    def update(self, other=(), /, **k):
        if isinstance(other, dict) and type(self).__setitem__ is _set and not k and type(other).__iter__ is _each: dict.update(self, other); return
        if isinstance(other, (dict, frozendict)):
            for x in other: self[x] = other[x]
        elif hasattr(other, "keys"):
            for x in other.keys(): self[x] = other[x]
        else:
            for x, v in (other.items() if hasattr(other, "items") else other): self[x] = v
        for x, v in k.items(): self[x] = v
    __marker = object()
    def pop(self, key, default=__marker):
        if dict.__contains__(self, key): return dict.pop(self, key)
        if default is _marker: raise KeyError(key)
        return default
    def setdefault(self, key, default=None):
        if key in self: return self[key]
        self[key] = default; return default
    def move_to_end(self, key, last=True):
        v = dict.pop(self, key)
        if last: _set(self, key, v)
        else: r = dict(self); dict.clear(self); _set(self, key, v); dict.update(self, r)
    def popitem(self, last=True):
        if not self: raise KeyError("dictionary is empty")
        k = next(dict.__reversed__(self) if last else dict.__iter__(self)); return k, dict.pop(self, k)
    def copy(self):
        n = len(self); r = self.__class__(self)
        if len(self) != n: raise RuntimeError("OrderedDict mutated during iteration")
        r.__dict__.update(self.__dict__); return r
    def __eq__(self, o):
        if not isinstance(o, OrderedDict): return dict.__eq__(self, o)
        if not dict.__eq__(self, o): return False
        a = list(dict.__iter__(self)); b = list(dict.__iter__(o)); r = a == b; c = list(dict.__iter__(self))
        if len(a) != len(c) or any([x is not y for x, y in zip(a, c)]): raise RuntimeError("OrderedDict mutated during iteration")
        return r
    def __ne__(self, o): r = self == o; return r if r is NotImplemented else not r
    __hash__ = None
    def __or__(self, o):
        if not isinstance(o, (dict, frozendict)): return NotImplemented
        r = self.__class__(self); r.update(o); return r
    def __ror__(self, o):
        if not isinstance(o, (dict, frozendict)): return NotImplemented
        r = self.__class__(o); r.update(self); return r
    def __ior__(self, o): self.update(o); return self
    def __sizeof__(self): return dict.__sizeof__(self) + 64 + 24 * len(self)
    @_once()
    def __repr__(self): return f"{type(self).__name__}({dict(self.items())!r})" if self else f"{type(self).__name__}()"
    def __reduce__(self): return self.__class__, (), self.__getstate__(), None, iter(self.items())
    @classmethod
    def fromkeys(cls, iterable, value=None):
        self = cls()
        for k in iterable: self[k] = value
        return self
_set = dict.__setitem__; _each = dict.__iter__; _marker = OrderedDict._OrderedDict__marker
def _count_elements(mapping, iterable):
    get = mapping.get
    for x in iterable: mapping[x] = get(x, 0) + 1
class _tuplegetter:
    __slots__ = ("_i", "__doc__")
    def __init__(self, i, doc): self._i = i; self.__doc__ = doc
    def __get__(self, o, t=None):
        if o is None: return self
        if not isinstance(o, tuple): raise TypeError(f"descriptor for index '{self._i}' for tuple subclasses doesn't apply to '{type(o).__name__}' object")
        return tuple.__getitem__(o, self._i)
    def __set__(self, o, v): raise AttributeError("can't set attribute" if v is not None else "can't set attribute")
    def __delete__(self, o): raise AttributeError("can't delete attribute")
    def __reduce__(self): return _tuplegetter, (self._i, self.__doc__)
def _namedtuple_new(typename, f, dm, new):
    n = len(f)
    def __new__(_cls, *a, **k):
        if len(a) != n or k:
            if len(a) > n: raise TypeError(f"{typename}.__new__() takes {n + 1 if not dm else f'from {n + 1 - len(dm)} to {n + 1}'} positional arguments but {len(a) + 1} were given")
            v = list(a); miss = []
            for x in f[len(a):]:
                if x in k: v.append(k.pop(x))
                elif x in dm: v.append(dm[x])
                else: miss.append(x)
            if k: x = next(iter(k)); raise TypeError(f"{typename}.__new__() got " + (f"multiple values for argument '{x}'" if x in f else f"an unexpected keyword argument '{x}'"))
            if miss: raise TypeError(f"{typename}.__new__() missing {len(miss)} required positional argument{'s' if len(miss) > 1 else ''}: " + (" and ".join(map(repr, miss)) if len(miss) < 3 else ", ".join(map(repr, miss[:-1])) + f", and {miss[-1]!r}"))
            a = v
        return new(_cls, a)
    return __new__
