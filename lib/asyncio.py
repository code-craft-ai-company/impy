"""A small single-threaded event loop."""
import _rt, heapq
class coroutines: _is_coroutine = object()
class CancelledError(BaseException): pass
class InvalidStateError(Exception): pass
class QueueEmpty(Exception): pass
class QueueFull(Exception): pass
TimeoutError = TimeoutError
class Future:
    _state = "PENDING"; _res = None; _exc = None
    def __init__(self, *, loop=None): self._cbs = []
    def done(self): return self._state != "PENDING"
    def cancelled(self): return self._state == "CANCELLED"
    def result(self):
        if self._state == "CANCELLED": raise self._exc or CancelledError()
        if self._state == "PENDING": raise InvalidStateError("Result is not set.")
        if self._exc is not None: raise self._exc
        return self._res
    def exception(self):
        if self._state == "CANCELLED": raise CancelledError()
        if self._state == "PENDING": raise InvalidStateError("Exception is not set.")
        return self._exc
    def _finish(self, st, r=None, e=None):
        if self.done(): raise InvalidStateError("invalid state")
        self._state = st; self._res = r; self._exc = e; cbs = self._cbs; self._cbs = []
        for c in cbs: _loop.call_soon(c, self)
    def set_result(self, r): self._finish("FINISHED", r)
    def set_exception(self, e): self._finish("FINISHED", None, e() if isinstance(e, type) else e)
    def cancel(self, msg=None):
        if self.done(): return False
        self._finish("CANCELLED"); return True
    def add_done_callback(self, f):
        if self.done(): _loop.call_soon(f, self)
        else: self._cbs.append(f)
    def __await__(self):
        if not self.done(): yield self
        return self.result()
class Task(Future):
    _n = 0
    def __init__(self, coro, *, name=None):
        super().__init__(); Task._n += 1; self._name = name or f"Task-{Task._n}"; self._coro = coro; self._wait = None; self._must = False; self._creq = 0; _loop.call_soon(self._step); _loop.tasks.append(self)
    def get_name(self): return self._name
    def set_name(self, n): self._name = n
    def cancelling(self): return self._creq
    def uncancel(self): self._creq -= 1; return self._creq
    def cancel(self, msg=None):
        if self.done(): return False
        self._creq += 1
        if self._wait is not None and self._wait.cancel(): return True
        self._must = True; return True
    def _wake(self, f):
        try: f.result()
        except BaseException as e: self._step(e)
        else: self._step()
    def _step(self, exc=None):
        if self.done(): return
        if self._must: exc = CancelledError(); self._must = False
        self._wait = None; prev = _loop.current; _loop.current = self
        try: y, v = _rt.step(self._coro, None, exc)
        except CancelledError as e: self._finish("CANCELLED")
        except (KeyboardInterrupt, SystemExit): raise
        except BaseException as e: self._finish("FINISHED", None, e)
        else:
            if not y: self._finish("FINISHED", v)
            elif v is None: _loop.call_soon(self._step)
            elif isinstance(v, Future):
                self._wait = v; v.add_done_callback(self._wake)
                if self._must and v.cancel(): self._must = False
            else: _loop.call_soon(self._step, RuntimeError(f"Task got bad yield: {v!r}"))
        finally: _loop.current = prev
class _Loop:
    def __init__(self): self.reset()
    def reset(self): self.ready = []; self.timers = []; self.seq = 0; self.current = None; self.tasks = []; self.running = False
    def time(self): return _rt.clock(1) / 1e9
    def call_soon(self, f, *a): self.ready.append((f, a))
    def call_later(self, d, f, *a): return self.call_at(self.time() + d, f, *a)
    def call_at(self, t, f, *a): self.seq += 1; h = [t, self.seq, f, a]; heapq.heappush(self.timers, h); return _Handle(h)
    def create_future(self): return Future()
    def create_task(self, c, **k): return Task(c, **k)
    def run_until(self, fut):
        while not fut.done():
            if not self.ready:
                if not self.timers: raise RuntimeError("Event loop stopped before Future completed.")
                d = self.timers[0][0] - self.time()
                if d > 0: _rt.sleep_ns(int(d * 1e9) + 1)
            now = self.time()
            while self.timers and self.timers[0][0] <= now:
                _, _, f, a = heapq.heappop(self.timers)
                if f: self.ready.append((f, a))
            r = self.ready; self.ready = []
            for f, a in r: f(*a)
class _Handle:
    def __init__(self, h): self._h = h
    def cancel(self): self._h[2] = None
_loop = _Loop()
def get_running_loop():
    if not _loop.running: raise RuntimeError("no running event loop")
    return _loop
get_event_loop = get_running_loop
def run(coro, *, debug=None):
    if _loop.running: raise RuntimeError("asyncio.run() cannot be called from a running event loop")
    _loop.reset(); _loop.running = True
    try:
        t = Task(coro); _loop.run_until(t); left = [x for x in _loop.tasks if not x.done()]
        for x in left: x.cancel()
        for x in left:
            if not x.done(): _loop.run_until(x)
        return t.result()
    finally: _loop.running = False
class Runner:
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def run(self, c): return run(c)
def create_task(c, *, name=None): return Task(c, name=name)
def ensure_future(c): return c if isinstance(c, Future) else Task(c)
def current_task(): return _loop.current
def all_tasks(): return {t for t in _loop.tasks if not t.done()}
def iscoroutine(c): return type(c).__name__ == "coroutine"
class _Yield:
    def __await__(self): yield
async def sleep(d, result=None):
    if d <= 0: await _Yield(); return result
    f = Future(); h = _loop.call_later(d, lambda: f.done() or f.set_result(None))
    try: await f
    finally: h.cancel()
    return result
