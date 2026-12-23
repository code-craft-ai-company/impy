"""What a program wants done when it ends."""
import _rt
_l = []; _next = None; _hooked = False
def register(func, /, *args, **kwargs):
    if not callable(func): raise TypeError("the first argument must be callable")
    global _next, _hooked
    if not _hooked: _hooked = True; _next = _rt.at_exit(_end)
    _l.append((func, args, kwargs)); return func
def unregister(func, /): _l[:] = [t for t in _l if not t[0] == func]
def _clear(): _l.clear()
def _ncallbacks(): return len(_l)
def _end():
    _run_exitfuncs()
    if _next: _next()
def _run_exitfuncs():
    while _l:
        f, a, k = _l.pop()
        try: f(*a, **k)
        except BaseException as e: import sys; sys.stderr.write(f"Exception ignored in atexit callback {f!r}:\n{_rt.tb_lines(e)}")
