import asyncio
async def w(n,d):
    for i in range(2): print(n,i); await asyncio.sleep(d)
    return n*2
async def ag():
    for i in range(3): yield i; await asyncio.sleep(0)
class AC:
    async def __aenter__(s): print("aenter"); return 5
    async def __aexit__(s,*a): print("aexit", a[0]); return True
class AI:
    def __init__(s): s.i=0
    def __aiter__(s): return s
    async def __anext__(s):
        s.i+=1
        if s.i>2: raise StopAsyncIteration
        return s.i
async def main():
    print(await w("a",0)); print(await asyncio.gather(w("b",0.01),w("c",0.015)))
    async for x in ag(): print(x)
    async for x in AI(): print("ai",x)
    else: print("else")
    async with AC() as v: print(v); raise ValueError
    print([x async for x in ag()], {x async for x in ag() if x}, [await w(str(i),0) for i in range(2)], [y async for y in (x*2 async for x in ag())])
    t=asyncio.create_task(w("t",0)); await asyncio.sleep(0); print(t.done()); print(await t, t.done(), t.result())
    try: await asyncio.wait_for(asyncio.sleep(5),0.01)
    except TimeoutError: print("timeout")
    t=asyncio.create_task(asyncio.sleep(10)); await asyncio.sleep(0); t.cancel()
    try: await t
    except asyncio.CancelledError: print("cancelled", t.cancelled())
    async def bad(): raise KeyError("x")
    try: await asyncio.gather(bad(),w("g",0))
    except KeyError as e: print("KeyError",e)
    print(await asyncio.gather(bad(),return_exceptions=True))
    q=asyncio.Queue()
    async def prod():
        for i in range(3): await q.put(i)
    async def cons(): return [await q.get() for _ in range(3)]
    print(await asyncio.gather(prod(),cons()))
    ev=asyncio.Event(); 
    async def waiter(): await ev.wait(); return "ev"
    t=asyncio.create_task(waiter()); await asyncio.sleep(0); ev.set(); print(await t)
    lock=asyncio.Lock()
    async def lk(n):
        async with lock: print("L",n); await asyncio.sleep(0); print("U",n)
    await asyncio.gather(lk(1),lk(2))
    try:
        async with asyncio.TaskGroup() as tg: a=tg.create_task(w("x",0)); b=tg.create_task(w("y",0))
        print(a.result(), b.result())
        async with asyncio.TaskGroup() as tg: tg.create_task(bad())
    except* KeyError as e: print(repr(e))
    try:
        async with asyncio.timeout(0.01): await asyncio.sleep(3)
    except TimeoutError: print("tmo")
    g=ag(); print(await g.__anext__(), await anext(g)); await g.aclose()
    async def fin():
        try: yield 1
        finally: print("agfin")
    g=fin(); await anext(g); await g.aclose()
    return "ret"
print(asyncio.run(main()))
