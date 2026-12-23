"""The builtin memoryview, in a module of its own, since few programs need it."""
def _mvsize(f): return {"b": 1, "B": 1, "c": 1, "?": 1, "h": 2, "H": 2, "e": 2, "i": 4, "I": 4, "f": 4, "l": 8, "L": 8, "q": 8, "Q": 8, "n": 8, "N": 8, "P": 8, "d": 8}.get(f[1:] if f[:1] == "@" else f)
class memoryview:
    """A view of bytes. The items are `_n`, the first at byte `_o` of the object, each `_t` bytes after the one before."""
    __slots__ = ("obj", "_o", "_n", "_t", "format", "itemsize", "_live", "_shape", "_hash", "__weakref__"); __module__ = "builtins"
    def __new__(cls, object):
        s = super().__new__(cls); o = object
        if type(o) is not bytes and type(o) is not memoryview and not isinstance(o, (bytes, bytearray)):
            f = getattr(type(o), "__buffer__", None)
            if f is not None: o = f(o, 284)
        if type(o) is memoryview:
            o._check(); s.obj = o.obj; s._o = o._o; s._n = o._n; s._t = o._t; s.format = o.format; s.itemsize = o.itemsize; s._shape = o._shape
        elif isinstance(o, (bytes, bytearray)): s.obj = o; s._o = 0; s._n = len(o); s._t = 1; s.format = "B"; s.itemsize = 1; s._shape = None
        else: raise TypeError(f"memoryview: a bytes-like object is required, not '{type(o).__name__}'")
        s._live = True; s._hash = None; return s
    def _check(self):
        if not self._live: raise ValueError("operation forbidden on released memoryview object")
    def release(self): self._live = False
    def __enter__(self): self._check(); return self
    def __exit__(self, *a): self.release()
    @property
    def readonly(self): self._check(); return isinstance(self.obj, bytes) or self._hash == "ro"
    @property
    def nbytes(self): self._check(); return self._n * self.itemsize
    @property
    def ndim(self): self._check(); return len(self.shape)
    @property
    def shape(self): self._check(); return (self._n,) if self._shape is None else self._shape
    @property
    def strides(self):
        t = self._t; r = ()
        for n in reversed(self.shape): r = (t, *r); t *= n
        return r
    @property
    def suboffsets(self): self._check(); return ()
    @property
    def contiguous(self): self._check(); return self._t == self.itemsize or self._n < 2
    c_contiguous = f_contiguous = contiguous
    def toreadonly(self): m = self[:] if self._shape is None else memoryview(self); m._hash = "ro"; return m
    def __len__(self): return self.shape[0] if self.shape else 1
    def _item(self, b):
        f = self.format[-1]
        if f == "c": return b
        if f == "B": return b[0]
        if f == "?": return b[0] != 0
        if f in "efd": import struct; return struct.unpack("<" + f, b)[0]
        return int.from_bytes(b, "little", signed=f in "bhilqn")
    def _bytes(self, i): a = self._o + i * self._t; return bytes(self.obj[a:a + self.itemsize])
    def _flat(self, i):
        r = 0
        for k, n in zip(i, self.shape):
            if not -n <= k < n: raise IndexError("index out of bounds on dimension 1")
            r = r * n + k % n
        return r
    def __getitem__(self, i):
        self._check()
        if self._shape is not None:
            if isinstance(i, tuple) and len(i) == len(self._shape): return self._item(self._bytes(self._flat(i)))
            raise NotImplementedError("multi-dimensional sub-views are not implemented")
        if isinstance(i, slice):
            a, b, c = i.indices(self._n); m = object.__new__(memoryview); m.obj = self.obj; m._o = self._o + a * self._t; m._n = len(range(a, b, c)); m._t = self._t * c; m.format = self.format; m.itemsize = self.itemsize; m._live = True; m._shape = None; m._hash = self._hash if self._hash == "ro" else None; return m
        if isinstance(i, tuple):
            if len(i) != 1: raise TypeError("cannot index %d-dimension view with %d-element tuple" % (1, len(i)))
            i = i[0]
        if not hasattr(i, "__index__"): raise TypeError("memoryview: invalid slice key")
        i = i.__index__(); i += self._n if i < 0 else 0
        if not 0 <= i < self._n: raise IndexError("index out of bounds on dimension 1")
        return self._item(self._bytes(i))
    def __setitem__(self, i, v):
        self._check()
        if self.readonly: raise TypeError("cannot modify read-only memory")
        if isinstance(i, slice):
            a, b, c = i.indices(self._n); r = range(a, b, c); w = memoryview(v)
            if w.format != self.format or w._n != len(r): raise ValueError("memoryview assignment: lvalue and rvalue have different structures")
            z = self.itemsize; v = w.tobytes()
            if c == 1 and self._t == z: a = self._o + a * z; self.obj[a:a + len(v)] = v; return
            for k, x in enumerate(r): a = self._o + x * self._t; self.obj[a:a + z] = v[k * z:k * z + z]
            return
        if self._shape is not None: i = self._flat(i)
        if not hasattr(i, "__index__"): raise TypeError("memoryview: invalid slice key")
        i = i.__index__(); i += self._n if i < 0 else 0; f = self.format[-1]
        if not 0 <= i < self._n: raise IndexError("index out of bounds on dimension 1")
        if f == "c":
            if not isinstance(v, bytes) or len(v) != 1: raise TypeError("memoryview: invalid type for format 'c'")
            b = v
        elif f == "?": b = b"\1" if v else b"\0"
        elif f in "efd":
            import struct
            try: b = struct.pack("<" + f, v)
            except struct.error: raise TypeError(f"memoryview: invalid type for format '{f}'") from None
        else:
            if not hasattr(v, "__index__"): raise TypeError(f"memoryview: invalid type for format '{f}'")
            try: b = v.__index__().to_bytes(self.itemsize, "little", signed=f in "bhilqn")
            except OverflowError: raise ValueError(f"memoryview: invalid value for format '{f}'") from None
        a = self._o + i * self._t; self.obj[a:a + self.itemsize] = b
    def __delitem__(self, i): raise TypeError("cannot delete memory")
    def __iter__(self): self._check(); return iter([self[i] for i in range(self._n)] if self._t != 1 or self.format != "B" else bytes(self.obj[self._o:self._o + self._n]))
    def __reversed__(self): return reversed(self.tolist())
    def __contains__(self, x): return x in self.tolist()
    def index(self, value, start=0, stop=9223372036854775807, /):
        l = self.tolist(); a, b, _ = slice(start, stop).indices(len(l))
        for i in range(a, b):
            if l[i] == value: return i
        raise ValueError("memoryview.index(x): x not found")
    def count(self, value, /): return self.tolist().count(value)
    def tobytes(self, order="C"):
        self._check()
        if order not in (None, "C", "F", "A"): raise ValueError("order must be 'C', 'F' or 'A'")
        z = self.itemsize; o = self._o; t = self._t
        if t == z or self._n < 2: return bytes(self.obj[o:o + self._n * z])
        if z == 1: b = bytes(self.obj); return bytes([b[o + i * t] for i in range(self._n)])
        return b"".join([self._bytes(i) for i in range(self._n)])
    __bytes__ = tobytes
    def __buffer__(self, flags): return memoryview(self)
    def tolist(self):
        self._check()
        if self._shape is not None:
            l = [self._item(self._bytes(i)) for i in range(self._n)]
            for n in reversed(self._shape[1:]): l = [l[i:i + n] for i in range(0, len(l), n)]
            return l if self._shape else l[0]
        return list(self)
    def hex(self, *a, **k): return self.tobytes().hex(*a, **k)
    def cast(self, format, shape=None):
        self._check(); z = _mvsize(format) if isinstance(format, str) else None
        if not isinstance(format, str): raise TypeError(f"cast() argument 'format' must be str, not {type(format).__name__}")
        if z is None: raise ValueError("memoryview: destination format must be a native single character format prefixed with an optional '@'")
        if not self.contiguous: raise TypeError("memoryview: casts are restricted to C-contiguous views")
        if self.format[-1] not in "bBc" and format[-1] not in "bBc": raise TypeError("memoryview: cannot cast between two non-byte formats")
        n = self.nbytes
        if n % z: raise TypeError("memoryview: length is not a multiple of itemsize")
        m = memoryview(self); m.format = format; m.itemsize = m._t = z; m._n = n // z; m._shape = None; m._hash = self._hash if self._hash == "ro" else None
        if shape is not None:
            p = 1
            for x in shape: p *= x
            if p != m._n: raise TypeError("memoryview: product(shape) * itemsize != buffer size")
            m._shape = tuple(shape) if len(shape) != 1 else None
        return m
    def __eq__(self, o):
        if self is o: return True
        if not isinstance(o, memoryview):
            if not isinstance(o, (bytes, bytearray)): return NotImplemented
            o = memoryview(o)
        if not self._live or not o._live: return False
        return self.shape == o.shape and (self.tobytes() == o.tobytes() if self.format == o.format and self.format[-1] not in "efd" else self.tolist() == o.tolist())
    def __hash__(self):
        if isinstance(self._hash, int): return self._hash
        self._check()
        if not self.readonly: raise ValueError("cannot hash writable memoryview object")
        if self.format[-1] not in "bBc": raise ValueError("memoryview: hashing is restricted to formats 'B', 'b' or 'c'")
        r = hash(self.tobytes())
        if self._hash is None: self._hash = r
        return r
    def __repr__(self): return f"<{'memory' if self._live else 'released memory'} at {id(self):#x}>"
    def __reduce_ex__(self, p): raise TypeError("cannot pickle 'memoryview' object")
    def __init_subclass__(cls): raise TypeError("type 'memoryview' is not an acceptable base type")
import sys as _sys
setattr(memoryview, "\0sequence", True)
if "_collections_abc" in _sys.modules: _sys.modules["_collections_abc"].Sequence.register(memoryview)
