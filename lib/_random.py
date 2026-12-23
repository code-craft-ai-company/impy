"""Mersenne Twister, bit-compatible with CPython."""
import _rt
class Random:
    def __new__(cls, *a, **k): s = object.__new__(cls); Random.seed(s, *a[:1]); return s
    def __init__(self, x=None, /): pass
    def seed(self, a=None, /):
        if a is None: a = _rt.clock(0) ^ _rt.clock(1)
        a = abs(a) if isinstance(a, int) else hash(a) & 0xffffffffffffffff; key = []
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
        mt[0] = 0x80000000; self._mt = mt; self._i = 624
    def _u32(self):
        mt = self._mt
        if self._i >= 624:
            for k in range(624):
                y = mt[k] & 0x80000000 | mt[(k + 1) % 624] & 0x7fffffff; mt[k] = mt[(k + 397) % 624] ^ y >> 1 ^ (0x9908b0df if y & 1 else 0)
            self._i = 0
        y = mt[self._i]; self._i += 1
        y ^= y >> 11; y ^= y << 7 & 0x9d2c5680; y ^= y << 15 & 0xefc60000; return y ^ y >> 18
    def random(self, /): return ((self._u32() >> 5) * 67108864.0 + (self._u32() >> 6)) * (1.0 / 9007199254740992.0)
    def getrandbits(self, k, /):
        k = range(k).stop
        if k < 0: raise ValueError("number of bits must be non-negative")
        if k > 9223372036854775807: raise OverflowError("Python int too large to convert to C int")
        r = 0; s = 0
        while k > 0:
            x = self._u32()
            if k < 32: x >>= 32 - k
            r |= x << s; s += 32; k -= 32
        return r
    def getstate(self, /): return (*self._mt, self._i)
    def setstate(self, s, /):
        if not isinstance(s, tuple): raise TypeError("state vector must be a tuple")
        if len(s) != 625: raise ValueError("state vector is the wrong size")
        l = [x.__index__() for x in s]
        for x in l:
            if not isinstance(x, int): raise TypeError("an integer is required")
        if not 0 <= l[-1] <= 624: raise ValueError("invalid state")
        self._mt = [x & 0xffffffff for x in l[:-1]]; self._i = l[-1]
