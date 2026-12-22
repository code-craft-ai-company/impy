class A:
    "doc A"; n = 0
    def __init__(self, x): self.x = x; A.n += 1
    def __repr__(self): return f"A({self.x!r})"
    def __eq__(self, o): return isinstance(o, A) and self.x == o.x
    def __hash__(self): return hash(self.x)
    def __lt__(self, o): return self.x < o.x
    @property
    def dbl(self): return self.x*2
    @dbl.setter
    def dbl(self, v): self.x = v//2
    @dbl.deleter
    def dbl(self): self.x = None
    @staticmethod
    def st(a): return a+1
    @classmethod
    def cl(cls, a): return cls(a)
a = A(3); a.dbl = 20; print(a, a.dbl, A.st(1), a.cl(4), A.n, a == A(10), a != A(10), {a: 1}[A(10)], sorted([A(3),A(1)]), A.__doc__, a.__dict__, A.__name__, a.__class__)
del a.dbl; print(a); a.new = 1; print(vars(a), hasattr(a,'zz'), getattr(a,'zz',5)); setattr(a,'q',2); delattr(a,'q')
class B(A):
    def __init__(self, x, y): super().__init__(x); self.y = y
    def __repr__(self): return "B<" + super().__repr__() + f",{self.y}>"
print(B(1,2), isinstance(B(1,2),A), B.__mro__, B.__bases__, issubclass(B,A), type(B), B.cl.__self__ is B)
class X: 
    def f(self): return ['X']
class Y(X):
    def f(self): return ['Y']+super().f()
class Z(X):
    def f(self): return ['Z']+super().f()
class W(Y,Z):
    def f(self): return ['W']+super().f()
print(W().f(), [c.__name__ for c in W.__mro__])
try:
    class Bad(X, Y): pass
except TypeError as e: print(e)
class V:
    def __init__(s,*a): s.a=list(a)
    def __add__(s,o): return V(*s.a,o)
    def __radd__(s,o): return V(o,*s.a)
    def __iadd__(s,o): s.a.append(o); return s
    def __mul__(s,o): return NotImplemented
    def __neg__(s): return V(*[-i for i in s.a])
    def __len__(s): return len(s.a)
    def __getitem__(s,i): return s.a[i]
    def __setitem__(s,i,v): s.a[i]=v
    def __delitem__(s,i): del s.a[i]
    def __contains__(s,v): return v==42
    def __iter__(s): return iter(s.a)
    def __bool__(s): return len(s.a)>1
    def __call__(s,*a,**k): return a,k
    def __str__(s): return "V"+str(s.a)
    def __format__(s,f): return f"<{f}>"
    def __matmul__(s,o): return 'mm'
    def __index__(s): return 3
    def __float__(s): return 1.5
    def __int__(s): return 7
    def __reversed__(s): return 'rev'
    def __enter__(s): print('enter'); return s
    def __exit__(s,t,v,tb): print('exit', t and t.__name__, v); return t is ValueError
v = V(1,2); print(v+3, 0+v, -v, len(v), v[0], v[-1:], 42 in v, 1 in v, list(v), bool(v), bool(V()), v(1,k=2), f"{v:abc} {v}", v@1, [0,1,2,3,4][v], float(v), int(v), reversed(v), range(5)[v], hex(v))
v += 9; v[0]=100; del v[1]; print(v)
for op in (lambda: v*2, lambda: v-1, lambda: v<v, lambda: A(1)>5, lambda: v.nope, lambda: V.nope, lambda: A(), lambda: A(1,2), lambda: object().x, lambda: A.dbl.fget(5), lambda: super(), lambda: object(1), lambda: setattr(5,'x',1), lambda: setattr(object(),'x',1)):
    try: print(op())
    except Exception as e: print(type(e).__name__, "|", e)
with V(1) as q: raise ValueError("sup")
try:
    with V(1), V(2): raise KeyError("k")
