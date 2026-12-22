from dataclasses import *
from enum import *
from abc import *
from contextlib import *
import typing, types, json, string, warnings, io, time
from typing import *
@dataclass
class A:
    x: int; y: str = "d"; z: list = field(default_factory=list, repr=False); c: ClassVar[int] = 5; w: int = field(init=False, default=7)
a=A(1); print(a, a==A(1), a!=A(2), A(1).z is A(1).z, asdict(a), astuple(a), [f.name for f in fields(a)], replace(a,x=5), a.w, A.c, is_dataclass(A))
@dataclass(frozen=True, order=True)
class F: a: int; b: int = 0
print(F(1)<F(1,2), hash(F(1))==hash(F(1)), sorted([F(2),F(1,5),F(1)]), {F(1):1}[F(1)])
try: F(1).a = 5
except FrozenInstanceError as e: print(type(e).__name__, e)
@dataclass
class B(A):
    q: int = 0
    def __post_init__(self): self.sum = self.x + self.q
print(B(1,q=5).sum, B(1)); 
@dataclass(kw_only=True, slots=True)
class K: a: int; b: int = 2
print(K(a=1), K.__slots__)
try: K(1)
except TypeError as e: print(e)
@dataclass
class IV:
    a: int; b: InitVar[int] = 3
    def __post_init__(self, b): self.a += b
print(IV(1), IV(1,10))
try:
    @dataclass
    class Bad: a: int = 0; b: int
except TypeError as e: print(e)
try:
    @dataclass
    class Bad2: a: list = []
except ValueError as e: print(e)
class C(Enum):
    RED=1; GREEN=2; ALIAS=1
    @property
    def low(self): return self.name.lower()
print(C.RED, repr(C.RED), C(2), C["RED"], C.ALIAS is C.RED, list(C), C.RED.low, C.RED.value, len(C), C.RED==1, C.RED in C, {C.RED:1}, C.__members__.keys(), isinstance(C.RED,C))
try: C(9)
except ValueError as e: print(e)
try: C.RED = 5
except AttributeError as e: print("AttributeError", e)
class Au(Enum): A=auto(); B=auto()
class IE(IntEnum): X=1; Y=5
class SE(StrEnum): FOO=auto(); BAR="b"
class Fl(Flag): R=1; W=2; X=4; RW=3
print(list(Au), IE.Y+1, IE.X<IE.Y, IE.X==1, f"{IE.Y}", str(IE.Y), repr(IE.Y), SE.FOO, SE.BAR=="b", repr(SE.FOO), Fl.R|Fl.X, Fl.RW, bool(Fl.R&Fl.W), Fl.R in Fl.RW, ~Fl.R, list(Fl.RW), Fl(0), Fl(5).value)
class Pl(Enum):
    E=(1,2); M=(3,4)
    def __init__(self,m,r): self.m=m; self.r=r
print(Pl.E.m, Pl.M.r, Pl((1,2)), Enum("Dyn","A B").B)
class Ab(ABC):
    @abstractmethod
    def f(self): ...
    @property
    @abstractmethod
    def p(self): ...
try: Ab()
except TypeError as e: print(e)
class Co(Ab):
    def f(self): return 1
    p = 5
print(Co().f(), Co().p)
@contextmanager
def cm(x):
    print("in",x)
    try: yield x*2
    except ValueError as e: print("caught",e)
    finally: print("out")
with cm(2) as v: print(v)
with cm(3): raise ValueError("boo")
with suppress(KeyError): {}["a"]
@cm(1)
def deco(): print("body")
deco()
class Cl:
    def close(self): print("closed")
with closing(Cl()): pass
with nullcontext(5) as n: print(n)
f=io.StringIO()
with redirect_stdout(f): print("hid")
print(repr(f.getvalue()))
print(Optional[int], Union[int,str], List[int], Dict[str,int], Callable[[int],str], Any, Tuple[int,...], Literal["a",1], Annotated[int,"m"], int|None, list[int]|None, get_origin(List[int]), get_args(Dict[str,int]), get_type_hints(A))
class Mov(TypedDict): name: str; year: int
print(Mov(name="x",year=1), Mov.__annotations__); class_=NamedTuple
class NT(NamedTuple): a: int; b: str = "z"
print(NT(1), NT(1).b, NT._fields); T=TypeVar("T"); print(T)
class G(Generic[T]):
    def g(self, x: T) -> T: return x
print(G[int]().g(4), G.__name__)
@runtime_checkable
class Pr(Protocol):
    def quack(self): ...
class Dk:
    def quack(self): return 1
print(isinstance(Dk(),Pr), isinstance(5,Pr), cast(int,"5"))
print(json.dumps({"a":[1,2.5,None,True,"é\n\""],"b":{}}), json.dumps([1,{"z":1,"a":2}],indent=2,sort_keys=True), json.dumps("é",ensure_ascii=False), json.dumps((1,),separators=(",",":")), json.loads('{"a":[1,2.5e1,null,true,"\\u00e9\\n"],"b":{}}'), json.loads(" [] "))
for bad in ("{", "[1,]", "{'a':1}", "nul", "1 2"):
    try: json.loads(bad)
    except json.JSONDecodeError as e: print(e)
print(string.ascii_lowercase, string.digits, string.Template("$a ${b} $$").substitute(a=1,b=2), string.capwords("a bc"))
s=io.StringIO("a\nb\n"); print(s.readline(), list(s)); b=io.BytesIO(b"abc"); print(b.read(2), b.read())
