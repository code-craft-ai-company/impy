"""Tuples with names for their fields, some of which are not among the items: what `os` and `time` return."""
def _item(i):
    def get(s): return s[i]
    return property(get, _read_only)
def _more(i):
    def get(s): return s._x[i]
    return property(get, _read_only)
def _read_only(s, v): raise AttributeError("readonly attribute")
_no = object()
class structseq(tuple):
    def __new__(cls, sequence=_no, dict=None):
        what = f"{cls.__module__}.{cls.__name__}"; k = cls.n_sequence_fields; names = cls._names
        if sequence is _no: raise TypeError("structseq() missing required argument 'sequence' (pos 1)")
        try: t = tuple(sequence)
        except TypeError: raise TypeError("constructor requires a sequence") from None
        if dict is not None and not hasattr(dict, "keys"): raise TypeError(f"{what}() takes a dict as second arg, if any")
        n = len(t)
        if k == len(names):
            if n != k: raise TypeError(f"{what}() takes a {k}-sequence ({n}-sequence given)")
        elif n < k: raise TypeError(f"{what}() takes an at least {k}-sequence ({n}-sequence given)")
        elif n > len(names): raise TypeError(f"{what}() takes an at most {len(names)}-sequence ({n}-sequence given)")
        s = tuple.__new__(cls, t[:k])
        if k < len(names):
            x = [*t[k:]]; x += [None] * (len(names) - k - len(x))
            if dict:
                for m, v in dict.items():
                    i = names.index(m) if m in names else -1
                    if i < n: raise TypeError(f"{what}() got duplicate or unexpected field name(s)")
                    x[i - k] = v
            s._x = x
        elif dict: raise TypeError(f"{what}() got duplicate or unexpected field name(s)")
        return s
    def __init_subclass__(cls, names="", n=0):
        if not names: return
        names = names.split(); cls._names = names = tuple(names); cls.n_fields = len(names); n = n or len(names)
        cls.n_sequence_fields = n; cls.n_unnamed_fields = names.count("-"); cls.__match_args__ = tuple([x for x in names[:n] if x != "-"])
        for i, x in enumerate(names):
            if x != "-": setattr(cls, x, _item(i) if i < n else _more(i - n))
    def __repr__(self):
        c = type(self); m = self._shown if "_shown" in c.__dict__ else c._names; return f"{'posix' if c.__name__ == 'times_result' else c.__module__}.{c.__name__}(" + ", ".join([f"{n}={v!r}" for n, v in zip(m, self)]) + ")"
    def __reduce__(self): k = self.n_sequence_fields; return type(self), (tuple(self), {n: v for n, v in zip(self._names[k:], self._x)} if k < len(self._names) else {})
    def __replace__(self, /, **k):
        c = type(self)
        if c.n_unnamed_fields: raise TypeError(f"__replace__() is not supported for {c.__module__}.{c.__name__} because it has unnamed field(s)")
        r = [k.pop(n) if n in k else v for n, v in zip(c._names, [*self, *(self._x if c.n_sequence_fields < len(c._names) else ())])]
        if k: raise TypeError(f"Got unexpected field name(s): {list(k)}")
        return c(r)
