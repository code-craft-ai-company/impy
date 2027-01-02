"""math, on the runtime's libm."""
import _rt
__c__ = True  # its functions do not become methods
from _rt import sin, cos, tan, asin, acos, atan, sinh, cosh, tanh, asinh, acosh, atanh, exp, expm1, log1p, sqrt, cbrt, fabs, atan2, copysign, fmod, log, log2, log10, floor, ceil, trunc, isnan, isinf, isfinite, isqrt, frexp
pi = 3.141592653589793; e = 2.718281828459045; tau = 2 * pi; inf = float("inf"); nan = float("nan")
def _f(x):
    """A number as a float."""
    if type(x) is float: return x
    if isinstance(x, (str, bytes, bytearray)) or not (hasattr(x, "__float__") or hasattr(x, "__index__")): raise TypeError(f"must be real number, not {type(x).__name__}")
    return float(x)
def _ints(x):
    if isinstance(x, int): return x
    f = getattr(type(x), "__index__", None)
    if f is None: raise TypeError(f"'{type(x).__name__}' object cannot be interpreted as an integer")
    return f(x)
def pow(x, y, /):
    x = _f(x); y = _f(y)
    if y == 0 or x == 1: return 1.0
    if x != x or y != y: return nan
    if isinf(y):
        a = abs(x); return 1.0 if a == 1 else inf if (a > 1) == (y > 0) else 0.0
    if isinf(x):
        odd = fmod(abs(y), 2.0) == 1.0; return (x if odd else inf) if y > 0 else copysign(0.0, x) if odd else 0.0
    if x == 0 and y < 0 or x < 0 and y != floor(y): raise ValueError("math domain error")
    r = _rt.mpow(x, y)
    if isinf(r): raise OverflowError("math range error")
    return r
def degrees(x, /): return _f(x) * (180.0 / pi)
def radians(x, /): return _f(x) * (pi / 180.0)
def hypot(*coordinates):
    a = [abs(_f(x)) for x in coordinates]
    if len(a) == 2: return _rt.hypot2(*a)
    m = max(a, default=0.0)
    if inf in a: return inf
    if any([x != x for x in a]): return nan
    if m == 0: return 0.0
    if len(a) == 1: return m
    # exactly, then rounded: the sum of the squares as one whole number
    _, e = frexp(m); k = 60 - e; s = 0
    for x in a:
        n, d = x.as_integer_ratio(); n = n << k if k >= 0 else n; d = d if k >= 0 else d << -k; q = n // d if n % d == 0 or n // d == 0 else (n << 64) // d
        s += q * q << 128 if n % d == 0 else q * q
    r = isqrt(s << 64)
    try: return ldexp(r, -96 - k)
    except OverflowError: return inf
def dist(p, q, /):
    p = tuple(p); q = tuple(q)
    if len(p) != len(q): raise ValueError("both points must have the same number of dimensions")
    return hypot(*[_f(a) - _f(b) for a, b in zip(p, q)])
def fsum(seq, /):
    ps = []; special = 0.0; infs = 0.0
    for x in seq:
        x = _f(x); i = 0
        if not isfinite(x):
            if isinf(x): infs += x
            special += x; continue
        for y in ps:
            if abs(x) < abs(y): x, y = y, x
            hi = x + y; lo = y - (hi - x)
            if lo: ps[i] = lo; i += 1
            x = hi
        if isinf(x) or x != x: raise OverflowError("intermediate overflow in fsum")
        ps[i:] = [x] if x else []
    if special != 0.0 or special != special:
        if infs != infs: raise ValueError("-inf + inf in fsum")
        return special
    if not ps: return 0.0
    hi = ps.pop(); lo = 0.0
    while ps:
        x = hi; y = ps.pop(); hi = x + y; lo = y - (hi - x)
        if lo: break
    if ps and (lo < 0 and ps[-1] < 0 or lo > 0 and ps[-1] > 0):
        y = lo * 2; x = hi + y
        if y == x - hi: hi = x
    return hi
