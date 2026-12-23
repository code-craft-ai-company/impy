__c__ = True  # Impy: its functions do not become methods
import _rt
_STRUCT_TM_ITEMS = 11
timezone = altzone = daylight = 0; tzname = ("UTC", "UTC")
def time(): return _rt.clock(0) / 1e9
def time_ns(): return _rt.clock(0)
def monotonic(): return _rt.clock(1) / 1e9
def monotonic_ns(): return _rt.clock(1)
perf_counter = process_time = thread_time = monotonic; perf_counter_ns = process_time_ns = thread_time_ns = monotonic_ns
def sleep(s, /):
    if s < 0: raise ValueError("sleep length must be non-negative")
    _rt.sleep_ns(int(s * 1e9))
def tzset(): pass
def _ro(i): return property(lambda s: s[i] if i < 9 else s._x[i - 9])
class struct_time(tuple):
    n_fields = 11; n_sequence_fields = 9; n_unnamed_fields = 0; __match_args__ = ("tm_year", "tm_mon", "tm_mday", "tm_hour", "tm_min", "tm_sec", "tm_wday", "tm_yday", "tm_isdst")
    tm_year = _ro(0); tm_mon = _ro(1); tm_mday = _ro(2); tm_hour = _ro(3); tm_min = _ro(4); tm_sec = _ro(5); tm_wday = _ro(6); tm_yday = _ro(7); tm_isdst = _ro(8); tm_zone = _ro(9); tm_gmtoff = _ro(10)
    def __new__(cls, t, d={}):
        t = tuple(t)
        if len(t) < 9: raise TypeError(f"time.struct_time() takes an at least 9-sequence ({len(t)}-sequence given)")
        if len(t) > 11: raise TypeError(f"time.struct_time() takes an at most 11-sequence ({len(t)}-sequence given)")
        s = tuple.__new__(cls, t[:9]); s._x = (*t[9:], None, None)[:2]; return s
    def __repr__(self): return "time.struct_time(" + ", ".join([f"{n}={v!r}" for n, v in zip(self.__match_args__, self)]) + ")"
    def __reduce__(self): return struct_time, (tuple(self) + self._x,)
def _days(y, m, d): y -= m < 3; e = y // 400; n = y - e * 400; return e * 146097 + n * 365 + n // 4 - n // 100 + (153 * (m + (9 if m < 3 else -3)) + 2) // 5 + d - 719469
def gmtime(s=None, /):
    s = _rt.clock(0) // 1000000000 if s is None else s
    if s != s: raise ValueError("Invalid value NaN (not a number)")
    s = s.__floor__() if isinstance(s, float) else s.__index__()
    if not -67768040609740800 <= s <= 67767976233532799: raise OverflowError("timestamp out of range for platform time_t")
    n, t = divmod(s, 86400); z = n + 719468; e = z // 146097; o = z - e * 146097; y = (o - o // 1460 + o // 36524 - o // 146096) // 365; k = o - (365 * y + y // 4 - y // 100); m = (5 * k + 2) // 153
    d = k - (153 * m + 2) // 5 + 1; m += 3 if m < 10 else -9; y += e * 400 + (m < 3); return struct_time((y, m, d, t // 3600, t // 60 % 60, t % 60, (n + 3) % 7, n - _days(y, 1, 1) + 1, 0, "UTC", 0))
localtime = gmtime
def _check(t, what="time tuple"):
    if not isinstance(t, tuple): raise TypeError("Tuple or struct_time argument required")
    if len(t) != 9: raise TypeError(f"{what} must have exactly 9 items, not {len(t)}" if False else "function takes exactly 9 arguments (%d given)" % len(t))
    return [x.__index__() for x in t]
