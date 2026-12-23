import _rt
__version__ = "1.0"; QUOTE_MINIMAL = 0; QUOTE_ALL = 1; QUOTE_NONNUMERIC = 2; QUOTE_NONE = 3; QUOTE_STRINGS = 4; QUOTE_NOTNULL = 5
_dialects = {}; _limit = 131072
class Error(Exception): __module__ = "_csv"
def _char(n, v, d, none):
    if v is None and none: return None
    if not isinstance(v, str): raise TypeError(f'"{n}" must be a unicode character{" or None" if none else ""}, not {type(v).__name__}')
    if len(v) != 1: raise TypeError(f'"{n}" must be a unicode character{" or None" if none else ""}, not a string of length {len(v)}')
    return v
class Dialect:
    __slots__ = ("delimiter", "doublequote", "escapechar", "lineterminator", "quotechar", "quoting", "skipinitialspace", "strict")
    def __new__(cls, dialect=None, **k):
        if isinstance(dialect, str): dialect = get_dialect(dialect)
        if type(dialect) is Dialect and not k and cls is Dialect: return dialect
        g = lambda n, d: k.pop(n) if n in k else getattr(dialect, n, d); no = object(); s = object.__new__(cls); put = lambda n, v: object.__setattr__(s, n, v)
        dl = _char("delimiter", g("delimiter", ","), ",", False); dq = bool(g("doublequote", True)); esc = _char("escapechar", g("escapechar", None), None, True)
        lt = g("lineterminator", "\r\n"); qc = g("quotechar", no); q = g("quoting", no); sk = bool(g("skipinitialspace", False)); st = bool(g("strict", False))
        if k: raise TypeError(f"this function got an unexpected keyword argument '{next(iter(k))}'")
        if not isinstance(lt, str): raise TypeError(f'"lineterminator" must be a string, not {type(lt).__name__}')
        if q is no: q = QUOTE_NONE if qc is None else QUOTE_MINIMAL
        if type(q) is not int: raise TypeError(f'"quoting" must be an integer, not {type(q).__name__}')
        if not 0 <= q <= 5: raise TypeError('bad "quoting" value')
        qc = '"' if qc is no else _char("quotechar", qc, '"', True)
        if q != QUOTE_NONE and qc is None: raise TypeError("quotechar must be set if quoting enabled")
        for n, v in (("delimiter", dl), ("escapechar", esc), ("quotechar", qc)):
            if v is not None and (v in "\r\n" or v == " " and n != "delimiter" and sk): raise ValueError(f"bad {n} value")
            if v is not None and v in lt: raise ValueError(f"bad {n} or lineterminator value")
        if dl == " " and sk: raise ValueError("bad delimiter value")
        if dl == esc: raise ValueError("bad delimiter or escapechar value")
        if dl == qc: raise ValueError("bad delimiter or quotechar value")
        if esc is not None and esc == qc: raise ValueError("bad escapechar or quotechar value")
        for n, v in zip(Dialect.__slots__, (dl, dq, esc, lt, qc, q, sk, st)): put(n, v)
        return s
    def __setattr__(self, n, v): raise AttributeError(f"attribute '{n}' of '_csv.Dialect' objects is not writable" if hasattr(self, n) else f"'_csv.Dialect' object has no attribute '{n}'")
    def __delattr__(self, n): raise AttributeError(f"attribute '{n}' of '_csv.Dialect' objects is not writable")
    def __reduce_ex__(self, p): raise TypeError(f"cannot pickle '{type(self).__name__}' instances")
def register_dialect(name, /, dialect=None, **k):
    if not isinstance(name, str): raise TypeError("dialect name must be a string")
    _dialects[name] = Dialect(dialect, **k)
def unregister_dialect(name):
    if name not in _dialects: raise Error("unknown dialect")
    del _dialects[name]
def get_dialect(name):
    try: return _dialects[name]
    except (KeyError, TypeError): raise Error("unknown dialect") from None
def list_dialects(): return list(_dialects)
def field_size_limit(*a):
    global _limit
    old = _limit
    if a:
        if not isinstance(a[0], int): raise TypeError("limit must be an integer")
        _limit = a[0]
    return old
