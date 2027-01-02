import sys, warnings, logging, traceback, types, functools, inspect
warnings.simplefilter("default"); sys.stderr = sys.stdout
def show(n=1):
    f=sys._getframe(n); r=[]
    while f: r.append((f.f_code.co_name,f.f_lineno)); f=f.f_back
    print(r)
def a(): show()
def b():
    x=1
    a(); return (x,
       a())
b()
def g():
    show(); yield 1
    show(); yield 2
for i in g(): pass
def g2(): yield from g()
list(g2())
class C:
    def __getattr__(s,n): show(); return 1
    def __add__(s,o): show(); return 1
    def __eq__(s,o): show(); return True
    def __init__(s): show()
    def __len__(s): show(); return 3
    @property
    def p(s): show(); return 2
    def __repr__(s): show(); return "C"
    def __hash__(s): show(); return 1
def d():
    c=C()
    c.foo
    c+1
    c==2
    c.p
    len(c)
    f"{c!r}"
    {c:1}
    if c: pass
    sorted([3,1],key=lambda v: (show(),v)[1])
    [show() for i in (1,)]
    max(1,2,key=lambda v:(show(),1)[1])
d()
def w():
    warnings.warn("x", DeprecationWarning, stacklevel=2)
def w1(): w()
w1(); w1(); w()
warnings.warn("here")
for i in range(2): warnings.warn("loop")
try: 1/0
except ZeroDivisionError: show()
def rec(n):
    if n: return rec(n-1)
    show()
rec(3)
def ex():
    try: rec2()
    except ValueError: show()
def rec2(): raise ValueError
ex(); show()
logging.basicConfig(format="%(filename)s %(lineno)d %(funcName)s %(message)s",stream=sys.stdout)
def lg(): logging.warning("hi")
lg(); logging.getLogger("q").error("x",stack_info=True)
class M(type):
    def __call__(c,*a): show(); return super().__call__(*a)
class K(metaclass=M):
    show()
    def __init__(s): show()
K()
def tb(): traceback.print_stack(file=sys.stdout); print(traceback.format_stack(limit=1))
tb(); print(sys._getframe().f_globals is globals(), sys._getframe().f_globals["__name__"], sys._getframemodulename())
async def co(): show(); await co2()
async def co2(): show()
import asyncio; 
async def main(): await co()
try: sys._getframe(1000)
except ValueError as e: print(e)
print(inspect.currentframe().f_code.co_name, inspect.stack()[0].lineno)
