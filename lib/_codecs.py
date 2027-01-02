"""The codecs that are built in, and the search for others. `str.encode` knows the Unicode ones, ASCII and Latin-1 by itself."""
__c__ = True  # Impy: its functions do not become methods
import _rt
from _buffer import as_bytes
_errors = {}; _search = []; _cache = {}
def _normalize_encoding(e):
    if isinstance(e, bytes): e = e.decode("ascii")
    o = []; gap = False
    for c in e:
        if c.isalnum() or c == ".":
            if gap and o: o.append("_")
            if c.isascii(): o.append(c)
            gap = False
        else: gap = True
    return "".join(o)
def register(f, /):
    if not callable(f): raise TypeError("argument must be callable")
    _search.append(f)
def unregister(f, /):
    if f in _search: _search.remove(f); _cache.clear()
def _forget_codec(n, /): _cache.pop(n, None)
_native = {"utf_8": "utf-8", "utf8": "utf-8", "u8": "utf-8", "utf": "utf-8", "cp65001": "utf-8", "ascii": "ascii", "us_ascii": "ascii", "646": "ascii", "latin_1": "iso8859-1", "latin1": "iso8859-1", "l1": "iso8859-1", "latin": "iso8859-1", "iso_8859_1": "iso8859-1", "iso8859_1": "iso8859-1", "8859": "iso8859-1", "cp819": "iso8859-1", "utf_16": "utf-16", "utf16": "utf-16", "u16": "utf-16",
           "utf_16_le": "utf-16-le", "utf_16le": "utf-16-le", "utf_16_be": "utf-16-be", "utf_16be": "utf-16-be", "utf_32": "utf-32", "utf32": "utf-32", "u32": "utf-32", "utf_32_le": "utf-32-le", "utf_32le": "utf-32-le", "utf_32_be": "utf-32-be", "utf_32be": "utf-32-be", "utf_8_sig": "utf-8-sig", "unicode_escape": "unicode-escape", "raw_unicode_escape": "raw-unicode-escape", "hex_codec": "hex", "hex": "hex", "base64_codec": "base64", "base64": "base64", "rot_13": "rot-13", "rot13": "rot-13", "charmap": "charmap"}
_MORE = {"utf_7": "utf-7", "utf7": "utf-7", "u7": "utf-7", "unicode_1_1_utf_7": "utf-7", "punycode": "punycode", "uu_codec": "uu", "uu": "uu", "quopri_codec": "quopri", "quopri": "quopri", "quoted_printable": "quopri", "quotedprintable": "quopri", "undefined": "undefined"}
def _page(m):
    import _codepages
    name, t = _codepages.PAGES[m]; t = t if len(t) == 256 else "".join(map(chr, range(128))) + t; back = charmap_build(t)
    return name, lambda s, errors="strict": charmap_encode(s, errors, back), lambda b, errors="strict": charmap_decode(b, errors, t)
def lookup(encoding, /):
    if not isinstance(encoding, str): raise TypeError(f"lookup() argument must be str, not {type(encoding).__name__}")
    if "\0" in encoding: raise ValueError("embedded null character")
    k = encoding.lower().replace(" ", "-"); r = _cache.get(k)
    if r is not None: return r
    if not encoding.isascii():
        import warnings
        warnings.warn("Support for non-ascii encoding names will be removed in 3.17", DeprecationWarning, stacklevel=2)
    n = _normalize_encoding(k)
    for f in _search:
        r = f(k)
        if r is not None:
            if not isinstance(r, tuple) or len(r) != 4: raise TypeError("codec search functions must return 4-tuples")
            break
    if r is None:
        m = _native.get(n) or _MORE.get(n)
        if m is None:
            import _codepages
            m = _codepages.ALIASES.get(n, n)
            if m not in _codepages.PAGES:
                from encodings.aliases import aliases
                m = aliases.get(n); m = _native.get(m) or _MORE.get(m) or m
                if m not in _native.values() and m not in _codepages.PAGES: raise LookupError(f"unknown encoding: {encoding}")
        r = _make(m)
    if len(_cache) >= 500: _cache.clear()
    _cache[k] = r; return r
