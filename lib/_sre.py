"""The pattern and match objects of `re`. The matching itself is in the runtime (loup/runtime/sre.lpfree)."""
import _rt
MAGIC = 20230612; CODESIZE = 4; MAXREPEAT = 4294967295; MAXGROUPS = 1073741823
_FLAGS = ((2, "IGNORECASE"), (4, "LOCALE"), (8, "MULTILINE"), (16, "DOTALL"), (64, "VERBOSE"), (128, "DEBUG"), (256, "ASCII"))
def getcodesize(): return 4
def ascii_iscased(c): return 65 <= c <= 90 or 97 <= c <= 122
def ascii_tolower(c): return c + 32 if 65 <= c <= 90 else c
def unicode_tolower(c): return _rt.sre_case(c, True)
def unicode_iscased(c): l = _rt.sre_case(c, True); return c != l or chr(l) != chr(l).upper()
def compile(pattern, flags, code, groups, groupindex, indexgroup):
    p = object.__new__(Pattern); p.pattern = pattern; p.flags = flags; p.groups = groups; p._index = groupindex; p._names = indexgroup; p._list = code; p._code = _rt.sre_code(code); return p
class _Template:
    __slots__ = ("parts",)
def template(pattern, parts): t = _Template(); t.parts = parts; return t
def _text(p, s):
    if isinstance(s, str):
        if p.pattern is not None and not isinstance(p.pattern, str): raise TypeError("cannot use a bytes pattern on a string-like object")
        return s
    if not isinstance(s, (bytes, bytearray)):
        if not hasattr(s, "__buffer__"): raise TypeError(f"expected string or bytes-like object, got {type(s).__name__!r}")
        from _buffer import as_bytes; s = as_bytes(s)
    if isinstance(p.pattern, str): raise TypeError("cannot use a string pattern on a bytes-like object")
    return s if type(s) is bytes else bytes(s)
def _match(p, s, pos, endpos, how):
    t = _text(p, s); n = len(t)
    if pos.__class__ is not int: pos = pos.__index__()
    if endpos is None: endpos = n
    elif endpos.__class__ is not int: endpos = endpos.__index__()
    pos = 0 if pos < 0 else n if pos > n else pos; endpos = 0 if endpos < 0 else n if endpos > n else endpos
    if pos > endpos: return None
    r = _rt.sre_match(p._code, t, _rt.sre_off(t, pos) if pos else 0, _rt.sre_off(t, endpos), how, p.groups, False)
    return None if r is None else _made(p, s, t, r, pos, endpos)
def _made(p, s, t, r, pos, endpos):
    m = object.__new__(Match); m.re = p; m.string = s; m._t = t; m._r = r; m.pos = pos; m.endpos = endpos; return m
def _all(p, s, pos=0, endpos=None):
    """The places of all matches, one after another."""
    t = _text(p, s); n = len(t); a = 0; e = _rt.sre_off(t, n)
    if endpos is not None and endpos < n: n = max(endpos, 0); e = _rt.sre_off(t, n)
    if pos > 0: a = _rt.sre_off(t, pos)
    code = p._code; g = p.groups; empty = False
    while a <= e:
        r = _rt.sre_match(code, t, a, e, 0, g, empty)
        if r is None: return
        yield r
        a = r[2]; empty = a == r[1]
def _expand(m, parts):
    t = m._t; r = m._r; l = [parts[0]]; i = 1
    while i < len(parts):
        g = parts[i] * 2 + 1
        if r[g] >= 0: l.append(_rt.sre_cut(t, r[g], r[g + 1]))
        l.append(parts[i + 1]); i += 2
    return (b"" if isinstance(t, bytes) else "").join(l)
