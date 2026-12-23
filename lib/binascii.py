"""Conversion between binary data and ASCII."""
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
    if isinstance(d, (bytes, bytearray)) or hasattr(d, "tobytes"): return bytes(d) if not hasattr(d, "tobytes") else d.tobytes()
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
    if ignorechars: s = bytes([c for c in s if c not in ignorechars or c in b"0123456789abcdefABCDEF"])
    if len(s) & 1: raise Error("Odd-length string" if not ignorechars else "Odd number of hexadecimal digits")
    try:
        if s.isalnum() or not s: return bytes.fromhex(s.decode())
    except ValueError: pass
    raise Error("Non-hexadecimal digit found")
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
def _maps(alphabet): return {c: i for i, c in enumerate(alphabet)}
_no = object()
def a2b_base64(data, /, *, strict_mode=_no, padded=True, alphabet=BASE64_ALPHABET, ignorechars=_no, canonical=False):
    s = _in(data); m = _maps(_alphabet(alphabet, 64)); strict = bool(strict_mode) if strict_mode is not _no else ignorechars is not _no; ignore = b"" if ignorechars is _no else _data(ignorechars)
    o = bytearray(); acc = 0; k = 0; pads = 0; done = False; first = True
    for c in s:
        if c == 61 and 61 not in m and padded:
            pads += 1
            if strict and 61 not in ignore:
                if first: raise Error("Leading padding not allowed")
                if k == 0: raise Error("Excess padding not allowed" if done or o else "Leading padding not allowed")
                if k == 1: raise Error("Discontinuous padding not allowed") if False else Error(f"Invalid base64-encoded string: number of data characters ({len(o) // 3 * 4 + 1}) cannot be 1 more than a multiple of 4")
            if k >= 2 and k + pads >= 4:
                done = True
                if not strict: break
                if k + pads > 4 and 61 not in ignore: raise Error("Excess data after padding" if False else "Excess padding not allowed")
            continue
        v = m.get(c)
        if v is None:
            if strict and c not in ignore: raise Error("Only base64 data is allowed")
            continue
        first = False
        if pads and strict: raise Error("Excess data after padding" if done else "Discontinuous padding not allowed")
        pads = 0; acc = acc << 6 | v; k += 1
        if k == 4: o += acc.to_bytes(3); acc = k = 0
    if k:
        if k == 1: raise Error(f"Invalid base64-encoded string: number of data characters ({len(o) // 3 * 4 + 1}) cannot be 1 more than a multiple of 4")
        if padded and not done: raise Error("Incorrect padding")
        if canonical and acc & (15 if k == 2 else 3): raise Error("Non-zero padding bits")
        o += (acc >> 4).to_bytes(1) if k == 2 else (acc >> 2).to_bytes(2)
    return bytes(o)
def a2b_base32(data, /, *, padded=True, alphabet=BASE32_ALPHABET, ignorechars=b"", canonical=False):
    s = _in(data); m = _maps(_alphabet(alphabet, 32)); ignorechars = _data(ignorechars); o = bytearray(); acc = k = pads = 0; count = 0
    for c in s:
        if c == 61 and padded:
            pads += 1
            if k == 0 and c not in ignorechars: raise Error("Excess padding not allowed" if o else "Leading padding not allowed")
            continue
        v = m.get(c)
        if v is None:
            if c in ignorechars: continue
            raise Error("Only base32 data is allowed")
        if pads: raise Error("Excess data after padding" if k + pads >= 8 else "Discontinuous padding not allowed")
        acc = acc << 5 | v; k += 1; count += 1
        if k == 8: o += acc.to_bytes(5); acc = k = 0
    if k:
        if k in (1, 3, 6): raise Error(f"Invalid base32-encoded string: number of data characters ({count}) cannot be 1, 3, or 6 more than a multiple of 8")
        if padded and k + pads != 8: raise Error("Incorrect padding" if k + pads < 8 else "Excess padding not allowed")
        n = k * 5 // 8; extra = k * 5 - n * 8
        if canonical and acc & (1 << extra) - 1: raise Error("Non-zero padding bits")
        o += (acc >> extra).to_bytes(n)
    return bytes(o)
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
    if adobe: s = b"<~" + s
    if wrapcol:
        wrapcol = max(2 if adobe else 1, wrapcol); l = [s[i:i + wrapcol] for i in range(0, len(s), wrapcol)]
        if adobe and len(l[-1]) + 2 > wrapcol: l.append(b"")
        s = b"\n".join(l)
    return s + b"~>" if adobe else s
