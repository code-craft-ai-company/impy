__c__ = True  # Impy: its functions do not become methods
def _compare_digest(a, b, /):
    from _buffer import as_bytes
    if isinstance(a, str) and isinstance(b, str):
        if not (a.isascii() and b.isascii()): raise TypeError("comparing strings with non-ASCII characters is not supported")
        a = a.encode(); b = b.encode()
    a = as_bytes(a); b = as_bytes(b); r = len(a) ^ len(b)
    for x, y in zip(a, b): r |= x ^ y
    return r == 0
