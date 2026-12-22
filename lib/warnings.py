import sys
_seen = set(); _mode = []
def warn(m, category=None, stacklevel=1, source=None, **k):
    c = type(m) if isinstance(m, Warning) else category or UserWarning
    for a, t in _mode:
        if issubclass(c, t):
            if a == "ignore": return
            if a == "error": raise m if isinstance(m, Warning) else c(m)
            break
    if (str(m), c) not in _seen: _seen.add((str(m), c)); sys.stderr.write(f"{c.__name__}: {m}\n")
def simplefilter(a, category=Warning, lineno=0, append=False): _mode.insert(0, (a, category))
def filterwarnings(a, message="", category=Warning, module="", lineno=0, append=False): _mode.insert(0, (a, category))
def deprecated(msg, /, *, category=DeprecationWarning, stacklevel=1):
    def d(o): o.__deprecated__ = msg; return o
    return d
class catch_warnings:
    def __init__(self, *a, **k): pass
    def __enter__(self): self._m = _mode[:]
    def __exit__(self, *a): _mode[:] = self._m
