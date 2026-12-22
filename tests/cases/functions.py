def f(a, b=2, /, c=3, *args, d, e=5, **kw): return a,b,c,args,d,e,kw
print(f(1,d=4), f(1,2,3,4,5,d=6,z=7), f(1,**{'d':1,'a':9}), f(*[1,2],*[3,4],d=0))
def g(a,b): return a-b
print(g(b=1,a=5), g(*(3,),b=1), (lambda *a,**k:(a,k))(1,x=2), (lambda x,y=2:x+y)(1))
def t(fn,*a,**k):
    try: print(fn(*a,**k))
    except TypeError as e: print("TypeError:", e)
t(g); t(g,1); t(g,1,2,3); t(g,1,a=2); t(g,1,c=2); t(f,1); t(f,b=1,d=1); t(f); t(lambda:0,1); t(lambda a,b,c:0); t(len); t(len,1,2); t(f,1,d=1,**{'e':2,'q':3})
def kwo(*,a,b): return a,b
t(kwo); t(kwo,1,a=1,b=2); t(kwo,a=1)
def dup(a, **k): return a
try: dup(**{'a':1}, **{'a':2})
except TypeError as e: print(str(e)[-44:])
def counter():
    n = 0
    def inc(by=1):
        nonlocal n; n += by; return n
    return inc
c = counter(); c(); c(5); print(c(), [fn() for fn in [lambda i=i: i for i in range(3)]], [fn() for fn in [lambda: i for i in range(3)]])
def mut(a, l=[]): l.append(a); return l
mut(1); print(mut(2), mut.__defaults__, mut.__name__, f.__kwdefaults__, mut.__qualname__, counter().__qualname__)
def deco(n):
    def d(fn):
        def w(*a,**k): return [n, fn(*a,**k)]
        return w
    return d
@deco(1)
@deco(2)
def h(x): "doc"; return x
print(h(5), g.__doc__, f.__code__.co_name if hasattr(f,'__code__') else 'f')
def fib(n, memo={}):
    if n<2: return n
    if n not in memo: memo[n]=fib(n-1)+fib(n-2)
    return memo[n]
print(fib(80))
x = 10
def sc():
    global x, newg
    x += 1; newg = 5; return x
print(sc(), x, newg)
def unb():
    print(y); y = 1
try: unb()
except UnboundLocalError as e: print(e)
def cellunb():
    def i(): return q
    try: i()
    except NameError as e: print(type(e).__name__, e)
    q = 1; del q
    try: i()
    except NameError as e: print(type(e).__name__, e)
cellunb()
def rec(n): return rec(n+1)
try: rec(0)
except RecursionError as e: print("RecursionError", e)
print((lambda: (yield))().__class__.__name__, (w := 5) + w, [y := 1, y**2], callable(f), callable(5))
def walrus(): return [last := i for i in range(4)], last
print(walrus()); print(f"{(z:=3)} {z}")
def ann(a: int, b: "str" = 'x', *c: float) -> list[int]: ...
print(ann.__annotations__, ann(1), ann.__annotate__ is not None)
class CallMe:
    def __call__(self, a, *b, k=1): return a, b, k
print(CallMe()(1,2,k=3)); t(CallMe()); print(f.__module__, type(f), type(len), type(print).__name__)
f.attr = 5; print(f.attr, f.__dict__)
def many(a0,a1,a2,a3,a4,a5,a6,a7,a8,a9,a10,a11): return a0+a11
print(many(*range(12)), many(**{f'a{i}':i for i in range(12)}))
def outer():
    x = 'o'
    class K:
        x = 'k'
        def m(self): return x
        y = [x for _ in range(1)]
        z = (lambda: x)()
    return K().m(), K.y, K.z
print(outer(), eval if 0 else 1)
print(abs(-3), sorted([3,1,2], reverse=True), divmod(7,2), isinstance(1,(str,int)), issubclass(bool,int), id(f)==id(f), pow(2,10), repr(...), list(map(str,[1,2])), print("a","b",sep="-",end="!\n"), type(None), NotImplemented)
