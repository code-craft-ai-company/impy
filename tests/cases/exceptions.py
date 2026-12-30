import sys, traceback
def f(k):
    try:
        print('try',k)
        if k==1: return 'r'
        if k==2: raise ValueError('v')
        if k==3: raise KeyError('k')
        if k==4: raise ValueError
    except ValueError as e: print('ve',repr(e),e.args); return 'h'
    except (KeyError,IndexError) as e: print('ke',e); raise RuntimeError('from') from e
    else: print('else')
    finally: print('fin')
    return 'end'
for k in range(5):
    try: print(f(k))
    except RuntimeError as e: print(repr(e), repr(e.__cause__), e.__suppress_context__, repr(e.__context__))
def g():
    for i in range(5):
        try:
            if i==1: continue
            if i==3: break
            print(i)
        finally: print('f',i)
    else: print('no')
    while True:
        try: return 1
        finally: break
    return 2
print(g())
def ov():
    try: return 1
    finally: return 2
print(ov())
class My(Exception):
    def __init__(s,a,b): super().__init__(a,b); s.a=a
    def __str__(s): return f"my {s.a}"
try: raise My(1,2)
except Exception as e: print(e, repr(e), e.args, type(e).__mro__[1].__name__, isinstance(e,BaseException)); e.add_note("n1"); print(e.__notes__)
try:
    try: 1/0
    except ZeroDivisionError: raise TypeError('t')
except TypeError as e: print(repr(e.__context__), e.__cause__, e.__suppress_context__)
try:
    try: 1/0
    except ZeroDivisionError as z: raise TypeError('t') from None
except TypeError as e: print(repr(e.__context__), e.__cause__, e.__suppress_context__)
try: z
except NameError as e: print(e, e.name)
try: raise
except RuntimeError as e: print(e)
for bad in (5, "s", int):
    try: raise bad
    except TypeError as e: print(e)
try:
    try: raise ValueError(1)
    except 5: pass
except TypeError as e: print(e)
def re_():
    try: raise ValueError('a')
    except ValueError:
        try: raise KeyError('b')
        except KeyError: pass
        print(repr(sys.exception())); raise
try: re_()
except ValueError as e: print(repr(e), sys.exc_info()[0], e.__traceback__ is not None)
print(sys.exception())
try: assert 1==2, "msg"
except AssertionError as e: print(repr(e))
try: assert ()
except AssertionError as e: print(repr(e))
try: raise ExceptionGroup("eg",[ValueError(1),TypeError(2),ExceptionGroup("in",[ValueError(3),OSError(4)])])
except* ValueError as e: print('V',repr(e))
except* TypeError as e: print('T',repr(e), e.exceptions)
except* OSError as e: print('O', repr(e), e.message)
try:
    try: raise ExceptionGroup("eg",[ValueError(1),TypeError(2)])
    except* ValueError as e: print(e)
except ExceptionGroup as e: print('left',repr(e), e)
try: raise ValueError('naked')
except* ValueError as e: print(repr(e))
try:
    try: raise ExceptionGroup("eg",[ValueError(1),TypeError(2)])
    except* ValueError as e: raise KeyError('new')
except ExceptionGroup as e: print(repr(e))
eg = ExceptionGroup("x",[ValueError(1),TypeError(2)]); print(eg.split(ValueError), eg.subgroup(TypeError), eg.derive([OSError()]))
print(issubclass(FileNotFoundError,OSError), LookupError.__subclasses__()!=[], KeyError.__mro__, StopIteration(5).value, SystemExit(3).code, OSError(2,'nope').errno, str(OSError(2,'nope')), str(KeyError('a')), str(KeyError()), str(ValueError(1,2)))
class CM:
    def __init__(s,sw): s.sw=sw
    def __enter__(s): return s
    def __exit__(s,*a): print('x',a[0]); return s.sw
def w():
    with CM(True): raise ValueError
    with CM(False): return 'ret'
print(w())
for i in range(3):
    with CM(0):
        if i==1: continue
        if i==2: break
def deep(n):
    if n==0: raise ValueError('deep')
    deep(n-1)
try: deep(3)
except ValueError as e: print(len(traceback.extract_tb(e.__traceback__)), [x.name for x in traceback.extract_tb(e.__traceback__)], [x.lineno for x in traceback.extract_tb(e.__traceback__)])
try: del nope
except NameError as e: print(e)
e = 5
try: 1/0
except ZeroDivisionError as e: pass
try: e
except NameError as x: print(x)
def gen():
    try: yield 1
    except GeneratorExit: print('ge'); raise
    finally: print('gf')
