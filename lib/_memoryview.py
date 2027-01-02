"""The builtin memoryview, in a module of its own, since few programs need it."""
import _rt
def _mvsize(f): return {"Zf": 8, "Zd": 16, "b": 1, "B": 1, "c": 1, "?": 1, "h": 2, "H": 2, "e": 2, "i": 4, "I": 4, "f": 4, "l": 8, "L": 8, "q": 8, "Q": 8, "n": 8, "N": 8, "P": 8, "d": 8}.get(f[1:] if f[:1] == "@" else f)
def _code(f): return f[-1] if f[-2:-1] != "Z" else "F" if f[-1] == "f" else "D"
_out = {}  # the views of an object that are in a `with`, by its `data_id`, as handles that do not keep them alive
def _used(h): v = _rt.weak_get(h); return v is not None and v._in and v._live
def _fixed(o):
    """The runtime asks this before an object changes its size, which CPython forbids while any view of it is left. Here a view that
    nobody has any more may still be around, so only one that is in a `with` counts."""
    i = _rt.data_id(o); l = _out.get(i)
    if l is None: return
    if any([_used(h) for h in l]):
        _rt.gc_collect()  # a generator that nobody has any more may have stopped in the `with`
        for _ in (1, 2, 3): pass  # a loop is where collecting happens
    if any([_used(h) for h in l]):
        raise BufferError("cannot resize an array that is exporting buffers" if getattr(type(o), "__c__", None) == "array.array" else "Existing exports of data: object cannot be re-sized")
    _drop(i)
def _drop(i):
    l = [h for h in _out.pop(i, ()) if _used(h)]
    if l: _out[i] = l
    if not _out: _rt.views(None)
