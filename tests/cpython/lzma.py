"""Enough of lzma for the data of test_zoneinfo: decompress() for an .xz file. Written for these tests; checksums are not looked at."""
class LZMAError(Exception): pass
class _Range:
    def __init__(self, b, p): self.b = b; self.code = int.from_bytes(b[p + 1:p + 5], "big"); self.range = 0xffffffff; self.p = p + 5
    def bit(self, t, i):
        v = t[i]; bound = (self.range >> 11) * v
        if self.code < bound: self.range = bound; t[i] = v + (2048 - v >> 5); r = 0
        else: self.range -= bound; self.code -= bound; t[i] = v - (v >> 5); r = 1
        if self.range < 1 << 24: self.range <<= 8; self.code = (self.code << 8 | self.b[self.p]) & 0xffffffff; self.p += 1
        return r
    def direct(self, n):
        r = 0
        for _ in range(n):
            self.range >>= 1; one = self.code >= self.range; r = r << 1 | one
            if one: self.code -= self.range
            if self.range < 1 << 24: self.range <<= 8; self.code = (self.code << 8 | self.b[self.p]) & 0xffffffff; self.p += 1
        return r
    def tree(self, t, bits, base=0):
        m = 1
        for _ in range(bits): m = m << 1 | self.bit(t, base + m)
        return m - (1 << bits)
    def back(self, t, bits, base=0):
        m = 1; r = 0
        for i in range(bits): b = self.bit(t, base + m); m = m << 1 | b; r |= b << i
        return r
def _new(n): return [1024] * n
class _Length:
    def __init__(self): self.choice = _new(2); self.low = [_new(8) for _ in range(16)]; self.mid = [_new(8) for _ in range(16)]; self.high = _new(256)
    def read(self, r, pos):
        if not r.bit(self.choice, 0): return r.tree(self.low[pos], 3)
        if not r.bit(self.choice, 1): return 8 + r.tree(self.mid[pos], 3)
        return 16 + r.tree(self.high, 8)
class _State:
    def __init__(self, props):
        self.lc = props % 9; self.lp = props // 9 % 5; self.pb = props // 45; self.state = 0; self.rep = [0] * 4
        self.match = _new(192); self.isrep = _new(12); self.g0 = _new(12); self.g1 = _new(12); self.g2 = _new(12); self.long = _new(192)
        self.slot = [_new(64) for _ in range(4)]; self.special = _new(128); self.align = _new(16); self.len = _Length(); self.replen = _Length()
        self.lit = [_new(768) for _ in range(1 << self.lc + self.lp)]
    def run(self, o, r, end, start):
        while len(o) < end:
            n = len(o) - start; pos = n & (1 << self.pb) - 1; s = self.state
            if not r.bit(self.match, s * 16 + pos):
                prev = o[-1] if n else 0; t = self.lit[(n & (1 << self.lp) - 1) << self.lc | prev >> 8 - self.lc]; m = 1
                if s >= 7:
                    was = o[-self.rep[0] - 1]
                    while m < 256:
                        b = was >> 7 & 1; was <<= 1; c = r.bit(t, (1 + b << 8) + m); m = m << 1 | c
                        if b != c: break
                while m < 256: m = m << 1 | r.bit(t, m)
                o.append(m & 255); self.state = 0 if s < 4 else s - 3 if s < 10 else s - 6; continue
            if not r.bit(self.isrep, s):
                size = self.len.read(r, pos); self.state = 7 if s < 7 else 10; slot = r.tree(self.slot[min(size, 3)], 6); d = slot
                if slot >= 4:
                    k = (slot >> 1) - 1; d = (2 | slot & 1) << k
                    if slot < 14: d += r.back(self.special, k, d - slot)
                    else: d += r.direct(k - 4) << 4; d += r.back(self.align, 4)
                self.rep = [d, *self.rep[:3]]
            else:
                if not r.bit(self.g0, s):
                    if not r.bit(self.long, s * 16 + pos): self.state = 9 if s < 7 else 11; o.append(o[-self.rep[0] - 1]); continue
                else:
                    i = 1 if not r.bit(self.g1, s) else 2 if not r.bit(self.g2, s) else 3
                    self.rep.insert(0, self.rep.pop(i))
                size = self.replen.read(r, pos); self.state = 8 if s < 7 else 11
            size += 2; d = self.rep[0] + 1
            if d > len(o) - start: raise LZMAError("Corrupt input data")
            while size > 0: k = min(size, d); i = len(o) - d; o += o[i:i + k]; size -= k
def decompress(b, format=None, memlimit=None, filters=None):
    if b[:6] != b"\xfd7zXZ\0": raise LZMAError("Input format not supported by decoder")
    if not b[12]: return b""
    p = 12 + (b[12] + 1) * 4; o = bytearray(); st = None; start = 0
    while c := b[p]:
        if c == 1 or c >= 0xe0: start = len(o)
        if c < 3: n = int.from_bytes(b[p + 1:p + 3], "big") + 1; o += b[p + 3:p + 3 + n]; p += 3 + n; continue
        n = ((c & 31) << 16) + int.from_bytes(b[p + 1:p + 3], "big") + 1; size = int.from_bytes(b[p + 3:p + 5], "big") + 1; p += 5
        if c >= 0xc0: props = b[p]; p += 1
        if c >= 0xa0: st = _State(props)
        st.run(o, _Range(b, p), len(o) + n, start); p += size
    return bytes(o)