def sumprod(p, q, /):
    a = []; b = []; fl = False; plain = True; r = 0; p = iter(p); q = iter(q); no = object()
    while True:
        x = next(p, no); y = next(q, no)
        if (x is no) != (y is no): raise ValueError("Inputs are not the same length")
        if x is no: break
        s = type(x) is float; v = type(y) is float
        if plain and (s or v) and (s or type(x) in (int, bool)) and (v or type(y) in (int, bool)): a.append(float(x)); b.append(float(y)); fl = True
        elif plain and not fl and type(x) in (int, bool) and type(y) in (int, bool): r += x * y
        elif plain and fl and type(x) in (int, bool) and type(y) in (int, bool): a.append(float(x)); b.append(float(y))
        else:
            if fl and plain: r += _dots(a, b); a = []; b = []
            plain = False; r += x * y
    return r + _dots(a, b) if a else r
def _dots(a, b):
    """The sum of products, rounded once."""
    n = 0; e = 0
    for x, y in zip(a, b):
        if not isfinite(x) or not isfinite(y): return float(sum([u * v for u, v in zip(a, b)]))
        i, c = x.as_integer_ratio(); j, d = y.as_integer_ratio(); k = c.bit_length() + d.bit_length() - 2; m = i * j
        if k > e: n <<= k - e; e = k
        n += m << e - k
    try: return n / (1 << e)
    except OverflowError: return inf if n > 0 else -inf
def prod(iterable, /, *, start=1):
    for x in iterable: start = start * x
    return start
def factorial(n, /):
    n = _ints(n)
    if n < 0: raise ValueError("factorial() not defined for negative values")
    if n > 9223372036854775807: raise OverflowError("factorial() argument should not exceed 9223372036854775807")
    return _range_product(2, n + 1)
def _range_product(a, b):
    if b - a < 24:
        r = 1
        for i in range(a, b): r *= i
        return r
    m = (a + b) // 2; return _range_product(a, m) * _range_product(m, b)
def gcd(*integers):
    r = 0
    for x in integers: r = _rt.gcd2(r, _ints(x))
    return r
def lcm(*integers):
    r = 1
    for x in integers: x = _ints(x); r = abs(r * x) // _rt.gcd2(r, x) if x and r else 0
    return r
def comb(n, k, /):
    n = _ints(n); k = _ints(k)
    if n < 0 or k < 0: raise ValueError("n must be a non-negative integer" if n < 0 else "k must be a non-negative integer")
    if k > n: return 0
    k = min(k, n - k); r = 1
    if k > 9223372036854775807: raise OverflowError("min(n - k, k) must not exceed 9223372036854775807")
    for i in range(k): r = r * (n - i) // (i + 1)
    return r
def perm(n, k=None, /):
    if k is None: return factorial(n)
    n = _ints(n); k = _ints(k)
    if n < 0 or k < 0: raise ValueError("n must be a non-negative integer" if n < 0 else "k must be a non-negative integer")
    if k > n: return 0
    if k > 9223372036854775807: raise OverflowError("k must not exceed 9223372036854775807")
    return _range_product(n - k + 1, n + 1)
def modf(x, /): x = _f(x); return (copysign(0.0, x), x) if isinf(x) else (copysign(fmod(x, 1.0), x), copysign(x - fmod(x, 1.0), x))
def ldexp(x, i, /):
    x = _f(x); n = i
    if not isinstance(n, int): raise TypeError("Expected an int as second argument to ldexp.")
    if x == 0 or not isfinite(x): return x
    if n > 5000: raise OverflowError("math range error")
    if n < -5000: return copysign(0.0, x)
    m, e = frexp(x); n += e
    if n > 1024: raise OverflowError("math range error")
    if n < -1021:
        # a subnormal: round once, half to even
        k = int(m * 9007199254740992.0); s = -1021 - n; a = abs(k); r = a >> s if s < 60 else 0; rest = a - (r << s) if s < 60 else a; half = 1 << s - 1
        if s < 60 and (rest > half or rest == half and r & 1): r += 1
        return copysign(r * 5e-324, x)
    return m * 2.0 * 2.0 ** (n - 1)
