_len = len  # `builtins.len` may be a function that is cached here

def _lru_cache_wrapper(func, maxsize, typed, info):
    if not callable(func): raise TypeError("the first argument must be callable")
    d = {}; hits = misses = 0; no = object(); mark = object()
    def wrapper(*a, **k):
        nonlocal hits, misses
        if maxsize == 0: misses += 1; return func(*a, **k)
        key = a if not k else (*a, mark, *k.items())
        if typed: key = (key, *map(type, a), *map(type, k.values()))
        elif _len(key) == 1 and key[0].__class__ in (int, str): key = key[0]
        r = d.get(key, no)
        if r is not no:
            hits += 1
            if maxsize is not None: del d[key]; d[key] = r
            return r
        misses += 1; r = func(*a, **k)
        if maxsize is not None and key not in d and _len(d) >= maxsize: del d[next(iter(d))]
        d[key] = r
        return r
    def cache_clear(): nonlocal hits, misses; d.clear(); hits = misses = 0
    wrapper.cache_info = lambda: info(hits, misses, maxsize, _len(d)); wrapper.cache_clear = cache_clear
    wrapper.__copy__ = lambda: wrapper; wrapper.__deepcopy__ = lambda memo: wrapper; return wrapper
