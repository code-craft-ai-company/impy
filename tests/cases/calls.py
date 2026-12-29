# Calls whose frames start on their own arguments, and the short paths for methods, properties and builtins.
import sys
class A:
    k = 5
    def __init__(self, x=1, y=2): self.x = x; self.y = y
    def m(self): return self.x
    def d(self, a, b=10, *, c=3): return a, b, c
    def e(self, a, b=10, c="z"): a = a; loc = [a, b, c]; self = None; return loc
    def rec(self, n): return n if n == 0 else self.rec(n - 1) + 1
    def junk(self, a, b): x1 = [a]; x2 = [b]; x3 = [[i] for i in range(20000)]; return x1 + x2 + x3[:1]
    def __getitem__(self, i): return ("item", i)
    def __len__(self): return self.x
    def __call__(self, *a, **k): return a, k
    @property
    def p(self): return self.x * 2
    @property
    def bad(self): raise AttributeError("inside")
    @property
    def boom(self): return 1 // 0
    @staticmethod
    def s(a, b=2): return a, b
    @classmethod
    def c(cls, a=1): return cls.__name__, a
class B(A):
    def __getattr__(self, n): return "fallback " + n
class C(A):
    __slots__ = ("q",)
    def m(self): return super().m() + 100
def t(f, *a, **k):
    try: r = f(*a, **k); print(r)
    except Exception as e: print(type(e).__name__, e)
def two(a, b=2, c=3): return a, b, c
def swap(a, b): a, b = b, a; return a, b
a = A(); b = B(7); c = C(8)
print(a.m(), b.m(), c.m(), a.e(1), a.e(1, 2), a.e(1, 2, 3), a.d(1), a.d(1, c=9), a.rec(50))
# arguments that are calls themselves, with other values waiting around them
print(two(two(1), two(2, 3), two(4, 5, 6)), [two(i, two(i)) for i in range(3)], (1, two(2), 3, a.e(two(5), a.e(6))), {two(1): a.m(), "k": two(2)[1] + a.e(3)[0]})
print(two(1) + two(2) + (a.m() + two(3)[0] * a.m(),), f"{two(1)} {a.e(2)} {a.m():>{two(5)[0]}}", swap(swap(1, 2), swap(3, 4)))
print([a.junk([i], [i + 1]) for i in range(6)], a.junk(a.junk(1, 2), a.junk(3, 4)))
print(two(x := two(1), x, (y := 5)), x, y, two(*[1, 2]), two(1, c=4), two(c=1, a=2))
# instance attributes in front of the class
a.m = lambda: "own"; print(a.m(), a.e(0)); del a.m; print(a.m())
A.m = lambda self: "new"; print(a.m(), c.m if False else b.m()); A.m = two; print(a.m()[1:])
A.k = property(lambda s: "prop"); print(a.k); a.__dict__["k"] = 1; print(a.k); del A.k; print(a.k)
for i in range(12): setattr(a, f"z{i}", i)
a.z3 = lambda *q: ("z3", q); print(a.z3(1), a.z4, a.e(4))
a.__dict__["".join(["d", ""])] = lambda x: ("shadow", x); print(a.d(1))
for f in (lambda: a.bad), (lambda: b.bad), (lambda: a.boom), (lambda: b.boom), (lambda: b.nothing), (lambda: a.nothing), (lambda: a.nothing()), (lambda: b.nothing()): t(f)
for f in two, a.e, lambda *q, **k: sorted(vars(A(*q, **k)).items()), a.s, a.c: t(f); t(f, 1); t(f, 1, 2); t(f, 1, 2, 3); t(f, 1, 2, 3, 4); t(f, 1, zz=1); t(f, a=1)
t(lambda: two()); t(lambda: two(1, 2, 3, 4)); t(lambda: a.e()); t(lambda: a.e(1, 2, 3, 4)); t(lambda: A.e()); t(lambda: A(1, 2, 3)); t(lambda: a.p()); t(lambda: a[3]); t(lambda: a[1:2]); t(lambda: len(b)); t(lambda: a(1, z=2))
print(A(5).y, A(5, 6).y, A(y=9).x, A().p, C(3).p)
# from generators, whose frames are elsewhere
def g(n):
    for i in range(n): yield two(i, a.e(i)), (yield a.p), a.rec(3)
