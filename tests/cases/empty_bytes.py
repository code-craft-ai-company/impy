import array, re
for p in (r"", r"\b", r"\B", r"^$", r"a*", r"(a)?"):
    for s in ("", b"", bytearray(), array.array("i"), "a", b"a"):
        q = p if isinstance(s, str) else p.encode()
        r = re.compile(q)
        print(p, type(s).__name__, r.search(s) and r.search(s).span(), r.fullmatch(s) is None, r.sub("x" if isinstance(s, str) else b"x", s), r.split(s), r.findall(s))