q=gen(); next(q); q.close(); 
def pr():
    try: yield 1
    except ValueError as e: print('got',e); yield 2
q=pr(); next(q); print(q.throw(ValueError('inj')))
def st():
    raise StopIteration(1); yield
try: next(st())
except RuntimeError as e: print(e, repr(e.__cause__))

# ---- what the shortcuts for exceptions have to notice
def show(f, *a, **k):
    try: r = f(*a, **k)
    except BaseException as e: print(type(e).__name__, e.args, str(e), vars(e), end=" | "); return e
    print("no error:", repr(r), end=" | ")
class A(Exception): pass
class B(Exception):
    def __init__(self, x, *more): self.x = x
class C(B):
    def __init__(self, x): super().__init__(x); self.y = 1; Exception.__init__(self, "new", x)
class D(Exception):
    def __new__(cls, *a): r = super().__new__(cls, "made", *a); r.n = len(a); return r
class E(D):
    def __init__(self, *a): super().__init__(*a[1:])
class F(Exception):
    def __new__(cls, *a): return 5
class G(Exception):
    def __init__(self): return 1
class M(type):
    def __call__(cls, *a): print("meta", end=" "); return super().__call__(*a, "m")
class H(Exception, metaclass=M): pass
class K(KeyError, AttributeError): pass
class O(OSError): pass
class O2(OSError):
    def __init__(self, a, b): super().__init__(a, b); self.b = b
class S(StopIteration): pass
class X(SystemExit): pass
class T(Exception): __slots__ = ("t",)
def rs(e): raise e
for c, a in (A, ()), (A, (1, 2)), (B, (1, 2)), (B, ()), (C, (3,)), (C, (1, 2)), (D, (1, 2)), (E, (7, 8)), (F, ()), (G, ()), (H, (1,)), (K, ("k",)), (O, (2, "no", "f")), (O2, (2, "no")), (S, (4,)), (X, (3, 4)), (T, (1,)), (ImportError, ("m",)), (UnicodeDecodeError, ("u", b"ab", 0, 1, "r")), (UnicodeDecodeError, ()), (UnicodeEncodeError, ("u", 1, 0, 1, "r")), (SyntaxError, ("m", (1, 2))), (ExceptionGroup, ("g", [A()])), (KeyError, ()), (KeyError, ("a", 1)), (NameError, ("n",)), (AttributeError, (1, 2)):
    show(lambda: rs(c(*a))); show(rs, c)
print()
print(show(lambda: A(x=1)), show(lambda: AttributeError("m", name="n", obj=3)).__class__ if 0 else AttributeError("m", name="n", obj=3).name, show(lambda: NameError(1, zzzz=2)), repr(ImportError("m", name="q").name))
# with more kept in them than there is room for at first, and what is in `__dict__`
e = A("a"); e.p = 1; e.q = 2; e.r = 3; e.args = (4, 5); e.add_note("note"); print(e, vars(e), e.args, e.__notes__)
try: raise e from KeyError(1)
except A as f:
    f.__traceback__ = None; f.s = 1; del f.p; print(vars(f), f.__cause__, f.__suppress_context__, f is e)
for name in ("zz", "name", "obj", "value", "code", "errno", "msg", "args", "characters_written", "message", "reason", "filename", "filename2", "__cause__", "__zz__"):
    print(name, [type(x).__name__ for x in (A(), KeyError(), NameError("q"), StopIteration(), OSError(1, "x"), ImportError(), SyntaxError(), ExceptionGroup("g", [A()]), UnicodeEncodeError("u", "ab", 0, 1, "r")) if hasattr(x, name)], end="; ")
print()
# which handler takes it
class Liar(Exception): __class__ = property(lambda s: KeyError)
class IM(type):
    def __instancecheck__(c, x): print("asked"); return True
    def __subclasscheck__(c, x): print("asked"); return True
class Q(Exception, metaclass=IM): pass
def which(e, *cs):
    for c in cs:
        try:
            try: raise e
            except c as f: print("yes", end=" ")
        except BaseException as g: print("no" if g is e else repr(g), end=" ")
