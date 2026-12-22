class Error(Exception): pass
_atom = (type(None), int, float, bool, complex, str, bytes, range, type, type(lambda: 0), type(len), type(...), type(NotImplemented), property)
def _rebuild(o, c, memo=None):
    n = c.__new__(c) if not isinstance(o, BaseException) else c.__new__(c, *o.args)
    if memo is not None: memo[id(o)] = n
    f = (lambda x: deepcopy(x, memo)) if memo is not None else (lambda x: x)
    if isinstance(o, list): n.extend([f(x) for x in list.__iter__(o)])
    elif isinstance(o, dict):
        for k, v in dict.items(o): dict.__setitem__(n, f(k), f(v))
    elif isinstance(o, set): n.update([f(x) for x in o])
    for k in getattr(o, "__dict__", {}): object.__setattr__(n, k, f(o.__dict__[k]))
    for k in {s for b in c.__mro__ for s in ([b.__dict__["__slots__"]] if isinstance(b.__dict__.get("__slots__"), str) else b.__dict__.get("__slots__", ()))}:
        if hasattr(o, k): object.__setattr__(n, k, f(getattr(o, k)))
    return n
def copy(x):
    c = type(x)
    if c in _atom or c is tuple or c is frozenset or isinstance(x, type): return x
    if c in (list, dict, set, bytearray): return x.copy() if c is not bytearray else bytearray(x)
    f = getattr(c, "__copy__", None)
    if f: return f(x)
    if isinstance(x, tuple) or isinstance(x, frozenset): return c.__new__(c, x)
    return _rebuild(x, c)
def deepcopy(x, memo=None):
    c = type(x)
    if c in _atom or isinstance(x, type): return x
    if memo is None: memo = {}
    if id(x) in memo: return memo[id(x)]
    if c is list:
        n = memo[id(x)] = []
        for v in x: n.append(deepcopy(v, memo))
        return n
    if c is dict:
        n = memo[id(x)] = {}
        for k, v in x.items(): n[deepcopy(k, memo)] = deepcopy(v, memo)
        return n
    f = getattr(c, "__deepcopy__", None)
    if f: n = f(x, memo)
    elif c is tuple:
        l = [deepcopy(v, memo) for v in x]
        if id(x) in memo: return memo[id(x)]
        n = x if all(a is b for a, b in zip(l, x)) else tuple(l)
    elif isinstance(x, tuple): n = tuple.__new__(c, [deepcopy(v, memo) for v in x])
    elif c in (set, frozenset): n = c([deepcopy(v, memo) for v in x])
    elif c is bytearray: n = bytearray(x)
    elif c.__module__ == "builtins" and not isinstance(x, BaseException): return x
    else: n = _rebuild(x, c, memo)
    memo[id(x)] = n; return n
def replace(o, /, **k):
    f = getattr(type(o), "__replace__", None)
    if f is None: raise TypeError(f"replace() does not support {type(o).__name__} objects")
    return f(o, **k)