def _replacer(p, repl):
    """What to put in for a match: a constant and False, or a function and True."""
    if callable(repl): return repl, True
    if isinstance(repl, str):
        if "\\" not in repl: return repl, False
    elif isinstance(repl, (bytes, bytearray)) or hasattr(repl, "__buffer__"):
        from _buffer import as_bytes; repl = as_bytes(repl)
        if b"\\" not in repl: return repl, False
    import re
    parts = re._compile_template(p, repl).parts
    return (parts[0], False) if len(parts) == 1 else ((lambda m: _expand(m, parts)), True)
class Pattern:
    __c__ = "re.Pattern"
    def __init_subclass__(cls, **k): raise TypeError("type 're.Pattern' is not an acceptable base type")
    __slots__ = ("pattern", "flags", "groups", "_index", "_names", "_code", "_list", "__weakref__"); __module__ = "re"
    def __new__(cls, *a, **k): raise TypeError("cannot create 're.Pattern' instances")
    def __class_getitem__(cls, i): import types; return types.GenericAlias(cls, i)
    @property
    def groupindex(self): import types; return types.MappingProxyType(self._index)
    def __setattr__(self, k, v):
        if hasattr(self, k) and hasattr(self, "_code"): raise AttributeError("readonly attribute")
        object.__setattr__(self, k, v)
    def __repr__(self):
        f = self.flags; l = []
        if isinstance(self.pattern, str) and f & 0x124 == 0x20: f &= ~32
        for v, n in _FLAGS:
            if f & v: l.append("re." + n); f &= ~v
        if f: l.append(hex(f))
        return f"re.compile({repr(self.pattern):.200}{', ' + '|'.join(l) if l else ''})"
    def __eq__(self, o):
        if not isinstance(o, Pattern): return NotImplemented
        return self is o or self.flags == o.flags and self._code == o._code and type(self.pattern) is type(o.pattern) and self.pattern == o.pattern
    def __hash__(self): return hash((self.flags, self._code, self.pattern))
    def __copy__(self): return self
    def __deepcopy__(self, memo): return self
    def __reduce__(self): import re; return re._compile, (self.pattern, self.flags)
    def prefixmatch(self, string, pos=0, endpos=None): return _match(self, string, pos, endpos, 1)
    match = prefixmatch
    def fullmatch(self, string, pos=0, endpos=None): return _match(self, string, pos, endpos, 2)
    def search(self, string, pos=0, endpos=None): return _match(self, string, pos, endpos, 0)
    def finditer(self, string, pos=0, endpos=None):
        t = _text(self, string); n = len(t); lo = min(max(pos, 0), n); hi = n if endpos is None else min(max(endpos, 0), n)
        return (_made(self, string, t, r, lo, hi) for r in _all(self, t, pos, endpos))
    def findall(self, string, pos=0, endpos=None):
        t = _text(self, string); g = self.groups; cut = _rt.sre_cut
        if g == 0: return [cut(t, r[1], r[2]) for r in _all(self, t, pos, endpos)]
        no = t[:0]
        if g == 1: return [cut(t, r[3], r[4]) if r[3] >= 0 else no for r in _all(self, t, pos, endpos)]
        return [tuple([cut(t, r[i], r[i + 1]) if r[i] >= 0 else no for i in range(3, 2 * g + 3, 2)]) for r in _all(self, t, pos, endpos)]
    def split(self, string, maxsplit=0):
        t = _text(self, string); l = []; at = 0; g = self.groups; cut = _rt.sre_cut
        if maxsplit.__index__() >= 0:
            for r in _all(self, t):
                l.append(cut(t, at, r[1])); at = r[2]
                for i in range(3, 2 * g + 3, 2): l.append(cut(t, r[i], r[i + 1]) if r[i] >= 0 else None)
                maxsplit -= 1
                if maxsplit == 0: break
        l.append(cut(t, at, _rt.sre_off(t, len(t)))); return l
    def sub(self, repl, string, count=0): return self.subn(repl, string, count)[0]
    def subn(self, repl, string, count=0):
        t = _text(self, string); f, call = _replacer(self, repl); l = []; at = 0; cut = _rt.sre_cut; n = 0; size = len(t); count = count.__index__()
        if count >= 0:
            for r in _all(self, t):
                if at < r[1]: l.append(cut(t, at, r[1]))
                if call:
                    x = f(_made(self, string, t, r, 0, size))
                    if x is not None: l.append(x)
                else: l.append(f)
                at = r[2]; n += 1
                if n == count: break
        if n == 0: return (string if type(string) in (str, bytes) else t), 0
        l.append(cut(t, at, _rt.sre_off(t, size))); return t[:0].join(l), n
    def scanner(self, string, pos=0, endpos=None): return SRE_Scanner(self, string, pos, endpos)