def b2a_base85(data, /, *, pad=False, wrapcol=0, alphabet=BASE85_ALPHABET): return _wrap(_b85(_data(data), _alphabet(alphabet, 85), pad, False, False), wrapcol, 5)
def _un85(s, m, ignore, what, canonical, table, zero=False, fold=False):
    o = bytearray(); acc = k = 0
    for i, c in enumerate(s):
        v = m.get(c)
        if v is not None:
            acc = acc * 85 + v; k += 1
            if k == 5:
                if acc > 0xffffffff: raise Error(f"{what} overflow in hunk starting at byte {i - i % 5}" if not zero else "Ascii85 overflow")
                if canonical and zero and acc == 0: raise Error("Non-canonical encoding, use 'z' for all-zero groups")
                o += acc.to_bytes(4); acc = k = 0
        elif zero and c == 122:
            if k: raise Error("'z' inside Ascii85 5-tuple")
            o += bytes(4)
        elif fold and c == 121:
            if k: raise Error("'y' inside Ascii85 5-tuple")
            o += b"    "
        elif c in ignore: pass
        else: raise Error(f"Non-Ascii85 digit found: {chr(c)}" if zero else f"bad {what} character at position {i}")
    if k:
        if k == 1 and canonical: raise Error("Incomplete group") 
        n = 5 - k
        for _ in range(n): acc = acc * 85 + 84
        if acc > 0xffffffff: raise Error("Ascii85 overflow" if zero else f"{what} overflow in hunk starting at byte {len(s) - k}")
        b = acc.to_bytes(4)[:4 - n]
        if canonical and _b85(b, table, False, False, False)[:k] != _b85(b, table, False, False, False)[:k]: raise Error("Non-canonical encoding")
        o += b
    return bytes(o)
def a2b_ascii85(data, /, *, foldspaces=False, adobe=False, ignorechars=b"", canonical=False):
    s = _in(data)
    if adobe:
        if not s.endswith(b"~>"): raise Error("Ascii85 encoded byte sequences must end with b'~>'")
        s = s[2 if s.startswith(b"<~") else 0:-2]
    return _un85(s, _maps(ASCII85_ALPHABET), _data(ignorechars), "Ascii85", canonical, ASCII85_ALPHABET, True, foldspaces)
def a2b_base85(data, /, *, alphabet=BASE85_ALPHABET, ignorechars=b"", canonical=False): a = _alphabet(alphabet, 85); return _un85(_in(data), _maps(a), _data(ignorechars), "z85" if a == Z85_ALPHABET else "base85", canonical, a)
def b2a_uu(data, /, *, backtick=False):
    d = _data(data)
    if len(d) > 45: raise Error("At most 45 bytes at once")
    t = b"`" + UU_ALPHABET[1:] if backtick else UU_ALPHABET; n = len(d); s, pad = _bits(d, 3, 6, t); return t[n:n + 1] + s + t[:1] * pad + b"\n"
def a2b_uu(data, /):
    s = _in(data)
    if not s: return bytes(32)
    n = s[0] - 32 & 63; o = bytearray(); acc = k = 0; i = 1
    while len(o) < n:
        c = s[i] if i < len(s) else 0
        if c in b"\r\n" or i >= len(s): c = 32
        elif c < 32 or c > 96: raise Error("Illegal char")
        i += 1; acc = acc << 6 | c - 32 & 63; k += 1
        if k == 4: o += acc.to_bytes(3); acc = k = 0
    for c in s[i:]:
        if c not in b" `\r\n": raise Error("Trailing garbage")
    return bytes(o[:n])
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
def crc32(data, value=0, /):
    global _crc
    if _crc is None:
        t = []
        for i in range(256):
            for _ in range(8): i = i >> 1 ^ 0xedb88320 if i & 1 else i >> 1
            t.append(i)
        _crc = t
    c = value & 0xffffffff ^ 0xffffffff; t = _crc
    for b in _data(data): c = c >> 8 ^ t[(c ^ b) & 255]
    return c ^ 0xffffffff
def crc_hqx(data, crc, /):
    crc &= 0xffff
    for b in _data(data):
        crc ^= b << 8
        for _ in range(8): crc = (crc << 1 ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xffff
    return crc
