from dataclasses import dataclass
from enum import Enum
@dataclass
class P: x:int; y:int=0
class C(Enum): R=1; G=2
class Q:
    __match_args__=('a',)
    def __init__(s,a): s.a=a
def m(v):
    match v:
        case 0: return 'zero'
        case True: return 'true'
        case -1|-2.5: return 'neg'
        case 1+2j: return 'cplx'
        case "s"|b"b": return 'str'
        case None: return 'none'
        case C.R: return 'red'
        case C(): return f'color {v.name}'
        case P(0,y=0): return 'origin'
        case P(x,y) if x==y: return f'diag {x}'
        case P(x=xx): return f'P {xx}'
        case Q([a,_]): return f'Q2 {a}'
        case Q(int()|str() as z): return f'Q {z}'
        case []: return 'empty'
        case [x]: return f'one {x}'
        case ["go",("n"|"s") as d]: return f'go {d}'
        case [1,*mid,9]: return f'1..9 {mid}'
        case (a,b): return f'pair {a} {b}'
        case [a,[b,*_],*rest]: return f'nest {a} {b} {rest}'
        case {"k":1,**r}: return f'map {r}'
        case {"t":{"u":[x,y]}}: return f'deep {x} {y}'
        case {}: return 'anymap'
        case str(s): return f'str {s}'
        case int(n)|float(n) if n>100: return f'big {n}'
        case object(real=r): return f'real {r}'
        case _: return 'other'
for v in (0,0.0,False,True,1,-1,-2.5,1+2j,"s",b"b",None,C.R,C.G,P(0),P(3,3),P(1,2),Q([1,2]),Q(5),Q("q"),Q(1.5),[],(1,),["go","n"],["go","x"],[1,2,3,9],[4,[5,6],7],{"k":1,"z":2},{"t":{"u":[1,2]}},{"q":0},{},"zz",500,1e9,50,{1},range(2),range(0)): print(repr(v) if not isinstance(v,Q) else 'Q', '->', m(v))
match 5, 6:
    case 5, y: print(y)
match = 3; case = 4; type = 5; print(match, case, type)
match [1]:
    case [x] as whole: print(x, whole)
match {"a":1}:
    case {"a":1,"b":2}: print("no")
    case {"a":v}: print(v)
try:
    match P(1):
        case P(1,2,3): pass
except TypeError as e: print(e)
def fall(x):
    match x:
        case 1: r='one'
        case 2: r='two'
    return r
print(fall(2))
try: fall(3)
except UnboundLocalError as e: print(e)