def mktime(t, /):
    y, m, d, h, mi, s, *_ = _check(t); m -= 1
    if abs(y) > 1 << 31: raise OverflowError("mktime argument out of range")
    return float((_days(y + m // 12, m % 12 + 1, 1) + d - 1) * 86400 + h * 3600 + mi * 60 + s)
_WD = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(); _MO = "January February March April May June July August September October November December".split()
def asctime(t=None, /):
    y, m, d, h, mi, s, w, *_ = _range(_check(gmtime() if t is None else t)); return f"{_WD[w][:3]} {_MO[m - 1][:3]} {d:2} {h:02}:{mi:02}:{s:02} {y}"
def ctime(s=None, /): return asctime(gmtime(s))
def _range(t):
    y, m, d, h, mi, s, w, j, z = t
    if abs(y) >= 1 << 31: raise OverflowError("year out of range")
    m = m or 1; d = d or 1; j = j or 1; w = (w + 1) % 7 - 1 if w >= -1 else w
    for v, a, b, n in (m, 1, 12, "month"), (d, 1, 31, "day of month"), (h, 0, 23, "hour"), (mi, 0, 59, "minute"), (s, 0, 61, "seconds"), (j, 1, 366, "day of year"):
        if not a <= v <= b: raise ValueError(n + " out of range")
    if w < -1: raise ValueError("day of week out of range")
    return y, m, d, h, mi, s, w % 7, j, z
def _iso(y, w, j):
    """The ISO year and week."""
    n = (j - 1 - w + 10) // 7; leap = lambda y: y % 4 == 0 and (y % 100 != 0 or y % 400 == 0); p = lambda y: (y + y // 4 - y // 100 + y // 400) % 7; weeks = lambda y: 53 if p(y) == 4 or p(y - 1) == 3 else 52
    return (y - 1, weeks(y - 1)) if n < 1 else (y + 1, 1) if n > weeks(y) else (y, n)
def strftime(format, t=None, /):
    if not isinstance(format, str): raise TypeError(f"strftime() argument 1 must be str, not {type(format).__name__}")
    y, m, d, h, mi, s, w, j, z = _range(_check(gmtime() if t is None else t)); o = []; i = 0; n = len(format)
    while i < n:
        c = format[i]; i += 1
        if c != "%" or i >= n: o.append(c); continue
        c = format[i]; i += 1; flag = ""
        if c in "-_0^#" and i < n: flag = c; c = format[i]; i += 1
        while c in "EO" and i < n: c = format[i]; i += 1
        g = lambda v, k, f="0": str(v) if flag == "-" else f"{v:{' ' if flag == '_' else f}{k}}"; h12 = h % 12 or 12
        match c:
            case "Y": r = str(y)
            case "m": r = g(m, 2)
            case "d": r = g(d, 2)
            case "H": r = g(h, 2)
            case "M": r = g(mi, 2)
            case "S": r = g(s, 2)
            case "y": r = g(y % 100, 2)
            case "C": r = g(y // 100, 2)
            case "e": r = g(d, 2, " ")
            case "I": r = g(h12, 2)
            case "k": r = g(h, 2, " ")
            case "l": r = g(h12, 2, " ")
            case "j": r = g(j, 3)
            case "p": r = "AM" if h < 12 else "PM"
            case "P": r = "am" if h < 12 else "pm"
            case "A": r = _WD[w]
            case "a": r = _WD[w][:3]
            case "B": r = _MO[m - 1]
            case "b" | "h": r = _MO[m - 1][:3]
            case "w": r = str((w + 1) % 7)
            case "u": r = str(w + 1)
            case "U": r = g((j + 6 - (w + 1) % 7) // 7, 2)
            case "W": r = g((j + 6 - w) // 7, 2)
            case "V": r = g(_iso(y, w, j)[1], 2)
            case "G": r = str(_iso(y, w, j)[0])
            case "g": r = g(_iso(y, w, j)[0] % 100, 2)
            case "c": r = strftime("%a %b %e %H:%M:%S %Y", (y, m, d, h, mi, s, w, j, z))
            case "D" | "x": r = strftime("%m/%d/%y", (y, m, d, h, mi, s, w, j, z))
            case "F": r = strftime("%Y-%m-%d", (y, m, d, h, mi, s, w, j, z))
            case "T" | "X": r = strftime("%H:%M:%S", (y, m, d, h, mi, s, w, j, z))
            case "R": r = strftime("%H:%M", (y, m, d, h, mi, s, w, j, z))
            case "r": r = strftime("%I:%M:%S %p", (y, m, d, h, mi, s, w, j, z))
            case "s": r = str(int(mktime((y, m, d, h, mi, s, w, j, z))))
            case "Z": r = "UTC"
            case "z": r = "+0000"
            case "n": r = "\n"
            case "t": r = "\t"
            case "%": r = "%"
            case _: r = "%" + flag + c
        o.append(r.upper() if flag == "^" else r)
    return "".join(o)
def strptime(string, format="%a %b %d %H:%M:%S %Y", /): import _strptime; return _strptime._strptime_time(string, format)
class _ClockInfo:
    def __init__(self, i, a, m): self.implementation = i; self.adjustable = a; self.monotonic = m; self.resolution = 1e-9
    def __repr__(self): return f"namespace(implementation={self.implementation!r}, monotonic={self.monotonic}, adjustable={self.adjustable}, resolution={self.resolution})"
def get_clock_info(name, /):
    if name not in ("time", "monotonic", "perf_counter", "process_time", "thread_time"): raise ValueError("unknown clock")
    return _ClockInfo("host clock", name == "time", name != "time")
CLOCK_REALTIME = 0; CLOCK_MONOTONIC = 1
def clock_gettime(c, /): return _rt.clock(c) / 1e9
def clock_gettime_ns(c, /): return _rt.clock(c)
