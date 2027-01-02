"""Arrays of numbers. The items are a list; the bytes are made when asked for."""
import sys, _rt, _struct
from _buffer import as_bytes
_index = _rt.index; _held = _rt.held  # raises if a view needs the size to stay
typecodes = ("b", "B", "u", "w", "h", "H", "i", "I", "l", "L", "q", "Q", "e", "f", "d", "Zf", "Zd")
_SIZE = {"b": 1, "B": 1, "u": 4, "w": 4, "h": 2, "H": 2, "i": 4, "I": 4, "l": 8, "L": 8, "q": 8, "Q": 8, "e": 2, "f": 4, "d": 8, "Zf": 8, "Zd": 16}
_CODE = {"l": "q", "L": "Q", "Zf": "F", "Zd": "D"}
_NAME = {"b": "signed char", "B": "unsigned byte integer", "h": "signed short integer", "H": "unsigned short", "i": "signed integer", "I": "unsigned int", "l": "signed long", "L": "unsigned long"}
class array:
    __c__ = "array.array"
    __slots__ = ("_t", "_l", "__weakref__"); __module__ = "array"
    def __new__(cls, typecode, initializer=(), /, **kw):
        if cls is array and kw: raise TypeError("array.array() takes no keyword arguments")
        if not isinstance(typecode, str): raise TypeError(f"array() argument 1 must be str, not {type(typecode).__name__}")
        if typecode not in _SIZE: raise ValueError("bad typecode (must be b, B, u, w, h, H, i, I, l, L, q, Q, e, f, d, Zf or Zd)")
        s = super().__new__(cls); s._t = typecode; s._l = []; i = initializer
        if isinstance(i, str):
            if typecode not in "uw": raise TypeError(f"cannot use a str to initialize an array with typecode '{typecode}'")
            s._l = list(i)
        elif isinstance(i, array):
            if i._t in "uw" and typecode not in "uw": raise TypeError(f"cannot use a unicode array to initialize an array with typecode '{typecode}'")
            s._l = list(i._l) if i._t == typecode else [s._one(x) for x in i._l]
        elif isinstance(i, (bytes, bytearray)): s.frombytes(i)
        else: s._l = [s._one(x) for x in i]
        return s
    def _one(self, x):
        t = self._t
        if t in "efd":
            if isinstance(x, str): raise TypeError("must be real number, not str")
            x = float(x); return x if t == "d" else _struct.unpack(t, _struct.pack(t, x))[0]
        if t[0] == "Z": x = complex(x); return x if t == "Zd" else _struct.unpack("F", _struct.pack("F", x))[0]
        if t in "uw":
            if not isinstance(x, str): raise TypeError(f"array item must be a unicode character, not {type(x).__name__}")
            if len(x) != 1: raise TypeError(f"array item must be a string of length 1, not a string of length {len(x)}")
            return str(x)
        if not hasattr(x, "__index__"): raise TypeError(f"'{type(x).__name__}' object cannot be interpreted as an integer")
        x = _index(x); b = _SIZE[t] * 8; lo, hi = (0, (1 << b) - 1) if t.isupper() else (-(1 << b - 1), (1 << b - 1) - 1)
        if x < lo: raise OverflowError("can't convert negative int to unsigned" if t in "LQI" else f"{_NAME.get(t, 'int')} is less than minimum")
        if x > hi: raise OverflowError("int too big to convert" if t in "lLqQ" else f"{_NAME.get(t, 'int')} is greater than maximum")
        return x
    typecode = property(lambda s: s._t); itemsize = property(lambda s: _SIZE[s._t])
    def _same(self, o, what):
        if not isinstance(o, array): raise TypeError(what % type(o).__name__)
        if o._t != self._t: raise TypeError("bad argument type for built-in operation")
        return o._l
    def _new(self, l): a = array(self._t); a._l = l; return a
    def append(self, x, /): x = self._one(x); _held(self); self._l.append(x)
    def extend(self, it, /):
        if isinstance(it, array):
            if it._t != self._t: raise TypeError("can only extend with array of same kind")
            l = list(it._l)
            if l: _held(self)
            self._l.extend(l)
        else:
            for x in it: self.append(x)
    def insert(self, i, x, /): x = self._one(x); _held(self); self._l.insert(i, x)
    def pop(self, i=-1, /):
        if not self._l: raise IndexError("pop from empty array")
        _held(self)
        return self._l.pop(i)
    def remove(self, x, /):
        try: i = self._l.index(x)
        except ValueError: raise ValueError("array.remove(x): x not in array") from None
        _held(self); del self._l[i]
    def index(self, x, start=0, stop=9223372036854775807, /):
        try: return self._l.index(x, start, stop)
        except ValueError: raise ValueError("array.index(x): x not in array") from None
    def count(self, x, /): return self._l.count(x)
    def clear(self):
        if self._l: _held(self)
        self._l.clear()
    def reverse(self): self._l.reverse()
    def tolist(self): return list(self._l)
    def fromlist(self, l, /):
        if not isinstance(l, list): raise TypeError("arg must be list")
        n = [self._one(x) for x in l]
        if n: _held(self)
        self._l.extend(n)
    def tobytes(self):
        if self._t in "uw": return b"".join([ord(c).to_bytes(4, "little") for c in self._l])
        return bytes(self._l) if self._t == "B" else _struct.pack(f"={len(self._l)}{_CODE.get(self._t, self._t)}", *self._l)
    def frombytes(self, b, /):
        if isinstance(b, str): raise TypeError("a bytes-like object is required, not 'str'")
        b = as_bytes(b); z = _SIZE[self._t]
        if len(b) % z: raise ValueError("bytes length not a multiple of item size")
        if b: _held(self)
        if self._t in "uw":
            l = [int.from_bytes(b[i:i + 4], "little") for i in range(0, len(b), 4)]
            for x in l:
                if x > 0x10ffff: raise ValueError(f"character U+{x:x} is not in range [U+0000; U+10ffff]")
            self._l.extend(map(chr, l))
        elif self._t == "B": self._l.extend(b)
        else: self._l.extend(_struct.unpack(f"={len(b) // z}{_CODE.get(self._t, self._t)}", b))
    def fromfile(self, f, n, /):
        if n < 0: raise ValueError("negative count")
        z = _SIZE[self._t]; b = f.read(n * z)
        if not isinstance(b, bytes): raise TypeError("read() didn't return bytes")
        self.frombytes(b)
        if len(b) != n * z: raise EOFError("read() didn't return enough bytes")
    def tofile(self, f, /): f.write(self.tobytes())
    def fromunicode(self, s, /):
        if self._t not in "uw": raise ValueError("fromunicode() may only be called on unicode type arrays ('u' or 'w')")
        if not isinstance(s, str): raise TypeError(f"fromunicode() argument must be str, not {type(s).__name__}")
        if s: _held(self)
        self._l.extend(s)
    def tounicode(self):
        if self._t not in "uw": raise ValueError("tounicode() may only be called on unicode type arrays ('u' or 'w')")
        return "".join(self._l)
    def byteswap(self):
        z = _SIZE[self._t] >> (self._t[0] == "Z"); b = self.tobytes(); self._l = []; self.frombytes(b"".join([b[i:i + z][::-1] for i in range(0, len(b), z)]))
    def buffer_info(self): return id(self._l), len(self._l)
    def __buffer__(self, flags):
        t = self._t; return memoryview(b"")._over(self, "I" if t in "uw" else t, _SIZE[t])
    def _get(self, a, b):
        """The bytes from `a` to `b`, for a view."""
        z = _SIZE[self._t]; i = a // z; n = self._new(self._l[i:-(-b // z)]).tobytes(); return n[a - i * z:b - i * z]
    def _put(self, a, v):
        if not v: return
        z = _SIZE[self._t]; i = a // z; e = -(-(a + len(v)) // z); o = bytearray(self._get(i * z, e * z)); o[a - i * z:a - i * z + len(v)] = v
        n = self._new([]); n.frombytes(o); self._l[i:e] = n._l
    def __len__(self): return len(self._l)
    def __iter__(self): return _rt.iter_over(self._l, self)
    def __getitem__(self, i):
        if isinstance(i, slice): return self._new(self._l[i])
        if not hasattr(i, "__index__"): raise TypeError("array indices must be integers")
        try: return self._l[i]
        except IndexError: raise IndexError("array index out of range") from None
    def __setitem__(self, i, x):
        if isinstance(i, slice):
            l = list(self._same(x, "can only assign array (not \"%s\") to array slice"))
            if len(l) != len(range(*i.indices(len(self._l)))): _held(self)
            self._l[i] = l; return
        if not hasattr(i, "__index__"): raise TypeError("array indices must be integers")
        x = self._one(x)
        try: self._l[i] = x
        except IndexError: raise IndexError("array assignment index out of range") from None
    def __delitem__(self, i):
        if not isinstance(i, slice) and not hasattr(i, "__index__"): raise TypeError("array indices must be integers")
        if not isinstance(i, slice) or len(range(*i.indices(len(self._l)))): _held(self)
        try: del self._l[i]
        except IndexError: raise IndexError("array assignment index out of range") from None
    def __contains__(self, x): return x in self._l
    def __add__(self, o): return self._new(self._l + self._same(o, "can only append array (not \"%s\") to array"))
    def __iadd__(self, o):
        if not isinstance(o, array): raise TypeError(f'can only extend with array (not "{type(o).__name__}")')
        self.extend(o); return self
    def __mul__(self, n): return self._new(self._l * self._times(n))
    __rmul__ = __mul__
    def __imul__(self, n):
        n = self._times(n)
        if self._l and n != 1: _held(self)
        self._l *= n; return self
    def _times(self, n):
        if not hasattr(n, "__index__"): raise TypeError(f"can't multiply sequence by non-int of type '{type(n).__name__}'")
        return n
    def __eq__(self, o): return self._l == o._l if isinstance(o, array) else NotImplemented
    def __lt__(self, o): return self._l < o._l if isinstance(o, array) else NotImplemented
    def __le__(self, o): return self._l <= o._l if isinstance(o, array) else NotImplemented
    def __gt__(self, o): return self._l > o._l if isinstance(o, array) else NotImplemented
    def __ge__(self, o): return self._l >= o._l if isinstance(o, array) else NotImplemented
    __hash__ = None
    def __copy__(self): a = type(self).__new__(type(self), self._t); a._l = list(self._l); return a
    def __deepcopy__(self, memo): return self.__copy__()
    def __reduce_ex__(self, p):
        t = self._t; d = getattr(self, "__dict__", None) or None
        if p < 3: return type(self), (t, "".join(self._l) if t in "uw" else list(self._l)), d
        return _array_reconstructor, (type(self), t, _FORMAT[t], self.tobytes()), d
    def __repr__(self): n = type(self).__name__; t = self._t; return f"{n}('{t}')" if not self._l else f"{n}('{t}', {''.join(self._l)!r})" if t in "uw" else f"{n}('{t}', {self._l!r})"
    __class_getitem__ = classmethod(lambda cls, i: __import__("types").GenericAlias(cls, i))
