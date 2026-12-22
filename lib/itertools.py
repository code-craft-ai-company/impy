_m = object()
class count:
    def __init__(self, start=0, step=1): self._n = start; self._s = step
    def __iter__(self): return self
    def __next__(self): n = self._n; self._n = n + self._s; return n
    def __repr__(self): return f"count({self._n})" if self._s == 1 else f"count({self._n}, {self._s})"
def cycle(it):
    s = []
    for x in it: yield x; s.append(x)
    while s: yield from s
def repeat(x, times=None):
    if times is None:
        while True: yield x
    for _ in range(times): yield x
def accumulate(it, func=None, *, initial=None):
    it = iter(it); t = initial
    if t is None:
        for t in it: break
        else: return
    yield t
    for x in it: t = t + x if func is None else func(t, x); yield t
class chain:
    def __init__(self, *its): self._g = _chain(its)
    def __iter__(self): return self
    def __next__(self): return next(self._g)
    @classmethod
    def from_iterable(cls, its): c = cls(); c._g = _chain(its); return c
def _chain(its):
    for i in its: yield from i
def compress(d, s): return (a for a, b in zip(d, s) if b)
def dropwhile(p, it):
    it = iter(it)
    for x in it:
        if not p(x): yield x; break
    yield from it
def takewhile(p, it):
    for x in it:
        if not p(x): return
        yield x
def filterfalse(p, it):
    for x in it:
        if not (p(x) if p else x): yield x
class groupby:
    def __init__(self, it, key=None): self._it = iter(it); self._key = key or (lambda x: x); self._cur = self._tgt = self._v = _m; self._id = None; self._done = False
    def __iter__(self): return self
    def _adv(self):
        self._v = next(self._it); self._cur = self._key(self._v)
    def __next__(self):
        self._id = object()
        while self._cur is _m or self._cur == self._tgt: self._adv()
        self._tgt = self._cur; return (self._cur, self._grp(self._tgt, self._id))
    def _grp(self, tgt, id):
        while self._id is id and self._cur == tgt:
            yield self._v
            try: self._adv()
            except StopIteration: self._cur = _m; self._tgt = _m; return
def islice(it, *a):
    s = slice(*a); start = s.start or 0; step = s.step or 1; stop = s.stop
    for v in (start, stop, step):
        if v is not None and v < 0: raise ValueError("Indices for islice() must be None or an integer: 0 <= x <= sys.maxsize.")
    return _islice(iter(it), start, stop, step)
def _islice(it, start, stop, step):
    i = 0; nxt = start
    if stop is not None and stop <= start:
        for _, _x in zip(range(stop), it): pass
        return
    for x in it:
        if i == nxt: yield x; nxt += step
        i += 1
        if stop is not None and i >= stop: return
def starmap(f, it):
    for a in it: yield f(*a)
def tee(it, n=2):
    it = iter(it); qs = [[] for _ in range(n)]
    def g(q):
        while True:
            if not q:
                try: v = next(it)
                except StopIteration: return
                for o in qs: o.append(v)
            yield q.pop(0)
    return tuple(g(q) for q in qs)
def zip_longest(*its, fillvalue=None):
    its = [iter(i) for i in its]; n = len(its); live = n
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
def pairwise(it):
    p = _m
    for x in it:
        if p is not _m: yield (p, x)
        p = x
def batched(it, n, *, strict=False):
    if n < 1: raise ValueError("n must be at least one")
    it = iter(it)
    while b := tuple(islice(it, n)):
        if strict and len(b) != n: raise ValueError("batched(): incomplete batch")
        yield b
def product(*its, repeat=1):
    ps = [tuple(i) for i in its] * repeat; r = [()]
    if not all(ps): return
    ix = [0] * len(ps)
    while True:
        yield tuple([p[i] for p, i in zip(ps, ix)])
        for k in reversed(range(len(ps))):
            ix[k] += 1
            if ix[k] < len(ps[k]): break
            ix[k] = 0
        else: return
def permutations(it, r=None):
    p = tuple(it); n = len(p); r = n if r is None else r
    if r > n: return
    ix = list(range(n)); cy = list(range(n, n - r, -1)); yield tuple([p[i] for i in ix[:r]])
    while n:
        for i in reversed(range(r)):
            cy[i] -= 1
            if cy[i] == 0: ix[i:] = ix[i+1:] + ix[i:i+1]; cy[i] = n - i
            else: j = cy[i]; ix[i], ix[-j] = ix[-j], ix[i]; yield tuple([p[i] for i in ix[:r]]); break
        else: return
def combinations(it, r):
    p = tuple(it); n = len(p)
    if r > n: return
    ix = list(range(r)); yield tuple([p[i] for i in ix])
    while True:
        for i in reversed(range(r)):
            if ix[i] != i + n - r: break
        else: return
        ix[i] += 1
        for j in range(i + 1, r): ix[j] = ix[j-1] + 1
        yield tuple([p[i] for i in ix])
def combinations_with_replacement(it, r):
    p = tuple(it); n = len(p)
    if not n and r: return
    ix = [0] * r; yield tuple([p[i] for i in ix])
    while True:
        for i in reversed(range(r)):
            if ix[i] != n - 1: break
        else: return
        ix[i:] = [ix[i] + 1] * (r - i); yield tuple([p[i] for i in ix])
