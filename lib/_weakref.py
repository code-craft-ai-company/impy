"""Weak references. The collector, not a count of references, finds out that an object is gone, so a reference goes dead at a
collection (`gc.collect()`, or on its own as memory fills up)."""
import _rt
_all = {}  # id of an object: its references that are in use, each as a handle that does not keep it alive
class ReferenceType:
    __slots__ = ("_h", "_c", "_hash"); __module__ = "weakref"; __qualname__ = "ReferenceType"
    def __new__(cls, ob, callback=None, /, *a, **k):
        if _rt_plain(type(ob)): raise TypeError(f"cannot create weak reference to '{type(ob).__name__}' object")
        if cls is ReferenceType and callback is None:
            for h in _all.get(id(ob), ()):
                r = _rt.weak_get(h)
                if type(r) is ReferenceType and r._c is None and r() is ob: return r
        self = object.__new__(cls); self._h = _rt.weak_new(ob, 0 if callback is None else 2); self._c = callback; self._hash = None
        _all.setdefault(id(ob), []).append(_rt.weak_new(self, 1))
        if callback is not None: _waiting.append(_rt.weak_new(self, 1))
        return self
    def __init__(self, ob, callback=None, /): pass
    @property
    def __callback__(self): return self._c
    def __init_subclass__(cls, **k): pass
    def __call__(self): return _rt.weak_get(self._h)
    def __hash__(self):
        if self._hash is None:
            o = _to(self)
            if o is None: raise TypeError("weak object has gone away")
            self._hash = hash(o)
        return self._hash
    def __eq__(self, o):
        if not isinstance(o, ReferenceType): return NotImplemented
        a = _to(self); b = _to(o); return self is o if a is None or b is None else a is b or a == b
    def __ne__(self, o): r = self.__eq__(o); return r if r is NotImplemented else not r
    def __class_getitem__(cls, i): import types; return types.GenericAlias(cls, i)
    def __repr__(self): o = self(); return f"<weakref at {id(self):#x}; dead>" if o is None else f"<weakref at {id(self):#x}; to '{type(o).__name__}' at {id(o):#x}{' (%s)' % o.__name__ if isinstance(getattr(o, '__name__', None), str) else ''}>"
ref = ReferenceType
_waiting = []
def _rt_plain(t): return t in (int, str, tuple, list, dict, float, bool, bytes, type(None), complex, bytearray, range, slice)
def _to(r): return _rt.weak_get(object.__getattribute__(r, "_h"))
def _collected():
    """After a collection: drop what is gone and call the callbacks."""
    for k in [k for k, l in _all.items() if all(_rt.weak_get(h) is None for h in l)]: del _all[k]
    l = [(h, r) for h in _waiting if (r := _rt.weak_get(h)) is not None]; dead = [r for _, r in l if _to(r) is None]
    if dead or len(l) < len(_waiting):
        _waiting[:] = [h for h, r in l if _to(r) is not None]
        for r in reversed(dead):
            c = object.__getattribute__(r, "_c"); object.__setattr__(r, "_c", None)
            try: c(r)
            except BaseException as e: _rt.unraisable(e, "Exception ignored while calling weakref callback", c)
_rt.weak_hook(_collected)
def _refs(ob):
    l = [r for h in _all.get(id(ob), ()) if (r := _rt.weak_get(h)) is not None]
    l = [r for r in l if _to(r) is ob]
    return sorted(l, key=lambda r: (type(r) not in (ReferenceType, ProxyType, CallableProxyType) or object.__getattribute__(r, "_c") is not None, type(r) is not ReferenceType))
def _first(ob):
    l = _refs(ob); return l[0] if l and type(l[0]) is ReferenceType and l[0]._c is None else None
_keep = _first  # the runtime looks for `_first` when asked for `__weakref__`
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
    __slots__ = ("_h", "_c"); __module__ = "weakref"; __hash__ = None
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
    if f is None: raise TypeError("Weakref proxy referenced a non-iterator" if n == "__next__" else f"'{type(o).__name__}' object does not support {n}")
    return f.__get__(o) if hasattr(f, "__get__") else getattr(o, n)
_defined = False
def proxy(ob, callback=None, /):
    global _defined
    if not _defined: _define(); _defined = True
    if _rt_plain(type(ob)): raise TypeError(f"cannot create weak reference to '{type(ob).__name__}' object")
    if callback is None:
        for h in _all.get(id(ob), ()):
            r = _rt.weak_get(h)
            if type(r) in (ProxyType, CallableProxyType) and object.__getattribute__(r, "_c") is None and _to(r) is ob: return r
    p = object.__new__(CallableProxyType if callable(ob) else ProxyType); object.__setattr__(p, "_h", _rt.weak_new(ob, 0 if callback is None else 2))
    object.__setattr__(p, "_c", callback); _all.setdefault(id(ob), []).append(_rt.weak_new(p, 1))
    if callback is not None: _waiting.append(_rt.weak_new(p, 1))
    return p