def isclose(a, b, *, rel_tol=1e-09, abs_tol=0.0):
    a = _f(a); b = _f(b)
    if rel_tol < 0 or abs_tol < 0: raise ValueError("tolerances must be non-negative")
    if a == b: return True
    if isinf(a) or isinf(b): return False
    return abs(a - b) <= max(rel_tol * max(abs(a), abs(b)), abs_tol)
def nextafter(x, y, /, *, steps=None):
    x = _f(x); y = _f(y)
    if steps is not None:
        steps = _ints(steps)
        if steps < 0: raise ValueError("steps must be a non-negative integer")
        if steps == 0: return x
    else: steps = 1
    if x != x or y != y: return nan
    if x == y: return y
    a = _rank(x); b = _rank(y); r = min(a + steps, b) if b > a else max(a - steps, b)
    return y if r == b else _rt.bits_float(r) if r > 0 else copysign(0.0, x) if r == 0 else -_rt.bits_float(-r)
def _rank(x): b = _rt.float_bits(abs(x)); return -b if x < 0 else b
def ulp(x, /): x = abs(_f(x)); return x if not isfinite(x) else nextafter(x, inf) - x if nextafter(x, inf) != inf else x - nextafter(x, 0)
def remainder(x, y, /):
    x = _f(x); y = _f(y)
    if x != x or y != y: return nan
    if y == 0 or isinf(x): raise ValueError("math domain error")
    if isinf(y): return x
    y = abs(y); a = abs(x); m = fmod(a, y); c = y - m
    r = m if m < c else -c if m > c else m - 2.0 * fmod(0.5 * (a - m), y)
    return copysign(1.0, x) * r
def fma(x, y, z, /):
    x = _f(x); y = _f(y); z = _f(z)
    if not isfinite(x) or not isfinite(y) or not isfinite(z):
        if isfinite(x) and isfinite(y): return z
        r = x * y + z
        if r != r and x == x and y == y and z == z: raise ValueError("invalid operation in fma")
        return r
    if x == 0 or y == 0: return x * y + z
    a, b = x.as_integer_ratio(); c, d = y.as_integer_ratio(); e, f = z.as_integer_ratio(); b *= d; n = a * c * f + e * b
    if n == 0: return 0.0 if z != 0 else x * y
    try: r = n / (b * f)
    except OverflowError: raise OverflowError("overflow in fma") from None
    return r if r else copysign(0.0, n)
def gamma(x, /):
    x = _f(x)
    if x == inf or x != x: return x
    if x == -inf: raise ValueError("expected a noninteger or positive integer, got -inf")
    if x == floor(x):
        if x <= 0: raise ValueError(f"expected a noninteger or positive integer, got {x}")
        if x < 171: return float(factorial(int(x) - 1))
    a = abs(x)
    if a < 1e-20:
        r = 1.0 / x
        if isinf(r): raise OverflowError("math range error")
        return r
    if a > 200:
        if x < 0: return 0.0 / _sinpi(x)
        raise OverflowError("math range error")
    y = a + 5.524680040776729583740234375
    z = (y - a) - 5.524680040776729583740234375 if a > 5.524680040776729583740234375 else (y - 5.524680040776729583740234375) - a
    z = z * 6.024680040776729583740234375 / y
    if x < 0:
        r = -pi / _sinpi(a) / a * exp(y) / _lanczos(a); r -= z * r
        r = r / _rt.mpow(y, a - 0.5) if a < 140 else r / _rt.mpow(y, a / 2 - 0.25) / _rt.mpow(y, a / 2 - 0.25)
    else:
        r = _lanczos(a) / exp(y); r += z * r
        r = r * _rt.mpow(y, a - 0.5) if a < 140 else r * _rt.mpow(y, a / 2 - 0.25) * _rt.mpow(y, a / 2 - 0.25)
    if isinf(r): raise OverflowError("math range error")
    return r
