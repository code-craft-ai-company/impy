"""cmath of CPython (Modules/cmathmodule.c), written over in Python."""
from math import atan2, cos as _cos, cosh as _cosh, e, exp as _rexp, hypot, inf, isfinite as _fin, isinf as _isinf, isnan as _isnan, ldexp, log as _log, log1p, nan, pi, sin as _sin, sinh as _sinh, sqrt as _sqrt, tan as _tan, tanh as _tanh, tau, asinh as _asinh, copysign as _sign
infj = complex(0.0, inf); nanj = complex(0.0, nan)
__c__ = True
_LARGE = 1.7976931348623157e308 / 4; _SQRT_LARGE = _sqrt(_LARGE); _LOG_LARGE = _log(_LARGE); _MIN = 2.2250738585072014e-308; _SQRT_MIN = _sqrt(_MIN)
_LN2 = 0.6931471805599453; _LN10 = 2.302585092994046
# What the functions give for infinities and NaNs (C99, annex G): rows and columns by the sort of the real and of the imaginary part
# (-inf, negative, -0, 0, positive, inf, nan); I infinity, N nan, P pi, H pi/2, Q pi/4, T 3*pi/4, U not used.
_TABLES = {
    "acos": "T,I P,I P,I P,-I P,-I T,-I N,I  H,I U,U U,U U,U U,U H,-I N,N  H,I U,U H,0 H,-0 U,U H,-I H,N  H,I U,U H,0 H,-0 U,U H,-I H,N  H,I U,U U,U U,U U,U H,-I N,N  Q,I 0,I 0,I 0,-I 0,-I Q,-I N,I  N,I N,N N,N N,N N,N N,-I N,N",
    "acosh": "I,-T I,-P I,-P I,P I,P I,T I,N  I,-H U,U U,U U,U U,U I,H N,N  I,-H U,U 0,-H 0,H U,U I,H N,H  I,-H U,U 0,-H 0,H U,U I,H N,H  I,-H U,U U,U U,U U,U I,H N,N  I,-Q I,-0 I,-0 I,0 I,0 I,Q I,N  I,N N,N N,N N,N N,N I,N N,N",
    "asinh": "-I,-Q -I,-0 -I,-0 -I,0 -I,0 -I,Q -I,N  -I,-H U,U U,U U,U U,U -I,H N,N  -I,-H U,U -0,-0 -0,0 U,U -I,H N,N  I,-H U,U 0,-0 0,0 U,U I,H N,N  I,-H U,U U,U U,U U,U I,H N,N  I,-Q I,-0 I,-0 I,0 I,0 I,Q I,N  I,N N,N N,-0 N,0 N,N I,N N,N",
    "atanh": "-0,-H -0,-H -0,-H -0,H -0,H -0,H -0,N  -0,-H U,U U,U U,U U,U -0,H N,N  -0,-H U,U -0,-0 -0,0 U,U -0,H -0,N  0,-H U,U 0,-0 0,0 U,U 0,H 0,N  0,-H U,U U,U U,U U,U 0,H N,N  0,-H 0,-H 0,-H 0,H 0,H 0,H 0,N  0,-H N,N N,N N,N N,N 0,H N,N",
    "cosh": "I,N U,U I,0 I,-0 U,U I,N I,N  N,N U,U U,U U,U U,U N,N N,N  N,0 U,U 1,0 1,-0 U,U N,0 N,0  N,0 U,U 1,-0 1,0 U,U N,0 N,0  N,N U,U U,U U,U U,U N,N N,N  I,N U,U I,-0 I,0 U,U I,N I,N  N,N N,N N,0 N,0 N,N N,N N,N",
    "exp": "0,0 U,U 0,-0 0,0 U,U 0,0 0,0  N,N U,U U,U U,U U,U N,N N,N  N,N U,U 1,-0 1,0 U,U N,N N,N  N,N U,U 1,-0 1,0 U,U N,N N,N  N,N U,U U,U U,U U,U N,N N,N  I,N U,U I,-0 I,0 U,U I,N I,N  N,N N,N N,-0 N,0 N,N N,N N,N",
    "log": "I,-T I,-P I,-P I,P I,P I,T I,N  I,-H U,U U,U U,U U,U I,H N,N  I,-H U,U -I,-P -I,P U,U I,H N,N  I,-H U,U -I,-0 -I,0 U,U I,H N,N  I,-H U,U U,U U,U U,U I,H N,N  I,-Q I,-0 I,-0 I,0 I,0 I,Q I,N  I,N N,N N,N N,N N,N I,N N,N",
    "sinh": "I,N U,U -I,-0 -I,0 U,U I,N I,N  N,N U,U U,U U,U U,U N,N N,N  0,N U,U -0,-0 -0,0 U,U 0,N 0,N  0,N U,U 0,-0 0,0 U,U 0,N 0,N  N,N U,U U,U U,U U,U N,N N,N  I,N U,U I,-0 I,0 U,U I,N I,N  N,N N,N N,-0 N,0 N,N N,N N,N",
    "sqrt": "I,-I 0,-I 0,-I 0,I 0,I I,I N,I  I,-I U,U U,U U,U U,U I,I N,N  I,-I U,U 0,-0 0,0 U,U I,I N,N  I,-I U,U 0,-0 0,0 U,U I,I N,N  I,-I U,U U,U U,U U,U I,I N,N  I,-I I,-0 I,-0 I,0 I,0 I,I I,N  I,-I N,N N,N N,N N,N I,I N,N",
    "tanh": "-1,0 U,U -1,-0 -1,0 U,U -1,0 -1,0  N,N U,U U,U U,U U,U N,N N,N  -0,N U,U -0,-0 -0,0 U,U -0,N -0,N  0,N U,U 0,-0 0,0 U,U 0,N 0,N  N,N U,U U,U U,U U,U N,N N,N  1,0 U,U 1,-0 1,0 U,U 1,0 1,0  N,N N,N N,-0 N,0 N,N N,N N,N",
    "rect": "I,N U,U -I,0 -I,-0 U,U I,N I,N  N,N U,U U,U U,U U,U N,N N,N  0,0 U,U -0,0 -0,-0 U,U 0,0 0,0  0,0 U,U 0,-0 0,0 U,U 0,0 0,0  N,N U,U U,U U,U U,U N,N N,N  I,N U,U I,-0 I,0 U,U I,N I,N  N,N N,N N,0 N,0 N,N N,N N,N",
}
_VALUES = {"I": inf, "N": nan, "P": pi, "H": 0.5 * pi, "Q": 0.25 * pi, "T": 0.75 * pi, "U": -9.5426319407711027e33, "0": 0.0, "1": 1.0}
def _value(s): return -_VALUES[s[1]] if s[0] == "-" else _VALUES[s]
def _kind(d):
    if d != d: return 6
    if d == 0.0: return 3 if _sign(1.0, d) > 0 else 2
    if d > 0.0: return 5 if d == inf else 4
    return 0 if d == -inf else 1
