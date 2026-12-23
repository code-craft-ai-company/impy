from math import sin
from _hashes import Hash
_K = [int(abs(sin(i + 1)) * 4294967296) for i in range(64)]; _S = [7, 12, 17, 22] * 4 + [5, 9, 14, 20] * 4 + [4, 11, 16, 23] * 4 + [6, 10, 15, 21] * 4
class MD5Type(Hash):
    __slots__ = (); name = "md5"; digest_size = 16; block_size = 64; _order = "little"
    def _start(self): return [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476]
    def _step(self, H, b):
        M = 0xffffffff; w = [int.from_bytes(b[i:i + 4], "little") for i in range(0, 64, 4)]; a, b, c, d = H
        for i in range(64):
            if i < 16: f = b & c | ~b & d; g = i
            elif i < 32: f = d & b | ~d & c; g = 5 * i + 1 & 15
            elif i < 48: f = b ^ c ^ d; g = 3 * i + 5 & 15
            else: f = c ^ (b | ~d & M); g = 7 * i & 15
            f = f + a + _K[i] + w[g] & M; a = d; d = c; c = b; s = _S[i]; b = b + (f << s | f >> 32 - s) & M
        return [x + y & M for x, y in zip(H, (a, b, c, d))]
def md5(data=b"", *, usedforsecurity=True): return MD5Type(data)