class memoryview:
    """A view of bytes. The items are `_n`, each of `_z` bytes in the format `_f`, the first at byte `_o` of the object `_b`, each
    `_t` bytes after the one before. An object with no bytes of its own (`_x`, an array) has `_get` and `_put` for them."""
    __slots__ = ("_b", "_x", "_o", "_n", "_t", "_f", "_z", "_live", "_shape", "_hash", "_ro", "_in", "_busy", "__weakref__"); __module__ = "builtins"
    def __new__(cls, object):
        s = super().__new__(cls); o = object
        if type(o) is not bytes and type(o) is not memoryview and not isinstance(o, (bytes, bytearray)):
            f = getattr(type(o), "__buffer__", None)
            if f is not None: o = f(o, 284)
        if type(o) is memoryview:
            o._check(); s._b = o._b; s._x = o._x; s._o = o._o; s._n = o._n; s._t = o._t; s._f = o._f; s._z = o._z; s._shape = o._shape; s._ro = o._ro
        elif isinstance(o, (bytes, bytearray)): s._b = o; s._x = False; s._o = 0; s._n = len(o); s._t = s._z = 1; s._f = "B"; s._shape = None; s._ro = isinstance(o, bytes)
        else: raise TypeError(f"memoryview: a bytes-like object is required, not '{type(o).__name__}'")
        s._live = True; s._in = False; s._busy = 0; s._hash = None; return s
    def _over(self, o, format, size):
        """Makes this a view of an object that has `_get` and `_put`."""
        self._b = o; self._x = True; self._n = len(o); self._f = format; self._z = self._t = size; self._ro = False; return self
    def _get(self, a, b): return self._b._get(a, b) if self._x else self._b[a:b]
    def _put(self, a, v):
        if self._x: self._b._put(a, v)
        else: self._b[a:a + len(v)] = v
    obj = property(lambda s: s._check() or s._b); format = property(lambda s: s._check() or s._f); itemsize = property(lambda s: s._check() or s._z)
    def _check(self):
        if not self._live: raise ValueError("operation forbidden on released memoryview object")
    def release(self):
        if self._busy: raise BufferError("memoryview has 1 exported buffer")
        self._live = False
        if self._in: self._in = False; _drop(_rt.data_id(self._b))
    def __enter__(self):
        self._check()
        if not isinstance(self._b, bytes) and not self._in:
            self._in = True
            if not _out: _rt.views(_fixed)
            _out.setdefault(_rt.data_id(self._b), []).append(_rt.weak_new(self, 1))
        return self
    def __exit__(self, *a): self.release()
    @property
    def readonly(self): self._check(); return self._ro
    @property
    def nbytes(self): self._check(); return self._n * self._z
    @property
    def ndim(self): self._check(); return len(self.shape)
    @property
    def shape(self): self._check(); return (self._n,) if self._shape is None else self._shape
    @property
    def strides(self):
        self._check(); t = self._t; r = ()
        for n in reversed(self.shape): r = (t, *r); t *= n
        return r
    @property
    def suboffsets(self): self._check(); return ()
    @property
    def contiguous(self): self._check(); return self._t == self._z or self._n < 2
    c_contiguous = f_contiguous = contiguous
    def toreadonly(self): m = memoryview(self); m._ro = True; return m
    def __len__(self): return self.shape[0] if self.shape else 1
    def _item(self, b):
        f = _code(self._f)
        if f == "c": return b if type(b) is bytes else bytes(b)
        if f == "B": return b[0]
        if f == "?": return b[0] != 0
        if f in "efdFD": import struct; return struct.unpack("<" + f, b)[0]
        return int.from_bytes(b, "little", signed=f in "bhilqn")
    def _bytes(self, i): a = self._o + i * self._t; return bytes(self._get(a, a + self._z))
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
            a, b, c = i.indices(self._n); m = object.__new__(memoryview); m._b = self._b; m._x = self._x; m._o = self._o + a * self._t; m._n = len(range(a, b, c)); m._t = self._t * c; m._f = self._f; m._z = self._z; m._live = True; m._shape = None; m._in = False; m._busy = 0; m._hash = None; m._ro = self._ro; return m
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
            if w._f != self._f or w._n != len(r): raise ValueError("memoryview assignment: lvalue and rvalue have different structures")
            z = self._z; v = w.tobytes()
            if c == 1 and self._t == z: self._put(self._o + a * z, v); return
            for k, x in enumerate(r): self._put(self._o + x * self._t, v[k * z:k * z + z])
            return
        if isinstance(i, tuple) and any([isinstance(x, slice) for x in i]):
            if all([isinstance(x, slice) for x in i]): raise NotImplementedError("memoryview slice assignments are currently restricted to ndim = 1")
            raise TypeError("memoryview: invalid slice key")
        if self._shape is not None: i = self._flat(i)
        if not hasattr(i, "__index__"): raise TypeError("memoryview: invalid slice key")
        i = i.__index__(); i += self._n if i < 0 else 0; f = _code(self._f)
        if not 0 <= i < self._n: raise IndexError("index out of bounds on dimension 1")
        if f == "c":
            if not isinstance(v, bytes): raise TypeError("memoryview: invalid type for format 'c'")
            if len(v) != 1: raise ValueError("memoryview: invalid value for format 'c'")
            b = v
        elif f == "?": b = b"\1" if v else b"\0"
        elif f in "efdFD":
            import struct
            try: b = struct.pack("<" + f, v)
            except struct.error: raise TypeError(f"memoryview: invalid type for format '{f}'") from None
        else:
            if not hasattr(v, "__index__"): raise TypeError(f"memoryview: invalid type for format '{f}'")
            try: b = v.__index__().to_bytes(self._z, "little", signed=f in "bhilqn")
            except OverflowError: raise ValueError(f"memoryview: invalid value for format '{f}'") from None
        self._check(); self._put(self._o + i * self._t, b)
    def __delitem__(self, i): raise TypeError("cannot delete memory")
    def __iter__(self): self._check(); return iter([self[i] for i in range(self._n)] if self._t != 1 or self._f != "B" else bytes(self._get(self._o, self._o + self._n)))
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
        z = self._z; o = self._o; t = self._t
        if t == z or self._n < 2: return bytes(self._get(o, o + self._n * z))
        if z == 1 and not self._x: b = bytes(self._b); return bytes([b[o + i * t] for i in range(self._n)])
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
    def hex(self, *a, **k):
        if a and isinstance(a[0], (str, bytes)) and type(a[0]) not in (str, bytes):
            self._busy += 1
            try: len(a[0])
            finally: self._busy -= 1
        return self.tobytes().hex(*a, **k)
    def cast(self, format, shape=None):
        self._check(); z = _mvsize(format) if isinstance(format, str) else None
        if not isinstance(format, str): raise TypeError(f"cast() argument 'format' must be str, not {type(format).__name__}")
        if z is None: raise ValueError("memoryview: destination format must be a native format prefixed with an optional '@'")
        if not self.contiguous: raise TypeError("memoryview: casts are restricted to C-contiguous views")
        if _code(self._f) not in "bBc" and _code(format) not in "bBc": raise TypeError("memoryview: cannot cast between two non-byte formats")
        n = self.nbytes
        if n % z: raise TypeError("memoryview: length is not a multiple of itemsize")
        m = memoryview(self); m._f = format; m._z = m._t = z; m._n = n // z; m._shape = None
        if shape is not None:
            p = 1
            for x in shape: p *= x
            if p != m._n: raise TypeError("memoryview: product(shape) * itemsize != buffer size")
            m._shape = tuple(shape) if len(shape) != 1 else None
        return m
    def __eq__(self, o):
        if self is o and (not self._live or _code(self._f) not in "efdFD"): return True
        if not isinstance(o, memoryview):
            if not isinstance(o, (bytes, bytearray)) and not hasattr(type(o), "__buffer__"): return NotImplemented
            o = memoryview(o)
        if not self._live or not o._live or self.shape != o.shape: return False
        if self._f == o._f and _code(self._f) not in "efdFD?": return self.tobytes() == o.tobytes()
        a = self.tolist(); b = o.tolist(); return all([x == y for x, y in zip(a, b)]) if self._shape is None else a == b # a NaN is not itself
    def __hash__(self):
        if isinstance(self._hash, int): return self._hash
        self._check()
        if not self._ro: raise ValueError("cannot hash writable memoryview object")
        if _code(self._f) not in "bBc": raise ValueError("memoryview: hashing is restricted to formats 'B', 'b' or 'c'")
        self._busy += 1
        try: hash(self._b)
        finally: self._busy -= 1
        r = self._hash = hash(self.tobytes()); return r
    def __repr__(self): return f"<{'memory' if self._live else 'released memory'} at {id(self):#x}>"
    def __reduce_ex__(self, p): raise TypeError("cannot pickle 'memoryview' object")
    def __class_getitem__(cls, i): import types; return types.GenericAlias(cls, i)
    def __init_subclass__(cls): raise TypeError("type 'memoryview' is not an acceptable base type")
import sys as _sys
setattr(memoryview, "\0sequence", True)
if "_collections_abc" in _sys.modules: _sys.modules["_collections_abc"].Sequence.register(memoryview)
