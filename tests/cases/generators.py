def g(n):
    r = 0
    for i in range(n):
        x = yield i+r
        if x: r += x
    return r
it=g(5); print(next(it), it.send(10), next(it), list(it))
def d():
    r = yield from g(2); print('ret',r); yield from "xy"; yield from [9]; return 'done'
x=d()
while 1:
    try: print(next(x))
    except StopIteration as e: print(e.value); break
def inf():
    i=0
    while True: yield i; i+=1
import itertools as I
print(list(I.islice(inf(),5)), [a for a,_ in zip(inf(),range(3))], sum(i*i for i in range(10)), list((i,j) for i in range(2) for j in range(2)), max((len(w),w) for w in ["a","bbb","cc"]))
def tree(t):
    if t: yield from tree(t[0]); yield t[1]; yield from tree(t[2])
print(list(tree(((None,1,None),2,(None,3,None)))))
def tf():
    for i in range(3):
        try:
            try: yield i
            finally: print('in',i)
        except ValueError as e: print('caught',e); yield 'c'
q=tf(); print(next(q), q.throw(ValueError('z')), next(q), next(q)); q.close(); print(list(q))
def ctx():
    with open_('a') as a, open_('b') as b: yield a+b
class open_:
    def __init__(s,n): s.n=n
    def __enter__(s): print('+',s.n); return s.n
    def __exit__(s,*a): print('-',s.n)
print(list(ctx()))
q=g(1); print(type(q).__name__, q.gi_running, iter(q) is q, q.__name__)
for f in (lambda: g(1).send(5), lambda: next(iter(())), lambda: next(iter(()), 'dflt')):
    try: print(f())
    except (TypeError,StopIteration) as e: print(type(e).__name__,e)
def selfref():
    try: next(me)
    except ValueError as e: print(e)
    yield
me=selfref(); next(me)
def swallow():
    while 1:
        try: yield
        except GeneratorExit: yield 5
q=swallow(); next(q)
try: q.close()
except RuntimeError as e: print(e)
def yexpr(): 
    a = (yield 1, (yield 2)), [(yield 3)], {'k': (yield 4)}, f"{(yield 5)}"
    return a
q=yexpr(); l=[next(q)]
try:
    for i in 'abcde': l.append(q.send(i))
except StopIteration as e: print(l, e.value)
def pipeline(src,*fs):
    for f in fs: src=f(src)
    return src
print(list(pipeline(range(10), lambda s:(x*2 for x in s), lambda s:(x for x in s if x%3==0))))
def locs():
    a=1; b=[1,2]; 
    for c in b:
        d=c*a; yield d; a+=d
    yield a,b,c,d
print(list(locs())); print(sum(1 for _ in g(1000)))
def match_gen():
    while True:
        m = yield
        match m:
            case int(n): print('i',n)
            case [a,*r]: print('l',a,r)
            case _: print('?')
q=match_gen(); next(q)
for v in (1,[1,2],'a'): q.send(v)
print([list(gg) for gg in [(j for j in range(i)) for i in range(3)]], (lambda: [(yield)])().__class__.__name__)

# ---- what the shortcuts for generators have to notice
import sys, weakref, gc
def st(g): return inspect.getgeneratorstate(g) if False else (g.gi_running, g.gi_frame is None, g.gi_suspended)
def cnt(n):
    for i in range(n): yield i
    return "end"
def log(f, *a):
    try: print(f(*a), end=" ")
    except BaseException as e: print(type(e).__name__, e, repr(e.__cause__), repr(e.__context__), end="; ")
g = cnt(2); print(st(g)); log(g.send, 1); log(next, g); print(st(g)); log(g.send, 5); log(next, g); log(next, g); log(g.send, 3); log(next, g, "d"); print(st(g))
# itself, while it runs
def me():
    yield 1
    try: next(h)
    except ValueError as e: yield str(e)
    try: h.send(None)
    except ValueError as e: yield str(e)
    yield h.gi_running
h = me(); print(list(h))
# StopIteration out of one, exceptions thrown in at every place, handled ones kept apart
def si():
    yield 1
    raise StopIteration(4)
g = si(); next(g); log(next, g); log(next, g); print()
def catcher():
    n = 0
    while n < 4:
        try: x = yield n
        except KeyError as e: print("caught", e, repr(sys.exception()), end=" "); y = yield "in"; print(repr(sys.exception()), y, end=" ")
        else: print("got", x, end=" ")
        finally: n += 1
g = catcher(); next(g)
try: raise OSError("outer")
except OSError:
    print(g.throw(KeyError("k"))); print(repr(sys.exception()), g.send("s"), repr(sys.exception()))
