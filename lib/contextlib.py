from functools import wraps
from abc import ABC
class AbstractContextManager(ABC):
    def __enter__(self): return self
    def __exit__(self, *a): return None
class AbstractAsyncContextManager(ABC):
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return None
class ContextDecorator:
    def _recreate_cm(self): return self
    def __call__(self, f):
        @wraps(f)
        def inner(*a, **k):
            with self._recreate_cm(): return f(*a, **k)
        return inner
class _GCM(ContextDecorator):
    def __init__(self, f, a, k): self.gen = f(*a, **k); self._f = f, a, k
    def _recreate_cm(self): return _GCM(*self._f)
    def __enter__(self):
        try: return next(self.gen)
        except StopIteration: raise RuntimeError("generator didn't yield") from None
    def __exit__(self, t, v, tb):
        if t is None:
            try: next(self.gen)
            except StopIteration: return False
            raise RuntimeError("generator didn't stop")
        try: self.gen.throw(v)
        except StopIteration as e: return e is not v
        except RuntimeError as e:
            if e is v: return False
            if isinstance(v, StopIteration) and e.__cause__ is v: return False
            raise
        except BaseException as e:
            if e is not v: raise
            return False
        raise RuntimeError("generator didn't stop after throw()")
def contextmanager(f): return wraps(f)(lambda *a, **k: _GCM(f, a, k))
class _AGCM:
    def __init__(self, g): self.gen = g
    async def __aenter__(self):
        try: return await anext(self.gen)
        except StopAsyncIteration: raise RuntimeError("generator didn't yield") from None
    async def __aexit__(self, t, v, tb):
        if t is None:
            try: await anext(self.gen)
            except StopAsyncIteration: return False
            raise RuntimeError("generator didn't stop")
        try: await self.gen.athrow(v)
        except StopAsyncIteration as e: return e is not v
        except BaseException as e:
            if e is not v: raise
            return False
        raise RuntimeError("generator didn't stop after athrow()")
def asynccontextmanager(f): return wraps(f)(lambda *a, **k: _AGCM(f(*a, **k)))
class closing:
    def __init__(self, t): self.thing = t
    def __enter__(self): return self.thing
    def __exit__(self, *a): self.thing.close()
class suppress:
    def __init__(self, *e): self._e = e
    def __enter__(self): pass
    def __exit__(self, t, v, tb):
        if t is None: return False
        if issubclass(t, self._e): return True
        if issubclass(t, BaseExceptionGroup):
            _, rest = v.split(self._e)
            if rest is None: return True
            raise rest
        return False
class nullcontext:
    def __init__(self, r=None): self.enter_result = r
    def __enter__(self): return self.enter_result
    def __exit__(self, *a): pass
    async def __aenter__(self): return self.enter_result
    async def __aexit__(self, *a): pass
class ExitStack:
    def __init__(self): self._cbs = []
    def push(self, x): self._cbs.append(x.__exit__ if hasattr(type(x), "__exit__") else x); return x
    def enter_context(self, cm): r = cm.__enter__(); self._cbs.append(cm.__exit__); return r
    def callback(self, f, /, *a, **k): self._cbs.append(lambda *e: f(*a, **k) and False); return f
    def pop_all(self): n = type(self)(); n._cbs = self._cbs; self._cbs = []; return n
    def close(self): self.__exit__(None, None, None)
    def __enter__(self): return self
    def __exit__(self, t, v, tb):
        cur = v; swallowed = False
        while self._cbs:
            cb = self._cbs.pop()
            try:
                if cb(*((type(cur), cur, None) if cur is not None else (None, None, None))): cur = None; swallowed = True
            except BaseException as e: cur = e
        if cur is not None and cur is not v: raise cur
        return v is not None and cur is None
class _Redirect:
    def __init__(self, new): self._new = new; self._old = []
    def __enter__(self): import sys; self._old.append(getattr(sys, self._n)); setattr(sys, self._n, self._new); return self._new
    def __exit__(self, *a): import sys; setattr(sys, self._n, self._old.pop())
class redirect_stdout(_Redirect): _n = "stdout"
class redirect_stderr(_Redirect): _n = "stderr"
