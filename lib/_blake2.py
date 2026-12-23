from _buffer import as_bytes
_SIGMA = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], [14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3], [11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4], [7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8], [9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13],
          [2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9], [12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11], [13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10], [6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5], [10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0]]
_G = [(0, 4, 8, 12), (1, 5, 9, 13), (2, 6, 10, 14), (3, 7, 11, 15), (0, 5, 10, 15), (1, 6, 11, 12), (2, 7, 8, 13), (3, 4, 9, 14)]
class _Blake:
    __slots__ = ("_h", "_b", "_n", "digest_size", "_last")
    def __init__(self, data=b"", /, *, digest_size=None, key=b"", salt=b"", person=b"", fanout=1, depth=1, leaf_size=0, node_offset=0, node_depth=0, inner_size=0, last_node=False, usedforsecurity=True, string=None):
        if string is not None: data = string
        m = self.MAX_DIGEST_SIZE; s = self.SALT_SIZE; digest_size = m if digest_size is None else digest_size; n = self.name
        if not 0 < digest_size <= m: raise ValueError(f"digest_size must be between 1 and {m} bytes, got {digest_size}")
        if len(key) > m: raise ValueError(f"maximum key length is {m} bytes")
        if len(salt) > s: raise ValueError(f"maximum salt length is {s} bytes")
        if len(person) > s: raise ValueError(f"maximum person length is {s} bytes")
        if not 0 <= fanout <= 255: raise ValueError("fanout must be between 0 and 255")
        if not 1 <= depth <= 255: raise ValueError("depth must be between 1 and 255")
        if not 0 <= node_depth <= 255: raise ValueError("node_depth must be between 0 and 255")
        if not 0 <= inner_size <= m: raise ValueError(f"inner_size must be between 0 and {m}")
        if leaf_size < 0 or node_offset < 0: raise ValueError("value must be positive")
        if leaf_size > 0xffffffff: raise OverflowError("leaf_size is too large")
        if node_offset >= 1 << (64 if m == 64 else 48): raise OverflowError("node_offset is too large" if m == 64 else "node_offset is too large")
        p = bytes((digest_size, len(key), fanout, depth)) + leaf_size.to_bytes(4, "little") + (node_offset.to_bytes(8, "little") if m == 64 else node_offset.to_bytes(6, "little")) + bytes((node_depth, inner_size)) + bytes(14 if m == 64 else 0) + bytes(salt).ljust(s, b"\0") + bytes(person).ljust(s, b"\0")
        w = m // 8; self._h = [v ^ int.from_bytes(p[i * w:i * w + w], "little") for i, v in enumerate(self._iv())]; self.digest_size = digest_size; self._last = last_node; self._n = 0; self._b = bytes(key).ljust(self.block_size, b"\0") if key else b""; self.update(data)
    def _iv(self): from _sha2 import _table; return _table(512 if self.MAX_DIGEST_SIZE == 64 else 256)[1]
    def _step(self, h, b, last):
        w = self.MAX_DIGEST_SIZE // 8; B = w * 8; M = (1 << B) - 1; m = [int.from_bytes(b[i:i + w], "little") for i in range(0, 16 * w, w)]; v = h + self._iv(); n = self._n; v[12] ^= n & M; v[13] ^= n >> B
        if last:
            v[14] ^= M
            if self._last: v[15] ^= M
        r1, r2, r3, r4 = (32, 24, 16, 63) if w == 8 else (16, 12, 8, 7)
        for r in range(12 if w == 8 else 10):
            s = _SIGMA[r % 10]
            for k, (a, b, c, d) in enumerate(_G):
                A = v[a] + v[b] + m[s[2 * k]] & M; D = v[d] ^ A; D = (D >> r1 | D << B - r1) & M; C = v[c] + D & M; E = v[b] ^ C; E = (E >> r2 | E << B - r2) & M
                A = A + E + m[s[2 * k + 1]] & M; D ^= A; D = (D >> r3 | D << B - r3) & M; C = C + D & M; E ^= C; v[a] = A; v[b] = (E >> r4 | E << B - r4) & M; v[c] = C; v[d] = D
        return [h[i] ^ v[i] ^ v[i + 8] for i in range(8)]
    def update(self, data, /):
        if isinstance(data, str): raise TypeError("Strings must be encoded before hashing")
        b = self._b + as_bytes(data); s = self.block_size; i = 0; h = self._h
        while len(b) - i > s: self._n += s; h = self._step(h, b[i:i + s], False); i += s
        self._h = h; self._b = b[i:]
    def digest(self):
        n = self._n; b = self._b; self._n += len(b); h = self._step(self._h, b.ljust(self.block_size, b"\0"), True); self._n = n; return b"".join([x.to_bytes(self.MAX_DIGEST_SIZE // 8, "little") for x in h])[:self.digest_size]
    def hexdigest(self): return self.digest().hex()
    def copy(self): c = object.__new__(type(self)); c._h = self._h; c._b = self._b; c._n = self._n; c.digest_size = self.digest_size; c._last = self._last; return c
class blake2b(_Blake): __slots__ = (); name = "blake2b"; block_size = 128; MAX_DIGEST_SIZE = MAX_KEY_SIZE = 64; SALT_SIZE = PERSON_SIZE = 16
class blake2s(_Blake): __slots__ = (); name = "blake2s"; block_size = 64; MAX_DIGEST_SIZE = MAX_KEY_SIZE = 32; SALT_SIZE = PERSON_SIZE = 8
