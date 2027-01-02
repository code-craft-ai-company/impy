import _rt
def formatter_field_name_split(s):
    import re
    m = re.match(r"[^.\[]*", s); head = m.group(); rest = s[m.end():]
    def parts():
        i = 0
        while i < len(rest):
            if rest[i] == ".":
                j = min([x for x in (rest.find(".", i + 1), rest.find("[", i + 1)) if x >= 0], default=len(rest)); a = rest[i + 1:j]
                if not a: raise ValueError("Empty attribute in format string")
                yield True, a; i = j
            elif rest[i] == "[":
                j = rest.find("]", i)
                if j < 0: raise ValueError("Missing ']' in format string")
                a = rest[i + 1:j]
                if not a: raise ValueError("Empty attribute in format string")
                yield False, int(a) if a.isdecimal() else a; i = j + 1
                if i < len(rest) and rest[i] not in ".[": raise ValueError("Only '.' or '[' may follow ']' in format field specifier")
            else: raise ValueError("Only '.' or '[' may follow ']' in format field specifier")
    return int(head) if head.isdecimal() else head, parts()
def formatter_parser(s, /):
    if not isinstance(s, str): raise TypeError(f"expected str, got {type(s).__name__}")
    return _parts(s)
def _parts(s):
    i = 0; n = len(s); lit = ""
    while i < n:
        c = s[i]
        if c == "{" or c == "}":
            if s[i + 1:i + 2] == c: yield lit + c, None, None, None; lit = ""; i += 2; continue
            if c == "}": raise ValueError("Single '}' encountered in format string")
            if i + 1 >= n: raise ValueError("Single '{' encountered in format string")
            i += 1; j = i; deep = 0; brackets = False
            while i < n:
                c = s[i]
                if c == "[" and not deep: brackets = True
                elif c == "]": brackets = False
                elif c == "{" and not brackets: deep += 1
                elif c == "}" and not brackets:
                    if not deep: break
                    deep -= 1
                i += 1
            if i >= n: raise ValueError("expected '}' before end of string")
            f = s[j:i]; i += 1; k = 0; br = False
            while k < len(f) and (br or f[k] not in ":!"):
                if f[k] == "[": br = True
                elif f[k] == "]": br = False
                elif f[k] == "{": raise ValueError("unexpected '{' in field name")
                k += 1
            name = f[:k]; conv = None; spec = ""
            if f[k:k + 1] == "!":
                if k + 1 >= len(f): raise ValueError("end of string while looking for conversion specifier" if False else "unmatched '{' in format spec" if False else "end of string while looking for conversion specifier")
                conv = f[k + 1]; k += 2
                if k < len(f) and f[k] != ":": raise ValueError("expected ':' after conversion specifier")
            if f[k:k + 1] == ":": spec = f[k + 1:]
            yield lit, name, spec, conv; lit = ""
        else:
            j = i
            while j < n and s[j] not in "{}": j += 1
            lit += s[i:j]; i = j
    if lit: yield lit, None, None, None
