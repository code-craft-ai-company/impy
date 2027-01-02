"""What the library uses in place of memoryview, which is larger."""
def as_bytes(x):
    """The bytes of a bytes-like object."""
    if isinstance(x, (bytes, bytearray)): return bytes(x)
    if getattr(type(x), "__c__", None) == "array.array": return x.tobytes()
    f = getattr(type(x), "__buffer__", None)
    if f is None: raise TypeError(f"a bytes-like object is required, not '{type(x).__name__}'")
    b = f(x, 0); return bytes(b) if isinstance(b, (bytes, bytearray)) else b.tobytes()
