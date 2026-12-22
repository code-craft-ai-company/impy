whitespace = " \t\n\r\v\f"; ascii_lowercase = "abcdefghijklmnopqrstuvwxyz"; ascii_uppercase = ascii_lowercase.upper(); ascii_letters = ascii_lowercase + ascii_uppercase; digits = "0123456789"; hexdigits = digits + "abcdefABCDEF"; octdigits = "01234567"; punctuation = r"""!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~"""; printable = digits + ascii_letters + punctuation + whitespace
def capwords(s, sep=None): return (sep or " ").join(map(str.capitalize, s.split(sep)))
class Template:
    delimiter = "$"
    def __init__(self, t): self.template = t
    def _sub(self, m, safe):
        o = []; t = self.template; i = 0
        while i < len(t):
            if t[i] != "$": o.append(t[i]); i += 1; continue
            if t[i+1:i+2] == "$": o.append("$"); i += 2; continue
            b = t[i+1:i+2] == "{"; j = s = i + 1 + b
            while j < len(t) and (t[j].isascii() and t[j].isalnum() or t[j] == "_"): j += 1
            n = t[s:j]; e = j + b
            if not n.isidentifier() or b and t[j:j+1] != "}":
                if safe: o.append("$"); i += 1; continue
                raise ValueError(f"Invalid placeholder in string: line {t.count(chr(10), 0, i) + 1}, col {i - t.rfind(chr(10), 0, i)}")
            if safe and n not in m: o.append(t[i:e])
            else: o.append(str(m[n]))
            i = e
        return "".join(o)
    def substitute(self, m={}, /, **k): return self._sub({**m, **k}, False)
    def safe_substitute(self, m={}, /, **k): return self._sub({**m, **k}, True)
