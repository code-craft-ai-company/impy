"""Everything that must defeat or refresh the cached per-class facts behind object creation and attributes."""
import abc
class A:
    k = "class"
    def __init__(self, x, y=2): self.x = x; self.y = y
    def m(self): return "m", self.x
def show(f):
    try: print(f())
    except Exception as e: print(type(e).__name__, e)
def new(*a, **k): return lambda: vars(A(*a, **k))
for f in (new(1, 5), new(1), new(), new(1, 2, 3), new(x=1), new(1, z=2)): show(f)
a = A(1, 2); show(a.m); a.m = lambda: "own m"; show(a.m); show(lambda: a.m()); del a.m; show(lambda: a.m())
# changing the class after use
A.__init__ = lambda self, q: setattr(self, "q", q); show(new(7)); show(new(1, 2))
def ret(self): return 5
A.__init__ = ret; show(lambda: A())
del A.__init__; show(lambda: vars(A())); show(lambda: A(1))
A.__new__ = staticmethod(lambda c, *r: "made"); show(lambda: A(1, 2)); del A.__new__; show(lambda: type(A()).__name__)
b = A(); b.k = "inst"; print(b.k, A.k); del b.k; print(b.k)
def k(s): return "prop"
A.k = property(k); print(b.k); show(lambda: setattr(b, "k", 1)); b.__dict__["k"] = "hidden"; print(b.k); del A.k; print(b.k)
A.__setattr__ = lambda s, n, v: object.__setattr__(s, n, ("via", v)); b.z = 1; print(b.z); del A.__setattr__; b.z = 1; print(b.z)
A.__getattribute__ = lambda s, n: "got " + n; print(b.z, b.nope); del A.__getattribute__; print(b.z); show(lambda: b.nope)
A.__getattr__ = lambda s, n: "miss " + n; print(b.nope, b.z); del A.__getattr__; show(lambda: b.nope)
# through a base class and __bases__ order
class P:
    def __init__(self): self.p = 1
class C(P): pass
print(vars(C())); P.__init__ = lambda self: setattr(self, "p", 2); print(vars(C())); C.__init__ = lambda self: None; print(vars(C()))
class D(P):
    def __init__(self): super().__init__(); self.d = 1
print(vars(D())); print([vars(D()) for _ in range(3)][2])
# changing __class__
c = C(); c.v = 1; c.__class__ = D; print(type(c).__name__, c.v); c.w = 2; print(vars(c))
# slots
class S:
    __slots__ = ("x", "_y")
    def __init__(self, x): self.x = x
s = S(1); print(s.x); show(lambda: setattr(s, "zz", 1)); show(lambda: s._y); s._y = 3; print(s._y); del s.x; show(lambda: s.x)
class T(S): pass
t = T(1); t.zz = 5; print(t.zz, t.x)
class U(S): __slots__ = ("u",)
u = U(1); u.u = 2; print(u.u, u.x); show(lambda: setattr(u, "vv", 1))
# abstract, metaclass __call__, __new__, builtin bases
class Ab(abc.ABC):
    @abc.abstractmethod
    def f(self): ...
    def __init__(self): self.i = 1
show(lambda: Ab())
class Con(Ab):
    def f(self): return self.i
print(Con().f())
class M(type):
    def __call__(c, *a): return ("meta", super().__call__(*a).n)
class N(metaclass=M):
    def __init__(self, n): self.n = n
print(N(4))
class O:
    def __new__(c, n): o = super().__new__(c); o.n = n; return o
    def __init__(self, n): self.n += 1
print(O(1).n)
class L(list):
    def __init__(self, *a): super().__init__(a); self.tag = "t"
print(L(1, 2), L(1).tag)
class Er(Exception):
    def __init__(self, a): self.a = a
print(repr(Er(3)), Er(3).a, Er(3).args)
class F(float):
    def __init__(self, v): self.half = v / 2
print(F(3.0), F(3.0).half)
# many attributes, odd names, exceptions inside __init__, init that lets go of self, recursion
class Big:
    def __init__(self, n):
        for i in range(n): setattr(self, "a%d" % i, i)
print([len(vars(Big(n))) for n in (0, 3, 8, 9, 20, 1)], sum(vars(Big(20)).values())); g = Big(12); g.a11 = "x"; g.a99 = "y"; print(g.a11, g.a99, g.a0)
setattr(g, "a" + "0", "dyn"); print(g.a0, list(vars(g))[:2])
class Bad:
    def __init__(self): self.x = 1; raise KeyError("no")
show(lambda: Bad())
class Gone:
    def __init__(self): self.x = [1]; self = None; l = [[i] for i in range(120000)]
print(Gone().x)
class R:
    def __init__(self, n): self.kid = R(n - 1) if n else None
r = R(100); n = 0
while r: r = r.kid; n += 1
print(n)
def deep(): 
    class Q:
        def __init__(self): Q()
    Q()
show(lambda: deep() if False else "skip")
try: deep()
except RecursionError as e: print("RecursionError")
