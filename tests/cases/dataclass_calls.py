from dataclasses import *
@dataclass
class A: x: int; y: int = 2; z: list = field(default_factory=list)
@dataclass(frozen=True, order=True)
class F: a: float; b: str = "q"
@dataclass
class Post:
    x: int; y: int = 5
    def __post_init__(self): self.s = self.x + self.y
@dataclass
class BadPost:
    x: int
    def __post_init__(self): raise ValueError("bad", self.x)
@dataclass
class Hook:
    x: int; y: int = 1
    def __setattr__(self, n, v): print("set", n, v); object.__setattr__(self, n, v)
@dataclass
class Sub(A): w: int = 9
@dataclass(slots=True)
class Sl: p: int; q: int = 3
@dataclass
class KO: a: int; _: KW_ONLY; b: int = 2
@dataclass
class Iv:
    a: int; b: InitVar[int] = 4
    def __post_init__(self, b): self.c = self.a * b
@dataclass
class Node: v: int; n: object = None
@dataclass
class Prop:
    x: int
    @property
    def dbl(self): return self.x * 2
class Child(A):
    def __init__(self, q): super().__init__(q, z=[q]); self.q = q
class E(A): pass
@dataclass
class Empty: pass
@dataclass
class Many: a: int; b: int; c: int; d: int; e: int; f: int; g: int; h: int; i: int; j: int = 0
def t(f, *a, **k):
    try: r = f(*a, **k); print(r); return r
    except RecursionError: print("RecursionError")
    except Exception as x: print(type(x).__name__, x)
for C in A, F, Post, BadPost, Hook, Sub, Sl, KO, Iv, Node, Prop, Child, E, Empty, Many:
    t(C); t(C, 1); t(C, 1, 2); t(C, 1, 2, 3, 4, 5); t(C, x=1); t(C, 1, x=1); t(C, y=1); t(C, 1, y=7); t(C, a=1, b=2); t(C, 1, b=5); t(C, y=1, x=2); t(C, *[1], **{"y": 3}); t(C, *range(9)); t(C, *range(8), i=4)
a, b = A(1), A(1)
print(a == b, a.z is b.z, a != b, a == E(1), a == 5, a.__eq__(5), A.__eq__(a, b), A.__init__(a, 7), a, a == b)
del a.x
t(lambda: a == b); t(lambda: b == a)
print(F(1.0) < F(1.0, "r"), sorted([F(2.0), F(1.0, "z"), F(1.0)]), hash(F(1.0)) == hash(F(1.0)), {F(1.0): 1}[F(1.0)])
t(lambda: setattr(F(1.0), "a", 2)); n = float("nan"); f = F(n); print(f == f, F(n) == F(n), F(float("nan")) == F(n))
def chain(k):
    x = None
    for i in range(k): x = Node(i, x)
    return x
print(chain(100) == chain(100)); t(lambda: chain(20000) == chain(20000))
x = Node(1); x.n = x; print(x == x)
class Cnt:
    k = 0
    def __eq__(self, o): Cnt.k += 1; return "yes"
print(Node(Cnt()) == Node(Cnt()), Cnt.k)
class BadEq:
    def __eq__(self, o): 1 / 0
t(lambda: Node(BadEq()) == Node(BadEq()))
class GcEq:
    def __eq__(self, o): x = [[i] for i in range(50000)]; return True
class P2:
    @property
    def v(self): return [[i] for i in range(50000)][5]
print(Node(GcEq(), [1, 2]) == Node(GcEq(), [1, 2]))
@dataclass
class GF: a: int = 1; b: list = field(default_factory=lambda: [[i] for i in range(60000)][3]); c: list = field(default_factory=lambda: [[i] for i in range(60000)][4])
print([GF() for _ in range(4)], GF(b=2), GF(3, c=1))
def boom(): raise KeyError("f")
@dataclass
class BF: a: int = field(default_factory=boom)
t(BF); t(BF, 1)
print(replace(A(1, 2), y=9), asdict(A(1, 2, [3])), astuple(A(1)), vars(A(1)), A.__init__.__dict__, A.__init__.__name__, A.__eq__.__dict__)
for i in range(300): assert A(i) == A(i, 2, []) and A(i) != A(i + 1)
A.x = 5; print(A(3), A.x)
@dataclass
class Dsc:
    x: int
    class D:
        def __get__(self, o, c): return "got"
        def __set__(self, o, v): print("dset", v)
Dsc.x = Dsc.D(); print(Dsc(4), Dsc(1) == Dsc(2))
