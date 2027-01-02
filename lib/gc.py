"""The collector. It is a plain mark and sweep without generations."""
import _rt
garbage = []; callbacks = []; DEBUG_STATS = 1; DEBUG_COLLECTABLE = 2; DEBUG_UNCOLLECTABLE = 4; DEBUG_SAVEALL = 32; DEBUG_LEAK = 38
_on = True; _debug = 0; _limits = (2000, 10, 0); _frozen = 0
_stats = [{"collections": 0, "collected": 0, "uncollectable": 0, "candidates": 0, "duration": 0.0} for _ in range(3)]
def collect(generation=2):
    if not isinstance(generation, int): raise TypeError(f"'{type(generation).__name__}' object cannot be interpreted as an integer")
    if not 0 <= generation <= 2: raise ValueError("invalid generation")
    if callbacks: _tell("start", {"generation": generation, "collected": 0, "uncollectable": 0, "candidates": 0, "duration": 0.0})
    import time
    t = time.perf_counter(); n = _rt.gc_collect()
    for _ in (1, 2, 3): pass  # a loop is where collecting happens
    m = max(n - _rt.heap_size(), 0); s = _stats[generation]; d = max(time.perf_counter() - t, 1e-9)
    s["collections"] += 1; s["collected"] += m; s["candidates"] += n; s["duration"] += d
    if callbacks: _tell("stop", {"generation": generation, "collected": m, "uncollectable": 0, "candidates": n, "duration": d})
    return m
def _tell(phase, info):
    for f in list(callbacks):
        try: f(phase, info)
        except BaseException as e: _rt.unraisable(e, "Exception ignored while calling GC callback", f)
def enable():
    global _on
    _on = True
def disable():
    global _on
    _on = False
def isenabled(): return _on
def set_debug(flags):
    global _debug
    _debug = flags
def get_debug(): return _debug
def set_threshold(a, b=10, c=0):
    global _limits
    _limits = (a, b, c)
def get_threshold(): return _limits
def get_count(): return (0, 0, 0)
def get_stats(): return [dict(s) for s in _stats]
def freeze():
    global _frozen
    _frozen = len(_rt.objects())
def unfreeze():
    global _frozen
    _frozen = 0
def get_freeze_count(): return _frozen
def _plain(t): return t.__module__ == "builtins"  # a type that the runtime has
def is_tracked(o): return type(o) not in (int, float, complex, str, bytes, bytearray, bool, type(None), range, object) and not (isinstance(o, type) and _plain(o))
def is_finalized(o): return _rt.finalized(o)
def get_objects(generation=None):
    if generation is not None:
        if not isinstance(generation, int): raise TypeError(f"argument should be integer or None, not {type(generation).__name__}")
        if generation >= 3: raise ValueError("generation must be less than the number of available generations (3)")
        if generation < 0: raise ValueError("generation cannot be negative")
        return _rt.objects() if generation == 2 else []
    return _rt.objects()
def get_referents(*objs):
    out = []
    for o in objs:
        if isinstance(o, (list, tuple, set, frozenset)): out += type(o).__iter__(o)
        elif isinstance(o, dict):
            for k, v in dict.items(o): out += (k, v)
        t = type(o)
        if t is type(get_referents): out += [x for x in (o.__code__, o.__globals__, o.__defaults__, o.__kwdefaults__, o.__closure__) if x is not None]
        elif t is type(out.append) or t is type(_L().m): out.append(o.__self__)
        elif isinstance(o, type): out += [*o.__dict__.values(), *o.__bases__]
        elif t is type(_rt) or not _plain(t):
            d = getattr(o, "__dict__", None)
            if d: out += [*d.values()]
            if not _plain(t): out.append(t)
    return out
class _L:
    def m(self): pass
def get_referrers(*objs): return [o for o in _rt.objects() if o is not objs and any(r is x for r in get_referents(o) for x in objs)]
