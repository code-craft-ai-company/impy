"""Tracebacks. The runtime writes the usual ones by itself (`_rt.tb_lines`); the classes here are for those who look into them."""
import _rt, sys
from collections.abc import Sequence
lazy import warnings as _warnings
class _Sentinel:
    def __repr__(self): return "<implicit>"
_none = _Sentinel(); _HINTED = (AttributeError, NameError, ImportError)
__all__ = ["extract_stack", "extract_tb", "format_exception", "format_exception_only", "format_list", "format_stack", "format_tb", "print_exc", "format_exc", "print_exception", "print_last", "print_stack", "print_tb", "clear_frames", "FrameSummary", "StackSummary", "TracebackException", "walk_stack", "walk_tb", "print_list"]
class FrameSummary:
    __slots__ = ("filename", "lineno", "end_lineno", "colno", "end_colno", "name", "_lines", "locals", "_code", "_place")
    def __init__(self, filename, lineno, name, *, lookup_line=True, locals=None, line=None, end_lineno=None, colno=None, end_colno=None, **k):
        self.filename = filename; self.lineno = lineno; self.end_lineno = lineno if end_lineno is None else end_lineno; self.colno = colno; self.end_colno = end_colno; self.name = name; self._lines = line; self._code = k.get("_code"); self._place = None
        self.locals = {k: _repr(v) for k, v in locals.items()} if locals else None
        if lookup_line: self.line
    def _text(self):
        if self._lines is None and self.lineno is not None and self.end_lineno is not None:
            self._lines = "".join([_source(self.filename, n).rstrip() + "\n" for n in range(self.lineno, self.end_lineno + 1)])
        return self._lines
    @property
    def line(self):
        s = self._text(); return None if s is None else s.partition("\n")[0].strip()
    def __eq__(self, o):
        if isinstance(o, FrameSummary): return (self.filename, self.lineno, self.name, self.locals) == (o.filename, o.lineno, o.name, o.locals)
        return (self.filename, self.lineno, self.name, self.line) == o if isinstance(o, tuple) else NotImplemented
    def __iter__(self): return iter((self.filename, self.lineno, self.name, self.line))
    def __getitem__(self, i): return (self.filename, self.lineno, self.name, self.line)[i]
    def __len__(self): return 4
    def __repr__(self): return f"<FrameSummary file {self.filename}, line {self.lineno} in {self.name}>"
def _source(file, n):
    c = sys.modules.get("linecache")  # it may have been told of files that do not exist
    if c is not None: return c.getline(file, n)
    try: return "" if file[:1] == "<" else _rt.read_text(file).split("\n")[n - 1]
    except (OSError, IndexError, UnicodeError): return ""
def _repr(v):
    try: return repr(v)
    except Exception: return "<local repr() failed>"
def _str(v, f=str, what="exception"):
    try: return f(v)
    except Exception: return f"<{what} {f.__name__}() failed>"
_WIDE = ((0x1100, 0x115f), (0x2e80, 0x303e), (0x3041, 0x4dbf), (0x4e00, 0xa4cf), (0xac00, 0xd7a3), (0xf900, 0xfaff), (0xfe30, 0xfe6f), (0xff00, 0xff60), (0xffe0, 0xffe6), (0x1f300, 0x1f64f), (0x1f900, 0x1f9ff), (0x20000, 0x3fffd))
def _width(s): return len(s) if s.isascii() else sum([1 + any([a <= ord(c) <= b for a, b in _WIDE]) for c in s])
_RECURSIVE_CUTOFF = 3
def _levenshtein_distance(a, b, max_cost): import _suggest; return _suggest._levenshtein_distance(a, b, max_cost)
class _Place:
    def __init__(self, line, place): self.line = line; self.place = place
def _walk_places(tb):
    while tb is not None: p = _rt.tb_place(tb); yield tb.tb_frame, tb.tb_lineno if p is None else _Place(tb.tb_lineno, p); tb = tb.tb_next
def walk_tb(tb):
    while tb is not None: yield tb.tb_frame, tb.tb_lineno; tb = tb.tb_next
def walk_stack(f):
    def walk(f):
        while f is not None: yield f, f.f_lineno; f = f.f_back
    return walk(sys._getframe().f_back if f is None else f)
