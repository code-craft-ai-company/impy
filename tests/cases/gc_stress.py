# allocation-heavy code whose results depend on nothing being freed early
import sys
class Node:
    def __init__(self, v, nxt=None): self.v = v; self.nxt = nxt
def chain(n):
    h = None
    for i in range(n): h = Node([i, str(i)], h)
    return h
def total(h):
    t = 0
    while h: t += h.v[0] + len(h.v[1]); h = h.nxt
    return t
keep = [chain(1000) for _ in range(5)]
for r in range(20): chain(5000)
print([total(k) for k in keep])
def gen(n):
    buf = []
    for i in range(n): buf.append({"i": i, "s": f"x{i}"}); yield buf[-1]["s"] + str(len(buf))
g = [gen(3000) for _ in range(5)]; acc = 0
for i in range(3000):
    for q in g: acc += len(next(q))
print(acc)
d = {}
for i in range(60000): d[f"k{i}"] = (i, [i]); 
for i in range(0, 60000, 2): del d[f"k{i}"]
print(len(d), sum(v[0] for v in d.values()), sum(v[1][0] for v in d.values()))
def closure(i): x = [i] * 3; return lambda y: x[0] + y
fs = [closure(i) for i in range(30000)]; junk = [str(i) * 3 for i in range(100000)]
print(sum(f(1) for f in fs), len(junk[-1]))
def rec(n): a = [n]; return a[0] + (rec(n - 1) if n else 0)
for _ in range(300): s = rec(400)
print(s); cyc = []
for i in range(50000): a = []; b = [a]; a.append(b)
s = ""
for i in range(20000): s += chr(97 + i % 26)
print(len(s), hash(s) == hash("".join(chr(97 + i % 26) for i in range(20000))))
try:
    def boom(n): l = ["y" * n]; return boom(n - 1) if n else 1 / 0
    boom(200)
except ZeroDivisionError as e: print("zd", sorted(["b", "a"], key=lambda k: [k] * 50))
class M(type): pass
cl = [M(f"C{i}", (), {"a": [i]}) for i in range(500)]; junk = [[i] for i in range(200000)]
print(sum(c.a[0] for c in cl), cl[7].__name__)
