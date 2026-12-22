"""Attribute writes that must be refused or converted, and ones that move or share the namespace."""
import types
def show(f):
    try: print(f())
    except BaseException as e: print(type(e).__name__, e)
def st(o, n, v):
    match n:
        case 'x': o.x = v; return repr(o.x)
        case 'args': o.args = v; return repr(o.args)
        case '__cause__': o.__cause__ = v; return repr(o.__cause__)
        case '__context__': o.__context__ = v; return repr(o.__context__)
        case '__traceback__': o.__traceback__ = v; return repr(o.__traceback__)
        case '__suppress_context__': o.__suppress_context__ = v; return repr(o.__suppress_context__)
        case 'zz': o.zz = v; return repr(o.zz)
        case 'a': o.a = v; return repr(o.a)
        case 'b': o.b = v; return repr(o.b)
        case '__dict__': o.__dict__ = v; return repr(o.__dict__)
        case '__class__': o.__class__ = v; return repr(o.__class__)
        case '__foo__': o.__foo__ = v; return repr(o.__foo__)
show(lambda: st(object(), "x", 1))
for n, v in [("args", [1, 2]), ("args", 5), ("__cause__", 5), ("__cause__", None), ("__context__", 5), ("__traceback__", 5), ("__suppress_context__", True), ("zz", 1)]:
    def f():
        e = ValueError("a")
        try: raise e from KeyError("k")
        except ValueError: pass
        return st(e, n, v)
    print(n, end=" "); show(f)
class E2(Exception):
    def __init__(self, a): self.args = [a]
print(E2(1).args)
show(lambda: st(types.SimpleNamespace(a=1), "a", 2)); show(lambda: st(types.SimpleNamespace(), "b", 2))
class A: pass
a = A(); show(lambda: st(a, "__dict__", {"q": 1})); print(a.q); a.q = 2; print(a.__dict__); show(lambda: st(a, "__dict__", 3))
show(lambda: st(a, "__class__", int)); show(lambda: st(a, "__foo__", 3))
d = a.__dict__; a.new = 1; print(d); d["n2"] = 3; print(a.n2)
class I(int): pass
i = I(3); i.x = 1; print(i.x, i + 1)
class SD(dict): __slots__ = ()
show(lambda: st(SD(), "x", 1))
class Desc:
    def __get__(s, o, t): return "nd"
class ND: d = Desc()
n = ND(); print(n.d); n.d = 1; print(n.d)
class Priv:
    def __init__(self): self.__p = 1
    def g(self): return self.__p
print(Priv().g(), vars(Priv()))
