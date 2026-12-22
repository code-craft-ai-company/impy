import time
def t(name, f, *a):
    s = time.perf_counter(); r = f(*a); print(f"{name:12} {(time.perf_counter()-s)*1e3:8.1f} ms", r)
def fib(n): return n if n < 2 else fib(n-1) + fib(n-2)
def loop(n):
    s = 0
    for i in range(n):
        if i % 3 == 0: s += i * 2
        else: s -= 1
    return s
def mandel(w):
    c = 0
    for y in range(w):
        for x in range(w):
            zr = zi = 0.0; cr = 3.0*x/w - 2.0; ci = 2.0*y/w - 1.0; i = 0
            while i < 50 and zr*zr + zi*zi < 4.0:
                zr, zi = zr*zr - zi*zi + cr, 2.0*zr*zi + ci; i += 1
            c += i
    return c
class V:
    def __init__(self, x, y): self.x = x; self.y = y
    def add(self, o): return V(self.x + o.x, self.y + o.y)
def objs(n):
    a = V(0, 0); b = V(1, 2)
    for _ in range(n): a = a.add(b)
    return a.x + a.y
def sieve(n):
    p = [True] * (n+1); p[0] = p[1] = False
    i = 2
    while i * i <= n:
        if p[i]:
            j = i * i
            while j <= n: p[j] = False; j += i
        i += 1
    return sum(p)
def dicts(n):
    d = {}
    for i in range(n): d[i % 1000] = d.get(i % 1000, 0) + 1
    return len(d)
def strs(n): return len("".join([str(i) for i in range(n)]))
t("fib(27)", fib, 27); t("loop 1M", loop, 1000000); t("mandel 100", mandel, 100); t("objs 200k", objs, 200000); t("sieve 500k", sieve, 500000); t("dict 500k", dicts, 500000); t("strs 200k", strs, 200000)
