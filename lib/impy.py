"""What compiled Loup modules (docs/native-modules.md) share."""
import _rt
class LoupError(Exception):
    """A Loup function returned `Err(error)`."""
    def __init__(self, error=None): super().__init__(error); self.error = error
class Object:
    """An object that lives in a compiled Loup module."""
    __slots__ = ()
    def __new__(cls, *args, **kwargs): return _rt.native_new(cls)
    def __reduce_ex__(self, protocol): raise TypeError(f"cannot copy or pickle '{type(self).__name__}' object: it lives in a Loup module")
class Struct(Object):
    __slots__ = (); _nx_fields = ()
    def __repr__(self): return f"{type(self).__name__}({', '.join([f'{n}={getattr(self, n)!r}' for n in self._nx_fields])})"
class Variant(Object):
    """A value of an enum with payloads: `name` is its variant, `values` a tuple of the variant's payload."""
    __slots__ = (); _nx_payloads = {}
    def __init__(self, *args, **kwargs): raise TypeError(f"use a variant of {type(self).__name__}")
    @property
    def values(self):
        p = self._nx_payloads.get(self.name)
        return () if p is None else _rt.native_call(p, self)
    def __repr__(self): v = self.values; return f"{type(self).__name__}.{self.name}" + (f"({', '.join(map(repr, v))})" if v else "")
