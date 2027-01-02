"""Bytes and numbers by a format."""
__c__ = True  # Impy: its functions do not become methods
import _rt
from _buffer import as_bytes
class error(Exception): __module__ = "struct"
_native = {"x": (1, 1), "c": (1, 1), "b": (1, 1), "B": (1, 1), "?": (1, 1), "h": (2, 2), "H": (2, 2), "i": (4, 4), "I": (4, 4), "l": (8, 8), "L": (8, 8), "q": (8, 8), "Q": (8, 8), "n": (8, 8), "N": (8, 8), "P": (8, 8), "e": (2, 2), "f": (4, 4), "d": (8, 8), "F": (8, 4), "D": (16, 8), "s": (1, 1), "p": (1, 1)}
_standard = {**{k: (v[0], 1) for k, v in _native.items() if k not in "nNP"}, "l": (4, 1), "L": (4, 1)}
_RANGE = {"b": "byte", "B": "ubyte", "h": "short", "H": "ushort"}
def _float16(v, order):
    s = 0x8000 if str(v)[0] == "-" or v < 0 else 0; a = abs(v)
    if v != v: return (0x7e00 | s).to_bytes(2, order)
    if a == float("inf"): return (0x7c00 | s).to_bytes(2, order)
    if a < 2.0 ** -14: m = round(a * 2.0 ** 24)
    else:
        import math
        f, e = math.frexp(a); m = round(f * 2048); e -= 1
        if m == 2048: m = 1024; e += 1
        if e > 15: raise OverflowError("float too large to pack with e format")
        m = m - 1024 + (e + 15 << 10)
    return (m | s).to_bytes(2, order)
def _unfloat16(b, order):
    n = int.from_bytes(b, order); e = n >> 10 & 31; m = n & 1023; s = -1.0 if n >> 15 else 1.0
    return s * m * 2.0 ** -24 if e == 0 else (s * float("inf") if m == 0 else float("nan")) if e == 31 else s * (1024 + m) * 2.0 ** (e - 25)