class SRE_Scanner:
    __module__ = "_sre"
    def __init__(self, p, s, pos, endpos):
        t = self._t = _text(p, s); n = len(t); self.pattern = p; self._s = s; self._lo = min(max(pos, 0), n); self._hi = n if endpos is None else min(max(endpos, 0), n)
        self._at = _rt.sre_off(t, self._lo); self._e = _rt.sre_off(t, self._hi); self._empty = False
    def _next(self, how):
        if self._at is None or self._at > self._e: return None
        r = _rt.sre_match(self.pattern._code, self._t, self._at, self._e, how, self.pattern.groups, self._empty)
        if r is None: self._at = None; return None
        self._at = r[2]; self._empty = r[1] == r[2]
        return _made(self.pattern, self._s, self._t, r, self._lo, self._hi)
    def prefixmatch(self): return self._next(1)
    match = prefixmatch
    def search(self): return self._next(0)
class Match:
    __c__ = "re.Match"
    def __init_subclass__(cls, **k): raise TypeError("type 're.Match' is not an acceptable base type")
    __slots__ = ("re", "string", "pos", "endpos", "_t", "_r"); __module__ = "re"
    def __new__(cls, *a, **k): raise TypeError("cannot create 're.Match' instances")
    def __class_getitem__(cls, i): import types; return types.GenericAlias(cls, i)
    def __copy__(self): return self
    def __deepcopy__(self, memo): return self
    def __repr__(self): return f"<re.Match object; span={self.span()!r}, match={repr(self.group()):.50}>"
    def _at(self, g):
        if g.__class__ is int: i = g
        elif isinstance(g, str) or not hasattr(g, "__index__"): i = self.re._index.get(g, -1) if g.__hash__ else -1
        else: i = g.__index__()
        if not 0 <= i <= self.re.groups: raise IndexError("no such group")
        return i * 2 + 1
    def _get(self, g, default=None): i = self._at(g); r = self._r; return default if r[i] < 0 else _rt.sre_cut(self._t, r[i], r[i + 1])
    def group(self, *g):
        if not g: r = self._r; return _rt.sre_cut(self._t, r[1], r[2])
        if len(g) == 1: return self._get(g[0])
        return tuple([self._get(x) for x in g])
    def __getitem__(self, g): return self._get(g)
    def groups(self, default=None): return tuple([self._get(i, default) for i in range(1, self.re.groups + 1)])
    def groupdict(self, default=None): return {k: self._get(i, default) for k, i in self.re._index.items()}
    def start(self, g=0, /): return _rt.sre_chars(self._t, self._r[self._at(g)])
    def end(self, g=0, /): return _rt.sre_chars(self._t, self._r[self._at(g) + 1])
    def span(self, g=0, /): i = self._at(g); return _rt.sre_chars(self._t, self._r[i]), _rt.sre_chars(self._t, self._r[i + 1])
    @property
    def regs(self): return tuple([self.span(i) for i in range(self.re.groups + 1)])
    @property
    def lastindex(self): return self._r[0] or None
    @property
    def lastgroup(self): return self.re._names[self._r[0]] if self._r[0] else None
    def expand(self, template):
        f, call = _replacer(self.re, template); return f(self) if call else f
