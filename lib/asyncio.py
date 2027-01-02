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
    def __init__(self, *, loop=None): self._cbs = []; self._loop = loop or _loop
    def get_loop(self): return self._loop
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
        for c, x in cbs: self._loop.call_soon(c, self, context=x)
    def set_result(self, r): self._finish("FINISHED", r)
    def set_exception(self, e): self._finish("FINISHED", None, e() if isinstance(e, type) else e)
    def cancel(self, msg=None):
        if self.done(): return False
        self._finish("CANCELLED"); return True
    def add_done_callback(self, f, *, context=None):
        if self.done(): self._loop.call_soon(f, self, context=context)
        else: self._cbs.append((f, _context() if context is None else context))
    def remove_done_callback(self, f): n = len(self._cbs); self._cbs = [t for t in self._cbs if t[0] != f]; return n - len(self._cbs)
    def __await__(self):
        if not self.done(): yield self
        return self.result()
    __iter__ = __await__
class Task(Future):
    _n = 0
    def __init__(self, coro, *, loop=None, name=None, context=None, eager_start=False):
        if not hasattr(coro, "send"): raise TypeError(f"a coroutine was expected, got {coro!r}")
        Future.__init__(self, loop=loop); Task._n += 1; self._name = str(name) if name is not None else f"Task-{Task._n}"; self._coro = coro; self._wait = None; self._must = False; self._creq = 0; self._ctx = _context() if context is None else context; self._loop.call_soon(self._step, context=self._ctx); self._loop.tasks[self] = None
    def _finish(self, st, r=None, e=None): self._loop.tasks.pop(self, None); Future._finish(self, st, r, e)
    def get_coro(self): return self._coro
    def get_context(self): return self._ctx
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
        self._wait = None; loop = self._loop; prev = loop.current; loop.current = self
        try: y, v = _rt.step(self._coro, None, exc)
        except CancelledError as e: self._finish("CANCELLED")
        except (KeyboardInterrupt, SystemExit): raise
        except BaseException as e: self._finish("FINISHED", None, e)
        else:
            if not y: self._finish("FINISHED", v)
            elif v is None: self._loop.call_soon(self._step, context=self._ctx)
            elif isinstance(v, Future):
                self._wait = v; v.add_done_callback(self._wake, context=self._ctx)
                if self._must and v.cancel(): self._must = False
            else: self._loop.call_soon(self._step, RuntimeError(f"Task got bad yield: {v!r}"), context=self._ctx)
        finally: loop.current = prev
def _context():
    """A copy of the context, if the program has contexts at all."""
    m = _rt.modules().get("_contextvars"); return m.copy_context() if m is not None else None
