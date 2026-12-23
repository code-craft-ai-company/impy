from _hashes import Hash
class SHA1Type(Hash):
    __slots__ = (); name = "sha1"; digest_size = 20; block_size = 64
    def _start(self): return [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476, 0xc3d2e1f0]
    def _step(self, H, b):
        M = 0xffffffff; w = [int.from_bytes(b[i:i + 4]) for i in range(0, 64, 4)]
        for i in range(16, 80): x = w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16]; w.append((x << 1 | x >> 31) & M)
        a, b, c, d, e = H
        for i, v in enumerate(w):
            if i < 20: f = (b & c | ~b & d) + 0x5a827999
            elif i < 40: f = (b ^ c ^ d) + 0x6ed9eba1
            elif i < 60: f = (b & c | b & d | c & d) + 0x8f1bbcdc
            else: f = (b ^ c ^ d) + 0xca62c1d6
            a, b, c, d, e = ((a << 5 | a >> 27) & M) + f + e + v & M, a, (b << 30 | b >> 2) & M, c, d
        return [x + y & M for x, y in zip(H, (a, b, c, d, e))]
def sha1(data=b"", *, usedforsecurity=True): return SHA1Type(data)
