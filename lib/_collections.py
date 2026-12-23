"""What `collections` has in C in CPython."""
import _rt
class deque:
    """Double-ended queue: a list plus a moving head, compacted as it drains."""
    def __init__(self, it=(), maxlen=None):
        if maxlen is not None and maxlen < 0: raise ValueError("maxlen must be non-negative")
        self._l = []; self._h = 0; self.maxlen = maxlen; self.extend(it)
    def _norm(self):
        if self._h: del self._l[:self._h]; self._h = 0
    def append(self, x):
        self._l.append(x)
        if self.maxlen is not None and len(self) > self.maxlen: self.popleft()
    def appendleft(self, x):
        if self.maxlen is not None and len(self) >= self.maxlen:
            if not self.maxlen: return
            self._l.pop()
        if not self._h: n = len(self._l) + 8; self._l[:0] = [None] * n; self._h = n
        self._h -= 1; self._l[self._h] = x
    def extend(self, it):
        for x in (list(it) if it is self else it): self.append(x)
    def extendleft(self, it):
        for x in (list(it) if it is self else it): self.appendleft(x)
    def pop(self):
        if not len(self): raise IndexError("pop from an empty deque")
        return self._l.pop()
    def popleft(self):
        if not len(self): raise IndexError("pop from an empty deque")
        x = self._l[self._h]; self._l[self._h] = None; self._h += 1
        if self._h > 32 and self._h * 2 > len(self._l): self._norm()
        return x
    def rotate(self, n=1):
        self._norm(); k = len(self._l)
        if k: n %= k; self._l = self._l[-n:] + self._l[:-n] if n else self._l
    def clear(self): self._l = []; self._h = 0
    def copy(self): return deque(self, self.maxlen)
    __copy__ = copy
    def count(self, x): return list(self).count(x)
    def index(self, x, *a):
        try: return list(self).index(x, *a)
        except ValueError: raise ValueError(f"{x!r} is not in deque") from None
    def insert(self, i, x):
        if self.maxlen is not None and len(self) >= self.maxlen: raise IndexError("deque already at its maximum size")
        self._norm(); self._l.insert(i, x)
    def remove(self, x): self._norm(); self._l.remove(x)
    def reverse(self): self._norm(); self._l.reverse()
    def _ix(self, i):
        n = len(self)
        if not -n <= i < n: raise IndexError("deque index out of range")
        return self._h + (i if i >= 0 else i + n)
    def __getitem__(self, i): return self._l[self._ix(i)]
    def __setitem__(self, i, v): self._l[self._ix(i)] = v
    def __delitem__(self, i): del self._l[self._ix(i)]
    def __len__(self): return len(self._l) - self._h
    def __bool__(self): return len(self._l) > self._h
    def __iter__(self):
        n = len(self); i = 0
        while i < n:
            if len(self) != n: raise RuntimeError("deque mutated during iteration")
            yield self._l[self._h + i]; i += 1
    def __reversed__(self): return reversed(list(self))
    def __contains__(self, x): return x in list(self)
    def __add__(self, o): r = self.copy(); r.extend(o); return r
    def __iadd__(self, o): self.extend(o); return self
    def __mul__(self, n): return deque(list(self) * n, self.maxlen)
    def __eq__(self, o): return list(self) == list(o) if isinstance(o, deque) else NotImplemented
    def __lt__(self, o): return list(self) < list(o) if isinstance(o, deque) else NotImplemented
    __hash__ = None
    def __repr__(self): return f"deque({list(self)!r})" if self.maxlen is None else f"deque({list(self)!r}, maxlen={self.maxlen})"
setattr(deque, "\0sequence", True)
class defaultdict(dict):
    def __init__(self, default_factory=None, /, *a, **k):
        if default_factory is not None and not callable(default_factory): raise TypeError("first argument must be callable or None")
        super().__init__(*a, **k); self.default_factory = default_factory
    def __missing__(self, k):
        if self.default_factory is None: raise KeyError(k)
        v = self[k] = self.default_factory(); return v
    def copy(self): return defaultdict(self.default_factory, self)
    __copy__ = copy
    def __repr__(self): return f"defaultdict({self.default_factory!r}, {dict(self)!r})"
class OrderedDict(dict):
    def move_to_end(self, k, last=True):
        v = self.pop(k)
        if last: self[k] = v
        else: r = dict(self); self.clear(); self[k] = v; self.update(r)
    def popitem(self, last=True):
        if not self: raise KeyError("dictionary is empty")
        k = next(reversed(self) if last else iter(self)); return (k, self.pop(k))
    def copy(self): return type(self)(self)
    def __eq__(self, o): return dict(self) == dict(o) and (not isinstance(o, OrderedDict) or list(self) == list(o)) if isinstance(o, dict) else NotImplemented
    def __repr__(self): return f"{type(self).__name__}({dict(self)!r})" if self else f"{type(self).__name__}()"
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
