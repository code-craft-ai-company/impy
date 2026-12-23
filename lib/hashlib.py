"""Hash functions. All are in Python here, so they are slow on much data."""
lazy import io
from _md5 import md5
from _sha1 import sha1
from _sha2 import sha224, sha256, sha384, sha512
from _sha3 import sha3_224, sha3_256, sha3_384, sha3_512, shake_128, shake_256
from _blake2 import blake2b, blake2s
_all = {"md5": md5, "sha1": sha1, "sha224": sha224, "sha256": sha256, "sha384": sha384, "sha512": sha512, "blake2b": blake2b, "blake2s": blake2s, "sha3_224": sha3_224, "sha3_256": sha3_256, "sha3_384": sha3_384, "sha3_512": sha3_512, "shake_128": shake_128, "shake_256": shake_256}
algorithms_guaranteed = set(_all); algorithms_available = set(_all)
__all__ = (*_all, "new", "algorithms_guaranteed", "algorithms_available", "file_digest", "pbkdf2_hmac")
def new(name, data=b"", **kwargs):
    if not isinstance(name, str): raise TypeError(f"new() argument 'name' must be str, not {type(name).__name__}")
    f = _all.get(name) or _all.get(name.lower().replace("-", "_") if name.lower().startswith("sha3") else name.lower().replace("-", ""))
    if f is None: raise ValueError("unsupported hash type " + name)
    return f(data, **kwargs)
def __get_builtin_constructor(name):
    if name not in _all: raise ValueError("unsupported hash type " + name)
    return _all[name]
__builtin_constructor_cache = {}
def file_digest(fileobj, digest, /, *, _bufsize=2**18):
    h = new(digest) if isinstance(digest, str) else digest()
    if isinstance(fileobj, io.BytesIO): h.update(fileobj.getvalue()[fileobj.tell():]); return h
    if not (hasattr(fileobj, "readinto") and hasattr(fileobj, "readable") and fileobj.readable()): raise ValueError(f"'{fileobj!r}' is not a file-like object in binary reading mode.")
    b = bytearray(_bufsize)
    while n := fileobj.readinto(b): h.update(bytes(b[:n]))
    if n is None: raise BlockingIOError("I/O operation would block.")
    return h
def pbkdf2_hmac(hash_name, password, salt, iterations, dklen=None):
    if not isinstance(hash_name, str): raise TypeError(hash_name)
    if iterations < 1: raise ValueError("iteration value must be great than 0.")
    a = new(hash_name); b = a.copy(); s = a.block_size; password = bytes(password); salt = bytes(salt); dklen = a.digest_size if dklen is None else dklen
    if dklen < 1: raise ValueError("key length must be greater than 0.")
    if len(password) > s: password = new(hash_name, password).digest()
    password = password.ljust(s, b"\0"); a.update(bytes([x ^ 0x36 for x in password])); b.update(bytes([x ^ 0x5c for x in password]))
    def prf(m): i = a.copy(); o = b.copy(); i.update(m); o.update(i.digest()); return o.digest()
    r = b""; k = 1
    while len(r) < dklen:
        p = prf(salt + k.to_bytes(4)); x = int.from_bytes(p)
        for _ in range(iterations - 1): p = prf(p); x ^= int.from_bytes(p)
        r += x.to_bytes(a.digest_size); k += 1
    return r[:dklen]
