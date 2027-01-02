"""itertools. Each is a class whose instances hold a generator, which the runtime runs by itself: it is what `\\0it` names."""
_m = object(); _big = 9223372036854775807
class _It:
    def __iter__(self): return self
    def __next__(self): return next(self._g)
    def _on(self, g):
        self._g = g
        if type(self).__next__ is _It.__next__: self.__dict__["\0it"] = g
        return self
def _index(x):
    if type(x) is int: return x
    f = getattr(type(x), "__index__", None)
    if f is None: raise TypeError(f"'{type(x).__name__}' object cannot be interpreted as an integer")
    return f(x)
class count(_It):
    def __new__(cls, start=0, step=1):
        for x in (start, step):
            if type(x) is not int and not (hasattr(type(x), "__add__") and (hasattr(type(x), "__index__") or hasattr(type(x), "__float__") or hasattr(type(x), "__complex__") or isinstance(x, complex)) and not isinstance(x, str)): raise TypeError("a number is required")
        s = object.__new__(cls); s._n = start; s._s = step; return s
    def __next__(self): n = self._n; self._n = n + self._s; return n
    def __repr__(self): return f"count({self._n!r})" if type(self._s) is int and self._s == 1 else f"count({self._n!r}, {self._s!r})"
class cycle(_It):
    def __new__(cls, iterable, /): return object.__new__(cls)._on(_cycle(iter(iterable)))
def _cycle(it):
    s = []
    for x in it: yield x; s.append(x)
    while s: yield from s
class repeat(_It):
    def __new__(cls, object, times=None):
        s = _new(cls); s._x = object; s._left = None if times is None else max(0, _index(times)); return s._on(s._run())
    def _run(self):
        x = self._x
        if self._left is None:
            while True: yield x
        while self._left > 0: self._left -= 1; yield x
    def __repr__(self): return f"repeat({self._x!r})" if self._left is None else f"repeat({self._x!r}, {self._left})"
    def __length_hint__(self):
        if self._left is None: raise TypeError("len() of unsized object")
        return self._left
_new = object.__new__
class accumulate(_It):
    def __new__(cls, iterable, func=None, *, initial=None): return object.__new__(cls)._on(_accumulate(iter(iterable), func, initial))
def _accumulate(it, func, t):
    if t is None:
        for t in it: break
        else: return
    yield t
    if func is None:
        for x in it: t = t + x; yield t
    else:
        for x in it: t = func(t, x); yield t
class chain(_It):
    def __new__(cls, *iterables): return object.__new__(cls)._on(_chain(iterables))
    @classmethod
    def from_iterable(cls, iterable, /): return object.__new__(cls)._on(_chain(iter(iterable)))
    def __class_getitem__(cls, i): import types; return types.GenericAlias(cls, i)
def _chain(its):
    for i in its: yield from _iter(i)
def _iter(x): return x if type(x) in (list, tuple) else iter(x)
class compress(_It):
    def __new__(cls, data, selectors): return object.__new__(cls)._on(_compress(iter(data), iter(selectors)))
def _compress(d, s):
    for a in d:
        for b in s: break
        else: return
        if b: yield a
class dropwhile(_It):
    def __new__(cls, predicate, iterable, /): return object.__new__(cls)._on(_dropwhile(predicate, iter(iterable)))
def _dropwhile(p, it):
    for x in it:
        if not p(x): yield x; break
    yield from it
class takewhile(_It):
    def __new__(cls, predicate, iterable, /): return object.__new__(cls)._on(_takewhile(predicate, iter(iterable)))
def _takewhile(p, it):
    for x in it:
        if not p(x): return
        yield x
class filterfalse(_It):
    def __new__(cls, function, iterable, /, **k):
        if k and (cls is filterfalse or cls.__init__ is object.__init__): raise TypeError("filterfalse() takes no keyword arguments")
        return object.__new__(cls)._on(_filterfalse(function, iter(iterable)))
