import _rt, sys
class FrameSummary:
    def __init__(self, filename, lineno, name, line=None): self.filename = filename; self.lineno = lineno; self.name = name; self._line = line
    @property
    def line(self):
        if self._line is None:
            try: self._line = _rt.read_text(self.filename).split("\n")[self.lineno - 1].strip()
            except (OSError, IndexError): self._line = ""
        return self._line
    def __iter__(self): return iter((self.filename, self.lineno, self.name, self.line))
    def __getitem__(self, i): return (self.filename, self.lineno, self.name, self.line)[i]
    def __len__(self): return 4
    def __repr__(self): return f"<FrameSummary file {self.filename}, line {self.lineno} in {self.name}>"
def extract_tb(tb, limit=None):
    l = []
    while tb is not None: c = tb.tb_frame.f_code; l.append(FrameSummary(c.co_filename, tb.tb_lineno, c.co_name)); tb = tb.tb_next
    return l if limit is None else l[:limit] if limit >= 0 else l[limit:]
def format_list(l): return [f'  File "{f.filename}", line {f.lineno}, in {f.name}\n' + (f"    {f.line}\n" if f.line else "") for f in l]
def format_tb(tb, limit=None): return format_list(extract_tb(tb, limit))
def print_tb(tb, limit=None, file=None): (file or sys.stderr).write("".join(format_tb(tb, limit)))
def format_exception(e, value=None, tb=None, **k): return [l + "\n" for l in _rt.tb_lines(value if value is not None else e).splitlines()]
def format_exc(limit=None): e = _rt.exc_info(); return _rt.tb_lines(e) if e is not None else "NoneType: None\n"
def format_exception_only(e, value=None):
    e = value if value is not None else e; m = type(e).__module__; n = type(e).__qualname__
    if m not in ("builtins", "__main__"): n = f"{m}.{n}"
    s = str(e); return [f"{n}: {s}\n" if s else f"{n}\n"] + [f"{x}\n" for x in getattr(e, "__notes__", ())]
def print_exc(limit=None, file=None, chain=True): (file or sys.stderr).write(format_exc())
def print_exception(e, value=None, tb=None, limit=None, file=None, chain=True): (file or sys.stderr).write("".join(format_exception(e, value)))
def print_stack(*a, **k): pass