def _special(name, x, y): r, i = _TABLES[name].split()[_kind(x) * 7 + _kind(y)].split(","); return complex(_value(r), _value(i))
def _odd(z): return not (_fin(z.real) and _fin(z.imag))
def _c(z):
    if type(z) is complex: return z
    t = type(z)
    if isinstance(z, (str, bytes)) or not (hasattr(t, "__complex__") or hasattr(t, "__float__") or hasattr(t, "__index__")): raise TypeError(f"must be real number, not {t.__name__}")
    return complex(z)
def _domain(): raise ValueError("math domain error")
def _ranged(r, i):
    if _isinf(r) or _isinf(i): raise OverflowError("math range error")
    return complex(r, i)
def _exp(x):
    try: return _rexp(x)
    except OverflowError: return inf
def _far(z): return abs(z.real) > _LARGE or abs(z.imag) > _LARGE

def sqrt(z, /):
    """Return the square root of z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z): return _special("sqrt", x, y)
    if x == 0.0 and y == 0.0: return complex(0.0, y)
    ax = abs(x); ay = abs(y)
    if ax < _MIN and ay < _MIN: ax = ldexp(ax, 53); s = ldexp(_sqrt(ax + hypot(ax, ldexp(ay, 53))), -27)
    else: ax /= 8.0; s = 2.0 * _sqrt(ax + hypot(ax, ay / 8.0))
    d = ay / (2.0 * s)
    return complex(s, _sign(d, y)) if x >= 0.0 else complex(d, _sign(s, y))
def acos(z, /):
    """Return the arc cosine of z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z): return _special("acos", x, y)
    if _far(z): return complex(atan2(abs(y), x), -_sign(_log(hypot(x / 2.0, y / 2.0)) + _LN2 * 2.0, y))
    a = sqrt(complex(1.0 - x, -y)); b = sqrt(complex(1.0 + x, y))
    return complex(2.0 * atan2(a.real, b.real), _asinh(b.real * a.imag - b.imag * a.real))