def _filterfalse(p, it):
    if p is None or p is bool:
        for x in it:
            if not x: yield x
    else:
        for x in it:
            if not p(x): yield x
class groupby:
    def __new__(cls, iterable, key=None): self = object.__new__(cls); self._it = iter(iterable); self._key = key; self._cur = self._tgt = self._v = _m; self._id = None; return self
    def __iter__(self): return self
    def _adv(self):
        v = next(self._it); self._cur = v if self._key is None else self._key(v); self._v = v
    def __next__(self):
        self._id = object()
        while self._cur is _m or self._tgt is not _m and _same(self._tgt, self._cur): self._adv()
        self._tgt = self._cur; return (self._cur, self._grp(self._tgt, self._id))
    def _grp(self, tgt, id):
        while self._id is id and self._cur is not _m and _same(tgt, self._cur):
            yield self._v
            if self._id is not id: return
            try: self._adv()
            except StopIteration: self._cur = _m; self._tgt = _m; return
def _same(a, b): return a is b or a == b
def _bound(x, what):
    if x is not None:
        try: x = _index(x)
        except TypeError: x = -1
        if not 0 <= x <= _big: raise ValueError(what)
    return x
class islice(_It):
    def __new__(cls, iterable, *a):
        if not a or len(a) > 3: raise TypeError(f"islice expected at {'least 2' if not a else 'most 4'} arguments, got {len(a) + 1}")
        if len(a) == 1: start = 0; step = 1; stop = _bound(a[0], "Stop argument for islice() must be None or an integer: 0 <= x <= sys.maxsize.")
        else:
            stop = _bound(a[1], "Stop argument for islice() must be None or an integer: 0 <= x <= sys.maxsize."); start = _bound(a[0], "Indices for islice() must be None or an integer: 0 <= x <= sys.maxsize.") or 0
            step = _bound(a[2] if len(a) > 2 else None, "Step for islice() must be a positive integer or None."); step = 1 if step is None else step
            if not step: raise ValueError("Step for islice() must be a positive integer or None.")
        return object.__new__(cls)._on(_islice(iter(iterable), start, stop, step))
def _islice(it, start, stop, step):
    i = 0
    if stop is not None and stop <= start:
        for _, _x in zip(range(stop), it): pass
        return
    if stop is not None and start == 0 and step == 1:
        if stop <= 0: return
        for x in it:
            i += 1; yield x
            if i >= stop: return
        return
    nxt = start
    for x in it:
        if i == nxt: yield x; nxt += step
        i += 1
        if stop is not None and i >= stop: return
        if stop is not None and nxt >= stop:
            for _, _x in zip(range(stop - i), it): pass
            return
class starmap(_It):
    def __new__(cls, function, iterable, /): return object.__new__(cls)._on(_starmap(function, iter(iterable)))
def _starmap(f, it):
    for a in it: yield f(*a)
class _tee(_It):
    """One reader of a linked list of the values: a cell is [value, next cell], and empty at the end of the list."""
    def __new__(cls, iterable, /):
        s = object.__new__(cls)
        if isinstance(iterable, _tee): s._src = iterable._src; s._at = iterable._at
        else: s._src = [iter(iterable), False]; s._at = []
        return s
    def __next__(self):
        c = self._at
        if not c:
            s = self._src
            if s[1]: raise RuntimeError("tee() iterator is already executing")
            s[1] = True
            try: v = next(s[0])
            finally: s[1] = False
            c.append(v); c.append([])
        self._at = c[1]; return c[0]
    def __copy__(self): return _tee(self)
_tee.__name__ = _tee.__qualname__ = "_tee"
def tee(iterable, n=2, /):
    n = _index(n)
    if n < 0: raise ValueError("n must be >= 0")
    if not n: return ()
    t = _tee(iterable) if not isinstance(iterable, _tee) else iterable; return (t, *[_tee(t) for _ in range(n - 1)])
class zip_longest(_It):
    def __new__(cls, *iterables, fillvalue=None): return object.__new__(cls)._on(_zip_longest([iter(i) for i in iterables], fillvalue))