print(g.send(1), sys.exception()); log(g.throw, ZeroDivisionError("z")); log(next, g); print()
g = cnt(3); log(g.throw, KeyError(1)); log(next, g); print(st(g))
g = cnt(3); next(g); g.close(); print(list(g), st(g))
def stubborn():
    while 1:
        try: yield 1
        except GeneratorExit: pass
        if done: return
done = False; g = stubborn(); next(g); log(g.close); done = True; print(g.close())
# branches over yields: forward, backward, nested, out of finally
def maze(n):
    for i in range(n):
        if i % 2:
            if i == 5: continue
            yield i
        else:
            for j in range(i):
                if j == 3: break
                if j and i % 4: yield i, j; continue
                k = j
                while k: k -= 1; yield "w" if k else "v"
            else:
                yield "else"
        try:
            if i == 7: return "seven"
            if i == 3: yield "three"
        finally:
            yield -i
def outer(): r = yield from maze(9); yield r
print(*outer())
def inner():
    try: t = yield 1; print("t", t, end=" "); yield t
    except KeyError: yield "k"
    return "r"
def deleg():
    while 1: r = yield from inner(); yield r
g = deleg(); print(next(g), g.send(7), next(g), next(g), g.throw(KeyError()), next(g), next(g)); g.close()
def nest(n):
    if n: yield n; yield from nest(n - 1); yield -n
print(*nest(12)); 
def tree(d): return None if not d else (tree(d - 1), d, tree(d - 1))
def walk(t):
    if t: yield from walk(t[0]); yield t[1]; yield from walk(t[2])
print(sum(walk(tree(10))), max(walk(tree(5))))
# too deep, and good again
def deep(n): yield from deep(n + 1)
log(next, deep(0)); print(next(cnt(3)), sum(cnt(5)))
# what was sent lives as long as it should
class W: pass
def hold():
    while 1: x = yield; del x
g = hold(); next(g); w = W(); r = weakref.ref(w); g.send(w); del w; gc.collect(); [0 for _ in range(3)]; print(r() is None)
def junk():
    keep = []
    for i in range(30000): keep.append([i]) if i % 100 == 0 else None; x = yield [i]; assert x == (i,), x
    yield keep
g = junk(); v = next(g)
for i in range(30000): assert v == [i] or i == 0; v = g.send((i,))
print(len(v), v[7], v[-1])
# bound methods as values
class B:
    def __init__(self): self.t = []
    def two(self, a, b=9): self.t.append((a, b)); return self
    @classmethod
    def c(cls, x): return cls.__name__, x
    @staticmethod
    def s(x): return x
b = B(); f = b.two; f(1); f(2, 3); f(b=5, a=4); print(b.t, b.c(1), b.s(2)); c = b.c; s = b.s; print(c(3), s(4)); log(f); log(f, 1, 2, 3); a = b.t.append; a(0); print(b.t[-1]); log(a); log(a, 1, 2); print()
def rec(self, n): m = self.r; return n if n == 0 else m(n - 1)
B.r = rec; m = b.r; print(m(100)); log(m, 10**6); print()
# sums
print(sum(cnt(5)), sum([True, 2, False]), sum([2**47] * 5), sum([-2**48, -2**48, -1]), sum([2**62, 2**62, 2**62]), sum([1, 2.5, 3]), sum([1, 2**70, -2**70, 1]), sum([[1], [2]], []), sum(x * x for x in range(2000)), sum([1.0, True, 1]))
print(sum([2**62 - 1, 5, 6]), sum([2**62, 5, -6]), sum([-2**62, -5, 6]), sum([-2**62 - 1, 5]), sum([2**63 - 1, 1]), sum([-2**63, -1]), sum([1] * 2500, 2**31 - 5), sum(range(-70000, 100000)), sum([1, 2], True), sum([], True), sum((2**31 - 1 for _ in range(3000)), 2**63))
class Odd(int):
    def __add__(s, o): return "odd"
    __radd__ = __add__
print(sum([1], Odd(5)), end=" "); print(sum([1, 2, Odd(5)]))
def consts():
    n = 0
    while 1:
        n += 1
        if n > 3: break
    else: print("no")
    while 0: print("no")
    else: n += 10
    if 2: n += 100
    if not 0 and 5 or n.x: n += 1000
    while 1 and n < 1120: n += 1
    return n
print(consts())
async def co(x): return x
c = co(1)
try: iter(c)
except TypeError as e: print(e)
try: c.send(None)
except StopIteration as e: print(e.value)