def gather(*cs, return_exceptions=False):
    fs = [ensure_future(c) for c in cs]; out = Future(); n = len(fs)
    if not fs: out.set_result([])
    def done(f):
        nonlocal n; n -= 1
        if out.done(): return
        if not return_exceptions:
            if f.cancelled(): return out.set_exception(CancelledError())
            if f._exc: return out.set_exception(f._exc)
        if n == 0: out.set_result([CancelledError() if x.cancelled() else x._exc or x._res for x in fs])
    for f in fs: f.add_done_callback(done)
    old = out.cancel
    def cancel(msg=None): [f.cancel() for f in fs]; return old()
    out.cancel = cancel; return out
FIRST_COMPLETED = "FIRST_COMPLETED"; FIRST_EXCEPTION = "FIRST_EXCEPTION"; ALL_COMPLETED = "ALL_COMPLETED"
async def wait(fs, *, timeout=None, return_when=ALL_COMPLETED):
    fs = list(fs); w = Future()
    def ck(f=None):
        if w.done(): return
        d = [x for x in fs if x.done()]
        if len(d) == len(fs) or d and return_when == FIRST_COMPLETED or return_when == FIRST_EXCEPTION and any(x._exc for x in d): w.set_result(None)
    for f in fs: f.add_done_callback(ck)
    ck(); h = _loop.call_later(timeout, lambda: w.done() or w.set_result(None)) if timeout is not None else None
    await w
    if h: h.cancel()
    return {f for f in fs if f.done()}, {f for f in fs if not f.done()}
async def as_completed(fs, *, timeout=None):
    q = Queue(); fs = [ensure_future(f) for f in fs]
    for f in fs: f.add_done_callback(q.put_nowait)
    for _ in fs: yield await q.get()
class timeout:
    def __init__(self, d): self._d = d; self._hit = False
    def expired(self): return self._hit
    async def __aenter__(self):
        t = _loop.current
        def fire(): self._hit = True; t.cancel()
        self._t = t; self._h = _loop.call_later(self._d, fire) if self._d is not None else None; return self
    async def __aexit__(self, t, v, tb):
        if self._h: self._h.cancel()
        if self._hit and t is CancelledError: self._t.uncancel(); raise TimeoutError from v
async def wait_for(c, timeout_):
    async with timeout(timeout_): return await c
async def shield(c): return await c
class TaskGroup:
    async def __aenter__(self): self._ts = []; self._parent = _loop.current; self._errs = []; self._abort = False; return self
    def create_task(self, c, *, name=None):
        t = Task(c, name=name); self._ts.append(t); t.add_done_callback(self._done); return t
    def _done(self, t):
        if not t.cancelled() and t._exc is not None:
            self._errs.append(t._exc)
            if not self._abort: self._stop(); self._parent.cancel() if self._parent._wait is not None and not self._in_exit else None
    _in_exit = False
    def _stop(self):
        self._abort = True
        for x in self._ts:
            if not x.done(): x.cancel()
    async def __aexit__(self, t, v, tb):
        self._in_exit = True
        if t is not None: self._stop()
        while any(not x.done() for x in self._ts): await wait([x for x in self._ts if not x.done()], return_when=FIRST_COMPLETED)
        await sleep(0)
        if t is not None and not issubclass(t, CancelledError): self._errs.append(v)
        if self._errs: raise BaseExceptionGroup("unhandled errors in a TaskGroup", self._errs)
class Event:
    def __init__(self): self._f = False; self._w = []
    def is_set(self): return self._f
    def set(self): self._f = True; [f.done() or f.set_result(True) for f in self._w]; self._w = []
    def clear(self): self._f = False
    async def wait(self):
        if not self._f: f = Future(); self._w.append(f); await f
        return True
class Semaphore:
    def __init__(self, value=1): self._v = value; self._w = []
    def locked(self): return self._v == 0
    async def acquire(self):
        while self._v <= 0: f = Future(); self._w.append(f); await f
        self._v -= 1; return True
    def release(self):
        self._v += 1
        while self._w:
            f = self._w.pop(0)
            if not f.done(): f.set_result(None); break
    async def __aenter__(self): await self.acquire()
    async def __aexit__(self, *a): self.release()
BoundedSemaphore = Semaphore
class Lock(Semaphore):
    def __init__(self): super().__init__(1)
    def release(self):
        if self._v: raise RuntimeError("Lock is not acquired.")
        super().release()
class Queue:
    def __init__(self, maxsize=0): self.maxsize = maxsize; self._q = []; self._g = []; self._p = []; self._un = 0; self._fin = Event(); self._fin.set()
    def qsize(self): return len(self._q)
    def empty(self): return not self._q
    def full(self): return 0 < self.maxsize <= len(self._q)
    def _wake(self, l):
        while l:
            f = l.pop(0)
            if not f.done(): f.set_result(None); break
    def _put(self, x): self._q.append(x)
    def _get(self): return self._q.pop(0)
    def put_nowait(self, x):
        if self.full(): raise QueueFull
        self._put(x); self._un += 1; self._fin.clear(); self._wake(self._g)
    def get_nowait(self):
        if not self._q: raise QueueEmpty
        x = self._get(); self._wake(self._p); return x
    async def put(self, x):
        while self.full(): f = Future(); self._p.append(f); await f
        self.put_nowait(x)
    async def get(self):
        while not self._q: f = Future(); self._g.append(f); await f
        return self.get_nowait()
    def task_done(self):
        self._un -= 1
        if not self._un: self._fin.set()
    async def join(self): await self._fin.wait()
class PriorityQueue(Queue):
    def _put(self, x): heapq.heappush(self._q, x)
    def _get(self): return heapq.heappop(self._q)
class LifoQueue(Queue):
    def _get(self): return self._q.pop()
