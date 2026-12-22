"""Mersenne Twister, bit-compatible with CPython's `random`."""
import _rt
from math import log, exp, sqrt, pi, cos, sin, floor, ceil
def _sha512(m):
    import math
    M = (1 << 64) - 1; ps = []; n = 2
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
    K = [root(p, 3) for p in ps]; H = [root(p, 2) for p in ps[:8]]
    rr = lambda x, k: (x >> k | x << 64 - k) & M
    m = m + b"\x80" + bytes(-(len(m) + 17) % 128) + (8 * len(m)).to_bytes(16)
    for o in range(0, len(m), 128):
        w = [int.from_bytes(m[o + i:o + i + 8]) for i in range(0, 128, 8)]
        for i in range(16, 80):
            x = w[i - 15]; y = w[i - 2]
            w.append(w[i - 16] + (rr(x, 1) ^ rr(x, 8) ^ x >> 7) + w[i - 7] + (rr(y, 19) ^ rr(y, 61) ^ y >> 6) & M)
        a, b, c, d, e, f, g, h = H
        for i in range(80):
            t1 = h + (rr(e, 14) ^ rr(e, 18) ^ rr(e, 41)) + (e & f ^ ~e & g) + K[i] + w[i]; t2 = (rr(a, 28) ^ rr(a, 34) ^ rr(a, 39)) + (a & b ^ a & c ^ b & c)
            h = g; g = f; f = e; e = d + t1 & M; d = c; c = b; b = a; a = t1 + t2 & M
        H = [x + y & M for x, y in zip(H, (a, b, c, d, e, f, g, h))]
    return b"".join(x.to_bytes(8) for x in H)