except KeyError as e: print(repr(e))
class S:
    __slots__=('a','b')
s=S(); s.a=1; print(s.a, S.__slots__)
for f in (lambda: s.b, lambda: setattr(s,'c',1)):
    try: f()
    except AttributeError as e: print(e)
class Dyn:
    def __getattr__(self, n):
        if n.startswith('_'): raise AttributeError(n)
        return n*2
    def __setattr__(self, n, v): object.__setattr__(self, n, v+1)
d=Dyn(); d.k=1; print(d.k, d.foo, hasattr(d,'_x'))
class GA:
    def __getattribute__(self, n): return ('ga', n)
print(GA().anything)
class Desc:
    def __set_name__(self,o,n): self.n=n; print('set_name',o.__name__,n)
    def __get__(self,i,o): return self if i is None else (self.n, i.__dict__.get(self.n))
    def __set__(self,i,v): i.__dict__[self.n]=v*10
class UD: z=Desc()
u=UD(); u.z=4; print(u.z, isinstance(UD.z,Desc))
class Meta(type):
    def __new__(m,n,b,d,**k): c=super().__new__(m,n,b,d); c.k=k; return c
    def __init__(c,n,b,d,**k): super().__init__(n,b,d)
    def __call__(c,*a): r=super().__call__(*a); r.made=True; return r
    def __len__(c): return 77
    @property
    def mp(c): return c.__name__*2
class M(metaclass=Meta, opt=1): pass
print(M.k, M().made, len(M), type(M).__name__, M.mp)
class IS:
    subs=[]
    def __init_subclass__(cls,/,tag=None,**k): super().__init_subclass__(**k); IS.subs.append((cls.__name__,tag))
class I1(IS,tag='t'): pass
class I2(I1): pass
print(IS.subs, IS.__subclasses__() == [I1])
class G:
    def __class_getitem__(cls,k): return (cls.__name__,k)
print(G[int], type('T',(A,),{'y':1})(5), type('T',(),{'y':1}).y)
class N: 
    def __new__(cls,*a): o=super().__new__(cls); o.v=a; return o
print(N(1,2).v); 
class I(int):
    def __add__(s,o): return I(int(s)*int(o))
    def __repr__(s): return f"I{int(s)}"
print(I(3)+4, I(5)*2, [I(1)], I(3)==3, type(I(2)+1).__name__, {I(1):1}[1])
class L(list):
    def total(s): return sum(s)
class D(dict):
    def __missing__(s,k): return k*2
class St(str):
    def shout(s): return s.upper()+'!'
print(L([1,2]).total(), L([1])+[2], D(a=1)['zz'], D(a=1), St("a").shout(), St("a")+"b", isinstance(L(),list), len(D(a=1)))
class P:
    __priv=1
    def g(self): return self.__priv
print(P().g(), P._P__priv, [n for n in dir(P) if 'priv' in n]); print(A.__qualname__, type(a).__module__, str(A), repr(type(1)), object.__repr__(a)[:12])
class E1:
    def __eq__(s,o): return True
try: hash(E1())
except TypeError as e: print(e)
print(E1()==1, 1==E1(), E1()!=1, None==E1())
class Cnt:
    def __init__(s): s.i=0
    def __iter__(s): return s
    def __next__(s):
        s.i+=1
        if s.i>3: raise StopIteration
        return s.i
print(list(Cnt()), sum(Cnt()), max(Cnt()), [*Cnt()], 2 in Cnt(), tuple(zip(Cnt(),Cnt())), dict(enumerate(Cnt())))
class Seq:
    def __getitem__(s,i):
        if i>2: raise IndexError
        return i*i
print(list(Seq()), 4 in Seq())
from types import SimpleNamespace, MethodType
n=SimpleNamespace(a=1); n.b=2; print(n, n==SimpleNamespace(a=1,b=2)); print(MethodType(lambda s,x:(s,x),5)(6), a.st(4), a.__repr__(), A.__repr__(A(1)))