class StackSummary(list):
    @classmethod
    def extract(cls, frame_gen, *, limit=None, lookup_lines=True, capture_locals=False):
        r = cls(); l = list(frame_gen)
        if limit is None: limit = getattr(sys, "tracebacklimit", None); limit = 0 if limit is not None and limit < 0 else limit
        if limit is not None: l = l[:limit] if limit >= 0 else l[limit:]
        for f, n in l:
            p = None; a = (None, None, None)
            if isinstance(n, _Place): p = n.place; a = n.line + p[1], p[2], p[3]; n = n.line
            elif isinstance(n, tuple): a = n[1:]; n = n[0]
            c = f.f_code; s = FrameSummary(c.co_filename, n, c.co_name, lookup_line=False, locals=f.f_locals if capture_locals else None, end_lineno=a[0], colno=a[1], end_colno=a[2]); s._place = p; r.append(s)
        if lookup_lines:
            for s in r: s.line
        return r
    @classmethod
    def from_list(cls, a): return cls([f if isinstance(f, FrameSummary) else FrameSummary(f[0], f[1], f[2], line=f[3]) for f in a])
    def format_frame_summary(self, f, **k):
        r = f'  File "{f.filename}", line {f.lineno}, in {f.name}\n'
        s = f._text()
        if s and not s.isspace():
            if f.colno is None or f.end_colno is None: r += f"    {f.line}\n"
            else: r += _rt.mark_place(s, f._place or (1, f.end_lineno - f.lineno, f.colno, f.end_colno, 0, 0))
        if f.locals: r += "".join([f"    {n} = {v}\n" for n, v in sorted(f.locals.items())])
        return r
    def format(self, **k):
        o = []; last = None; count = 0
        def more(): o.append(f"  [Previous line repeated {count - 3} more time{'s' if count > 4 else ''}]\n") if count > 3 else None
        for f in self:
            s = self.format_frame_summary(f)
            if s is None: continue
            key = f.filename, f.lineno, f.name
            if key != last: more(); last = key; count = 0
            count += 1
            if count <= 3: o.append(s)
        more(); return o
def extract_tb(tb, limit=None): return StackSummary.extract(_walk_places(tb), limit=limit)
def extract_stack(f=None, limit=None):
    s = StackSummary.extract(walk_stack(sys._getframe().f_back if f is None else f), limit=limit); s.reverse(); return s