def acosh(z, /):
    """Return the inverse hyperbolic cosine of z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z): return _special("acosh", x, y)
    if _far(z): return complex(_log(hypot(x / 2.0, y / 2.0)) + _LN2 * 2.0, atan2(y, x))
    a = sqrt(complex(x - 1.0, y)); b = sqrt(complex(x + 1.0, y))
    return complex(_asinh(a.real * b.real + a.imag * b.imag), 2.0 * atan2(a.imag, b.real))
def asinh(z, /):
    """Return the inverse hyperbolic sine of z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z): return _special("asinh", x, y)
    if _far(z): return complex(_sign(_log(hypot(x / 2.0, y / 2.0)) + _LN2 * 2.0, x), atan2(y, abs(x)))
    a = sqrt(complex(1.0 + y, -x)); b = sqrt(complex(1.0 - y, x))
    return complex(_asinh(a.real * b.imag - b.real * a.imag), atan2(y, a.real * b.real - a.imag * b.imag))
def atanh(z, /):
    """Return the inverse hyperbolic tangent of z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z): return _special("atanh", x, y)
    if x < 0.0: return -atanh(-z)
    ay = abs(y)
    if x > _SQRT_LARGE or ay > _SQRT_LARGE: h = hypot(x / 2.0, y / 2.0); return complex(x / 4.0 / h / h, _sign(pi / 2.0, y))
    if x == 1.0 and ay < _SQRT_MIN:
        if ay == 0.0: _domain()
        return complex(-_log(_sqrt(ay) / _sqrt(hypot(ay, 2.0))), _sign(atan2(2.0, -ay) / 2, y))
    return complex(log1p(4.0 * x / ((1 - x) * (1 - x) + ay * ay)) / 4.0, -atan2(-2.0 * y, (1 - x) * (1 + x) - ay * ay) / 2.0)
def _turned(f, z): r = f(complex(-z.imag, z.real)); return complex(r.imag, -r.real)  # f(iz) / i
def asin(z, /): """Return the arc sine of z."""; return _turned(asinh, _c(z))
def atan(z, /): """Return the arc tangent of z."""; return _turned(atanh, _c(z))
def sin(z, /): """Return the sine of z."""; return _turned(sinh, _c(z))
def tan(z, /): """Return the tangent of z."""; return _turned(tanh, _c(z))
def cos(z, /): """Return the cosine of z."""; z = _c(z); return cosh(complex(-z.imag, z.real))
def cosh(z, /):
    """Return the hyperbolic cosine of z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z):
        if _isinf(y) and not _isnan(x): _domain()
        if _isinf(x) and _fin(y) and y != 0.0: return complex(_sign(inf, _cos(y)), _sign(inf, _sin(y)) if x > 0 else -_sign(inf, _sin(y)))
        return _special("cosh", x, y)
    if abs(x) > _LOG_LARGE: x -= _sign(1.0, x); return _ranged(_cos(y) * _big(_cosh, x) * e, _sin(y) * _big(_sinh, x) * e)
    return _ranged(_cos(y) * _cosh(x), _sin(y) * _sinh(x))
def sinh(z, /):
    """Return the hyperbolic sine of z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z):
        if _isinf(y) and not _isnan(x): _domain()
        if _isinf(x) and _fin(y) and y != 0.0: return complex(_sign(inf, _cos(y)) if x > 0 else -_sign(inf, _cos(y)), _sign(inf, _sin(y)))
        return _special("sinh", x, y)
    if abs(x) > _LOG_LARGE: x -= _sign(1.0, x); return _ranged(_cos(y) * _big(_sinh, x) * e, _sin(y) * _big(_cosh, x) * e)
    return _ranged(_cos(y) * _sinh(x), _sin(y) * _cosh(x))
def _big(f, x):
    try: return f(x)
    except OverflowError: return inf if x > 0 or f is _cosh else -inf
def tanh(z, /):
    """Return the hyperbolic tangent of z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z):
        if _isinf(y) and _fin(x): _domain()
        if _isinf(x) and _fin(y) and y != 0.0: return complex(1.0 if x > 0 else -1.0, _sign(0.0, 2.0 * _sin(y) * _cos(y)))
        return _special("tanh", x, y)
    if abs(x) > _LOG_LARGE: return complex(_sign(1.0, x), 4.0 * _sin(y) * _cos(y) * _exp(-2.0 * abs(x)))
    tx = _tanh(x); ty = _tan(y); cx = 1.0 / _cosh(x); t = tx * ty; d = 1.0 + t * t
    return complex(tx * (1.0 + ty * ty) / d, ((ty / d) * cx) * cx)