which(Liar(), KeyError, Liar, Exception, (KeyError, Liar), ()); which(ValueError(), Q, (Q, OSError), 5, (ValueError, 5), ((ValueError,),), "x", BaseException, (Q, ValueError)); print()
# a class that changes
def one(): return A(1)
print(one().args, end=" "); A.__init__ = lambda s, x: setattr(s, "late", x); print(vars(one()), end=" "); del A.__init__
A.__new__ = lambda c, *a: ValueError("other"); print(repr(one()), end=" "); del A.__new__; print(repr(one()))
# tracebacks and contexts
import traceback
def f1(n): return f1(n - 1) if n else {}["k"]
def f2():
    try: f1(9)
    except KeyError as e:
        try: raise ValueError("v")
        except ValueError as g: g.w = 1; raise A("last") from g
try: f2()
except A as e:
    t = e.__traceback__; print([(x.name, x.lineno) for x in traceback.extract_tb(t)], t.tb_next.tb_frame.f_code.co_name, t.tb_lasti >= 0, t.tb_frame.f_lasti >= 0, sorted(k for k in dir(t) if k[0] != "_"))
    c = e.__context__; print(repr(c), repr(c.__context__), len(traceback.extract_tb(c.__context__.__traceback__)), c.w)
class W:
    def __init__(self, r): self.r = r
    def __enter__(self): return self
    def __exit__(self, t, v, tb): print(t and t.__name__, v, tb and tb.tb_lineno > 0, end=" "); return self.r
for r in (0, 1):
    try:
        with W(r) as w: raise A("in with")
        print("swallowed", end=" ")
    except A as e: print("came out", len(traceback.extract_tb(e.__traceback__)), end=" ")
    with W(r): pass
print()
# messages with holes in them
class Näme: pass
for f in (lambda: Näme().ü), (lambda: Näme.ü), (lambda: int("é%s")), (lambda: "a" + 1), (lambda: [] < 3), (lambda: one(1)), (lambda: "%d" % "x"), (lambda: (1, 2)["%"]), (lambda: float("%d%%")), (lambda: getattr(Näme(), "x" * 300)), (lambda: Näme() + Näme()), (lambda: undefined_name):
    try: f()
    except Exception as e: print(type(e).__name__, e)
import types
for f in (lambda: types.CellType(1, 2)), (lambda: enumerate([], 1, 2)), (lambda: types.GenericAlias(int)):
    try: f()
    except TypeError as e: print(e)
import gc
kept = []
for i in range(40000):
    try: raise (A if i % 2 else B)(i, [i])
    except (B, A) as e:
        e.k = [i]
        if i % 400 < 2: kept.append(e)
gc.collect(); print(len(kept), all(e.k == [e.args[0]] == e.args[1] and e.__traceback__ for e in kept), kept[3].args)

# ---- `with`, in every way out of it and with every kind of `__enter__` and `__exit__`
import functools
class R:
    def __init__(self, r=None): self.r = r
    def __enter__(self): print("in", end=" "); return self
    def __exit__(self, t, v, tb): print("out", t and t.__name__, v, tb and tb.tb_lineno - here.__code__.co_firstlineno, end="; "); return self.r
def here(): pass
def ways(c):
    for i in range(3):
        with c, R(c.r) as d:
            if i == 0: continue
            if i == 1: print(d is c, end=" "); break
    with c: return 5
def back(c):
    with c as x, R() as y: raise ValueError(x is c, y is c)
    return "swallowed"
print(ways(R()), back(R(1)))
try: back(R(0))
except ValueError as e: print(e, e.__context__)
class Rebinds:
    def __enter__(self): self = 1; return self
    def __exit__(self, *a): b = a; self = a = None; print(len(b), b[0], end="; "); return True
for i in range(2):
    with Rebinds() as r: print(r, end=" "); [][1]
class St:
    @staticmethod
    def __enter__(): return "static"
    @staticmethod
    def __exit__(*a): print(len(a), a[1], end="; "); return True
class Cl:
    @classmethod
    def __enter__(cls): return cls.__name__
    @classmethod
    def __exit__(cls, a, b, c, *d, e=4, **k): print(cls.__name__, a, d, e, k, end="; "); return True
class Call:
    def __call__(self, *a): print("called", len(a), end="; "); return True
class Ob: __enter__ = Call(); __exit__ = Call()
class Pa: __enter__ = functools.partial(lambda *a: print("partial", len(a), end=" "), 0); __exit__ = functools.partial(lambda n, *a: print(n, len(a), end="; ") or 1, 7)
class De:
    def __enter__(self, x="d"): return x
    def __exit__(self, a=1, b=2, c=3, d=4): print(a, d, end="; "); return 1
