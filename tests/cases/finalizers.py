"""Finalizers: what runs when an object or a generator is given up, and at the end."""
import gc, sys
class A:
    def __init__(s, n): s.n = n
    def __del__(s): print("del", s.n)
class Quiet:
    def __del__(s): gone.append(s.n)
gone=[]
def f(): a=Quiet(); b=Quiet(); a.n=1; b.n=2; a.b=b; b.a=a
f(); gc.collect(); print(sorted(gone))
class B:
    def __del__(s): 1/0
def g(n):
    try: yield 1
    finally: print("finally", n)
def f(): x=g(1); next(x); g(2); y=g(3); list(y)
f(); gc.collect()
kept=[]
class C:
    def __del__(s): kept.append(s); print("C")
def f(): C()
f(); gc.collect(); kept.clear(); gc.collect(); print("once")
seen=[]
sys.unraisablehook=lambda u: seen.append((u.exc_type,u.exc_value.args,u.err_msg[:60],u.object))
def f(): B()
f(); gc.collect(); print(seen)
sys.unraisablehook=sys.__unraisablehook__
class D:
    def __enter__(s): return s
    def __exit__(s,*a): print("exit", a[0])
def g(n):
    with D(): yield
def f(): x=g(1); next(x)
f(); gc.collect()
async def never(): pass
def f(): never()
import warnings
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    f(); gc.collect(); print([str(x.message) for x in w])
class S:
    __slots__ = ("x", "_y", "__z")
    k = 1
d = S.x; print(d, type(d).__name__, d.__name__, d.__objclass__, d.__qualname__)
a = S(); d.__set__(a, 3); print(a.x, d.__get__(a, S), d.__get__(None, S) is d); d.__delete__(a)
for g in (lambda: a.x, lambda: d.__get__(a), lambda: d.__get__(5), lambda: d.__set__(5, 1)):
    try: g()
    except (AttributeError, TypeError) as e: print(type(e).__name__, e)
print(sorted(k for k in vars(S) if k[:2] != "__"), sorted(k for k in dir(S) if k[:2] != "__"))
z=A("end"); z3=A("end2")
