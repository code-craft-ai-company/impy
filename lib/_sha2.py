"""SHA-2. The constants are the first bits of the roots of primes, so they are worked out rather than listed."""
from _hashes import Hash
_tables = {}
def _table(bits):
    """The constants for each round and the first state (as SHA-512 or SHA-256 have it)."""
    if bits not in _tables:
        import math
        ps = []; n = 2; M = (1 << 64) - 1
        while len(ps) < 80:
            if all(n % p for p in ps): ps.append(n)
            n += 1
        def root(p, k):  # fractional bits of the k-th root of a prime
            if k == 2: return math.isqrt(p << 128) & M
            x = p << 192; r = 1 << 67
            while True:
                s = (2 * r + x // (r * r)) // 3
                if s >= r: return r & M
                r = s
        K = [root(p, 3) for p in ps]; H = [root(p, 2) for p in ps[:16]]
        _tables[512] = K, H[:8], H[8:]; _tables[256] = [k >> 32 for k in K[:64]], [h >> 32 for h in H[:8]], None
    return _tables[bits]
class _Sha2(Hash):
    __slots__ = ()
    def _step(self, H, b):
        if self.block_size == 128:
            M = 0xffffffffffffffff; K = _table(512)[0]; w = [int.from_bytes(b[i:i + 8]) for i in range(0, 128, 8)]
            for i in range(16, 80):
                x = w[i - 15]; y = w[i - 2]; x |= x << 64; y |= y << 64
                w.append(w[i - 16] + ((x >> 1 ^ x >> 8) & M ^ (x & M) >> 7) + w[i - 7] + ((y >> 19 ^ y >> 61) & M ^ (y & M) >> 6) & M)
            a, b, c, d, e, f, g, h = H
            for k, v in zip(K, w):
                E = e | e << 64; A = a | a << 64
                t = h + ((E >> 14 ^ E >> 18 ^ E >> 41) & M) + (e & f ^ ~e & g) + k + v; h = g; g = f; f = e; e = d + t & M; d = c; c, b, a = b, a, t + ((A >> 28 ^ A >> 34 ^ A >> 39) & M) + (a & b ^ a & c ^ b & c) & M
        else:
            M = 0xffffffff; K = _table(256)[0]; w = [int.from_bytes(b[i:i + 4]) for i in range(0, 64, 4)]
            for i in range(16, 64):
                x = w[i - 15]; y = w[i - 2]; x |= x << 32; y |= y << 32
                w.append(w[i - 16] + ((x >> 7 ^ x >> 18) & M ^ (x & M) >> 3) + w[i - 7] + ((y >> 17 ^ y >> 19) & M ^ (y & M) >> 10) & M)
            a, b, c, d, e, f, g, h = H
            for k, v in zip(K, w):
                E = e | e << 32; A = a | a << 32
                t = h + ((E >> 6 ^ E >> 11 ^ E >> 25) & M) + (e & f ^ ~e & g) + k + v; h = g; g = f; f = e; e = d + t & M; d = c; c, b, a = b, a, t + ((A >> 2 ^ A >> 13 ^ A >> 22) & M) + (a & b ^ a & c ^ b & c) & M
        return [x + y & M for x, y in zip(H, (a, b, c, d, e, f, g, h))]
class SHA224Type(_Sha2):
    name = "sha224"; digest_size = 28; block_size = 64
    def _start(self): return [x & 0xffffffff for x in _table(512)[2]]
class SHA256Type(_Sha2):
    name = "sha256"; digest_size = 32; block_size = 64
    def _start(self): return _table(256)[1]
class SHA384Type(_Sha2):
    name = "sha384"; digest_size = 48; block_size = 128
    def _start(self): return _table(512)[2]
class SHA512Type(_Sha2):
    name = "sha512"; digest_size = 64; block_size = 128
    def _start(self): return _table(512)[1]
def sha224(data=b"", *, usedforsecurity=True): return SHA224Type(data)
def sha256(data=b"", *, usedforsecurity=True): return SHA256Type(data)
def sha384(data=b"", *, usedforsecurity=True): return SHA384Type(data)
def sha512(data=b"", *, usedforsecurity=True): return SHA512Type(data)
