from __future__ import annotations
def f(a: x**2, b: "hi", c: b"q\x00'", d: list["A"], e: t"{z}", g: 1**x, h: {1:2}, i: lambda q: q, j: f"{a}b", k: -x**-2, l: (1,), m: x[1:2,3], n: "it's", o: x if y else z, p: [i for i in x if i if not j], q: 1.0, r: (2**x)**3, s: not x, t: x.y(1,*b,k=2,**r), u: (x+1)*2, v: ..., w: 'a"b', x: (a,), y: {**a,'b':1}, z: {i:j for i,j in x},
 aa: a-(b-c), ab: (a-b)-c, ac: a or b and not c, ad: (a or b) and c, ae: a<b<=c is not d, af: (a<b)<c, ag: lambda a,/,b=1,*c,d=2,**e: a+b, ah: lambda *,a: 0, ai: x[a], aj: x[a,], ak: x[()], al: x[::2], am: x[a:], an: x[*b], ao: f(i for i in x), ap: (i for i in x), at: 1 .real, au: 1.5.real, av: "a\n\té\\", aw: f"{a!r:>{w}} {{x}} {b=}", ax: a|b, ay: (a|b)[c], az: -(-x), ba: ~x.y, bb: (-x).y, bc: (-x)**2, bd: {1}, be: (), bf: [], bg: {}, bh: a if (b if c else d) else (e if f else g), bi: (lambda: 0)(), bj: (lambda: 0) if a else b, bk: None, bl: True, bm: 0x10, bn: 10**30, bo: a@b//c%d<<1>>2^3&4, bq: a not in b, br: 100000000000000000000000, bs: [*a,b], bt: x[1:2], bu: x[(1,2)], bv: 2j,
 bw: f'{x:{"a"}}'): pass
for k,v in f.__annotations__.items(): print(k,v)
def bare():
    (no_such_global): int
    return no_such_global
try: bare()
except NameError as e: print(type(e).__name__, e)
