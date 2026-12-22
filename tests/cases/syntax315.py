# newer syntax: 3.8 to 3.15
from string.templatelib import Template, Interpolation
lazy import json
lazy from math import floor as fl
print(fl(2.5), json.dumps({"a":[1,None,True,1.5,"x\n"]}))
type Alias[T] = list[T]; print(Alias.__name__, Alias.__value__, Alias.__type_params__)
def first[T](x: list[T]) -> T: return x[0]
class Box[T, *Ts, **PS]:
    def __init__(self, v: T): self.v = v
    def get[U](self, d: U) -> T | U: return self.v
print(first([1]), Box(5).get(1), first.__type_params__, Box.__type_params__, Box[int, str, [int]])
class Bd[T: (int, str) = int]: pass
print(Bd.__type_params__[0].__constraints__, Bd.__type_params__[0].__default__, Bd.__type_params__[0].__bound__)
n = "W"; t = t"Hi {n!r:>5} {1+1}!"
print(type(t).__name__, t.strings, [(i.value, i.expression, i.conversion, i.format_spec) for i in t.interpolations], [x if isinstance(x,str) else x.value for x in t])
try: raise ValueError(1)
except ValueError, TypeError: print("paren-free except")
with (open_ := type('CM',(),{'__enter__':lambda s:7,'__exit__':lambda s,*a:None}))() as a, (open_()) as b: print(a,b)
print([*x for x in [[1,2],[3]]], {**x for x in [{'a':1},{'b':2}]}, {*x for x in ["a"]}, list((*x for x in [[1],[2]])))
print(f"{'nested "quotes"'}", f"{f"{f"{1}"}"}", f"{'\n'.join(['a','b'])}")
def pos(a, /, b, *, c): return a, b, c
print(pos(1, b=2, c=3)); x = {'a': 1} | {'b': 2}; print(x)
print((y := 10), y); a: int = 5; b: list["Undefined"]; print(a, __annotations__ if 0 else 'ann')
class An: z: Undefined1; w: int = 3
import annotationlib
print(annotationlib.get_annotations(An, format=annotationlib.Format.FORWARDREF)['w'], annotationlib.get_annotations(An, format=annotationlib.Format.STRING))
try: An.__annotations__
except NameError as e: print(e)
@(lambda f: f)
def dd(): return 'dd'
print(dd())
async def co(): return 5
c = co(); 
try: c.send(None)
except StopIteration as e: print(e.value)
for x in *[1], *[2]: print(x, end=' ')