class Struct:
    __module__ = "_struct"
    size = -1
    def __new__(cls, *a, **k):
        s = object.__new__(cls)
        if len(a) + len(k) == 1 and (a or "format" in k): bad = None
        elif len(a) + len(k) > 1: bad = TypeError(f"Struct() takes at most 1 argument ({len(a) + len(k)} given)")
        elif not k and cls.__init__ is Struct.__init__: return s  # `__init__` raises, unless it was `__new__` alone that was called
        else: bad = TypeError("Struct() missing required argument 'format' (pos 1)")
        if bad is None:
            try: s._set(a[0] if a else k["format"]); return s
            except (TypeError, ValueError, error) as e: bad = e; what = f"Invalid 'format' argument for Struct.__new__(): {e}"
        else: what = str(bad)
        if cls.__init__ is Struct.__init__ or cls.__new__ is not Struct.__new__: raise bad
        import warnings
        warnings.warn(what, DeprecationWarning, stacklevel=2); return s
    def __init__(self, *a, **k):
        if "format" in self.__dict__ and type(self).__init__ is Struct.__init__ and type(self).__new__ is not Struct.__new__: return
        if len(a) + len(k) > 1: raise TypeError(f"Struct() takes at most 1 argument ({len(a) + len(k)} given)")
        if not a and "format" not in k: raise TypeError("Struct() missing required argument 'format' (pos 1)")
        format = a[0] if a else k["format"]
        if "format" not in self.__dict__: self._set(format)
        elif type(format) is not str or format != self.format:
            f = bytes(format).decode("latin-1") if isinstance(format, (bytes, bytearray)) else format
            if f != self.format:
                import warnings
                warnings.warn("Re-initialization of Struct by calling the __init__() method will not work in future Python versions" if type(self).__init__ is Struct.__init__ else "Different format arguments for __new__() and __init__() methods of Struct", FutureWarning, stacklevel=2); self._set(format)
    def __getattr__(self, name):
        if name == "_items" or name == "_order": raise RuntimeError("Struct object is not initialized")
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'", name=name, obj=self)
    def _set(self, format):
        if isinstance(format, (bytes, bytearray)): format = bytes(format).decode("latin-1")
        elif not isinstance(format, str): raise TypeError(f"Struct() argument 1 must be a str or bytes object, not {type(format).__name__}")
        if not format.isascii(): raise ValueError("non-ASCII character in struct format")
        if "\0" in format: raise error("embedded null character")
        f = format; mode = "@"
        if f and f[0] in "@=<>!": mode = f[0]; f = f[1:]
        table = _native if mode == "@" else _standard; items = []; at = 0; i = 0
        while i < len(f):
            c = f[i]; i += 1
            if c.isspace(): continue
            n = 1
            if "0" <= c <= "9":
                n = int(c)
                while i < len(f) and f[i].isdigit(): n = n * 10 + int(f[i]); i += 1
                if i >= len(f): raise error("repeat count given without format specifier")
                c = f[i]; i += 1
            if c == "Z" and f[i:i + 1] in ("f", "d"): c = f[i].upper(); i += 1
            if c not in table: raise error("bad char in struct format")
            size, align = table[c]; at = (at + align - 1) // align * align
            if c in "spx":
                if at + n > 0x7fffffffffffffff: raise error("total struct size too long")
                if c != "x": items.append((c, at, n))
                at += n
            else:
                if at + n * size > 0x7fffffffffffffff: raise error("total struct size too long")
                if n * size >= 1 << 32: at += n * size  # past what there is memory for: only its size can be asked for
                else:
                    for _ in range(n): items.append((c, at, size)); at += size
        self.format = format; self._order = "big" if mode in ">!" else "little"; self.size = at; self._items = items
    def __repr__(self): self._items; return f"{type(self).__name__}({self.format!r})"
    def __sizeof__(self): return 48 + 24 * len(self._items)
    def _put(self, vals, name="pack"):
        if len(vals) != len(self._items): raise error(f"{name} expected {len(self._items)} items for packing (got {len(vals)})")
        o = bytearray(self.size); order = self._order
        for (c, at, n), v in zip(self._items, vals):
            if c in "bBhHiIlLqQnNP":
                if not isinstance(v, int):
                    if not hasattr(v, "__index__"): raise error("required argument is not an integer")
                    v = v.__index__()
                if c == "P" and v < 0: v += 1 << 64
                signed = c in "bhilqn"
                try: o[at:at + n] = v.to_bytes(n, order, signed=signed)
                except OverflowError:
                    lo = -(1 << 8 * n - 1) if signed else 0; hi = (1 << 8 * n - signed) - 1
                    if c in "qQ" and "@" == (self.format[:1] or "@") and False: pass
                    raise error(f"{_RANGE[c]} format requires {lo} <= number <= {hi}" if c in "bBhH" else f"'{c}' format requires {lo} <= number <= {hi}" if n < 8 else "int too large to convert" if v > 0 or signed else "argument out of range") from None
            elif c == "s" or c == "p":
                if not isinstance(v, (bytes, bytearray)): raise error(f"argument for '{c}' must be a bytes object")
                if c == "s": v = bytes(v[:n]); o[at:at + len(v)] = v
                elif n: v = bytes(v[:n - 1]); o[at] = min(len(v), 255); o[at + 1:at + 1 + len(v)] = v
            elif c == "c":
                if not isinstance(v, (bytes, bytearray)) or len(v) != 1: raise error("char format requires a bytes object of length 1")
                o[at] = v[0]
            elif c == "?": o[at] = 1 if v else 0
            elif c in "FD":
                if not isinstance(v, (complex, float, int)): raise error("required argument is not a complex")
                v = complex(v); h = n // 2; k = "f" if c == "F" else "d"; o[at:at + h] = _pack_float(k, v.real, order); o[at + h:at + n] = _pack_float(k, v.imag, order)
            else:
                try: v = float(v)
                except TypeError: raise error("required argument is not a float") from None
                o[at:at + n] = _pack_float(c, v, order)
        return o
    def pack(self, *vals): return bytes(self._put(vals))
    def pack_into(self, buffer, offset, /, *vals):
        with memoryview(buffer) as b: self._into(b, offset, vals)
    def _into(self, b, offset, vals):
        self._items
        if not hasattr(type(offset), "__index__"): raise TypeError(f"'{type(offset).__name__}' object cannot be interpreted as an integer")
        if b.readonly: raise TypeError("read-write bytes-like object expected")
        if b.format != "B" or b.ndim != 1: b = b.cast("B")
        o = self._put(vals, "pack_into"); n = len(b); offset = offset.__index__()
        if offset < 0:
            if offset + self.size > 0: raise error(f"no space to pack {self.size} bytes at offset {offset}")
            if offset + n < 0: raise error(f"offset {offset} out of range for {n}-byte buffer")
            offset += n
        if n - offset < self.size: raise error(f"pack_into requires a buffer of at least {offset + self.size} bytes for packing {self.size} bytes at offset {offset} (actual buffer size is {n})")
        b[offset:offset + self.size] = bytes(o)
    def _get(self, b, base):
        r = []; order = self._order
        for c, at, n in self._items:
            at += base; x = b[at:at + n]
            if c in "bBhHiIlLqQnNP": r.append(int.from_bytes(x, order, signed=c in "bhilqn"))
            elif c == "s" or c == "c": r.append(x)
            elif c == "p": r.append(x[1:1 + min(x[0], n - 1)] if n else b"")
            elif c == "?": r.append(x != b"\0")
            elif c in "FD": h = n // 2; k = "f" if c == "F" else "d"; r.append(complex(_unpack_float(k, x[:h], order), _unpack_float(k, x[h:], order)))
            else: r.append(_unpack_float(c, x, order))
        return tuple(r)
    def unpack(self, buffer, /):
        self._items
        b = buffer if type(buffer) is bytes else as_bytes(buffer)
        if len(b) != self.size: raise error(f"unpack requires a buffer of {self.size} bytes")
        return self._get(b, 0)
    def unpack_from(self, buffer, offset=0):
        self._items
        b = buffer if type(buffer) is bytes else as_bytes(buffer); n = len(b)
        if offset < 0:
            if offset + self.size > 0: raise error(f"not enough data to unpack {self.size} bytes at offset {offset}")
            if offset + n < 0: raise error(f"offset {offset} out of range for {n}-byte buffer")
            offset += n
        if n - offset < self.size: raise error(f"unpack_from requires a buffer of at least {offset + self.size} bytes for unpacking {self.size} bytes at offset {offset} (actual buffer size is {n})")
        return self._get(b, offset)
    def iter_unpack(self, buffer, /):
        self._items
        b = as_bytes(buffer)
        if self.size == 0: raise error("cannot iteratively unpack with a struct of length 0")
        if len(b) % self.size: raise error(f"iterative unpacking requires a buffer of a multiple of {self.size} bytes")
        return unpack_iterator(self, b)
