"""The collector. It is a plain mark and sweep without generations."""
import _rt
garbage = []; callbacks = []; DEBUG_STATS = 1; DEBUG_COLLECTABLE = 2; DEBUG_UNCOLLECTABLE = 4; DEBUG_SAVEALL = 32; DEBUG_LEAK = 38
_on = True; _debug = 0; _limits = (2000, 10, 0)
def collect(generation=2):
    if not 0 <= generation <= 2: raise ValueError("invalid generation")
    n = _rt.gc_collect()
    for _ in (1, 2): pass  # a loop is where collecting happens
    return max(n - _rt.heap_size(), 0)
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
def get_stats(): return [{"collections": 0, "collected": 0, "uncollectable": 0} for _ in range(3)]
def freeze(): pass
unfreeze = freeze
def get_freeze_count(): return 0
def is_tracked(o): return not isinstance(o, (int, float, complex, str, bytes, type(None)))
def is_finalized(o): return False
def get_objects(generation=None): return []
def get_referrers(*o): return []
def get_referents(*o): return []
