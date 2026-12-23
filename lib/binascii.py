"""Conversion between binary data and ASCII."""
__c__ = True  # Impy: its functions do not become methods
class Error(ValueError): pass
class Incomplete(Exception): pass
_AZ = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ"; _az = b"abcdefghijklmnopqrstuvwxyz"; _09 = b"0123456789"
BASE64_ALPHABET = _AZ + _az + _09 + b"+/"; URLSAFE_BASE64_ALPHABET = _AZ + _az + _09 + b"-_"; CRYPT_ALPHABET = b"./" + _09 + _AZ + _az
UU_ALPHABET = bytes(range(32, 96)); BINHEX_ALPHABET = b"!\"#$%&'()*+,-012345689@ABCDEFGHIJKLMNPQRSTUVXYZ[`abcdefhijklmpqr"
BASE32_ALPHABET = _AZ + b"234567"; BASE32HEX_ALPHABET = _09 + _AZ[:22]
ASCII85_ALPHABET = bytes(range(33, 118)); BASE85_ALPHABET = _09 + _AZ + _az + b"!#$%&()*+-;<=>?@^_`{|}~"; Z85_ALPHABET = _09 + _az + _AZ + b".-:+=^!/*?&<>()[]{}@%$#"
def _in(d):
    if isinstance(d, str):
        if not d.isascii(): raise ValueError("string argument should contain only ASCII characters")
        return d.encode("ascii")
    return _data(d, "argument should be bytes, buffer or ASCII string, not ")
def _data(d, msg="a bytes-like object is required, not "):
    if type(d) is bytes: return d
    if isinstance(d, (bytes, bytearray)) or hasattr(d, "tobytes"):
        if hasattr(d, "c_contiguous") and not d.c_contiguous:
            if msg[0] == "a" and msg[1] == " ": raise BufferError("memoryview: underlying buffer is not C-contiguous")
            raise TypeError(f"{msg}'{type(d).__name__}'")
        return bytes(d) if not hasattr(d, "tobytes") else d.tobytes()
    raise TypeError(f"{msg}'{type(d).__name__}'")
def _alphabet(a, n):
    a = _data(a)
    if len(a) != n: raise ValueError(f"alphabet must have length {n}")
    return a
