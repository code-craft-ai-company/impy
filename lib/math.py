"""math, on the runtime's libm."""
import _rt
from _rt import sin, cos, tan, asin, acos, atan, sinh, cosh, tanh, asinh, acosh, atanh, exp, expm1, log1p, sqrt, cbrt, fabs, atan2, copysign, fmod, log, log2, log10, floor, ceil, trunc, isnan, isinf, isfinite, isqrt, frexp
pi = 3.141592653589793; e = 2.718281828459045; tau = 2 * pi; inf = float("inf"); nan = float("nan")
def pow(x, y):
    x = float(x); y = float(y); r = _rt.mpow(x, y)
    if r != r and x == x and y == y or x == 0 and y < 0: raise ValueError("math domain error")
    if r in (inf, -inf) and isfinite(x) and isfinite(y): raise OverflowError("math range error")
    return r
def degrees(x): return x * (180.0 / pi)
def radians(x): return x * (pi / 180.0)
def hypot(*a):
    if len(a) == 2: return _rt.hypot2(*a)
    m = max((abs(x) for x in a), default=0.0)
    if m == 0 or m == inf: return float(m)
    return m * sqrt(fsum((x / m) ** 2 for x in a))
def dist(p, q):
    if len(p) != len(q): raise ValueError("both points must have the same number of dimensions")
    return hypot(*(a - b for a, b in zip(p, q)))
def fsum(it):
    ps = []
    for x in it:
        x = float(x); i = 0
        for y in ps:
            if abs(x) < abs(y): x, y = y, x
            hi = x + y; lo = y - (hi - x)
            if lo: ps[i] = lo; i += 1
            x = hi
        ps[i:] = [x]
    if not ps: return 0.0
    hi = ps.pop(); lo = 0.0
    while ps:
        x = hi; y = ps.pop(); hi = x + y; lo = y - (hi - x)
        if lo: break
    if ps and (lo < 0 and ps[-1] < 0 or lo > 0 and ps[-1] > 0):
        y = lo * 2; x = hi + y
        if y == x - hi: hi = x
    return hi
def sumprod(p, q): return sum(a * b for a, b in zip(p, q, strict=True))
def prod(it, *, start=1):
    for x in it: start *= x
    return start
def factorial(n):
    if n < 0: raise ValueError("factorial() not defined for negative values")
    r = 1
    for i in range(2, n + 1): r *= i
    return r
def gcd(*a):
    r = 0
    for x in a: r = _rt.gcd2(r, x)
    return r
def lcm(*a):
    r = 1
    for x in a:
        if x == 0: return 0
        r = abs(r * x) // _rt.gcd2(r, x)
    return r
def comb(n, k):
    if n < 0 or k < 0: raise ValueError("n must be a non-negative integer" if n < 0 else "k must be a non-negative integer")
    if k > n: return 0
    k = min(k, n - k); r = 1
    for i in range(k): r = r * (n - i) // (i + 1)
    return r
def perm(n, k=None):
    if k is None: return factorial(n)
    if n < 0 or k < 0: raise ValueError("n must be a non-negative integer" if n < 0 else "k must be a non-negative integer")
    r = 1
    for i in range(k): r *= n - i
    return r
def modf(x): return (copysign(0.0, x), x) if isinf(x) else (copysign(fmod(x, 1.0), x), float(x) - fmod(x, 1.0))
def ldexp(x, n):
    if x == 0 or not isfinite(x): return float(x)
    while n > 1000: x *= 2.0 ** 1000; n -= 1000
    while n < -1000: x *= 2.0 ** -1000; n += 1000
    r = x * 2.0 ** n
    if isinf(r): raise OverflowError("math range error")
    return r
def isclose(a, b, *, rel_tol=1e-09, abs_tol=0.0):
    if a == b: return True
    if isinf(a) or isinf(b): return False
    return abs(a - b) <= max(rel_tol * max(abs(a), abs(b)), abs_tol)
def nextafter(x, y, *, steps=1):
    for _ in range(steps):
        if x != x or y != y: return nan
        if x == y: return float(y)
        if x == 0: x = copysign(5e-324, y); continue
        b = _rt.float_bits(x); x = _rt.bits_float(b + 1 if (y > x) == (x > 0) else b - 1)
    return x
def ulp(x): x = abs(x); return x if not isfinite(x) else nextafter(x, inf) - x if nextafter(x, inf) != inf else x - nextafter(x, 0)
def remainder(x, y):
    if y == 0 or isinf(x): raise ValueError("math domain error")
    if isinf(y): return float(x)
    y = abs(y); r = fmod(x, y); c = abs(r)
    if c > y - c or c == y - c and fmod(fmod(abs(x), 2 * y), 2 * y) >= y: r -= copysign(y, r)
    return copysign(r, x) if r == 0 else r
def fma(x, y, z): return x * y + z
def gamma(x):
    if x == floor(x):
        if x <= 0: raise ValueError("math domain error")
        if x < 171: return float(factorial(int(x) - 1))
    if x < 0.5: return pi / (sin(pi * x) * gamma(1 - x))
    x -= 1; a = 0.99999999999980993; t = x + 7.5
    for i, c in enumerate((676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7)): a += c / (x + i + 1)
    return sqrt(2 * pi) * t ** (x + 0.5) * exp(-t) * a
def lgamma(x): return log(abs(gamma(x))) if x < 100 else (x - 0.5) * log(x) - x + 0.5 * log(2 * pi) + 1 / (12 * x) - 1 / (360 * x ** 3)
def signbit(x): return copysign(1.0, x) < 0
def fmax(a, b): return float(b) if a != a else float(a) if b != b else float(max(a, b))
def fmin(a, b): return float(b) if a != a else float(a) if b != b else float(min(a, b))
def _erf(x, b):
    """erf(x) times 2**b, by its series in whole numbers."""
    n, d = x.as_integer_ratio(); g = 64 + int(3 * x * x); b += g; X = (n << b) // d; q = X * X >> b; t = s = X; k = 0
    while t: k += 1; t = -(t * q >> b) // k; s += t // (2 * k + 1)
    return (2 * s << b) // isqrt(_pi(b) << b) >> g
def _pi(b):
    b += 16; f = lambda x: _atan_inv(x, b); return 4 * (4 * f(5) - f(239)) >> 16
def _atan_inv(x, b):
    t = s = (1 << b) // x; k = 1; x *= x
    while t: t = -(t // x) if t > 0 else -t // x; k += 2; s += t // k if t > 0 else -(-t // k)
    return s
def erf(x, /):
    x = float(x)
    if x != x: return x
    if abs(x) > 6: return copysign(1.0, x)
    if abs(x) < 1e-8: return x * 1.1283791670955126
    b = 70 if abs(x) > 0.001 else 100; return _erf(x, b) / (1 << b)
def erfc(x, /):
    x = float(x)
    if x != x: return x
    if x > 27.3: return 0.0
    if x < -6: return 2.0
    b = 70 + int(max(x, 0) ** 2 * 1.5); return ((1 << b) - _erf(x, b)) / (1 << b)
def exp2(x, /): return pow(2.0, x)
def isnormal(x, /): x = abs(float(x)); return 2.2250738585072014e-308 <= x < inf
def issubnormal(x, /): return 0 < abs(float(x)) < 2.2250738585072014e-308