def format_list(l): return StackSummary.from_list(l).format()
def print_list(l, file=None): (file or sys.stderr).write("".join(format_list(l)))
def format_tb(tb, limit=None): return extract_tb(tb, limit).format()
def print_tb(tb, limit=None, file=None): (file or sys.stderr).write("".join(format_tb(tb, limit)))
def format_stack(f=None, limit=None): return format_list(extract_stack(sys._getframe().f_back if f is None else f, limit=limit))
def print_stack(f=None, limit=None, file=None): print_list(extract_stack(sys._getframe().f_back if f is None else f, limit=limit), file=file)
class TracebackException:
    def __init__(self, exc_type, exc_value, exc_traceback, *, limit=None, lookup_lines=True, capture_locals=False, compact=False, max_group_width=15, max_group_depth=10, save_exc_type=True, _seen=None):
        seen = set() if _seen is None else _seen; seen.add(id(exc_value)); self.max_group_width = max_group_width; self.max_group_depth = max_group_depth
        self.stack = StackSummary.extract(_walk_places(exc_traceback), limit=limit, lookup_lines=lookup_lines, capture_locals=capture_locals); self._exc_type = exc_type if save_exc_type else None; self._str = _str(exc_value)
        self.exc_type_qualname = exc_type.__qualname__ if exc_type is not None else None; self.exc_type_module = exc_type.__module__ if exc_type is not None else None; self._is_syntax_error = False; 
        try: n = getattr(exc_value, "__notes__", None)
        except Exception as e: n = [f"Ignored error getting __notes__: {_str(e, repr)}"]
        self.__notes__ = list(n) if isinstance(n, (list, tuple)) else n
        if exc_type is not None and issubclass(exc_type, SyntaxError):
            self._is_syntax_error = True; self.filename = exc_value.filename; self.lineno = None if exc_value.lineno is None else str(exc_value.lineno); self.end_lineno = None if (l := getattr(exc_value, "end_lineno", None)) is None else str(l); self.text = exc_value.text; self.offset = exc_value.offset; self.end_offset = getattr(exc_value, "end_offset", None); self.msg = exc_value.msg
        elif isinstance(exc_value, _HINTED) and (getattr(exc_value, "name_from", None) if isinstance(exc_value, ImportError) else getattr(exc_value, "name", None)) is not None:
            import _suggest
            more = _suggest.added(exc_value, exc_traceback); self._str = more[1:] if more[:1] == "\0" else self._str + more
        self.__suppress_context__ = exc_value.__suppress_context__ if exc_value is not None else False; self.__cause__ = self.__context__ = self.exceptions = None
        if _seen is not None: return  # whoever made this goes on with its causes
        k = dict(limit=limit, lookup_lines=lookup_lines, capture_locals=capture_locals, max_group_width=max_group_width, max_group_depth=max_group_depth, _seen=seen)
        def sub(e):
            if e is None or id(e) in seen: return None
            t = TracebackException(type(e), e, e.__traceback__, **k); todo.append((t, e)); return t
        todo = [(self, exc_value)]
        while todo:
            t, e = todo.pop()
            if e is None: continue
            t.__cause__ = sub(e.__cause__)
            if not (compact and (t.__cause__ is not None or e.__suppress_context__)): t.__context__ = sub(e.__context__)
            if isinstance(e, BaseExceptionGroup): t.exceptions = [TracebackException(type(x), x, x.__traceback__, **k) for x in e.exceptions]; todo.extend(zip(t.exceptions, e.exceptions))
    @classmethod
    def from_exception(cls, exc, *a, **k): return cls(type(exc), exc, exc.__traceback__, *a, **k)
    @property
    def exc_type(self): _warnings.warn("Deprecated in 3.13. Use exc_type_str instead.", DeprecationWarning, stacklevel=2); return self._exc_type
    @property
    def exc_type_str(self):
        if self.exc_type_qualname is None: return None
        m = self.exc_type_module; return self.exc_type_qualname if m in ("__main__", "builtins") else f"{m if isinstance(m, str) else '<unknown>'}.{self.exc_type_qualname}"
    def __eq__(self, o): return self.__dict__ == o.__dict__ if isinstance(o, TracebackException) else NotImplemented
    def __str__(self): return self._str
    def format_exception_only(self, *, show_group=False, _depth=0, **k):
        ind = 3 * _depth * " "
        if self.exc_type_qualname is None: yield f"{ind}NoneType: {self._str}\n"; return
        n = self.exc_type_str
        if self._is_syntax_error: yield from [ind + l for l in self._syntax_error(n)]
        else:
            s = f"{n}: {self._str}" if self._str else n
            if _depth: yield from [ind + l + "\n" for l in s.split("\n")]
            else: yield s + "\n"
        if isinstance(self.__notes__, Sequence) and not isinstance(self.__notes__, (str, bytes)): notes = [_str(x, what="note") for x in self.__notes__]
        else: notes = [] if self.__notes__ is None else [_str(self.__notes__, repr, "__notes__")]
        for x in notes: yield from [ind + l + "\n" for l in x.split("\n")]
        if self.exceptions and show_group:
            for x in self.exceptions: yield from x.format_exception_only(show_group=True, _depth=_depth + 1)
    def _syntax_error(self, n):
        more = ""
        if self.lineno is not None: yield f'  File "{self.filename or "<string>"}", line {self.lineno}\n'
        elif self.filename is not None: more = f" ({self.filename})"
        if isinstance(self.text, str):
            t = self.text.rstrip("\n"); l = t.lstrip(" \n\f"); a = self.offset; cut = 1 + len(t) - len(l)
            if a is None or isinstance(a, int): yield f"    {l}\n"
            if isinstance(a, int):
                if self.lineno != self.end_lineno: b = len(t) + 1
                else: b = self.end_offset if isinstance(self.end_offset, int) and self.end_offset != 0 else a
                if self.text and a > len(self.text): a = len(t) + 1
                if self.text and b > len(self.text): b = len(t) + 1
                if a >= b or b < 0: b = a + 1
                if a >= cut: s = l[a - cut:b - cut]; yield "    " + " " * _width(l[:a - cut]) + "^" * (_width(s) if s else b - a) + "\n"
        try: m = self.msg or "<no detail available>"
        except TypeError: m = self.msg
        yield f"{n}: {m}{more}\n"
    def format(self, *, chain=True, _depth=0, **k):
        parts = []; e = self
        while e is not None:
            nxt = msg = None
            if chain:
                if e.__cause__ is not None: nxt = e.__cause__; msg = "\nThe above exception was the direct cause of the following exception:\n\n"
                elif e.__context__ is not None and not e.__suppress_context__: nxt = e.__context__; msg = "\nDuring handling of the above exception, another exception occurred:\n\n"
            parts.append((msg, e)); e = nxt
        for msg, e in reversed(parts):
            if msg is not None: yield from _bar(msg, _depth)
            if e.exceptions is None:
                if e.stack: yield from _bar("Traceback (most recent call last):\n", _depth); yield from _bar(e.stack.format(), _depth)
                yield from _bar(e.format_exception_only(), _depth)
            elif _depth > self.max_group_depth: yield from _bar(f"... (max_group_depth is {self.max_group_depth})\n", _depth)
            else:
                top = _depth == 0; d = _depth + top
                if e.stack: yield from _bar("Exception Group Traceback (most recent call last):\n", d, "+" if top else None); yield from _bar(e.stack.format(), d)
                yield from _bar(e.format_exception_only(), d); n = len(e.exceptions); m = min(n, self.max_group_width + 1)
                for i in range(m):
                    more = i >= self.max_group_width; yield "  " * d + ("+-" if i == 0 else "  ") + f"+---------------- {'...' if more else i + 1} ----------------\n"
                    if more: x = n - self.max_group_width; yield from _bar(f"and {x} more exception{'s' if x > 1 else ''}\n", d + 1)
                    else: yield from e.exceptions[i].format(chain=chain, _depth=d + 1)
                    if i == m - 1 and not (not more and _ends_group(e.exceptions[i])): yield "  " * (d + 1) + "+------------------------------------\n"
    def print(self, *, file=None, chain=True, **k): (file or sys.stderr).write("".join(self.format(chain=chain)))
