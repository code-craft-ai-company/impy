from _buffer import as_bytes
implementation = "Impy"
_R = [0, 1, 62, 28, 27, 36, 44, 6, 55, 20, 3, 10, 43, 25, 39, 41, 45, 15, 21, 8, 18, 2, 61, 56, 14]
def _rounds():
    r = 1; l = []
    for _ in range(24):
        c = 0
        for j in range(7):
            if r & 1: c |= 1 << (1 << j) - 1
            r = r << 1 ^ (0x171 if r & 128 else 0)
        l.append(c)
    return l
_RC = _rounds(); _M = 0xffffffffffffffff
def _f(a):
    for rc in _RC:
        c = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20] for x in range(5)]; d = [c[x - 1] ^ (c[(x + 1) % 5] << 1 | c[(x + 1) % 5] >> 63) & _M for x in range(5)]; b = [0] * 25
        for i in range(25): x = i % 5; y = i // 5; v = a[i] ^ d[x]; r = _R[i]; b[y + 5 * ((2 * x + 3 * y) % 5)] = (v << r | v >> 64 - r) & _M
        a = [b[i] ^ ~b[i // 5 * 5 + (i + 1) % 5] & b[i // 5 * 5 + (i + 2) % 5] for i in range(25)]; a[0] ^= rc
    return a
class _Sha3:
    __slots__ = ("_a", "_b"); _suffix = 6
    def __init__(self, data=b""): self._a = [0] * 25; self._b = b""; self.update(data)
    _capacity_bits = property(lambda s: 1600 - s.block_size * 8); _rate_bits = property(lambda s: s.block_size * 8)
    def _take(self, a, b): n = self.block_size; return _f([x ^ int.from_bytes(b[i * 8:i * 8 + 8], "little") if i * 8 < n else x for i, x in enumerate(a)])
    def update(self, data, /):
        if isinstance(data, str): raise TypeError("Strings must be encoded before hashing")
        b = self._b + as_bytes(data); s = self.block_size; n = len(b) // s * s; a = self._a
        for i in range(0, n, s): a = self._take(a, b[i:i + s])
        self._a = a; self._b = b[n:]
    def _out(self, n):
        s = self.block_size; b = bytearray(self._b + bytes(s - len(self._b))); b[len(self._b)] ^= self._suffix; b[-1] ^= 128; a = self._take(self._a, b); o = b""
        while True:
            o += b"".join([x.to_bytes(8, "little") for x in a[:s // 8]])
            if len(o) >= n: return o[:n]
            a = _f(a)
    def digest(self): return self._out(self.digest_size)
    def hexdigest(self): return self.digest().hex()
    def copy(self): c = object.__new__(type(self)); c._a = self._a; c._b = self._b; return c
    def __repr__(self): return f"<{self.name} _sha3.{self.name} object at {id(self):#x}>"
class _Shake(_Sha3):
    __slots__ = (); _suffix = 0x1f; digest_size = 0
    def digest(self, length):
        if length < 0: raise ValueError("value must be positive")
        if length >= 1 << 29: raise ValueError("value must be < 2**29")
        return self._out(length)
    def hexdigest(self, length): return self.digest(length).hex()
class _sha3_224(_Sha3): __slots__ = (); name = "sha3_224"; digest_size = 28; block_size = 144
class _sha3_256(_Sha3): __slots__ = (); name = "sha3_256"; digest_size = 32; block_size = 136
class _sha3_384(_Sha3): __slots__ = (); name = "sha3_384"; digest_size = 48; block_size = 104
class _sha3_512(_Sha3): __slots__ = (); name = "sha3_512"; digest_size = 64; block_size = 72
class _shake_128(_Shake): __slots__ = (); name = "shake_128"; block_size = 168
class _shake_256(_Shake): __slots__ = (); name = "shake_256"; block_size = 136
def sha3_224(data=b"", *, usedforsecurity=True): return _sha3_224(data)
def sha3_256(data=b"", *, usedforsecurity=True): return _sha3_256(data)
def sha3_384(data=b"", *, usedforsecurity=True): return _sha3_384(data)
def sha3_512(data=b"", *, usedforsecurity=True): return _sha3_512(data)
def shake_128(data=b"", *, usedforsecurity=True): return _shake_128(data)
def shake_256(data=b"", *, usedforsecurity=True): return _shake_256(data)