def _pair(name):
    if name == "unicode-escape": return unicode_escape_encode, unicode_escape_decode
    if name == "raw-unicode-escape": return raw_unicode_escape_encode, raw_unicode_escape_decode
    if name == "charmap": return charmap_encode, charmap_decode
    if name == "hex": import binascii; return (lambda d, errors="strict": (binascii.b2a_hex(d), len(d))), (lambda d, errors="strict": (binascii.a2b_hex(d), len(d)))
    if name == "base64": import binascii; return (lambda d, errors="strict": (_wrap64(d), len(d))), (lambda d, errors="strict": (binascii.a2b_base64(d), len(d)))
    if name == "rot-13": f = lambda s, errors="strict": ("".join([chr((ord(c) - b + 13) % 26 + b) if c.isascii() and c.isalpha() and (b := 65 if c < "a" else 97) else c for c in s]), len(s)); return f, f
    if name == "utf-7": import _utf7; return _utf7.utf_7_encode, lambda b, errors="strict": _utf7.utf_7_decode(b, errors, True)
    if name == "punycode": import _punycode as p; return (lambda s, errors="strict": (p.punycode_encode(s), len(s))), lambda b, errors="strict": (p.punycode_decode(b, errors), len(b))
    if name == "uu": return _uu_encode, _uu_decode
    if name == "quopri": import quopri; return (lambda d, errors="strict": (quopri.encodestring(d, quotetabs=True), len(d))), lambda d, errors="strict": (quopri.decodestring(d), len(d))
    if name == "undefined":
        def no(x, errors="strict"): raise UnicodeError("undefined encoding")
        return no, no
    def enc(s, errors="strict"):
        if not isinstance(s, str): raise TypeError(f"{name.replace('-', '_')}_encode() argument 1 must be str, not {type(s).__name__}")
        return s.encode(name, errors or "strict"), len(s)
    def dec(b, errors="strict"): b = _b(b); return b.decode(name, errors or "strict"), len(b)
    enc.__name__ = enc.__qualname__ = name.replace("-", "_") + "_encode"; dec.__name__ = dec.__qualname__ = name.replace("-", "_") + "_decode"
    return enc, dec
