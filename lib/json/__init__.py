"""JSON encoder and decoder. Plain data goes through `_rt.json_write` and `_rt.json_read`; the Python here does everything else and reports errors."""
import _rt
lazy from . import decoder, encoder, scanner
lazy from .decoder import JSONDecoder
lazy from .encoder import JSONEncoder
class JSONDecodeError(ValueError):
    __module__ = "json"
    def __init__(self, msg, doc, pos): self.msg = msg; self.doc = doc; self.pos = pos; self.lineno = doc.count("\n", 0, pos) + 1; self.colno = pos - doc.rfind("\n", 0, pos); super().__init__(f"{msg}: line {self.lineno} column {self.colno} (char {pos})")
    def __reduce__(self): return self.__class__, (self.msg, self.doc, self.pos)
_esc = {'"': '\\"', "\\": "\\\\", "\n": "\\n", "\r": "\\r", "\t": "\\t", "\f": "\\f", "\b": "\\b"}
def _str(s, asc):
    o = []
    for c in s:
        if c in _esc: o.append(_esc[c])
        elif c < " " or asc and c > "~":
            n = ord(c); o.append(f"\\u{n:04x}" if n < 65536 else f"\\u{0xd800 + (n - 65536 >> 10):04x}\\u{0xdc00 + (n - 65536 & 1023):04x}")
        else: o.append(c)
    return '"' + "".join(o) + '"'
def dumps(o, *, skipkeys=False, ensure_ascii=True, check_circular=True, allow_nan=True, cls=None, indent=None, separators=None, default=None, sort_keys=False, **kw):
    if cls is not None or kw: return (cls or JSONEncoder)(skipkeys=skipkeys, ensure_ascii=ensure_ascii, check_circular=check_circular, allow_nan=allow_nan, indent=indent, separators=separators, default=default, sort_keys=sort_keys, **kw).encode(o)
    isep, ksep = separators or (("," if indent is not None else ", "), ": "); ind = " " * indent if isinstance(indent, int) else indent; act = set()
    if default is None and not sort_keys and type(isep) is type(ksep) is str and (ind is None or type(ind) is str) and (r := _rt.json_write(o, bool(ensure_ascii), isep, ksep, ind)) is not None: return r
    def num(f):
        if f != f: r = "NaN"
        elif f in (float("inf"), float("-inf")): r = "Infinity" if f > 0 else "-Infinity"
        else: return float.__repr__(f)
        if not allow_nan: raise ValueError(f"Out of range float values are not JSON compliant: {f!r}")
        return r
    def go(o, lv):
        if o is None: return "null"
        if o is True: return "true"
        if o is False: return "false"
        if isinstance(o, str): return _str(o, ensure_ascii)
        if isinstance(o, int): return int.__repr__(o)
        if isinstance(o, float): return num(o)
        if isinstance(o, (list, tuple, dict, frozendict)):
            if id(o) in act: raise ValueError("Circular reference detected")
            act.add(id(o)); d = isinstance(o, (dict, frozendict))
            if d:
                l = []
                for k, v in (sorted(o.items()) if sort_keys else o.items()):
                    if isinstance(k, bool) or k is None: k = go(k, 0)
                    elif isinstance(k, float): k = num(k)
                    elif isinstance(k, int): k = int.__repr__(k)
                    elif not isinstance(k, str):
                        if skipkeys: continue
                        raise TypeError(f"keys must be str, int, float, bool or None, not {type(k).__name__}")
                    try: l.append(_str(k, ensure_ascii) + ksep + go(v, lv + 1))
                    except Exception as e: e.add_note(f"when serializing {type(o).__name__} item {k!r}"); raise
            else:
                l = []
                try:
                    for v in o: l.append(go(v, lv + 1))
                except Exception as e: e.add_note(f"when serializing {type(o).__name__} item {len(l)}"); raise
            act.discard(id(o)); a, b = "{}" if d else "[]"
            if not l: return a + b
            if ind is None: return a + isep.join(l) + b
            n = "\n" + ind * (lv + 1); return a + n + (isep + n).join(l) + "\n" + ind * lv + b
        if default is None: raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")
        if id(o) in act: raise ValueError("Circular reference detected")
        act.add(id(o)); r = default(o)
        try: r = go(r, lv)
        except Exception as e: e.add_note(f"when serializing {type(o).__name__} object"); raise
        act.discard(id(o)); return r
    return go(o, 0)