def _wrap(s, w, unit=1):
    if w < 0: raise ValueError("wrapcol must be >= 0")
    if not w: return s
    w = max(w // unit * unit, unit); return b"\n".join([s[i:i + w] for i in range(0, len(s), w)])
def hexlify(data, sep=None, bytes_per_sep=1):
    d = _data(data); return (d.hex() if sep is None else d.hex(sep, bytes_per_sep)).encode()
b2a_hex = hexlify
def unhexlify(hexstr, /, *, ignorechars=b""):
    s = _in(hexstr); ignorechars = _data(ignorechars)
    if s.isalnum() and not len(s) & 1:
        try: return bytes.fromhex(s.decode())
        except ValueError: pass
    s = [c for c in s if c in b"0123456789abcdefABCDEF" or c not in ignorechars]
    if any([c not in b"0123456789abcdefABCDEF" for c in s]): raise Error("Non-hexadecimal digit found")
    if len(s) & 1: raise Error("Odd number of hexadecimal digits")
    return bytes.fromhex(bytes(s).decode())
a2b_hex = unhexlify
def _bits(d, size, bits, table):
    """The digits of d, `size` bytes at a time."""
    n = size * 8 // bits; mask = (1 << bits) - 1; shifts = range((n - 1) * bits, -1, -bits); o = bytearray(); pad = -len(d) % size; d += bytes(pad)
    for i in range(0, len(d), size):
        x = int.from_bytes(d[i:i + size])
        for s in shifts: o.append(table[x >> s & mask])
    used = len(o) - pad * 8 // bits; return bytes(o[:used]), len(o) - used
def b2a_base64(data, /, *, padded=True, wrapcol=0, newline=True, alphabet=BASE64_ALPHABET):
    s, pad = _bits(_data(data), 3, 6, _alphabet(alphabet, 64))
    if padded: s += b"=" * pad
    return _wrap(s, wrapcol, 4) + (b"\n" if newline else b"")
def b2a_base32(data, /, *, padded=True, wrapcol=0, alphabet=BASE32_ALPHABET):
    s, pad = _bits(_data(data), 5, 5, _alphabet(alphabet, 32)); return _wrap(s + b"=" * pad if padded else s, wrapcol, 8)
_no = object()
def _decode(s, m, bits, size, name, strict, padded, ignore, canonical):
    """The bytes for the digits in s, `bits` bits each and `size` of them to a group; ignore: what may stand between them."""
    o = bytearray(); acc = k = pads = 0; full = size * bits // 8; bad = (1,) if size == 4 else (1, 3, 6); loose = not strict or 61 in ignore
    for c in s:
        if c == 61 and padded:
            pads += 1
            if k and k not in bad and k + pads <= size or loose: continue
            if k in bad: break
            raise Error("Excess padding not allowed" if k or o else "Leading padding not allowed")
        v = m.get(c)
        if v is None:
            if strict and c not in ignore: raise Error("Padding not allowed" if c == 61 else f"Only {name} data is allowed")
            continue
        if pads and not loose: raise Error("Excess data after padding" if k + pads == size else "Discontinuous padding not allowed")
        pads = 0; acc = acc << bits | v; k += 1
        if k == size: o += acc.to_bytes(full); acc = k = 0
    if k:
        if k in bad: raise Error(f"Invalid {name}-encoded string: number of data characters ({len(o) // full * size + k}) cannot be {'1' if size == 4 else '1, 3, or 6'} more than a multiple of {size}")
        if padded and k + pads < size: raise Error("Incorrect padding")
        n = k * bits // 8; extra = k * bits - n * 8
        if canonical and acc & (1 << extra) - 1: raise Error("Non-zero padding bits")
        o += (acc >> extra).to_bytes(n)
    return bytes(o)
def _maps(alphabet, n):
    if not isinstance(alphabet, bytes): raise TypeError(f"argument 'alphabet' must be bytes, not {type(alphabet).__name__}")
    _alphabet(alphabet, n); m = {c: i for i, c in enumerate(alphabet)}
    if n < 85: m.pop(61, 0)
    return m
def a2b_base64(data, /, *, strict_mode=_no, padded=True, alphabet=BASE64_ALPHABET, ignorechars=_no, canonical=False):
    ignore = b"" if ignorechars is _no else _data(ignorechars); return _decode(_in(data), _maps(alphabet, 64), 6, 4, "base64", bool(strict_mode) if strict_mode is not _no else ignorechars is not _no, padded, ignore, canonical)
def a2b_base32(data, /, *, padded=True, alphabet=BASE32_ALPHABET, ignorechars=b"", canonical=False):
    return _decode(_in(data), _maps(alphabet, 32), 5, 8, "base32", True, padded, _data(ignorechars), canonical)
def _b85(d, table, pad, zero, fold):
    n = -len(d) % 4; d += bytes(n); o = bytearray(); last = len(d) - 4
    for i in range(0, len(d), 4):
        x = int.from_bytes(d[i:i + 4])
        if zero and x == 0 and (i < last or not n or pad): o.append(122); continue
        if fold and x == 0x20202020: o.append(121); continue
        x, e = divmod(x, 85); x, f = divmod(x, 85); x, g = divmod(x, 85); a, b = divmod(x, 85)
        o += bytes((table[a], table[b], table[g], table[f], table[e]))
    return bytes(o[:len(o) - n] if n and not pad else o)
def b2a_ascii85(data, /, *, foldspaces=False, wrapcol=0, pad=False, adobe=False):
    s = _b85(_data(data), ASCII85_ALPHABET, pad, True, foldspaces)
    if not adobe: return _wrap(s, wrapcol)
    if wrapcol == 1: wrapcol = 2
    s = _wrap(b"<~" + s + b"~>", wrapcol); return s[:-3] + b"\n~>" if s[-2] == 10 else s
def b2a_base85(data, /, *, pad=False, wrapcol=0, alphabet=BASE85_ALPHABET): return _wrap(_b85(_data(data), _alphabet(alphabet, 85), pad, False, False), wrapcol, 5)
def _un85(s, m, ignore, ascii, canonical, fold=False):
    o = bytearray(); acc = k = 0; what = "Ascii85" if ascii else "Base85"
    def over(at): raise Error("Ascii85 overflow" if ascii else f"Base85 overflow in hunk starting at byte {at // 5 * 5}")
    for i, c in enumerate(s):
        v = m.get(c)
        if v is not None:
            acc = acc * 85 + v; k += 1
            if k == 5:
                if acc > 0xffffffff: over(i)
                if canonical and ascii and acc == 0: raise Error("Non-canonical encoding, use 'z' for all-zero groups")
                o += acc.to_bytes(4); acc = k = 0
        elif ascii and (c == 122 or fold and c == 121):
            if k: raise Error(f"'{chr(c)}' inside Ascii85 5-tuple")
            o += bytes(4) if c == 122 else b"    "
        elif c not in ignore: raise Error(f"Non-Ascii85 digit found: {chr(c)}" if ascii else f"bad Base85 character at position {i}")
    if k:
        n = 5 - k
        for _ in range(n): acc = acc * 85 + 84
        if acc > 0xffffffff: over(len(s))
        if k == 1: raise Error(f"Incomplete {what} group")
        if canonical and (acc >> n * 8 << n * 8) // 85 ** n != acc // 85 ** n: raise Error("Non-zero padding bits")
        o += acc.to_bytes(4)[:4 - n]
    return bytes(o)
def a2b_ascii85(data, /, *, foldspaces=False, adobe=False, ignorechars=b"", canonical=False):
    s = _in(data)
    if adobe:
        if not s.endswith(b"~>"): raise Error("Ascii85 encoded byte sequences must end with b'~>'")
        s = s[:-2]; s = s[2 if s.startswith(b"<~") else 0:]
    return _un85(s, _maps(ASCII85_ALPHABET, 85), _data(ignorechars), True, canonical, foldspaces)
def a2b_base85(data, /, *, alphabet=BASE85_ALPHABET, ignorechars=b"", canonical=False): return _un85(_in(data), _maps(alphabet, 85), _data(ignorechars), False, canonical)
def b2a_uu(data, /, *, backtick=False):
    d = _data(data)
    if len(d) > 45: raise Error("At most 45 bytes at once")
    t = b"`" + UU_ALPHABET[1:] if backtick else UU_ALPHABET; n = len(d); s, pad = _bits(d, 3, 6, t); return t[n:n + 1] + s + t[:1] * pad + b"\n"
def a2b_uu(data, /):
    s = _in(data)
    if not s: raise Error("Missing length byte")
    n = s[0] - 32 & 63; o = bytearray(); acc = bits = 0; i = 1
    while len(o) < n:
        c = s[i] if i < len(s) else 32
        if c in b"\r\n": c = 32
        elif c < 32 or c > 96: raise Error("Illegal char")
        i += 1; acc = acc << 6 | c - 32 & 63; bits += 6
        if bits >= 8: bits -= 8; o.append(acc >> bits & 255); acc &= (1 << bits) - 1
    for c in s[i:]:
        if c not in b" `\r\n": raise Error("Trailing garbage")
    return bytes(o)
def b2a_qp(data, quotetabs=False, istext=True, header=False):
    d = _data(data); o = bytearray(); line = 0; n = len(d); i = 0; crlf = d.find(b"\n") > 0 and d[d.find(b"\n") - 1] == 13; nl = b"\r\n" if crlf else b"\n"
    while i < n:
        c = d[i]; nx = d[i + 1] if i + 1 < n else -1
        if c > 126 or c == 61 or header and c == 95 or c == 46 and line == 0 and (nx in (10, 13, 0) or nx < 0) or not istext and c in (13, 10) or c in (9, 32) and i + 1 == n or c < 33 and c not in (13, 10, 9, 32) or c < 33 and (quotetabs or not quotetabs and c not in (9, 32) and c not in (13, 10)) and c not in (13, 10):
            if line + 3 >= 76 and False: pass
            if line + 3 >= 76: o += b"=" + nl; line = 0
            o += b"=%02X" % c; line += 3; i += 1
        elif istext and (c == 10 or c == 13 and nx == 10):
            line = 0
            if o and o[-1] in (32, 9): x = o.pop(); o += b"=%02X" % x
            o += nl; i += 2 if c == 13 else 1
        else:
            if nx >= 0 and nx != 10 and line + 1 >= 76: o += b"=" + nl; line = 0
            line += 1
            if header and c == 32: o.append(95)
            else: o.append(c)
            i += 1
    return bytes(o)
def a2b_qp(data, header=False):
    s = _in(data); o = bytearray(); i = 0; n = len(s); hx = b"0123456789abcdefABCDEF"
    while i < n:
        c = s[i]
        if c == 61:
            i += 1
            if i >= n: break
            if s[i] in b"\r\n":
                if s[i] != 10:
                    while i < n and s[i] != 10: i += 1
                if i < n: i += 1
            elif s[i] == 61: o.append(61); i += 1
            elif i + 1 < n and s[i] in hx and s[i + 1] in hx: o.append(int(s[i:i + 2], 16)); i += 2
            else: o.append(61)
        elif header and c == 95: o.append(32); i += 1
        else: o.append(c); i += 1
    return bytes(o)
_crc = None
def crc32(data, crc=0, /):
    global _crc
    if _crc is None:
        t = []
        for i in range(256):
            for _ in range(8): i = i >> 1 ^ 0xedb88320 if i & 1 else i >> 1
            t.append(i)
        _crc = t
    c = crc & 0xffffffff ^ 0xffffffff; t = _crc
    for b in _data(data): c = c >> 8 ^ t[(c ^ b) & 255]
    return c ^ 0xffffffff
def crc_hqx(data, crc, /):
    crc &= 0xffff
    for b in _data(data):
        crc ^= b << 8
        for _ in range(8): crc = (crc << 1 ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xffff
    return crc