def _wrap64(d): import binascii; d = _b(d); return b"".join([binascii.b2a_base64(d[i:i + 57]) for i in range(0, len(d), 57)])
def _uu_encode(d, errors="strict"): import binascii; return b"begin 666 <data>\n" + b"".join([binascii.b2a_uu(d[i:i + 45]) for i in range(0, len(d), 45)]) + b" \nend\n", len(d)
def _uu_decode(d, errors="strict"):
    import binascii
    l = bytes(d).splitlines(True); i = next((i for i, s in enumerate(l) if s[:5] == b"begin"), None); o = []
    if i is None: raise ValueError('Missing "begin" line in input data')
    for s in l[i + 1:]:
        if s == b"end\n": return b"".join(o), len(d)
        try: o.append(binascii.a2b_uu(s))
        except binascii.Error: o.append(binascii.a2b_uu(s[:((s[0] - 32 & 63) * 4 + 5) // 3])) # some encoders write too much
    raise ValueError("Truncated input data")
def _make(name):
    import codecs
    if name in _native.values() or name in _MORE.values(): enc, dec = _pair(name); page = None
    else: name, enc, dec = _page(name); page = dec
    class IncrementalEncoder(codecs.IncrementalEncoder):
        def __init__(self, errors="strict"): super().__init__(errors); self._first = True
        def encode(self, input, final=False):
            if name in ("utf-16", "utf-32", "utf-8-sig") and not self._first: return input.encode({"utf-8-sig": "utf-8"}.get(name, name + "-le"), self.errors)
            if name in ("utf-16", "utf-32", "utf-8-sig"): self._first = False
            return enc(input, self.errors)[0]
        def reset(self): self._first = True
        def getstate(self): return 0 if not self._first else 2
        def setstate(self, s): self._first = s != 0
    class Marked:  # what the byte order mark at the start says counts for the rest
        _as = None
        def _part(self, input, errors, final):
            n = self._as or name; input = bytes(input)
            if n in ("utf-16", "utf-32", "utf-8-sig"):
                z = {"utf-16": 2, "utf-32": 4, "utf-8-sig": 3}[n]
                if len(input) < z and not final and (n != "utf-8-sig" or codecs.BOM_UTF8.startswith(input)): return "", 0
                bom = input[:z]
                if n == "utf-8-sig": self._as = "utf-8"; skip = z if bom == codecs.BOM_UTF8 else 0
                else: big = bom in (codecs.BOM_UTF16_BE, codecs.BOM_UTF32_BE); skip = z if big or bom in (codecs.BOM_UTF16_LE, codecs.BOM_UTF32_LE) else 0; self._as = n + ("-be" if big else "-le")
                if input and not skip and len(input) >= z and n != "utf-8-sig": self._as = None; raise UnicodeDecodeError(n, input, 0, z, "Stream does not start with BOM")
                if not input: self._as = None; return "", 0
                s, k = self._part(input[skip:], errors, final); return s, k + skip
            return page(input, errors) if page else _partial(n, input, errors, final)
        def reset(self): super().reset(); self._as = None
    class IncrementalDecoder(Marked, codecs.BufferedIncrementalDecoder):
        def _buffer_decode(self, input, errors, final): return self._part(input, errors, final)
        def getstate(self):
            b, k = super().getstate()
            if name in ("utf-16", "utf-32"): k = 2 if self._as is None else int(self._as[-2:] == "be")
            elif name == "utf-8-sig": k = int(self._as is None)
            return b, k
        def setstate(self, state):
            super().setstate(state); k = state[1]
            if name in ("utf-16", "utf-32"): self._as = None if k == 2 else name + ("-be" if k else "-le")
            elif name == "utf-8-sig": self._as = None if k else "utf-8"
    class StreamWriter(codecs.StreamWriter):
        _inc = None  # writes the byte order mark once
        def encode(self, s, errors="strict"):
            if self._inc is None: self._inc = IncrementalEncoder(errors)
            return self._inc.encode(s), len(s)
        def reset(self): super().reset(); self._inc = None
        def seek(self, offset, whence=0):
            self.stream.seek(offset, whence)
            if whence == 0 and offset == 0: self.reset()
    class StreamReader(Marked, codecs.StreamReader):
        def decode(self, b, errors="strict"): return self._part(b, errors, False)
    if name in ("hex", "base64", "uu", "quopri", "rot-13"):
        class IncrementalDecoder(codecs.IncrementalDecoder):
            def decode(self, input, final=False): return dec(input, self.errors)[0]
    if name in ("hex", "base64", "uu", "quopri"):
        class StreamReader(codecs.StreamReader):
            charbuffertype = bytes
            def decode(self, b, errors="strict"): return dec(b, errors)
    return codecs.CodecInfo(enc, dec, streamreader=StreamReader, streamwriter=StreamWriter, incrementalencoder=IncrementalEncoder, incrementaldecoder=IncrementalDecoder, name=name, _is_text_encoding=name not in ("hex", "base64", "rot-13", "uu", "quopri"))
def _partial(name, b, errors, final):
    """Decode, but leave an unfinished character at the end for later unless this is all."""
    if name in ("unicode-escape", "raw-unicode-escape"): return _unescape(_b(b), errors, final, name[0] == "r")
    n = len(b)
    if not final:
        if name == "utf-8":
            for k in range(1, min(4, n + 1)):
                c = b[n - k]
                if c >= 192:
                    if (2 if c < 224 else 3 if c < 240 else 4 if c < 245 else 0) > k:
                        try: b[n - k:].decode()
                        except UnicodeDecodeError as e:
                            if e.reason == "unexpected end of data" or errors == "surrogatepass" and c == 0xed and (k == 1 or k == 2 and b[n - 1] & 0xc0 == 0x80): n -= k
                    break
                if c < 128: break
        elif name.startswith("utf-16"):
            n -= n % 2
            if n and b[n - 1 if name.endswith("le") else n - 2] & 0xfc == 0xd8: n -= 2
        elif name.startswith("utf-32"): n -= n % 4
        elif name == "utf-7": import _utf7; return _utf7.utf_7_decode(b, errors, False)
        elif name in ("unicode-escape", "raw-unicode-escape"): return _unescape(b, errors, False, name[0] == "r")
    return _pair(name)[1](b[:n], errors)[0], n
def _run(c, how, encoding, o, errors):
    try: return c[how != "encoding"](*((o,) if errors is None else (o, errors)))
    except Exception as e: e.add_note(f"{how} with '{encoding}' codec failed"); raise
def encode(obj, encoding="utf-8", errors=None):
    r = _run(lookup(encoding), "encoding", encoding, obj, errors)
    if not isinstance(r, tuple) or len(r) != 2: raise TypeError("encoder must return a tuple (object, integer)")
    return r[0]
def decode(obj, encoding="utf-8", errors=None):
    r = _run(lookup(encoding), "decoding", encoding, obj, errors)
    if not isinstance(r, tuple) or len(r) != 2: raise TypeError("decoder must return a tuple (object,integer)")
    return r[0]
def _b(d):
    if type(d) is bytes: return d
    if isinstance(d, str): raise TypeError("a bytes-like object is required, not 'str'")
    return as_bytes(d)
def _simple(name):
    def enc(s, errors=None, byteorder=0): return s.encode(name, errors or "strict"), len(s)
    def dec(b, errors=None, final=False): b = _b(b); return _partial(name, b, errors or "strict", final)
    return enc, dec
utf_8_encode, utf_8_decode = _simple("utf-8"); ascii_encode, ascii_decode = _simple("ascii"); latin_1_encode, latin_1_decode = _simple("iso8859-1"); utf_16_encode, utf_16_decode = _simple("utf-16"); utf_16_le_encode, utf_16_le_decode = _simple("utf-16-le"); utf_16_be_encode, utf_16_be_decode = _simple("utf-16-be")
utf_32_encode, utf_32_decode = _simple("utf-32"); utf_32_le_encode, utf_32_le_decode = _simple("utf-32-le"); utf_32_be_encode, utf_32_be_decode = _simple("utf-32-be")
def _ex(size):
    def decode(b, errors=None, byteorder=0, final=False):
        b = _b(b); skip = 0
        if byteorder == 0:
            if len(b) < size: return ("", 0, 0) if not final or not b else (b.decode(f"utf-{size * 8}", errors or "strict"), len(b), 0)
            first = int.from_bytes(b[:size], "little"); byteorder = -1 if first == 0xfeff else 1 if first == (0xfffe if size == 2 else 0xfffe0000) else 0; skip = size if byteorder else 0
        s, n = _partial(f"utf-{size * 8}-{'be' if byteorder > 0 else 'le'}", b[skip:], errors or "strict", final); return s, n + skip, byteorder
    return decode
utf_16_ex_decode, utf_32_ex_decode = _ex(2), _ex(4)
def utf_7_encode(s, errors=None): import _utf7; return _utf7.utf_7_encode(s, errors)
def utf_7_decode(b, errors=None, final=False): import _utf7; return _utf7.utf_7_decode(b, errors, final)
def readbuffer_encode(d, errors=None): d = d.encode() if isinstance(d, str) else _b(d); return d, len(d)
def unicode_escape_encode(s, errors=None):
    return "".join([{"\\": "\\\\", "\n": "\\n", "\r": "\\r", "\t": "\\t"}.get(c) or (c if " " <= c < "\x7f" else f"\\x{ord(c):02x}" if c < "\u0100" else f"\\u{ord(c):04x}" if c < "\U00010000" else f"\\U{ord(c):08x}") for c in s]).encode("ascii"), len(s)
def raw_unicode_escape_encode(s, errors=None): return "".join([c if c < "\u0100" else f"\\u{ord(c):04x}" if c < "\U00010000" else f"\\U{ord(c):08x}" for c in s]).encode("latin-1"), len(s)
_ESC = {"\n": "", "\\": "\\", "'": "'", '"': '"', "a": "\a", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v"}
def _odd(what, b):
    import warnings
    warnings.warn(f'{b}"\\{what}" is an invalid {"octal " * (len(what) > 1)}escape sequence. Such sequences will not work in the future. ', DeprecationWarning, stacklevel=2, skip_file_prefixes=("<impy>",))
def _unescape(b, errors, final, raw):
    s = b.decode("latin-1"); given = len(b); name = "rawunicodeescape" if raw else "unicodeescape"; n = len(s); o = []; i = 0; errors = errors or "strict"; odd = None
    while i < n:
        j = s.find("\\", i)
        if j < 0: o.append(s[i:]); i = n; break
        o.append(s[i:j]); i = j; c = s[i + 1:i + 2]; bad = None; e = i + 2
        if raw and not c and not final: break
        if raw and c not in ("u", "U"): o.append("\\"); i += 1; continue_ = c == "\\"; o.append("\\") if continue_ else None; i += continue_; continue
        if c == "":
            if not final: break
            bad = "\\ at end of string"; e = n
        elif c in _ESC: o.append(_ESC[c])
        elif "0" <= c <= "7":
            e = i + 1
            while e < min(n, i + 4) and "0" <= s[e] <= "7": e += 1
            v = int(s[i + 1:e], 8); o.append(chr(v))
            if v > 255: odd = odd or s[i + 1:e]
        elif c in "xuU":
            z = {"x": 2, "u": 4, "U": 8}[c]
            while e < min(n, i + 2 + z) and s[e] in "0123456789abcdefABCDEF": e += 1
            if e - i - 2 < z:
                if e == n and not final: break
                bad = "truncated " + {"x": "\\xXX", "u": "\\uXXXX", "U": "\\UXXXXXXXX"}[c] + " escape"
            else:
                v = int(s[i + 2:e], 16)
                if v > 0x10ffff: bad = "\\Uxxxxxxxx out of range" if raw else "illegal Unicode character"
                else: o.append(chr(v))
        elif c == "N":
            k = s.find("}", e) if s[e:e + 1] == "{" else -1
            if k < 0 and not final and s[e:e + 1] in ("", "{"): break
            bad = "malformed \\N character escape" if k < 0 else "unknown Unicode character name"; e = n if k < 0 else k + 1
        else: o.append("\\" + c); odd = odd or c
        if bad:
            r, now, e = _mend(errors, UnicodeDecodeError(name, b, i, e, bad)); o.append(r)
            if now is not b: b = now; s = b.decode("latin-1"); n = len(s)
        i = e
    if odd: _odd(odd, "")
    return "".join(o), (i if i < n else given)
def unicode_escape_decode(b, errors=None, final=True): return _unescape(b.encode("latin-1") if isinstance(b, str) else _b(b), errors, final, False)
def raw_unicode_escape_decode(b, errors=None, final=True): return _unescape(b.encode("latin-1") if isinstance(b, str) else _b(b), errors, final, True)
def escape_encode(b, errors=None):
    if not isinstance(b, bytes): raise TypeError(f"escape_encode() argument 1 must be bytes, not {type(b).__name__}")
    return repr(bytes(b))[2:-1].replace('"', '"').replace("'", "\\'").encode() if b"'" in b and b'"' not in b else repr(bytes(b))[2:-1].encode(), len(b)
def escape_decode(b, errors=None):
    s = (b if isinstance(b, str) else _b(b).decode("latin-1")); s = s.encode().decode("latin-1") if isinstance(b, str) else s; o = []; i = 0; n = len(s); odd = None
    while i < n:
        c = s[i]; i += 1
        if c != "\\": o.append(c); continue
        if i >= n: raise ValueError("Trailing \\ in string")
        c = s[i]; i += 1
        if c in _ESC: o.append(_ESC[c])
        elif "0" <= c <= "7":
            e = i
            while e < min(n, i + 2) and "0" <= s[e] <= "7": e += 1
            v = int(s[i - 1:e], 8); o.append(chr(v & 255))
            if v > 255: odd = odd or s[i - 1:e]
            i = e
        elif c == "x":
            h = s[i:i + 2]
            if len(h) == 2 and all(x in "0123456789abcdefABCDEF" for x in h): o.append(chr(int(h, 16))); i += 2
            elif errors in (None, "strict"): raise ValueError(f"invalid \\x escape at position {i - 2}")
            else:
                if errors == "replace": o.append("?")
                elif errors != "ignore": raise ValueError(f"decoding error; unknown error handling code: {errors}")
                i += bool(h) and h[0] in "0123456789abcdefABCDEF"
        elif c != "\n": o.append("\\" + c); odd = odd or c
    if odd: _odd(odd, "b")
    return "".join(o).encode("latin-1"), len(b)
def charmap_build(m): return {ord(c): i for i, c in enumerate(m) if c != "\ufffe"}
def charmap_encode(s, errors=None, mapping=None):
    if mapping is None: return s.encode("latin-1", errors or "strict"), len(s)
    o = bytearray(); i = 0; n = len(s)
    def one(c):
        try: v = mapping[ord(c)]
        except LookupError: return None
        if isinstance(v, int):
            if not 0 <= v < 256: raise TypeError("character mapping must be in range(256)")
            return bytes((v,))
        if v is not None and not isinstance(v, bytes): raise TypeError("character mapping must return integer, bytes or None, not " + type(v).__name__)
        return v
    while i < n:
        v = one(s[i])
        if v is not None: o += v; i += 1; continue
        e = i + 1
        while e < n and one(s[e]) is None: e += 1
        r, j = _other(UnicodeEncodeError("charmap", s, i, e, "character maps to <undefined>"), None, errors or "strict")
        if isinstance(r, bytes): o += r
        else:
            for c in r:
                v = one(c)
                if v is None: raise UnicodeEncodeError("charmap", s, i, e, "character maps to <undefined>")
                o += v
        i = j
    return bytes(o), n
def charmap_decode(b, errors=None, mapping=None):
    b = _b(b)
    if mapping is None: return b.decode("latin-1"), len(b)
    o = []; i = 0; given = len(b)
    while i < len(b):
        try: v = mapping[b[i]]
        except LookupError: v = None
        if isinstance(v, int):
            if not 0 <= v <= 0x10ffff: raise TypeError("character mapping must be in range(0x110000)")
            v = None if v == 0xfffe else chr(v)
        if v is None or v == "\ufffe": r, b, i = _mend(errors, UnicodeDecodeError("charmap", b, i, i + 1, "character maps to <undefined>")); o.append(r)
        elif not isinstance(v, str): raise TypeError("character mapping must return integer, None or str")
        else: o.append(v); i += 1
    return "".join(o), given
def register_error(name, f, /):
    if not isinstance(name, str): raise TypeError("register_error() argument 1 must be str, not " + type(name).__name__)
    if not callable(f): raise TypeError("handler must be callable")
    _errors[name] = f
def _unregister_error(name, /):
    if name in _handlers: raise ValueError(f"cannot un-register built-in error handler '{name}'")
    return _errors.pop(name, None) is not None
def lookup_error(name, /):
    f = _errors.get(name) or _handlers.get(name)
    if f is None: raise LookupError(f"unknown error handler name '{name}'")
    return f
def _want(e, *kinds):
    if not issubclass(type(e), kinds or (UnicodeEncodeError, UnicodeDecodeError, UnicodeTranslateError)): raise TypeError(f"don't know how to handle {type(e).__name__} in error callback")
    return e
def strict_errors(e, /):
    if not isinstance(e, Exception): raise TypeError("codec must pass exception instance")
    raise e
def ignore_errors(e, /): return "", _want(e).end
def _part(e):
    """Where the error begins and ends, both within the object."""
    o = e.object; w = bytes if isinstance(e, UnicodeDecodeError) else str
    if not isinstance(o, w): raise TypeError(f"UnicodeError 'object' attribute must be a {w.__name__}")
    n = len(o); a = min(max(e.start, 0), max(n - 1, 0)); return a, max(min(max(e.end, 1), n), a)
def replace_errors(e, /):
    a, b = _part(_want(e))
    return ("?" * (b - a) if isinstance(e, UnicodeEncodeError) else "\ufffd" if isinstance(e, UnicodeDecodeError) else "\ufffd" * (b - a)), b
def xmlcharrefreplace_errors(e, /): a, b = _part(_want(e, UnicodeEncodeError)); return "".join([f"&#{ord(c)};" for c in e.object[a:b]]), b
def backslashreplace_errors(e, /):
    a, b = _part(_want(e))
    if isinstance(e, UnicodeDecodeError): return "".join([f"\\x{c:02x}" for c in e.object[a:b]]), b
    return "".join([_escaped(c) for c in e.object[a:b]]), b
def _escaped(c): c = ord(c); return f"\\x{c:02x}" if c < 256 else f"\\u{c:04x}" if c < 65536 else f"\\U{c:08x}"
def namereplace_errors(e, /):
    import unicodedata
    a, b = _part(_want(e, UnicodeEncodeError)); return "".join([f"\\N{{{n}}}" if (n := unicodedata.name(c, None)) else _escaped(c) for c in e.object[a:b]]), b
def _surrogateescape(e, /):
    a, b = _part(_want(e, UnicodeEncodeError, UnicodeDecodeError))
    if isinstance(e, UnicodeEncodeError):
        s = e.object[a:b]
        if all("\udc80" <= c <= "\udcff" for c in s): return bytes([ord(c) - 0xdc00 for c in s]), b
        raise e
    r = ""
    for c in e.object[a:min(b, a + 4)]:
        if c < 128: break
        r += chr(0xdc00 + c)
    if r: return r, a + len(r)
    raise e
def _width(name):
    """How many bytes a unit has in this encoding, and in which order; None if it is none of the Unicode ones."""
    import sys
    n = name.lower().replace("_", "-"); n = n[:-3] + n[-2:] if n[-3:] in ("-le", "-be") else n; n = n.replace("-", "", 1)
    if n in ("utf8", "cputf8"): return 3, ""
    w = {"utf16": 2, "utf32": 4}.get(n[:5]); o = {"": sys.byteorder, "le": "little", "be": "big"}.get(n[5:])
    return (w, o) if w and o else None
def _surrogatepass(e, /):
    a, b = _part(_want(e, UnicodeEncodeError, UnicodeDecodeError)); w = _width(e.encoding)
    if w is None: raise e
    n, o = w
    if isinstance(e, UnicodeEncodeError):
        if not all("\ud800" <= c <= "\udfff" for c in e.object[a:b]): raise e
        return b"".join([bytes((0xe0 | ord(c) >> 12, 0x80 | ord(c) >> 6 & 63, 0x80 | ord(c) & 63)) if n == 3 else ord(c).to_bytes(n, o) for c in e.object[a:b]]), b
    c = e.object[a:a + n]; v = 0
    if len(c) == n: v = ((c[0] & 15) << 12 | (c[1] & 63) << 6 | c[2] & 63 if c[0] & 0xf0 == 0xe0 and c[1] & 0xc0 == c[2] & 0xc0 == 0x80 else 0) if n == 3 else int.from_bytes(c, o)
    if not 0xd800 <= v <= 0xdfff: raise e
    return chr(v), a + n
def _mend(errors, e):
    """What a handler gives for an error in decoding: the text, the bytes to go on with and where in them."""
    r = lookup_error(errors or "strict")(e)
    if type(r) is not tuple or len(r) != 2 or not isinstance(r[0], str) or not isinstance(r[1], int): raise TypeError("decoding error handler must return (str, int) tuple")
    b = e.object
    if not isinstance(b, bytes): raise TypeError("exception attribute 'object' must be bytes")
    i = r[1] + len(b) if r[1] < 0 else r[1]
    if not 0 <= i <= len(b): raise IndexError(f"position {r[1]} from error handler out of bounds")
    return r[0], b, i
_handlers = {"strict": strict_errors, "ignore": ignore_errors, "replace": replace_errors, "xmlcharrefreplace": xmlcharrefreplace_errors, "backslashreplace": backslashreplace_errors, "namereplace": namereplace_errors, "surrogateescape": _surrogateescape, "surrogatepass": _surrogatepass}
def _other(o, how, errors):
    """`str.encode` and `bytes.decode` with an encoding that they do not know themselves."""
    if how is None:  # what to do about an error: the text and where to go on
        r = lookup_error(errors)(o); w = isinstance(o, UnicodeEncodeError)
        if type(r) is not tuple or len(r) != 2 or not isinstance(r[0], (str, bytes) if w else str) or not isinstance(r[1], int): raise TypeError("encoding error handler must return (str/bytes, int) tuple" if w else "decoding error handler must return (str, int) tuple")
        t, i = r; n = len(o.object)
        if i < 0: i += n
        if not 0 <= i <= n: raise IndexError(f"position {r[1]} from error handler out of bounds")
        return t if type(t) in (str, bytes) else (bytes(t) if isinstance(t, bytes) else str.__str__(t)), int(i)
    enc, way = how; c = lookup(enc)
    if not getattr(c, "_is_text_encoding", True): raise LookupError(f"'{enc}' is not a text encoding; use codecs.{'encode' if way else 'decode'}() to handle arbitrary codecs")
    r = _run(c, "encoding" if way else "decoding", enc, o, None if errors == "strict" else errors)
    if not isinstance(r, tuple) or len(r) != 2: raise TypeError(f"{'encoder' if way else 'decoder'} must return a tuple (object, integer)")
    if not isinstance(r[0], bytes if way else str): raise TypeError(f"'{enc}' {'encoder' if way else 'decoder'} returned '{type(r[0]).__name__}' instead of '{'bytes' if way else 'str'}'; use codecs.{'encode' if way else 'decode'}() to {'encode' if way else 'decode'} to arbitrary types")
    return r[0]
_rt.codec_hook(_other)
