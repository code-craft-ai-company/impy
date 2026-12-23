"""What the hash functions share: the state so far, the bytes that do not fill a block yet, and the padding."""
from _buffer import as_bytes
class Hash:
    __slots__ = ("_h", "_b", "_n"); _order = "big"
    def __init__(self, data=b""): self._h = self._start(); self._b = b""; self._n = 0; self.update(data) if data != b"" else None
    def update(self, data, /):
        if isinstance(data, str): raise TypeError("Strings must be encoded before hashing")
        if type(data) is not bytes:
            try: data = as_bytes(data)
            except TypeError: raise TypeError("object supporting the buffer API required") from None
        s = self.block_size; self._n += len(data); b = self._b + data; h = self._h; i = 0
        for i in range(0, len(b) - s + 1, s): h = self._step(h, b[i:i + s])
        self._h = h; self._b = b[len(b) // s * s:]
    def digest(self):
        s = self.block_size; l = s // 8; b = self._b + b"\x80"; b += bytes(-(len(b) + l) % s) + (self._n * 8).to_bytes(l, self._order); h = self._h
        for i in range(0, len(b), s): h = self._step(h, b[i:i + s])
        w = 8 if s == 128 else 4; return b"".join([x.to_bytes(w, self._order) for x in h])[:self.digest_size]
    def hexdigest(self): return self.digest().hex()
    def copy(self): c = object.__new__(type(self)); c._h = self._h; c._b = self._b; c._n = self._n; return c
    def __repr__(self): return f"<{self.name} _hashlib.HASH object @ {id(self):#x}>"
