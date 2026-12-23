"""Weak references. The collector, not a count of references, finds out that an object is gone, so a reference goes dead at a
collection (`gc.collect()`, or on its own as memory fills up)."""
import _rt
_all = {}  # id of an object: its references that are in use, each as a handle that does not keep it alive
class ReferenceType:
    __slots__ = ("_h", "__callback__", "_hash", "__weakref__"); __module__ = "weakref"; __qualname__ = "ReferenceType"
    def __new__(cls, ob, callback=None, /, *a):
        if cls is ReferenceType and callback is None:
            for h in _all.get(id(ob), ()):
                r = _rt.weak_get(h)
                if type(r) is ReferenceType and r.__callback__ is None and r() is ob: return r
        self = object.__new__(cls); self._h = _rt.weak_new(ob); self.__callback__ = callback; self._hash = None
        _all.setdefault(id(ob), []).append(_rt.weak_new(self))
        if callback is not None: _waiting.append(self)
        return self
    def __init__(self, ob, callback=None, /): pass
    def __init_subclass__(cls, **k): pass
    def __call__(self): return _rt.weak_get(self._h)
    def __hash__(self):
        if self._hash is None:
            o = self()
            if o is None: raise TypeError("weak object has gone away")
            self._hash = hash(o)
        return self._hash
    def __eq__(self, o):
        if not isinstance(o, ReferenceType): return NotImplemented
        a = self(); b = o(); return self is o if a is None or b is None else a is b or a == b
    def __ne__(self, o): r = self.__eq__(o); return r if r is NotImplemented else not r
    def __class_getitem__(cls, i): import types; return types.GenericAlias(cls, i)
    def __repr__(self): o = self(); return f"<weakref at {id(self):#x}; dead>" if o is None else f"<weakref at {id(self):#x}; to '{type(o).__name__}' at {id(o):#x}{' (%s)' % o.__name__ if isinstance(getattr(o, '__name__', None), str) else ''}>"
ref = ReferenceType
_waiting = []
def _collected():
    """After a collection: drop what is gone and call the callbacks."""
    for k in [k for k, l in _all.items() if all(_rt.weak_get(h) is None for h in l)]: del _all[k]
    dead = [r for r in _waiting if r() is None]
    if dead:
        _waiting[:] = [r for r in _waiting if r() is not None]
        for r in reversed(dead):
            c = r.__callback__; r.__callback__ = None
            try: c(r)
            except Exception as e: import sys; sys.unraisablehook(e) if hasattr(sys, "_") else sys.stderr.write(f"Exception ignored in: {c!r}\n{type(e).__name__}: {e}\n")
_rt.weak_hook(_collected)
def _refs(ob):
    l = [r for h in _all.get(id(ob), ()) if (r := _rt.weak_get(h)) is not None]
    return [r for r in l if (r() if isinstance(r, ReferenceType) else object.__getattribute__(r, "_h") and _rt.weak_get(object.__getattribute__(r, "_h"))) is ob]
def getweakrefs(ob, /): return _refs(ob)
def getweakrefcount(ob, /): return len(_refs(ob))
def _remove_dead_weakref(d, key):
    r = d.get(key)
    if r is not None and r() is None: del d[key]
def _of(p):
    o = _rt.weak_get(object.__getattribute__(p, "_h"))
    if o is None: raise ReferenceError("weakly-referenced object no longer exists")
    return o
class ProxyType:
    __slots__ = ("_h", "_r", "__weakref__"); __module__ = "weakref"; __hash__ = None
    def __getattribute__(self, n): return getattr(_of(self), n)
    def __setattr__(self, n, v): setattr(_of(self), n, v)
    def __delattr__(self, n): delattr(_of(self), n)
    def __repr__(self): o = _rt.weak_get(object.__getattribute__(self, "_h")); return f"<weakproxy at {id(self):#x}; dead>" if o is None else f"<weakproxy at {id(self):#x}; to '{type(o).__name__}' at {id(o):#x}>"
    def __str__(self): return str(_of(self))
    def __bool__(self): return bool(_of(self))
class CallableProxyType(ProxyType):
    __slots__ = (); __module__ = "weakref"
    def __call__(self, *a, **k): return _of(self)(*a, **k)
def _define():
    import operator
    def un(x): return _of(x) if isinstance(x, ProxyType) else x
    for n in "len iter next reversed contains getitem setitem delitem enter exit length_hint index int float round trunc floor ceil bytes hash".split():
        if n != "hash": setattr(ProxyType, f"__{n}__", (lambda d: lambda self, *a: _special(_of(self), d)(*map(un, a)))(f"__{n}__"))
    for n in "add sub mul matmul truediv floordiv mod pow lshift rshift and or xor lt le gt ge eq ne neg pos abs invert".split():
        f = getattr(operator, n + "_" if n in ("and", "or") else n); setattr(ProxyType, f"__{n}__", (lambda f: lambda *a: f(*map(un, a)))(f))
        if n in "add sub mul matmul truediv floordiv mod pow lshift rshift and or xor".split():
            setattr(ProxyType, f"__r{n}__", (lambda f: lambda a, b: f(un(b), un(a)))(f))
            g = getattr(operator, "i" + n); setattr(ProxyType, f"__i{n}__", (lambda g: lambda a, b: g(un(a), un(b)))(g))
    setattr(ProxyType, "__divmod__", lambda a, b: divmod(un(a), un(b))); setattr(ProxyType, "__rdivmod__", lambda a, b: divmod(un(b), un(a)))
def _special(o, n):
    f = getattr(type(o), n, None)
    if f is None: raise TypeError(f"'{type(o).__name__}' object does not support {n}")
    return f.__get__(o)
_defined = False
def proxy(ob, callback=None, /):
    global _defined
    if not _defined: _define(); _defined = True
    p = object.__new__(CallableProxyType if callable(ob) else ProxyType); object.__setattr__(p, "_h", _rt.weak_new(ob))
    object.__setattr__(p, "_r", None if callback is None else ReferenceType(ob, lambda r: callback(p))); _all.setdefault(id(ob), []).append(_rt.weak_new(p)); return p