print(list(g(3)))
def deep(n): return 1 if n == 0 else deep(n - 1) + 1
def deep2(n, *r): return 1 if n == 0 else deep2(n - 1) + 1
class R:
    def __getitem__(s, i): return s[i + 1]
    def __len__(s): return len(s)
    def __eq__(s, o): return s == o
    @property
    def p(s): return s.p
    def m(s): return s.m()
    def __add__(s, o): return s + o
for f in (lambda: deep(10**6)), (lambda: deep2(10**6)), (lambda: R()[0]), (lambda: len(R())), (lambda: R().p), (lambda: R().m()), (lambda: R() == R()), (lambda: R() + 1):
    try: f()
    except RecursionError: print("RecursionError")
print(deep(400), a.rec(300))
# builtins and their methods
class L(list):
    def extra(self): return len(self)
l = L([3, 1]); l.append(2); l.sort(); print(l, l.extra(), l.index(2), len(l), sorted(l, key=lambda q: -q))
class U: up = str.upper; ap = list.append
t(lambda: U().up()); t(lambda: U().ap(1)); t(lambda: [].append()); t(lambda: [].append(1, 2)); t(lambda: "a".upper(1)); t(lambda: len()); t(lambda: len(1, 2)); t(lambda: list.append(1, 2)); t(lambda: "a,b".split(sep=",", maxsplit=1)); t(lambda: isinstance(1)); t(lambda: str.upper(L()))
class S(str): pass
print(S("ab").upper(), str.upper(S("x")), S("a b").split(), isinstance(S("q"), str), S("abc").find("c"))
def many(a0, a1, a2, a3, a4, a5=5, a6=6, a7=7): return a0 + a1 + a2 + a3 + a4 + a5 + a6 + a7
print(many(0, 1, 2, 3, 4), many(1, 1, 1, 1, 1, 1, 1, 1), many(1, 1, 1, 1, many(0, 0, 0, 0, 0), many(1, 1, 1, 1, 1, 1)))
try: print(two(1, a.boom))
except ZeroDivisionError as e:
    try: two(1, two(2, a.e(1, 2, 3, 4)))
    except TypeError as f: print(e, f, two(3))
    finally: print(two(4))

# ---- what the shortcuts for objects have to notice
class P:
    def __init__(self, x, y=None, *more):
        self.x = x; self.y = y
class Q:
    def __init__(self, x, y): self.x = x; self.y = y
    def get(self): return self.x
    def both(self): return self.x, self.y

# the same attributes, made in another order, or missing
class Order:
    def __init__(self, flip):
        if flip: self.b = 1; self.a = 2
        else: self.a = 1; self.b = 2
        if flip == 2: self.c = 3
print([(o.a, o.b, list(o.__dict__), hasattr(o, "c")) for o in map(Order, (0, 1, 2, 0, 2, 1))])
for f in (0, 1, 2) * 2:
    o = Order(f); o.b = 9; o.a += 1; o.d = 5; o.b += 1; print(o.__dict__, end=" ")
print()

# more attributes than fit in the object, gone ones, and a table with an index
def grow(n):
    o = Q(1, 2)
    for i in range(n): setattr(o, "k%d" % i, i)
    return o
for n in (0, 1, 5, 6, 7, 8, 9, 30, 3): 
    o = grow(n); print(len(o.__dict__), o.both(), sum(v for v in o.__dict__.values()), end=" ")
    if n > 4:
        del o.x, o.k2
        o.x = 7; o.k9 = 1; print(o.x, o.k3, o.k9, list(o.__dict__)[-2:], hasattr(o, "k2"), end=" ")
print()
def wide(o):
    o.a = 1; o.b = 2; o.c = 3; o.d = 4; o.e = 5; o.f = 6; o.g = 7; o.h = 8; o.i = 9; o.j = 10
    o.a += o.j; return o.a + o.b + o.c + o.d + o.e + o.f + o.g + o.h + o.i + o.j
class Bare: pass
print([wide(Bare()) for _ in range(3)], wide(Q(0, 0)))