class Random:
    def __init__(self, x=None): self.gauss_next = None; self.seed(x)
    def seed(self, a=None, version=2):
        if a is None: a = _rt.clock(0) ^ _rt.clock(1)
        if isinstance(a, float): a = hash(a)
        if isinstance(a, (str, bytes)):
            b = a.encode() if isinstance(a, str) else bytes(a); a = int.from_bytes(b + _sha512(b))
        a = abs(int(a)); key = []
        while a: key.append(a & 0xffffffff); a >>= 32
        key = key or [0]; mt = [19650218]
        for i in range(1, 624): mt.append((1812433253 * (mt[i-1] ^ mt[i-1] >> 30) + i) & 0xffffffff)
        i = 1; j = 0
        for _ in range(max(624, len(key))):
            mt[i] = ((mt[i] ^ (mt[i-1] ^ mt[i-1] >> 30) * 1664525) + key[j] + j) & 0xffffffff; i += 1; j += 1
            if i >= 624: mt[0] = mt[623]; i = 1
            if j >= len(key): j = 0
        for _ in range(623):
            mt[i] = ((mt[i] ^ (mt[i-1] ^ mt[i-1] >> 30) * 1566083941) - i) & 0xffffffff; i += 1
            if i >= 624: mt[0] = mt[623]; i = 1
        mt[0] = 0x80000000; self._mt = mt; self._i = 624; self.gauss_next = None
    def _u32(self):
        mt = self._mt
        if self._i >= 624:
            for k in range(624):
                y = mt[k] & 0x80000000 | mt[(k + 1) % 624] & 0x7fffffff; mt[k] = mt[(k + 397) % 624] ^ y >> 1 ^ (0x9908b0df if y & 1 else 0)
            self._i = 0
        y = mt[self._i]; self._i += 1
        y ^= y >> 11; y ^= y << 7 & 0x9d2c5680; y ^= y << 15 & 0xefc60000; return y ^ y >> 18
    def random(self): return ((self._u32() >> 5) * 67108864.0 + (self._u32() >> 6)) * (1.0 / 9007199254740992.0)
    def getrandbits(self, k):
        if k < 0: raise ValueError("number of bits must be non-negative")
        r = 0; s = 0
        while k > 0:
            x = self._u32()
            if k < 32: x >>= 32 - k
            r |= x << s; s += 32; k -= 32
        return r
    def randbytes(self, n): return self.getrandbits(n * 8).to_bytes(n, "little")
    def _randbelow(self, n):
        k = n.bit_length(); r = self.getrandbits(k)
        while r >= n: r = self.getrandbits(k)
        return r
    def randrange(self, start, stop=None, step=1):
        from operator import index
        a = index(start)
        if stop is None:
            if step != 1: raise TypeError("Missing a non-None stop argument")
            if a > 0: return self._randbelow(a)
            raise ValueError("empty range for randrange()")
        b = index(stop); s = index(step)
        if s == 0: raise ValueError("zero step for randrange()")
        n = (b - a + s + (-1 if s > 0 else 1)) // s
        if n <= 0: raise ValueError(f"empty range in randrange({start}, {stop})" if s == 1 else f"empty range in randrange({start}, {stop}, {step})")
        return a + s * self._randbelow(n)
    def randint(self, a, b):
        if b < a: raise ValueError(f"empty range in randint({a}, {b})")
        return a + self._randbelow(b - a + 1)
    def choice(self, s):
        if not len(s): raise IndexError("Cannot choose from an empty sequence")
        return s[self._randbelow(len(s))]
    def shuffle(self, x):
        for i in reversed(range(1, len(x))): j = self._randbelow(i + 1); x[i], x[j] = x[j], x[i]
    def sample(self, p, k, *, counts=None):
        if counts is not None: p = [x for x, c in zip(p, counts) for _ in range(c)]
        n = len(p)
        if not 0 <= k <= n: raise ValueError("Sample larger than population or is negative")
        res = [None] * k; setsize = 21
        if k > 5: setsize += 4 ** ceil(log(k * 3, 4))
        if n <= setsize:
            pool = list(p)
            for i in range(k): j = self._randbelow(n - i); res[i] = pool[j]; pool[j] = pool[n - i - 1]
        else:
            sel = set()
            for i in range(k):
                j = self._randbelow(n)
                while j in sel: j = self._randbelow(n)
                sel.add(j); res[i] = p[j]
        return res
    def choices(self, p, weights=None, *, cum_weights=None, k=1):
        n = len(p)
        if weights is None and cum_weights is None: return [p[floor(self.random() * n)] for _ in range(k)]
        if cum_weights is None:
            cum_weights = []; t = 0
            for w in weights: t += w; cum_weights.append(t)
        t = cum_weights[-1] + 0.0
        if t <= 0: raise ValueError("Total of weights must be greater than zero")
        from bisect import bisect
        return [p[bisect(cum_weights, self.random() * t, 0, n - 1)] for _ in range(k)]
    def uniform(self, a, b): return a + (b - a) * self.random()
    def triangular(self, low=0.0, high=1.0, mode=None):
        u = self.random(); c = 0.5 if mode is None else (mode - low) / (high - low)
        if u > c: u = 1.0 - u; c = 1.0 - c; low, high = high, low
        return low + (high - low) * sqrt(u * c)
    def gauss(self, mu=0.0, sigma=1.0):
        z = self.gauss_next; self.gauss_next = None
        if z is None: x = self.random() * 2 * pi; g = sqrt(-2.0 * log(1.0 - self.random())); z = cos(x) * g; self.gauss_next = sin(x) * g
        return mu + z * sigma
    def normalvariate(self, mu=0.0, sigma=1.0):
        while True:
            u1 = self.random(); u2 = 1.0 - self.random(); z = 1.7155277699214135 * (u1 - 0.5) / u2
            if z * z / 4.0 <= -log(u2): return mu + z * sigma
    def expovariate(self, lambd=1.0): return -log(1.0 - self.random()) / lambd
    def getstate(self): return (3, (*self._mt, self._i), self.gauss_next)
    def setstate(self, s): self._mt = list(s[1][:-1]); self._i = s[1][-1]; self.gauss_next = s[2]
_inst = Random()
seed = _inst.seed; random = _inst.random; getrandbits = _inst.getrandbits; randbytes = _inst.randbytes; randrange = _inst.randrange; randint = _inst.randint; choice = _inst.choice; shuffle = _inst.shuffle; sample = _inst.sample; choices = _inst.choices; uniform = _inst.uniform; triangular = _inst.triangular; gauss = _inst.gauss; normalvariate = _inst.normalvariate; expovariate = _inst.expovariate; getstate = _inst.getstate; setstate = _inst.setstate
