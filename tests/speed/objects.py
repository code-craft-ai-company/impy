import time
class V:
    def __init__(self, x, y): self.x = x; self.y = y
    def add(self, o): return V(self.x + o.x, self.y + o.y)
    def get(self): return self.x
class S:
    __slots__ = ("x", "y")
    def __init__(self, x, y): self.x = x; self.y = y
class E: pass
def t(name, f, n=300000):
    best = 1e9
    for _ in range(3):
        s = time.perf_counter(); f(n); best = min(best, time.perf_counter() - s)
    print(f"{name:18}{best/n*1e9:8.0f} ns")
def loop(n):
    for _ in range(n): pass
def empty(n):
    for _ in range(n): E()
def init(n):
    for _ in range(n): V(1, 2)
def slots(n):
    for _ in range(n): S(1, 2)
def add(n):
    a = V(0, 0); b = V(1, 2)
    for _ in range(n): a = a.add(b)
def meth(n):
    a = V(0, 0)
    for _ in range(n): a.get()
def attr(n):
    a = V(0, 0)
    for _ in range(n): a.x
def setat(n):
    a = V(0, 0)
    for _ in range(n): a.x = 1
def tup(n):
    x = 1
    for _ in range(n): (x, x)
def lst(n):
    x = 1
    for _ in range(n): [x, x]
def keep(n): l = [V(i, i) for i in range(n)]
def g(x, y): pass
def fn(n):
    for _ in range(n): g(1, 2)
for f in (loop, fn, attr, setat, meth, tup, lst, empty, init, slots, add, keep): t(f.__name__, f)
