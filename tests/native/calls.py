# Functions of Python that a compiled Loup module calls.
import gc, sys
import calls
from calls import *
from impy import LoupError
def fails(f, *a):
    try: print("  no error:", f(*a))
    except Exception as e: print(" ", type(e).__name__ + ":", e)

print(apply([1, 2, 3], lambda n: n * n), total(10, abs), apply([5], int), apply([1], [10, 20].__getitem__))
class Adder:
    def __init__(self, k): self.k = k
    def __call__(self, n): return n + self.k
    def twice(self, n): return 2 * self(n)
print(apply([1, 2], Adder(5)), apply([1, 2], Adder(5).twice), calls.apply.__doc__)
fails(apply, [1], 5); fails(apply, [1], None); fails(apply, [1], lambda: 1); fails(apply, [1], lambda n: "x"); fails(apply, [1], lambda n: 1 << 70)

# What it raises comes out as it was, whatever Loup was doing; Loup can catch it too.
class Mine(Exception): pass
mine = Mine("not this one")
def bad(n):
    if n == 3: raise mine
    return n
try: total(10, bad)
except Mine as e: print(e is mine, e)
def say(e): raise e
print(caught(lambda: None), "|", caught(lambda: say(Mine("text"))), "|", caught(lambda: say(KeyError("k"))), "|", caught(lambda: say(Mine("\ud800"))))
fails(twice, lambda: say(Mine()))

# Every type, there and back.
def quiet(*a):
    print(a[:-3], a[-3], a[-2].name, a[-1]); a[-2].name = "goat"
    return "back\0é", Colour.Green, [Vec(1), Vec(2)], a[-2], b"\0\1", {1: True}
r = everything(quiet); print(r[:3], r[3].name, r[4:])

# `Result`: the value, or LoupError.
print(result(lambda n: n + 1))
fails(result, lambda n: say(LoupError(3)))
fails(result, lambda n: say(LoupError()))
print(result(lambda n: say(LoupError(Oops.Bad(7)))), result(lambda n: say(LoupError(Oops.Worse))))

# Inside each other, both ways.
print(total(4, lambda n: total(n, lambda m: apply([m], lambda k: k + n)[0])))
def deep(n): return 0 if n == 0 else 1 + apply([n - 1], deep)[0]
print(deep(50))
def endless(n): return apply([n], endless)[0]
fails(endless, 1); print(deep(20))

# An object that cannot be copied is lent while the function runs.
p = Pool(); kept = []
def rule(pool, n):
    pool.level += n; pool.put(f"w{pool.level}"); kept.append(pool)
p.rule(rule); p.rule(lambda pool, n: print(" ", pool.level, pool.all()))
print(p.step(2), p.step(3), p.level, p.all())
fails(kept[0].all); fails(lambda: kept[1].level)
p.each(lambda w: print(" ", w, p.level, end=" ")); p.each(lambda w: fails(p.put, "x")); p.update(lambda n: fails(lambda: p.level) or n)
p.clear(); p.rule(lambda pool, n: print(" ", p.put("same one"))); print(p.step(1), p.all())
p.clear(); p.rule(lambda pool, n: say(LoupError(Oops.Bad(n)))); fails(p.step, 4)
p.clear(); p.rule(lambda pool, n: say(Mine("in a rule"))); fails(p.step, 4); p.put("still works"); print(p.all())
print(ask(p, lambda q: q.level == 5 and q.all() == p.all()))
fails(ask, p, lambda q: q.put("no")); fails(ask, p, lambda q: setattr(q, "level", 1)); fails(ask, p, lambda q: p.put("no"))
p.watch(lambda q: True); p.watch(None)

# A struct is changed in place.
v = Vec(1.0, y=2.0)
def shift(w, by): w.x += by; w.tag = "moved"; w.y = 7
move(v, shift); print(v)
print(maker(lambda n: Vec(n, y=n), 4), maker(lambda n: v, 4))

# Functions in fields, and what does not cross.
h = Handler("h", lambda n: n + 1)
print(h.run(1), h, end=" "); h.other = lambda n: n * 100; print(h.run(1)); h.f = lambda n: 0; print(h.run(1))
fails(lambda: h.f); fails(calls.both, 1); fails(calls.adder, 1)

# Loup lets go of a function, and so does Python.
class Watched:
    def __init__(self, n): self.n = n
    def __call__(self, *a): return self.n
    def __del__(self): pass
import weakref
def alive(): gc.collect(); return sum(r() is not None for r in refs)
refs = []
def one(n):
    w = Watched(n); refs.append(weakref.ref(w)); return w
for i in range(100): apply([1], one(i))
print(alive())
p.clear()
for i in range(300): p.rule(one(i))
print(alive()); p.clear()
for i in range(1000): apply([1], abs)
print(alive())
for i in range(300): p.clear(); p.rule(one(i))    # each takes the place of the last
print(alive() < 10); p.clear()

# Garbage while Loup waits.
def litter(n): x = [str(k) for k in range(300)]; return len(x)
print(total(3000, litter), total(200000, lambda n: n & 1))
print(sys.getrecursionlimit() > 0)
def leave(): print("leaving"); sys.exit(3)
twice(leave)
