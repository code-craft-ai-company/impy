"""The time zone of the machine, or that of the environment variable TZ, as the C library has it for `time`."""
import _rt, sys
_MAX = 1 << 62
def _days(y, m, d): y -= m < 3; e = y // 400; n = y - e * 400; return e * 146097 + n * 365 + n // 4 - n // 100 + (153 * (m + (9 if m < 3 else -3)) + 2) // 5 + d - 719469
def _year(s): n = s // 86400 + 719468; e = n // 146097; o = n - e * 146097; y = (o - o // 1460 + o // 36524 - o // 146096) // 365; return y + e * 400 + (o - (365 * y + y // 4 - y // 100) > 305)
class _Bad(Exception): pass
def _name(s, i):
    if s[i:i + 1] == "<":
        j = s.find(">", i)
        if j < 0: raise _Bad
        return s[i + 1:j], j + 1
    j = i
    while s[j:j + 1].isalpha(): j += 1
    if j < i + 3: raise _Bad
    return s[i:j], j
def _clock(s, i):
    """A signed number of hours with minutes and seconds, in seconds."""
    sign = 1
    if s[i:i + 1] in ("+", "-"): sign = -1 if s[i] == "-" else 1; i += 1
    t = 0
    for unit in 3600, 60, 1:
        j = i
        while "0" <= s[j:j + 1] <= "9": j += 1
        if j == i: raise _Bad
        t += int(s[i:j]) * unit; i = j
        if s[i:i + 1] != ":": break
        i += 1
    return sign * t, i
def _rule(r):
    """One end of summer time: a function from a year to seconds since 1970, of local time."""
    day, _, at = r.partition("/"); at = _clock(at, 0)[0] if at else 7200
    try:
        if day[:1] == "M":
            m, w, d = map(int, day[1:].split("."))
            if not (1 <= m <= 12 and 1 <= w <= 5 and 0 <= d <= 6): raise _Bad
            def when(y):
                first = _days(y, m, 1); n = (d - first - 4) % 7 + (w - 1) * 7; size = _days(y + m // 12, m % 12 + 1, 1) - first
                return (first + (n - 7 if n >= size else n)) * 86400 + at
        elif day[:1] == "J": n = int(day[1:]); when = lambda y: (_days(y, 1, 1) + n - 1 + (n > 59 and _days(y, 3, 1) - _days(y, 1, 1) == 60)) * 86400 + at
        else: n = int(day); when = lambda y: (_days(y, 1, 1) + n) * 86400 + at
    except ValueError: raise _Bad
    return when
class Zone:
    """`moves` has the times at which the zone changed, `kinds[i]` what it is from `moves[i]` on, `first` what it was before, and `rule` how it goes on."""
    def __init__(self, text=""):
        self.moves = []; self.kinds = []; self.first = self.std = (0, 0, "UTC"); self.dst = None; self.begin = self.end = None
        if text: self.parse(text)
    def parse(self, s):
        name, i = _name(s, 0); off, i = _clock(s, i); self.std = (-off, 0, name)
        if not self.moves: self.first = self.std
        if i < len(s):
            name, i = _name(s, i); off -= 3600
            if i < len(s) and s[i] != ",": off, i = _clock(s, i)
            rules = s[i:].split(",")
            if len(rules) == 1: rules = ["", "M3.2.0", "M11.1.0"]
            if len(rules) != 3: raise _Bad
            self.begin = _rule(rules[1]); self.end = _rule(rules[2]); self.dst = (-off, 1, name)
    def read(self, b):
        if b[:4] != b"TZif": raise _Bad
        big = lambda i, n: int.from_bytes(b[i:i + n], "big", signed=True)
        p = 0; z = 4
        while True:
            utc, std, leap, moves, kinds, chars = (big(p + 20 + 4 * i, 4) for i in range(6)); t = p + 44; k = t + moves * z; i = k + moves; c = i + kinds * 6; end = c + chars + leap * (z + 4) + std + utc
            if z == 8 or b[4] == 0: break
            p = end; z = 8
        def kind(n): j = i + n * 6; a = c + b[j + 5]; return big(j, 4), b[j + 4], b[a:b.index(0, a)].decode("ascii")
        all = [kind(n) for n in range(kinds)]; self.moves = [big(t + j * z, z) for j in range(moves)]; self.kinds = [all[b[k + j]] for j in range(moves)]
        self.first = next((x for x in all if not x[1]), all[0]); self.std = self.kinds[-1] if moves else self.first
        rule = b[end + 1:b.find(b"\n", end + 1)].decode("ascii") if z == 8 else ""
        if rule: self.parse(rule)
    def at(self, s):
        """The seconds east of Greenwich, whether it is summer time, and the name, at a time."""
        m = self.moves
        if m and s < m[-1]:
            if s < m[0]: return self.first
            lo = 0; hi = len(m)
            while hi - lo > 1:
                i = (lo + hi) // 2
                if s < m[i]: hi = i
                else: lo = i
            return self.kinds[lo]
        if self.dst is None: return self.std
        y = max(1970, _year(s + self.std[0])); # the C library has no rule for before
        a = self.begin(y) - self.std[0]; e = self.end(y) - self.dst[0]
        return self.dst if (a <= s < e if a < e else not e <= s < a) else self.std
    def seconds(self, u, dst):
        """The time at which the clocks show `u`; `dst` says which of two, or is negative."""
        near = (self.at(u - 86400), self.at(u + 86400)); fit = [k for k in near if self.at(u - k[0]) == k]
        if dst >= 0:
            for k in fit:
                if k[1] == (dst > 0): return u - k[0]
            for k in (*near, self.at(u - 15552000), self.at(u + 15552000)):
                if k[1] == (dst > 0): return u - k[0]
        return u - (fit or near)[0][0]
    def names(self, now):
        """What `time` has as `timezone`, `altzone`, `daylight` and `tzname`."""
        half = 15778800; t = now // (2 * half) * 2 * half; a = self.at(t); b = self.at(t + half)
        if a[0] > b[0]: a, b = b, a
        return -a[0], -b[0], int(a[0] != b[0]), (a[2], b[2])
def load():
    o = sys.modules.get("os"); tz = o.environ.get("TZ") if o else _rt.env("TZ"); z = Zone()
    if tz == "": return z
    path = "/etc/localtime" if tz is None else tz[1:] if tz[0] == ":" else tz
    for d in ("",) if path[:1] == "/" else ("/usr/share/zoneinfo/", "/usr/lib/zoneinfo/", "/usr/share/lib/zoneinfo/", "/etc/zoneinfo/"):
        try: z.read(_rt.read_bytes(d + path)); return z
        except (OSError, _Bad, ValueError, IndexError): z = Zone()
    if tz is None: return z
    try: z.parse(path)
    except _Bad:
        z = Zone()
        try: z.first = z.std = (0, 0, _name(path, 0)[0])
        except _Bad: pass
    return z
