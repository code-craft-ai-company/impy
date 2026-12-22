from collections import abc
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
abc.MutableSequence.register(deque); deque.__dict__; setattr(deque, "\0sequence", True)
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
class Counter(dict):
    def __init__(self, it=None, /, **k): super().__init__(); self.update(it, **k)
    def __missing__(self, k): return 0
    def update(self, it=None, /, **k):
        for s in (it, k):
            if s is None: continue
            if hasattr(s, "items"):
                for a, n in s.items(): self[a] = self.get(a, 0) + n
            else:
                for a in s: self[a] = self.get(a, 0) + 1
    def subtract(self, it=None, /, **k):
        for s in (it, k):
            if s is None: continue
            for a, n in (s.items() if hasattr(s, "items") else ((x, 1) for x in s)): self[a] = self.get(a, 0) - n
    def most_common(self, n=None): l = sorted(self.items(), key=lambda t: t[1], reverse=True); return l if n is None else l[:n]
    def elements(self): return (k for k, n in self.items() for _ in range(n))
    def total(self): return sum(self.values())
    def copy(self): return Counter(self)
    @classmethod
    def fromkeys(cls, it, v=None): raise NotImplementedError("Counter.fromkeys() is undefined.  Use Counter(iterable) instead.")
    def __repr__(self): return f"Counter({{{', '.join('%r: %r' % t for t in self.most_common())}}})" if self else "Counter()"
    def __eq__(self, o): return all(self[k] == o[k] for c in (self, o) for k in c) if isinstance(o, Counter) else NotImplemented
    def __delitem__(self, k):
        if k in self: super().__delitem__(k)
    def _op(self, o, f):
        if not isinstance(o, Counter): return NotImplemented
        r = Counter()
        for k in [*self, *(k for k in o if k not in self)]:
            n = f(self[k], o[k])
            if n > 0: r[k] = n
        return r
    def __add__(self, o): return self._op(o, lambda a, b: a + b)
    def __sub__(self, o): return self._op(o, lambda a, b: a - b)
    def __or__(self, o): return self._op(o, max)
    def __and__(self, o): return self._op(o, min)
    def __pos__(self): return self._op(Counter(), lambda a, b: a)
    def __neg__(self): return self._op(Counter(), lambda a, b: -a)
class ChainMap:
    def __init__(self, *maps): self.maps = list(maps) or [{}]
    def __getitem__(self, k):
        for m in self.maps:
            if k in m: return m[k]
        raise KeyError(k)
    def get(self, k, d=None): return self[k] if k in self else d
    def __contains__(self, k): return any(k in m for m in self.maps)
    def __iter__(self):
        d = {}
        for m in reversed(self.maps): d |= dict.fromkeys(m)
        return iter(d)
    def __len__(self): return len(set().union(*self.maps))
    def keys(self): return list(self)
    def values(self): return [self[k] for k in self]
    def items(self): return [(k, self[k]) for k in self]
    def __setitem__(self, k, v): self.maps[0][k] = v
    def __delitem__(self, k):
        if k not in self.maps[0]: raise KeyError(f"Key not found in the first mapping: {k!r}")
        del self.maps[0][k]
    def new_child(self, m=None, **k): return ChainMap({**(m or {}), **k}, *self.maps)
    @property
    def parents(self): return ChainMap(*self.maps[1:])
    def __repr__(self): return f"ChainMap({', '.join(map(repr, self.maps))})"
def _nt_field(i, n): p = property(lambda s: tuple.__getitem__(s, i)); return p
def namedtuple(typename, field_names, *, rename=False, defaults=None, module=None):
    if isinstance(field_names, str): field_names = field_names.replace(",", " ").split()
    f = [str(x) for x in field_names]
    if rename: f = [f"_{i}" if not n.isidentifier() or n.startswith("_") or n in f[:i] else n for i, n in enumerate(f)]
    for i, n in enumerate(f):
        if not n.isidentifier(): raise ValueError(f"Type names and field names must be valid identifiers: {n!r}")
        if n.startswith("_"): raise ValueError(f"Field names cannot start with an underscore: {n!r}")
        if n in f[:i]: raise ValueError(f"Encountered duplicate field name: {n!r}")
    f = tuple(f); n = len(f); d = tuple(defaults or ())
    if len(d) > n: raise TypeError("Got more default values than field names")
    dm = dict(zip(f[n - len(d):], d))
    def __new__(cls, *a, **k):
        if len(a) != n or k:
            if len(a) > n: raise TypeError(f"{typename}.__new__() takes {n + 1} positional arguments but {len(a) + 1} were given")
            v = list(a); miss = []
            for x in f[len(a):]:
                if x in k: v.append(k.pop(x))
                elif x in dm: v.append(dm[x])
                else: miss.append(x)
            if k: x = next(iter(k)); raise TypeError(f"{typename}.__new__() got " + (f"multiple values for argument '{x}'" if x in f else f"an unexpected keyword argument '{x}'"))
            if miss: raise TypeError(f"{typename}.__new__() missing {len(miss)} required positional argument{'s' if len(miss) > 1 else ''}: " + (" and ".join(map(repr, miss)) if len(miss) < 3 else ", ".join(map(repr, miss[:-1])) + f", and {miss[-1]!r}"))
            a = v
        return tuple.__new__(cls, a)
    def _make(cls, it): return cls(*it)
    def _replace(self, /, **k):
        r = self._make([k.pop(x, y) for x, y in zip(f, self)])
        if k: raise TypeError(f"Got unexpected field names: {list(k)!r}")
        return r
    def _asdict(self): return dict(zip(f, self))
    def __repr__(self): return f"{type(self).__name__}({', '.join(f'{x}={y!r}' for x, y in zip(f, self))})"
    ns = {"__new__": __new__, "_make": classmethod(_make), "_replace": _replace, "__replace__": _replace, "_asdict": _asdict, "__repr__": __repr__, "_fields": f, "_field_defaults": dm, "__match_args__": f, "__slots__": (), "__module__": module or "__main__", "__doc__": f"{typename}({', '.join(f)})"}
    for i, x in enumerate(f): ns[x] = _nt_field(i, x)
    return type(typename, (tuple,), ns)
class UserDict(abc.MutableMapping):
    def __init__(self, d=None, /, **k): self.data = {}; self.update(d or {}, **k)
    def __getitem__(self, k):
        if k in self.data: return self.data[k]
        if hasattr(type(self), "__missing__"): return type(self).__missing__(self, k)
        raise KeyError(k)
    def __setitem__(self, k, v): self.data[k] = v
    def __delitem__(self, k): del self.data[k]
    def __iter__(self): return iter(self.data)
    def __len__(self): return len(self.data)
    def __contains__(self, k): return k in self.data
    def __repr__(self): return repr(self.data)
class UserList(abc.MutableSequence):
    def __init__(self, l=()): self.data = list(l)
    def __getitem__(self, i): return type(self)(self.data[i]) if isinstance(i, slice) else self.data[i]
    def __setitem__(self, i, v): self.data[i] = v
    def __delitem__(self, i): del self.data[i]
    def __len__(self): return len(self.data)
    def insert(self, i, v): self.data.insert(i, v)
    def __repr__(self): return repr(self.data)
    def __eq__(self, o): return self.data == (o.data if isinstance(o, UserList) else o)