def exp(z, /):
    """Return the exponential value e**z."""
    z = _c(z); x = z.real; y = z.imag
    if _odd(z):
        if _isinf(y) and (_fin(x) or x == inf): _domain()
        if _isinf(x) and _fin(y) and y != 0.0: s = inf if x > 0 else 0.0; return complex(_sign(s, _cos(y)), _sign(s, _sin(y)))
        return _special("exp", x, y)
    if x > _LOG_LARGE: l = _exp(x - 1.0); return _ranged(l * _cos(y) * e, l * _sin(y) * e)
    l = _exp(x); return _ranged(l * _cos(y), l * _sin(y))
def _clog(z):
    x = z.real; y = z.imag
    if _odd(z): return _special("log", x, y)
    ax = abs(x); ay = abs(y)
    if ax > _LARGE or ay > _LARGE: r = _log(hypot(ax / 2.0, ay / 2.0)) + _LN2
    elif ax < _MIN and ay < _MIN:
        if ax == 0.0 == ay: _domain()
        r = _log(hypot(ldexp(ax, 53), ldexp(ay, 53))) - 53 * _LN2
    else:
        h = hypot(ax, ay)
        if 0.71 <= h <= 1.73: am = max(ax, ay); an = min(ax, ay); r = log1p((am - 1) * (am + 1) + an * an) / 2.0
        else: r = _log(h)
    return complex(r, atan2(y, x))
def log(z, base=None, /):
    """log(z[, base]) -> the logarithm of z to the given base."""
    if base is None: return _clog(_c(z))
    a = _clog(_c(z)); b = _clog(_c(base))
    if b == 0: _domain()
    return a / b
def log10(z, /): """Return the base-10 logarithm of z."""; r = _clog(_c(z)); return complex(r.real / _LN10, r.imag / _LN10)
def phase(z, /): """Return argument, also known as the phase angle, of a complex."""; z = _c(z); return atan2(z.imag, z.real)
def polar(z, /):
    """Convert a complex from rectangular coordinates to polar coordinates."""
    z = _c(z); phi = atan2(z.imag, z.real); r = hypot(z.real, z.imag)
    if r == inf and not _odd(z): raise OverflowError("math range error")
    return r, phi
def rect(r, phi, /):
    """Convert from polar coordinates to rectangular coordinates."""
    r = _real(r); phi = _real(phi)
    if not (_fin(r) and _fin(phi)):
        if r != 0.0 and not _isnan(r) and _isinf(phi): _domain()
        if _isinf(r) and _fin(phi) and phi != 0.0: return complex(_sign(inf, _cos(phi)) * _sign(1.0, r), _sign(inf, _sin(phi)) * _sign(1.0, r))
        return _special("rect", r, phi)
    if phi == 0.0: return complex(r, r * phi)
    return complex(r * _cos(phi), r * _sin(phi))
def _real(x):
    if isinstance(x, (str, bytes, complex)): raise TypeError(f"must be real number, not {type(x).__name__}")
    return float(x)
def isfinite(z, /): """Return True if both the real and imaginary parts of z are finite, else False."""; return not _odd(_c(z))
def isnan(z, /): """Checks if the real or imaginary part of z not a number (NaN)."""; z = _c(z); return _isnan(z.real) or _isnan(z.imag)
def isinf(z, /): """Checks if the real or imaginary part of z is infinite."""; z = _c(z); return _isinf(z.real) or _isinf(z.imag)
def isclose(a, b, *, rel_tol=1e-09, abs_tol=0.0):
    """Determine whether two complex numbers are close in value."""
    a = _c(a); b = _c(b)
    if rel_tol < 0.0 or abs_tol < 0.0: raise ValueError("tolerances must be non-negative")
    if a == b: return True
    if isinf(a) or isinf(b): return False
    d = a - b; d = hypot(d.real, d.imag)
    return d <= rel_tol * hypot(b.real, b.imag) or d <= rel_tol * hypot(a.real, a.imag) or d <= abs_tol
