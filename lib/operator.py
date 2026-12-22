def add(a, b): return a + b
def sub(a, b): return a - b
def mul(a, b): return a * b
def matmul(a, b): return a @ b
def truediv(a, b): return a / b
def floordiv(a, b): return a // b
def mod(a, b): return a % b
def pow(a, b): return a ** b
def lshift(a, b): return a << b
def rshift(a, b): return a >> b
def and_(a, b): return a & b
def or_(a, b): return a | b
def xor(a, b): return a ^ b
def neg(a): return -a
def pos(a): return +a
def invert(a): return ~a
inv = invert
def not_(a): return not a
def truth(a): return bool(a)
def lt(a, b): return a < b
def le(a, b): return a <= b
def eq(a, b): return a == b
def ne(a, b): return a != b
def gt(a, b): return a > b
def ge(a, b): return a >= b
def is_(a, b): return a is b
def is_not(a, b): return a is not b
def is_none(a): return a is None
def is_not_none(a): return a is not None
def contains(a, b): return b in a
def getitem(a, b): return a[b]
def setitem(a, b, c): a[b] = c
def delitem(a, b): del a[b]
def concat(a, b): return a + b
def countOf(a, b): return sum(1 for x in a if x is b or x == b)
def indexOf(a, b):
    for i, x in enumerate(a):
        if x is b or x == b: return i
    raise ValueError("sequence.index(x): x not in sequence")
def index(a): return a.__index__()
def abs(a): return a.__abs__() if hasattr(type(a), "__abs__") else a if a >= 0 else -a
def call(f, /, *a, **k): return f(*a, **k)
def iadd(a, b): a += b; return a
def imul(a, b): a *= b; return a
def itemgetter(*ks):
    if len(ks) == 1: k = ks[0]; return lambda o: o[k]
    return lambda o: tuple([o[k] for k in ks])
def _get(o, p):
    for n in p.split("."): o = getattr(o, n)
    return o
def attrgetter(*ns):
    if len(ns) == 1: n = ns[0]; return lambda o: _get(o, n)
    return lambda o: tuple([_get(o, n) for n in ns])
def methodcaller(n, /, *a, **k): return lambda o: getattr(o, n)(*a, **k)
def length_hint(o, default=0): return len(o) if hasattr(o, "__len__") else default