class AbstractEventLoop: pass
class EventLoop(AbstractEventLoop):
    def __init__(self): self.ready = []; self.timers = []; self.seq = 0; self.current = None; self.tasks = {}; self.running = self._closed = self._stop = self._debug = False; self._handler = None
    def time(self): return _rt.clock(1) / 1e9
    def call_soon(self, f, *a, context=None):
        if self._closed: raise RuntimeError("Event loop is closed")
        h = [0, 0, f, a, _context() if context is None else context]; self.ready.append(h); return Handle(h)
    call_soon_threadsafe = call_soon
    def call_later(self, d, f, *a, context=None): return self.call_at(self.time() + d, f, *a, context=context)
    def call_at(self, t, f, *a, context=None):
        if self._closed: raise RuntimeError("Event loop is closed")
        self.seq += 1; h = [t, self.seq, f, a, _context() if context is None else context]; heapq.heappush(self.timers, h); return TimerHandle(h)
    def create_future(self): return Future(loop=self)
    def create_task(self, c, **k): return Task(c, loop=self, **k)
    def is_running(self): return self.running
    def is_closed(self): return self._closed
    def get_debug(self): return self._debug
    def set_debug(self, on): self._debug = on
    def get_exception_handler(self): return self._handler
    def set_exception_handler(self, h):
        if h is not None and not callable(h): raise TypeError(f"A callable object or None is expected, got {h!r}")
        self._handler = h
    def default_exception_handler(self, c):
        import sys
        e = c.get("exception"); sys.stderr.write((c.get("message") or "Unhandled exception in event loop") + "\n" + "".join([f"{k}: {v!r}\n" for k, v in sorted(c.items()) if k not in ("message", "exception")]) + (_rt.tb_lines(e) if e is not None else ""))
    def call_exception_handler(self, c): self._handler(self, c) if self._handler is not None else self.default_exception_handler(c)
    def stop(self): self._stop = True
    def close(self):
        if self.running: raise RuntimeError("Cannot close a running event loop")
        self._closed = True; self.ready = []; self.timers = []
    async def shutdown_asyncgens(self): pass
    async def shutdown_default_executor(self, timeout=None): pass
    def run_in_executor(self, *a): raise RuntimeError("can't start new thread")
    def _enter(self):
        global _loop, _active
        if self._closed: raise RuntimeError("Event loop is closed")
        if self.running: raise RuntimeError("This event loop is already running")
        if _active is not None: raise RuntimeError("Cannot run the event loop while another loop is running")
        old = _loop; _loop = _active = self; self.running = True; self._stop = False; return old
    def _leave(self, old):
        global _loop, _active
        _loop = old; _active = None; self.running = self._stop = False
    def run_forever(self):
        old = self._enter()
        try: self._turn(None)
        finally: self._leave(old)
    def run_until_complete(self, f):
        if self._closed: raise RuntimeError("Event loop is closed")
        if self.running: raise RuntimeError("This event loop is already running")
        if not isinstance(f, Future): f = Task(f if hasattr(f, "send") else _await(f), loop=self)
        old = self._enter()
        try: self._turn(f)
        finally: self._leave(old)
        return f.result()
    def _turn(self, fut):
        while fut is None or not fut.done():
            if not self.ready and not self._stop:
                if not self.timers: raise RuntimeError("Event loop stopped before Future completed.")
                d = self.timers[0][0] - self.time()
                if d > 0: _rt.sleep_ns(int(d * 1e9) + 1)
            if self.timers:
                now = self.time()
                while self.timers and self.timers[0][0] <= now: self.ready.append(heapq.heappop(self.timers))
            r = self.ready; self.ready = []
            for i, h in enumerate(r):
                f = h[2]
                if f is None: continue
                try: f(*h[3]) if (x := h[4]) is None else x.run(f, *h[3])
                except (KeyboardInterrupt, SystemExit): self.ready = r[i + 1:] + self.ready; raise
                except BaseException as e: self.call_exception_handler({"message": f"Exception in callback {f!r}", "exception": e})
            if self._stop:
                if fut is not None and not fut.done(): raise RuntimeError("Event loop stopped before Future completed.")
                return
BaseEventLoop = SelectorEventLoop = EventLoop
async def _await(x): return await x
class Handle:
    def __init__(self, h): self._h = h
    def cancel(self): self._h[2] = None
    def cancelled(self): return self._h[2] is None
    def get_context(self): return self._h[4]
class TimerHandle(Handle):
    def when(self): return self._h[0]
_loop = EventLoop(); _active = None; _set = False
def new_event_loop(): return EventLoop()
def set_event_loop(loop):
    global _loop, _set
    if loop is not None and not isinstance(loop, AbstractEventLoop): raise TypeError(f"loop must be an instance of AbstractEventLoop or None, not '{type(loop).__name__}'")
    _set = loop is not None; _loop = loop or EventLoop()
def get_running_loop():
    if _active is None: raise RuntimeError("no running event loop")
    return _active
def _get_running_loop(): return _active
def get_event_loop():
    if _active is None and not _set: raise RuntimeError("There is no current event loop in thread 'MainThread'.")
    return _active or _loop