# the class gets the name afterwards
def read(o): return o.x
def write(o, v): o.x = v
o = Q(1, 2); print(read(o), read(o), end=" ")
Q.x = 5; print(read(o), read(o), end=" ")
Q.x = property(lambda s: "prop", lambda s, v: print("set", v, end=" ")); print(read(o), end=" "); write(o, 3); print(o.__dict__, end=" ")
del Q.x; print(read(o)); write(o, 4); print(read(o))
def spy(self, n, v): print("setattr", n, end=" "); object.__setattr__(self, n, v)
Q.__setattr__ = spy; write(o, 5); q = Q(6, 7); del Q.__setattr__; write(q, 8); print(read(o), read(q))
Q.__getattribute__ = lambda s, n: "all" if n == "x" else object.__getattribute__(s, n); print(read(o), o.get(), end=" ")
del Q.__getattribute__; print(read(o), o.get())

# a method covered by an attribute of the object, and uncovered again
o = Q(1, 2); print(o.get(), end=" "); o.get = lambda: "own"; print(o.get(), end=" "); del o.get; print(o.get(), end=" ")
Q.get = lambda self, k=3: k; print(o.get(), o.get(4))

# another class, another dict, a shared dict
class R(Q): z = 1
o = Q(1, 2); o.__class__ = R; print(read(o), o.z, o.both(), end=" ")
d = o.__dict__; d["x"] = "d"; print(read(o), end=" "); write(o, "w"); print(d, end=" ")
o.__dict__ = {"y": 1, "x": 2}; print(read(o), o.both(), d, end=" ")
d2 = dict(x=1); o.__dict__ = d2; o.y = 5; print(d2, vars(o) is d2)
o.__dict__["".join(["n", "ew"])] = 1; o.new += 1; print(o.new, o.__dict__)

# __slots__
class S:
    __slots__ = "x", "y"
    def __init__(self, x): self.x = x
s = S(1); s.y = 2; print(read(s), s.y, end=" ")
for t in (1, 2):
    try: s.z = 1
    except AttributeError as e: print("no z", end=" ")
del s.x
try: read(s)
except AttributeError as e: print("no x")

# __init__ that lets go of self, returns something, raises, calls itself, or is not there yet
class I:
    def __init__(self, n): self.n = n; self = None; [[] for _ in range(20)]
print([I(i).n for i in range(3)])
class J:
    def __init__(self, a): self.a = a; return a
print(J(None).a)
for v in (1, "s"):
    try: J(v)
    except TypeError as e: print(e)
class N:
    def __init__(self, d): self.d = d; self.kid = N(d - 1) if d else None
n = N(50); k = 0
while n: n = n.kid; k += 1
print(k)
try: N(10**6)
except RecursionError as e: print("RecursionError")
print(N(3).kid.kid.d)
for a in ((), (1,), (1, 2, 3)):
    try: print(Q(*a).x)
    except TypeError as e: print(e)
try: Q()
except TypeError as e: print(e)
try: Q(1)
except TypeError as e: print(e)
print(Q(y=1, x=2).both(), P(1).y, P(1, 2, 3).y, P(x=5).x)
class L:
    def __init__(self): self.a = 1
L(); L.__init__ = lambda self: setattr(self, "b", 2); print(L().__dict__); L.__new__ = lambda c: "new"; print(L())

# collections while objects are being made, kept and dropped, with their attributes in them or not
import gc
keep = []
for i in range(60000):
    o = Q(i, [i]); o.extra = (i,)
    if i % 600 == 0:
        keep.append(o); setattr(o, "k%d" % (i % 7), str(i)); e = Order(i % 3); e.me = e; keep.append(e); gc.collect() if i % 12000 == 0 else None
print(len(keep), all(o.y == [o.x] and o.extra == (o.x,) for o in keep[::2]), sum(len(o.__dict__) for o in keep), keep[-2].__dict__)

# loops over ranges end where they should, once and for all
it = iter(range(3)); print([*it], [*it], next(it, "end"))
it = iter(range(2**47 - 2, 2**47 + 2)); print([x - 2**47 for x in it], [*range(5, 5)], [x for x in range(3, 0)])
it = iter(range(4))
for x in it:
    if x == 1: break
for x in it: print(x, end=" ")
print()

# functions whose frame does not start at their arguments, and defaults
def dflt(a, b=2, c=3): t = a + b; return t + c
def gen():
    for i in range(3): yield dflt(i), dflt(i, 1), dflt(i, 1, 1), Q(i, i).both(), (yield)
g = gen(); print([next(g) for _ in range(5)])
try: dflt(1, 2, 3, 4)
except TypeError as e: print(e)
