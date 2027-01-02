import traceback
def boom(*a, **k): raise ValueError("boom")
class B:
    def __init__(s, **k): s.__dict__.update(k)
    def m(s, *a): boom()
    @property
    def p(s): boom()
    @p.setter
    def p(s, v): boom()
    def __enter__(s): boom()
    def __exit__(s, *a): pass
class NE:
    def __enter__(s): return 3
    def __exit__(s, *a): boom()
class It:
    def __iter__(s): return s
    def __next__(s): boom()
b = B(x=1); z = 0; l = [1]; d = {}
T = []
def t(f): T.append(f); return f
@t
def f1(): return 1/z
@t
def f2(): x = 1/z + 2
@t
def f3(): x = (1 +
    2 / z)
@t
def f4():
    return boom()
@t
def f5():
    x = boom(1, 2)
@t
def f6():
    x = boom(1,
        2)
@t
def f7():
    b.m(1)
@t
def f8():
    b.p
@t
def f9():
    b.p = 3
@t
def f10():
    l[4]
@t
def f11():
    l[4] = 3
@t
def f12():
    del l[9]
@t
def f13():
    del b.q
@t
def f14():
    d["a"]["b"]["c"]
@t
def f15():
    undefined
@t
def f16():
    x = [1, 2,
         undefined]
@t
def f17():
    for i in It(): pass
@t
def f18():
    for i in 3: pass
@t
def f19():
    for a, c in [(1, 2, 3)]: pass
@t
def f20():
    a, c = 1, 2, 3
@t
def f21():
    with b: pass
@t
def f22():
    with NE() as q:
        pass
@t
def f23():
    with NE() as q, b: pass
@t
def f24():
    assert z, "no"
@t
def f25():
    assert z == 1
@t
def f26():
    raise ValueError("x")
@t
def f27():
    raise ValueError(
        "x")
@t
def f28():
    try: 1/0
    except ValueError: pass
@t
def f29():
    try: 1/0
    except Exception as e: raise KeyError from e
@t
def f32():
    x = 1; x += "a"
@t
def f33():
    l[0] += "a"
@t
def f34():
    x = -"a"
@t
def f35():
    return not boom
    
@t
def f36():
    return 1 < "a"
@t
def f37():
    return 1 < 2 < "a"
@t
def f38():
    return [boom(i) for i in l]
@t
def f39():
    return [i for i in boom()]
@t
def f40():
    return {**3}
@t
def f41():
    return [*3]
@t
def f42():
    boom(*3)
@t
def f43():
    boom(**3)
@t
def f44():
    return f"a {boom()} b {undefined}"
@t
def f45():
    return f"{z:q}"
@t
def f46():
    return f"{z!r:q}"
@t
def f47():
    (lambda: 1/z)()
@t
def f48():
    def g(a): pass
    g()
@t
def f50():
    class C:
        x = 1/z
@t
def f51():
    @boom
    def g(): pass
@t
def f52():
    def g(a=1/z): pass
@t
def f53():
    (b
      .x
      .y)
@t
def f54():
    (b
      .m(1,
         2))
@t
def f56():
    x = yy; yy = 1
@t
def f57():
    while undefined: pass
@t
def f58():
    if z: pass
    elif undefined: pass
@t
def f59():
    return 1 if undefined else 2
@t
def f60():
    return 1 and undefined
@t
def f61():
    (x := undefined)
@t
def f62():
    return l[1:undefined]
@t
def f63():
    return next(i/0 for i in l)
@t
def f64():
    def g(): yield from 3
    next(g())
@t
def f65():
    def g(): yield 1/z
    for i in g(): pass
@t
def f66():
    match undefined:
        case 1: pass
@t
def f68():
    match 3:
        case int(a, c): pass
@t
def f69():
    x: undefined = 1/z
@t
def f70():
    return (1 + 2) * (3) /  (  z )
@t
def f71():
    return 1 // (z)
@t
def f72():
    return ( l ) [ 9 ]
@t
def f73():
    return b.m ( 9 ) + 2
@t
def f74():
    a = 1 if z else 1/z
@t
def f75():
    "é" + "中" + 1/0
@t
def f76():
    raise undefined
@t
def f77():
    global gg; del gg
@t
def f78():
    return undefined2
@t
def f79():
    return boom(1,
                2,
                3,
                4, 5) + 1
@t
def f80():
    print(1,
        boom(1,
                2,
                3,
                4, 5))
@t
def f81():
    return (1 + 1 + 2 + 3 + # c
            4 \
            /
            z)
@t
def f82():
    async def g(): await 3
    g().send(None)
@t
def f83():
    async def g():
        async with 3: pass
    g().send(None)
@t
def f84():
    async def g():
        async for i in 3: pass
    g().send(None)
@t
def f85():
    try: pass
    finally: 1/z
@t
def f87():
    b.x.y.z
@t
def f88():
    b.x = b.q = 1/z
@t
def f89():
    return {1: 2, [1]: 3}
@t
def f90():
    return {[1]}
@t
def f91():
    return {k: undefined for k in l}
@t
def f92():
    l.index(99); 1
@t
def f93():
    a = l.index(99)
@t
def f94():
    return int("a")
@t
def f95():
    return int("a").x
@t
def f96():
    a = b.c = boom()
@t
def f97(x=3):
    if x: return boom()
@t
def f98():
    a, *c = 3
@t
def f99():
    [(a, c), e] = (1, 2), (3)
    (a, c), e = (1,), (3)
if __name__ == "__main__":
    for f in T:
        try: f()
        except Exception as e:
            print("==", f.__name__); x = e.__traceback__.tb_next
            print("".join(traceback.format_exception(type(e), e, x)))
