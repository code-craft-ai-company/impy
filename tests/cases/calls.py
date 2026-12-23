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