class reader:
    __module__ = "_csv"
    def __init__(self, iterable, /, dialect=None, **k):
        self._it = iter(iterable); self.dialect = Dialect(dialect, **k); self.line_num = 0
    def __iter__(self): return self
    def __next__(self):
        d = self.dialect; dl = d.delimiter; qc = d.quotechar if d.quoting != QUOTE_NONE else None; esc = d.escapechar; q = d.quoting; strict = d.strict; skip = d.skipinitialspace; dq = d.doublequote
        row = []; f = ""; state = 0; quoted = False; plain = True  # 0 start of the line, 1 start of a field, 2 in one, 3 in quotes, 4 after a quote in quotes, 5/6 after an escape, 7 end of the line
        stops = "\r\n" + dl + (esc or ""); qstops = (qc or "") + (esc or "")
        def save(quoted):
            nonlocal f
            if not quoted:
                if q == QUOTE_NONNUMERIC: row.append(float(f) if f else f)
                elif q == QUOTE_STRINGS: row.append(None if f == "" else float(f))
                elif q == QUOTE_NOTNULL: row.append(None if f == "" else f)
                else: row.append(f)
            else: row.append(f)
            f = ""
        while True:
            try: line = next(self._it)
            except StopIteration:
                if (f or state == 1 or quoted) and state not in (0, 7):
                    if strict and state in (3, 5, 6): raise Error("unexpected end of data") from None
                    if state in (5, 6): f += "\n"
                    save(quoted); return row
                if row and state != 0: return row
                raise
            if not isinstance(line, str): raise Error(f"iterator should return strings, not {type(line).__name__} (the file should be opened in text mode)")
            self.line_num += 1; i = 0; n = len(line)
            while i < n:
                c = line[i]; i += 1
                if state == 7:
                    if c in "\r\n": continue
                    raise Error("new-line character seen in unquoted field - do you need to open the file with newline=''?")
                if state == 0:
                    if c in "\r\n": state = 7; continue
                    state = 1
                if state == 1:
                    quoted = False
                    if c in "\r\n": save(False); state = 7
                    elif c == qc: state = 3; quoted = True
                    elif c == esc: state = 5
                    elif c == " " and skip: pass
                    elif c == dl: save(False)
                    else: f = c; state = 2
                elif state == 2:
                    if c in "\r\n": save(quoted); state = 7
                    elif c == esc: state = 5
                    elif c == dl: save(quoted); state = 1
                    else:
                        j = i
                        while j < n and line[j] not in stops: j += 1
                        f += c + line[i:j]; i = j
                elif state == 3:
                    if c == esc: state = 6
                    elif c == qc: state = 4 if dq else 2
                    else:
                        j = i
                        while j < n and line[j] not in qstops: j += 1
                        f += c + line[i:j]; i = j
                elif state == 4:
                    if q != QUOTE_NONE and c == qc: f += c; state = 3
                    elif c == dl: save(True); state = 1
                    elif c in "\r\n": save(True); state = 7
                    elif not strict: f += c; state = 2
                    else: raise Error(f"'{dl}' expected after '{qc}'")
                elif state == 5: f += c; state = 2
                elif state == 6: f += c; state = 3
                if len(f) > _limit: raise Error(f"field larger than field limit ({_limit})")
            if state in (2, 4): save(quoted); return row
            if state == 1: save(False); return row
            if state in (0, 7): return row
            if state == 5: f += "\n"; state = 2; continue
            if state == 6: f += "\n"; state = 3
class writer:
    __module__ = "_csv"
    def __init__(self, fileobj, /, dialect=None, **k):
        self.dialect = Dialect(dialect, **k)
        if not callable(getattr(fileobj, "write", None)): raise TypeError('argument 1 must have a "write" method')
        self._w = fileobj.write
    def writerow(self, row, /):
        try: row = iter(row)
        except TypeError: raise Error(f"iterable expected, not {type(row).__name__}") from None
        d = self.dialect; dl = d.delimiter; qc = d.quotechar; esc = d.escapechar; q = d.quoting; lt = d.lineterminator; out = []
        special = dl + (qc or "") + (esc or "") + lt + "\r\n"
        for x in row:
            num = isinstance(x, (int, float)); s = x if isinstance(x, str) else "" if x is None else str(x)
            want = q == QUOTE_ALL or q == QUOTE_NONNUMERIC and not num or q == QUOTE_STRINGS and isinstance(x, str) or q == QUOTE_NOTNULL and x is not None
            o = ""; bad = False
            for c in s:
                if c in special:
                    if q == QUOTE_NONE: e = True
                    elif c == qc:
                        bad = True
                        if d.doublequote: o += qc; e = False
                        else: e = True; bad = want
                    elif c == esc: e = True
                    else: e = False; bad = True
                    if e:
                        if esc is None: raise Error("need to escape, but no escapechar set")
                        o += esc
                o += c
            if not want and (bad or s.startswith(" ") and dl == " " and False): want = True
            if not want and dl == " " and d.skipinitialspace: want = True
            out.append((qc + o + qc if want and q != QUOTE_NONE else o, want))
        if len(out) == 1 and out[0][0] == "":
            if q == QUOTE_NONE or q in (QUOTE_STRINGS, QUOTE_NOTNULL): raise Error("single empty field record must be quoted")
            out[0] = (qc + qc, True)
        return self._w(dl.join([o for o, _ in out]) + lt)
    def writerows(self, rows, /):
        for r in rows: self.writerow(r)
