"""pickle.PickleBuffer, which CPython has in C."""
class PickleBuffer:
    __slots__ = ("_m", "__weakref__"); __module__ = "pickle"
    def __new__(cls, buffer, /):
        self = object.__new__(cls); self._m = memoryview(buffer); return self
    def __init_subclass__(cls, **k): raise TypeError("type 'pickle.PickleBuffer' is not an acceptable base type")
    def _view(self):
        if self._m is None: raise ValueError("operation forbidden on released PickleBuffer object")
        return self._m
    def raw(self):
        m = self._view()
        if not m.contiguous: raise BufferError("cannot extract raw buffer from non-contiguous buffer")
        return m.cast("B") if m.format != "B" or m.ndim != 1 else memoryview(m)
    def release(self):
        if self._m is not None: self._m.release(); self._m = None
    def __buffer__(self, flags): return memoryview(self._view())
    def __reduce_ex__(self, p): raise TypeError("cannot pickle 'PickleBuffer' object")
