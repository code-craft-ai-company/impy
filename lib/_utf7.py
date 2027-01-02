"""UTF-7, which few programs want."""
from _codecs import _mend
_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_DIRECT = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'(),-./:? !\"#$%&*;<=>@[]^_`{|}\t\n\r\0")
_VALUE = {ord(c): i for i, c in enumerate(_B64)}
def utf_7_encode(s, errors=None):
    o = []; shift = False; buf = bits = 0
    for c in s:
        if shift:
            if c in _DIRECT:
                if bits: o.append(_B64[buf << 6 - bits & 63]); buf = bits = 0
                shift = False; o.append("-" + c if c in _B64 or c == "-" else c); continue
        elif c == "+": o.append("+-"); continue
        elif c in _DIRECT: o.append(c); continue
        else: o.append("+"); shift = True
        n = ord(c)
        for u in (n,) if n < 65536 else (0xd7c0 + (n >> 10), 0xdc00 | n & 1023):
            buf = buf << 16 | u; bits += 16
            while bits >= 6: bits -= 6; o.append(_B64[buf >> bits & 63])
            buf &= (1 << bits) - 1
    if bits: o.append(_B64[buf << 6 - bits & 63])
    if shift: o.append("-")
    return "".join(o).encode("ascii"), len(s)
def utf_7_decode(b, errors=None, final=False):
    b = bytes(b); o = []; i = start = 0; n = len(b); shift = False; buf = bits = high = mark = 0
    while True:
        bad = None
        if i >= n:
            if not shift: return "".join(o), n
            if not final: return "".join(o[:mark]), start
            shift = False
            if high or bits >= 6 or bits and buf: bad = "unterminated shift sequence"
            else: continue
        else:
            c = b[i]
            if shift:
                if c in _VALUE:
                    buf = buf << 6 | _VALUE[c]; bits += 6; i += 1
                    if bits >= 16:
                        bits -= 16; u = buf >> bits & 65535; buf &= (1 << bits) - 1
                        if high:
                            if 0xdc00 <= u < 0xe000: o.append(chr((high - 0xd7c0 << 10) + (u & 1023))); high = 0; continue
                            o.append(chr(high)); high = 0
                        if 0xd800 <= u < 0xdc00: high = u
                        else: o.append(chr(u))
                    continue
                shift = False
                if bits >= 6: i += 1; bad = "partial character in base-64 sequence"
                elif bits and buf: i += 1; bad = "non-zero padding bits in base-64 sequence"
                else:
                    if high and c < 128 and c != 43: o.append(chr(high))
                    high = 0
                    if c == 45: i += 1
                    continue
            elif c == 43:
                start = i; i += 1
                if i < n and b[i] == 45: i += 1; o.append("+"); continue
                if i < n and b[i] not in _VALUE: i += 1; bad = "ill-formed sequence"
                else: shift = True; high = bits = buf = 0; mark = len(o); continue
            elif c < 128: o.append(chr(c)); i += 1; continue
            else: start = i; i += 1; bad = "unexpected special character"
        r, b, i = _mend(errors, UnicodeDecodeError("utf7", b, start, i, bad)); o.append(r); n = len(b); high = bits = buf = 0