def _ends_group(e): return e.exceptions is not None and len(e.exceptions) > 0
def _bar(s, d, first=None):
    if isinstance(s, str): s = s,
    if not d: yield from s; return
    p = "  " * d + (first or "|") + " "
    for x in s: yield "".join([p + l for l in x.splitlines(True)])
def _parse(e, value, tb):
    if value is _none and tb is _none:
        if e is None: return None, None, None
        if not isinstance(e, BaseException): raise TypeError(f"Exception expected for value, {type(e).__name__} found")
        return type(e), e, e.__traceback__
    if value is _none or tb is _none: raise ValueError("Both or neither of value and tb must be given")
    return None if value is None else type(value), value, tb
def _text(exc, value=_none, tb=_none, limit=None, chain=True):
    t, v, tb = _parse(exc, value, tb)
    if limit is None and chain and v is not None and tb is v.__traceback__ and not isinstance(v, (SyntaxError, BaseExceptionGroup) + _HINTED) and "__notes__" not in v.__dict__ and not hasattr(type(v), "__getattr__") and isinstance(type(v).__module__, str) and not hasattr(sys, "tracebacklimit"): return _rt.tb_lines(v)
    return "".join(format_exception(t, v, tb, limit, chain))
def format_exception(exc, /, value=_none, tb=_none, limit=None, chain=True, **kwargs):
    t, v, tb = _parse(exc, value, tb)
    return list(TracebackException(t, v, tb, limit=limit, compact=True).format(chain=chain))
def format_exception_only(exc, /, value=_none, *, show_group=False, **kwargs):
    if value is _none: value = exc
    return list(TracebackException(type(value) if value is not None else None, value, None, compact=True).format_exception_only(show_group=show_group))
def print_exception(exc, /, value=_none, tb=_none, limit=None, file=None, chain=True, **kwargs): (file or sys.stderr).write(_text(exc, value, tb, limit, chain))
def format_exc(limit=None, chain=True): return _text(_rt.exc_info(), limit=limit, chain=chain) if _rt.exc_info() is not None else "NoneType: None\n"
def print_exc(limit=None, file=None, chain=True): (file or sys.stderr).write(format_exc(limit, chain))
def print_last(limit=None, file=None, chain=True):
    if not hasattr(sys, "last_exc"): raise ValueError("no last exception")
    print_exception(sys.last_exc, limit=limit, file=file, chain=chain)
def clear_frames(tb): pass
def _format_final_exc_line(etype, value, **k): s = _str(value) if value is not None else ""; return f"{etype}: {s}\n" if s else f"{etype}\n"