ArrayType = array
# The machine formats of a pickle, by number: the code for `struct` and the order of the bytes.
_FORMAT = {"B": 0, "b": 1, "H": 2, "h": 4, "I": 6, "i": 8, "L": 10, "l": 12, "Q": 10, "q": 12, "f": 14, "d": 16, "u": 20, "w": 20, "e": 26, "Zf": 22, "Zd": 24}
_FORMATS = ("B", "b", "<H", ">H", "<h", ">h", "<I", ">I", "<i", ">i", "<Q", ">Q", "<q", ">q", "<f", ">f", "<d", ">d", "utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be", "<F", ">F", "<D", ">D", "<e", ">e")
def _array_reconstructor(cls, typecode, mformat, items, /):
    if not isinstance(cls, type): raise TypeError(f"first argument must be a type object, not {type(cls).__name__}")
    if not issubclass(cls, array): raise TypeError(f"{cls.__name__} is not a subtype of array.array")
    if not isinstance(typecode, str): raise TypeError(f"_array_reconstructor() argument 2 must be str, not {type(typecode).__name__}")
    if typecode not in _SIZE: raise ValueError("second parameter must be a valid type code")
    if not isinstance(mformat, int): raise TypeError(f"'{type(mformat).__name__}' object cannot be interpreted as an integer")
    if not 0 <= mformat < len(_FORMATS): raise ValueError("third argument must be a valid machine format code.")
    if not isinstance(items, bytes): raise TypeError(f"fourth argument should be bytes, not {type(items).__name__}")
    f = _FORMATS[mformat]
    if f[0] == "u": return cls(typecode, items.decode(f))
    o = f[0] if len(f) == 2 else "="; f = f[-1]; z = _struct.calcsize("=" + f)
    if len(items) % z: raise ValueError("bytes length not a multiple of item size")
    return cls(typecode, list(_struct.unpack(f"{o}{len(items) // z}{f}", items)))
setattr(array, "\0sequence", True)
sys.modules.get("_collections_abc") and sys.modules["_collections_abc"].MutableSequence.register(array)