class unpack_iterator:
    __module__ = "_struct"
    def __init__(self, s, b): self._s = s; self._b = b; self._i = 0
    def __iter__(self): return self
    def __length_hint__(self): return (len(self._b) - self._i) // self._s.size
    def __next__(self):
        if self._i >= len(self._b): raise StopIteration
        r = self._s._get(self._b, self._i); self._i += self._s.size; return r
def _pack_float(c, v, order):
    if c == "d": return (_rt.float_bits(v) & 0xffffffffffffffff).to_bytes(8, order)
    if c == "e": return _float16(v, order)
    b = _f32_bits(v)
    if b & 0x7fffffff == 0x7f800000 and v - v == 0: raise OverflowError("float too large to pack with f format")
    return b.to_bytes(4, order)
def _unpack_float(c, x, order): return _rt.bits_float(int.from_bytes(x, order)) if c == "d" else _unfloat16(x, order) if c == "e" else _f32_from(int.from_bytes(x, order))
_cache = {}
def _struct(f):
    s = _cache.get(f)
    if s is None:
        if len(_cache) >= 100: _cache.clear()
        s = _cache[f] = Struct(f)
    return s
def _clearcache(): _cache.clear()
def calcsize(format, /): return _struct(format).size
def pack(format, /, *vals): return _struct(format).pack(*vals)
def pack_into(format, buffer, offset, /, *vals): _struct(format).pack_into(buffer, offset, *vals)
def unpack(format, buffer, /): return _struct(format).unpack(buffer)
def unpack_from(format, /, buffer, offset=0): return _struct(format).unpack_from(buffer, offset)
def iter_unpack(format, buffer, /): return _struct(format).iter_unpack(buffer)
def _f32_bits(v):
    b = _rt.float_bits(v) & 0xffffffffffffffff; s = b >> 32 & 0x80000000; e = (b >> 52 & 2047) - 1023; m = b & (1 << 52) - 1
    if e == 1024: return s | 0x7f800000 | (m >> 29 | (m != 0) << 22 if m else 0)
    if e < -150: return s
    cut = 29 if e >= -126 else -97 - e
    m |= 1 << 52; q = m >> cut; r = m & (1 << cut) - 1; h = 1 << cut - 1
    if r > h or r == h and q & 1: q += 1
    return s | (q + (e + 126 << 23) if e >= -126 else q)
def _f32_from(n):
    s = (n >> 31) << 63; e = n >> 23 & 255; m = n & 0x7fffff
    if e == 255: return _rt.bits_float(s | 0x7ff << 52 | m << 29)
    if e: return _rt.bits_float(s | e + 896 << 52 | m << 29)
    v = m * 2.0 ** -149; return -v if s else v