def _zip_longest(its, fillvalue):
    n = len(its); live = n
    while live:
        r = []
        for i, it in enumerate(its):
            if it is None: r.append(fillvalue); continue
            v = next(it, _m)
            if v is _m:
                its[i] = None; live -= 1; v = fillvalue
                if not live: return
            r.append(v)
        yield tuple(r)
class pairwise(_It):
    def __new__(cls, iterable, /): return object.__new__(cls)._on(_pairwise(iter(iterable)))
def _pairwise(it):
    p = _m
    for x in it:
        if p is not _m: yield (p, x)
        p = x
class batched(_It):
    def __new__(cls, iterable, n, *, strict=False):
        n = _index(n)
        if n < 1: raise ValueError("n must be at least one")
        return object.__new__(cls)._on(_batched(iter(iterable), n, strict))
def _batched(it, n, strict):
    r = []
    for x in it:
        r.append(x)
        if len(r) == n: yield tuple(r); r = []
    if r:
        if strict: raise ValueError("batched(): incomplete batch")
        yield tuple(r)
class product(_It):
    def __new__(cls, *iterables, repeat=1):
        n = _index(repeat)
        if n < 0: raise ValueError("repeat argument cannot be negative")
        if n > _big: raise OverflowError("Python int too large to convert to C ssize_t")
        ps = [tuple(i) for i in iterables] if n else []
        if len(ps) * n > 1 << 28: raise OverflowError("repeat argument too large")
        return object.__new__(cls)._on(_product(ps * n))
def _product(ps):
    if not all(ps): return
    if not ps: yield (); return
    *head, last = ps; ix = [0] * len(head)
    while True:
        h = tuple([p[i] for p, i in zip(head, ix)])
        for x in last: yield (*h, x)
        for k in range(len(ix) - 1, -1, -1):
            ix[k] += 1
            if ix[k] < len(head[k]): break
            ix[k] = 0
        else: return
def _size(r):
    r = _index(r)
    if r < 0: raise ValueError("r must be non-negative")
    if r > _big: raise OverflowError("Python int too large to convert to C ssize_t")
    return r
class permutations(_It):
    def __new__(cls, iterable, r=None):
        p = tuple(iterable)
        if r is not None and not isinstance(r, int): raise TypeError("Expected int as r")
        return object.__new__(cls)._on(_permutations(p, len(p) if r is None else _size(r)))
def _permutations(p, r):
    n = len(p)
    if r > n: return
    ix = list(range(n)); cy = list(range(n, n - r, -1)); yield tuple([p[i] for i in ix[:r]])
    while n:
        for i in range(r - 1, -1, -1):
            cy[i] -= 1
            if cy[i] == 0: ix[i:] = ix[i+1:] + ix[i:i+1]; cy[i] = n - i
            else: j = cy[i]; ix[i], ix[-j] = ix[-j], ix[i]; yield tuple([p[i] for i in ix[:r]]); break
        else: return
class combinations(_It):
    def __new__(cls, iterable, r): return object.__new__(cls)._on(_combinations(tuple(iterable), _size(r)))
def _combinations(p, r):
    n = len(p)
    if r > n: return
    ix = list(range(r)); yield tuple([p[i] for i in ix])
    while True:
        for i in range(r - 1, -1, -1):
            if ix[i] != i + n - r: break
        else: return
        ix[i] += 1
        for j in range(i + 1, r): ix[j] = ix[j-1] + 1
        yield tuple([p[i] for i in ix])
class combinations_with_replacement(_It):
    def __new__(cls, iterable, r): return object.__new__(cls)._on(_cwr(tuple(iterable), _size(r)))
def _cwr(p, r):
    n = len(p)
    if not n and r: return
    ix = [0] * r; yield tuple([p[i] for i in ix])
    while True:
        for i in range(r - 1, -1, -1):
            if ix[i] != n - 1: break
        else: return
        ix[i:] = [ix[i] + 1] * (r - i); yield tuple([p[i] for i in ix])
