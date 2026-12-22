import time, json, random
from dataclasses import dataclass
def t(name, f):
    best = 9e9
    for _ in range(5):
        a = time.perf_counter(); f(); best = min(best, time.perf_counter() - a)
    print(f"{name:12} {best*1e3:8.2f} ms")
R = random.Random(1); L = [R.randrange(10**6) for _ in range(20000)]; S = [str(x) for x in L]
def srt(): sorted(L); sorted(S); sorted(L, key=lambda x: -x)
def gen():
    def g(n):
        for i in range(n): yield i
    return sum(g(60000))
def exc():
    n = 0
    for i in range(15000):
        try: raise ValueError(i)
        except ValueError: n += 1
def big():
    a = 1
    for i in range(1, 700): a *= i
    return len(str(a))
def comp(): return [x*2 for x in range(60000) if x % 3], {x: x for x in range(20000)}, {x % 7 for x in range(20000)}
def strs():
    for s in S[:6000]: s.upper().lower().strip().replace("1", "22").split("2"); s.find("9"); s.startswith("1"); "-".join([s, s])
def fmt():
    for i in range(12000): f"{i:05d} {i/7:.3f} {i!r}"
def flt():
    for i in range(12000): str(i / 7); float("3.25")
def js(): json.loads(json.dumps({"a": L[:1500], "b": S[:1500]}))
@dataclass
class P: x: int; y: int = 0
def dc(): return [P(i) == P(i, 1) for i in range(8000)]
def mat():
    r = 0
    for i in range(20000):
        match (i % 3, i):
            case (0, x): r += x
            case (1, x) if x > 5: r -= 1
            case _: r += 2
def sl():
    for i in range(20000): L[i:i+10]; S[i]; L[-1]
def call():
    def f(a, b=2, *c, d=4, **e): return a
    for i in range(30000): f(1); f(1, 2, 3, d=5); f(1, z=3)
def cls():
    class A:
        @property
        def p(self): return 1
        def __getitem__(self, i): return i
        def __len__(self): return 3
    a = A()
    for i in range(20000): a.p; a[i]; len(a); isinstance(a, A)
def gcx():
    for i in range(40000): x = [i]; x.append(x)
for n, f in list(dict(srt=srt, gen=gen, exc=exc, big=big, comp=comp, strs=strs, fmt=fmt, flt=flt, js=js, dc=dc, mat=mat, sl=sl, call=call, cls=cls, gcx=gcx).items()): t(n, f)