# the coefficients that CPython uses, for g = 6.024680040776729583740234375
_NUM = (23531376880.410759688572007674451636754734846804940, 42919803642.649098768957899047001988850926355848959, 35711959237.355668049440185451547166705960488635843, 17921034426.037209699919755754458931112671403265390,
        6039542586.3520280050642916443072979210699388420708, 1439720407.3117216736632230727949123939715485786372, 248874557.86205415651146038641322942321632125127801, 31426415.585400194380614231628318205362874684987640,
        2876370.6289353724412254090516208496135991145378768, 186056.26539522349504029498971604569928220784236328, 8071.6720023658162106380029022722506138218516325024, 210.82427775157934587250973392071336271166969580291, 2.5066282746310002701649081771338373386264310793408)
_DEN = (0.0, 39916800.0, 120543840.0, 150917976.0, 105258076.0, 45995730.0, 13339535.0, 2637558.0, 357423.0, 32670.0, 1925.0, 66.0, 1.0)
def _lanczos(x):
    n = d = 0.0
    if x < 5.0:
        for i in range(12, -1, -1): n = n * x + _NUM[i]; d = d * x + _DEN[i]
    else:
        for i in range(13): n = n / x + _NUM[i]; d = d / x + _DEN[i]
    return n / d
def _sinpi(x):
    y = fmod(abs(x), 2.0); n = int(2.0 * y + 0.5) if 2.0 * y % 1 != 0.5 else round(2.0 * y)
    r = sin(pi * y) if n == 0 else cos(pi * (y - 0.5)) if n == 1 else sin(pi * (1.0 - y)) if n == 2 else -cos(pi * (y - 1.5)) if n == 3 else sin(pi * (y - 2.0))
    return copysign(1.0, x) * r
def lgamma(x, /):
    x = _f(x)
    if x != x: return x
    if isinf(x): return inf
    if x == floor(x) and x <= 2:
        if x <= 0: raise ValueError(f"expected a noninteger or positive integer, got {x}")
        return 0.0
    a = abs(x)
    if a < 1e-20: return -log(a)
    r = log(_lanczos(a)) - 6.024680040776729583740234375 + (a - 0.5) * (log(a + 6.024680040776729583740234375 - 0.5) - 1)
    if x < 0: r = 1.144729885849400174143427351353058711647 - log(abs(_sinpi(a))) - log(a) - r
    if isinf(r): raise OverflowError("math range error")
    return r
def signbit(x, /): return copysign(1.0, _f(x)) < 0
def fmax(x, y, /): a = _f(x); b = _f(y); return b if a != a else a if b != b else a if a > b or a == b and not signbit(a) else b
def fmin(x, y, /): a = _f(x); b = _f(y); return b if a != a else a if b != b else a if a < b or a == b and signbit(a) else b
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
    x = _f(x)
    if x != x: return x
    if abs(x) > 6: return copysign(1.0, x)
    if abs(x) < 1e-8: return x * 1.1283791670955126
    b = 70 if abs(x) > 0.001 else 100; return _erf(x, b) / (1 << b)
def erfc(x, /):
    x = _f(x)
    if x != x: return x
    if x > 27.3: return 0.0
    if x < -6: return 2.0
    b = 70 + int(max(x, 0) ** 2 * 1.5); return ((1 << b) - _erf(x, b)) / (1 << b)
def exp2(x, /): return pow(2.0, x)
def isnormal(x, /): x = abs(float(x)); return 2.2250738585072014e-308 <= x < inf
def issubnormal(x, /): return 0 < abs(float(x)) < 2.2250738585072014e-308