class _Policy:
    get_event_loop = staticmethod(get_event_loop); set_event_loop = staticmethod(set_event_loop); new_event_loop = staticmethod(new_event_loop)
class events:
    get_running_loop = staticmethod(get_running_loop); _get_running_loop = staticmethod(_get_running_loop); get_event_loop = staticmethod(get_event_loop); set_event_loop = staticmethod(set_event_loop); new_event_loop = staticmethod(new_event_loop)
    AbstractEventLoop = AbstractEventLoop; Handle = Handle; TimerHandle = TimerHandle
    _set_event_loop_policy = staticmethod(lambda p: set_event_loop(None)); _get_event_loop_policy = staticmethod(_Policy)
class Runner:
    _on = None
    def __init__(self, *, debug=None, loop_factory=None): self._debug = debug; self._factory = loop_factory; self._closed = False; self._context = None
    def _start(self):
        if self._closed: raise RuntimeError("Runner is closed")
        if self._on is None:
            self._on = (self._factory or EventLoop)(); self._context = _context()
            if self._factory is None: set_event_loop(self._on)
            if self._debug is not None: self._on.set_debug(self._debug)
    def get_loop(self): self._start(); return self._on
    def __enter__(self): self._start(); return self
    def __exit__(self, *a): self.close()
    def run(self, coro, *, context=None):
        if _active is not None: raise RuntimeError("Runner.run() cannot be called from a running event loop")
        if not hasattr(coro, "send"):
            if not hasattr(coro, "__await__"): raise TypeError("An asyncio.Future, a coroutine or an awaitable is required")
            coro = _await(coro)
        self._start(); t = self._on.create_task(coro, context=self._context if context is None else context); return self._on.run_until_complete(t)
    def close(self):
        l = self._on
        if l is None or self._closed: return
        self._closed = True
        try:
            left = list(l.tasks)
            for x in left: x.cancel()
            if left: l.run_until_complete(gather(*left, return_exceptions=True, _loop=l))
            for x in left:
                if not x.cancelled() and x._exc is not None: l.call_exception_handler({"message": "unhandled exception during asyncio.run() shutdown", "exception": x._exc, "task": x})
            l.run_until_complete(l.shutdown_asyncgens())
        finally:
            if self._factory is None: set_event_loop(None)
            l.close(); self._on = None
def run(coro, *, debug=None, loop_factory=None):
    if _active is not None: raise RuntimeError("asyncio.run() cannot be called from a running event loop")
    with Runner(debug=debug, loop_factory=loop_factory) as r: return r.run(coro)
def create_task(c, *, name=None, context=None): return Task(c, loop=get_running_loop(), name=name, context=context)
def isfuture(f): return isinstance(f, Future)
def ensure_future(c, *, loop=None):
    if isinstance(c, Future): return c
    if not hasattr(c, "send"):
        if not hasattr(c, "__await__"): raise TypeError("An asyncio.Future, a coroutine or an awaitable is required")
        c = _await(c)
    return Task(c, loop=loop or get_event_loop())
def current_task(loop=None): return (loop or get_running_loop()).current
def all_tasks(loop=None): return set((loop or get_running_loop()).tasks)
def iscoroutine(c): return type(c).__name__ == "coroutine"
class _Yield:
    def __await__(self): yield
async def sleep(d, result=None):
    if d != d: raise ValueError("Invalid delay: NaN (not a number)")
    if d <= 0: await _Yield(); return result
    f = Future(); h = _loop.call_later(d, lambda: f.done() or f.set_result(None))
    try: await f
    finally: h.cancel()
    return result
def gather(*cs, return_exceptions=False, _loop=None):
    seen = {}; fs = []
    for c in cs:
        if c not in seen: seen[c] = ensure_future(c, loop=_loop)
        fs.append(seen[c])
    out = Future(loop=fs[0]._loop if fs else _loop or get_event_loop()); n = len(fs)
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