class Ge:
    def __enter__(self): yield 1
    def __exit__(self, *a): yield 2
class Pr:
    @property
    def __enter__(self): print("got", end=" "); return lambda: "p"
    @property
    def __exit__(self): return lambda *a: print("prop", len(a), end="; ") or True
for c in St(), Cl(), Ob(), Pa(), De(), Ge(), Pr():
    with c as x: print(x if isinstance(x, (str, bool)) else type(x).__name__, end=" ")
    with c: raise KeyError("k")
print()
class Bad1:
    def __enter__(self): pass
class Bad2:
    def __exit__(self): pass
class Bad3:
    def __enter__(self): pass
    def __exit__(self, a): pass
class Bad4:
    def __enter__(self): raise OSError("enter")
    def __exit__(self, *a): print("never")
class Bad5:
    def __enter__(self): pass
    def __exit__(self, *a): raise OSError("exit")
class Own: pass
o = Own(); o.__enter__ = o.__exit__ = lambda *a: 1
def use(c, bad):
    with c:
        if bad: raise KeyError("in")
for c in Bad1(), Bad2(), Bad3(), Bad4(), Bad5(), o, 5, Own:
    for bad in 0, 1:
        try: use(c, bad); print("fine", end="; ")
        except Exception as e: print(type(e).__name__, str(e) if type(c) is not Bad3 else "", repr(e.__context__), end="; ")
print()
class Fake(Exception):
    __class__ = property(lambda s: KeyError); __traceback__ = 5
class Look:
    def __enter__(self): pass
    def __exit__(self, t, v, tb): print(t.__name__, type(v).__name__, type(tb).__name__, tb.tb_next, sorted(k for k in dir(tb.tb_frame) if k in ("f_back", "f_code", "f_lasti", "f_lineno")), end="; "); return True
with Look(): raise Fake
def nest(n):
    with R() as r:
        if n: nest(n - 1)
        else: raise IndexError("deep")
try: nest(3)
except IndexError as e: print(len(traceback.extract_tb(e.__traceback__)))
async def co():
    class A2:
        async def __aenter__(self): return "a"
        async def __aexit__(self, *a): print("aexit", len(a), a[0] and a[0].__name__, end="; "); return True
    async with A2() as a: print(a, end=" ")
    async with A2() as a: raise KeyError
    async with A2() as a: return 3
try: co().send(None)
except StopIteration as e: print(e.value)
# what an attribute of an exception does when it is set, before and after the place is known
class V(Exception):
    def __init__(self, a): super().__init__(a); self.a = a; self.b = 2
def sets(e, n, v):
    try: setattr(e, n, v)
    except Exception as x: return f"{type(x).__name__}: {x}"
    return getattr(e, n)
for i in range(3):
    e = V(i); e.args = [i, 1]; e.a += 1; e.__cause__ = V(9); print(e.args, e.a, e.b, e.__suppress_context__, e.__cause__, vars(e), end=" ")
    e.__suppress_context__ = False
    print(sets(e, "__cause__", 5), sets(e, "__context__", 5), sets(e, "__traceback__", 5), sets(e, "args", 5), sets(e, "args", "ab"), e.args)
class V2(V):
    b = property(lambda s: "p", lambda s, v: print("set", v, end=" "))
class V3(V):
    def __setattr__(self, n, v): print("sa", n, end=" "); super().__setattr__(n, v)
for c in V2, V3, V2, V3: e = c(1); e.a = 5; e.args = [3]; print(vars(e), e.b, e.args, end="; ")
print()
# the text of a missing attribute's error
def miss(o, n):
    try: getattr(o, n)
    except AttributeError as e: return f"{e} {e.name} {e.obj is o}"
class N1: pass
class N2: pass
for o in N1(), N1(), N2(), N1(), 5, "s", None, N1, N2, []: print(miss(o, "zz"), miss(o, "yy"), miss(o, "yy"), sep=", ")
o = N1(); print(miss(o, "q")); N1.__name__ = "Other"; print(miss(o, "q")); o.__class__ = N2; print(miss(o, "q"))
def fresh(i): return type(f"T{i}", (), {})()
gc.collect(); print({miss(fresh(i), "w") == f"'T{i}' object has no attribute 'w' w True" for i in range(20000)})
def final(n):
    raise LookupError(f"bye {n}")
final(3)
