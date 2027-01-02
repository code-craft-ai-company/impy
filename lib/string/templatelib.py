"""Template strings: t"..." evaluates to Template."""
class Interpolation:
    __c__ = "string.templatelib.Interpolation"
    __match_args__ = ("value", "expression", "conversion", "format_spec"); __slots__ = ("value", "expression", "conversion", "format_spec")
    def __init__(self, value, expression="", conversion=None, format_spec=""): self.value = value; self.expression = expression; self.conversion = conversion; self.format_spec = format_spec
    def __init_subclass__(cls): raise TypeError("type 'string.templatelib.Interpolation' is not an acceptable base type")
    def __reduce__(self): return Interpolation, (self.value, self.expression, self.conversion, self.format_spec)
    def __repr__(self): return f"Interpolation({self.value!r}, {self.expression!r}, {self.conversion!r}, {self.format_spec!r})"
class Template:
    __c__ = "string.templatelib.Template"
    __slots__ = ("strings", "interpolations")
    def __init__(self, *parts):
        s = [""]; n = []
        for p in parts:
            if isinstance(p, str): s[-1] += p
            elif isinstance(p, Interpolation): n.append(p); s.append("")
            else: raise TypeError(f"Template.__new__ *args need to be of type 'str' or 'Interpolation', got {type(p).__name__}")
        self.strings = tuple(s); self.interpolations = tuple(n)
    @property
    def values(self): return tuple([i.value for i in self.interpolations])
    def __iter__(self):
        for i, s in enumerate(self.strings):
            if s: yield s
            if i < len(self.interpolations): yield self.interpolations[i]
    def __add__(self, o):
        if not isinstance(o, Template): raise TypeError(f'can only concatenate string.templatelib.Template (not "{type(o).__name__}") to string.templatelib.Template')
        return Template(*self, *o)
    def __init_subclass__(cls): raise TypeError("type 'string.templatelib.Template' is not an acceptable base type")
    def __reduce__(self): return _template_unpickle, (self.strings, self.interpolations)
    def __repr__(self): return f"Template(strings={self.strings!r}, interpolations={self.interpolations!r})"
def _template_unpickle(strings, interpolations):
    a = []
    for i, s in enumerate(strings): a += [s, *interpolations[i:i + 1]]
    return Template(*a)
def convert(o, c): return o if c is None else {"s": str, "r": repr, "a": ascii}[c](o)