def dump(o, f, **k): f.write(dumps(o, **k))
def loads(s, *, cls=None, object_hook=None, parse_float=None, parse_int=None, parse_constant=None, object_pairs_hook=None, array_hook=None, **kw):
    if isinstance(s, (bytes, bytearray)): s = s.decode(detect_encoding(s), "surrogatepass")
    if not isinstance(s, str): raise TypeError(f"the JSON object must be str, bytes or bytearray, not {type(s).__name__}")
    if cls is not None or kw:
        if s.startswith("\ufeff"): raise JSONDecodeError("Unexpected UTF-8 BOM (decode using utf-8-sig)", s, 0)
        for k, v in (("object_hook", object_hook), ("object_pairs_hook", object_pairs_hook), ("parse_float", parse_float), ("parse_int", parse_int), ("parse_constant", parse_constant), ("array_hook", array_hook)):
            if v is not None: kw[k] = v
        return (cls or JSONDecoder)(**kw).decode(s)
    if object_hook is parse_float is parse_int is parse_constant is object_pairs_hook is array_hook is None and (r := _rt.json_read(s)) is not NotImplemented: return r
    if s.startswith("\ufeff"): raise JSONDecodeError("Unexpected UTF-8 BOM (decode using utf-8-sig)", s, 0)
    n = len(s); pf = parse_float or float; pi = parse_int or int
    def ws(i):
        while i < n and s[i] in " \t\n\r": i += 1
        return i
    def hex4(i):
        h = s[i:i+4]
        if len(h) != 4 or any(c not in "0123456789abcdefABCDEF" for c in h): raise JSONDecodeError("Invalid \\uXXXX escape", s, i - 1)
        return int(h, 16)
    def string(i):
        o = []; b = i - 1
        while True:
            j = i
            while j < n and s[j] not in '"\\' and s[j] >= " ": j += 1
            o.append(s[i:j])
            if j >= n: raise JSONDecodeError("Unterminated string starting at", s, b)
            if s[j] == '"': return "".join(o), j + 1
            if s[j] != "\\": raise JSONDecodeError("Invalid control character at", s, j)
            e = s[j+1:j+2]
            if not e: raise JSONDecodeError("Unterminated string starting at", s, b)
            if e == "u":
                c = hex4(j + 2); j += 6
                if 0xd800 <= c < 0xdc00 and s[j:j+2] == "\\u" and 0xdc00 <= (d := hex4(j + 2)) < 0xe000: c = 65536 + (c - 0xd800 << 10) + d - 0xdc00; j += 6
                o.append(chr(c)); i = j; continue
            if e not in tuple('"\\/bfnrt'): raise JSONDecodeError("Invalid \\escape", s, j)
            o.append({"b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}.get(e, e)); i = j + 2
    def val(i):
        if i >= n: raise JSONDecodeError("Expecting value", s, i)
        c = s[i]
        if c == '"': return string(i + 1)
        if c == "{":
            l = []; i = ws(i + 1)
            if s[i:i+1] == "}": i += 1
            else:
                while True:
                    if s[i:i+1] != '"': raise JSONDecodeError("Expecting property name enclosed in double quotes", s, i)
                    k, i = string(i + 1); i = ws(i)
                    if s[i:i+1] != ":": raise JSONDecodeError("Expecting ':' delimiter", s, i)
                    v, i = val(ws(i + 1)); l.append((k, v)); i = ws(i)
                    if s[i:i+1] == "}": i += 1; break
                    if s[i:i+1] != ",": raise JSONDecodeError("Expecting ',' delimiter", s, i)
                    q = i; i = ws(i + 1)
                    if s[i:i+1] == "}": raise JSONDecodeError("Illegal trailing comma before end of object", s, q)
            if object_pairs_hook: return object_pairs_hook(l), i
            d = dict(l); return (object_hook(d) if object_hook else d), i
        if c == "[":
            l = []; i = ws(i + 1)
            if s[i:i+1] == "]": return (array_hook(l) if array_hook else l), i + 1
            while True:
                v, i = val(i); l.append(v); i = ws(i)
                if s[i:i+1] == "]": return (array_hook(l) if array_hook else l), i + 1
                if s[i:i+1] != ",": raise JSONDecodeError("Expecting ',' delimiter", s, i)
                q = i; i = ws(i + 1)
                if s[i:i+1] == "]": raise JSONDecodeError("Illegal trailing comma before end of array", s, q)
        for t, v in (("null", None), ("true", True), ("false", False), ("NaN", float("nan")), ("Infinity", float("inf")), ("-Infinity", float("-inf"))):
            if s.startswith(t, i): return (parse_constant(t) if parse_constant and v is not None and v is not True and v is not False else v), i + len(t)
        j = i + (c == "-"); b = j
        while j < n and s[j] in "0123456789": j += 1
        if s[b:b+1] == "0": j = b + 1
        if j == b: raise JSONDecodeError("Expecting value", s, i)
        f = False
        if s[j:j+1] == "." and s[j+1:j+2] in tuple("0123456789"):
            f = True; j += 1
            while j < n and s[j] in "0123456789": j += 1
        if s[j:j+1] in ("e", "E"):
            q = j + 1 + (s[j+1:j+2] in ("+", "-"))
            if s[q:q+1] in tuple("0123456789"):
                f = True; j = q
                while j < n and s[j] in "0123456789": j += 1
        return (pf if f else pi)(s[i:j]), j
    v, i = val(ws(0)); i = ws(i)
    if i != n: raise JSONDecodeError("Extra data", s, i)
    return v
def load(f, **k): return loads(f.read(), **k)
def detect_encoding(b):
    s = b.startswith
    if s((b"\xff\xfe\0\0", b"\0\0\xfe\xff")): return "utf-32"
    if s((b"\xff\xfe", b"\xfe\xff")): return "utf-16"
    if s(b"\xef\xbb\xbf"): return "utf-8-sig"
    if len(b) >= 4:
        if not b[0]: return "utf-16-be" if b[1] else "utf-32-be"
        if not b[1]: return "utf-16-le" if b[2] or b[3] else "utf-32-le"
    elif len(b) == 2:
        if not b[0]: return "utf-16-be"
        if not b[1]: return "utf-16-le"
    return "utf-8"
