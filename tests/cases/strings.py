s = "Hello, Wörld! ☃ 𝄞"
print(len(s), s[0], s[-1], s[7:12], s[::-1], s.upper(), s.lower(), s.swapcase(), s.title(), s.casefold())
print(repr(s), ascii(s), s.encode(), s.encode().decode() == s, s.encode('utf-16-le')[:4], "abc".encode('ascii'), 'é'.encode('latin-1'))
print(repr("it's"), repr('say "hi"'), repr("both ' \""), repr("\n\t\r\\\x00\x7f\x80\xa0\u2028"), "\N{SNOWMAN}", "\u0041\x41\101")
print("a,b,,c".split(","), "  a b  c ".split(), "a,b,c".split(",", 1), "a,b,c".rsplit(",", 1), "a\nb\r\nc".splitlines(), "a\nb\n".splitlines(True), "".split(), "".split(","), "abcabc".partition("c"), "abcabc".rpartition("c"), "x".partition("y"))
print("abc".find("c"), "abc".find("z"), "abcabc".rfind("b"), "abc".index("b"), "aaa".count("a"), "aaa".count("aa"), "abc".count(""), "abc".replace("b","XX"), "aaa".replace("a","b",2), "abc".replace("","-"))
print("abc".startswith("ab"), "abc".startswith(("x","a")), "abc".endswith("bc"), "abc".startswith("b",1), "  x ".strip()+"|", "xxaxx".strip("x"), "xxaxx".lstrip("x"), "xxaxx".rstrip("x"), "abc".removeprefix("a"), "abc".removesuffix("c"))
print("abc".center(9,"*"), "abc".ljust(5)+"|", "abc".rjust(5), "42".zfill(5), "-42".zfill(5), "a\tb".expandtabs(4), "-".join(["a","b"]), "".join(str(i) for i in range(5)))
print("abc".isalpha(), "123".isdigit(), "a1".isalnum(), " ".isspace(), "Abc".istitle(), "abc".islower(), "ABC".isupper(), "a_1".isidentifier(), "1a".isidentifier(), "".isalpha(), "²".isdigit(), "²".isdecimal(), "½".isnumeric(), "abc".isascii(), "\n".isprintable())
print("%s %d %5.2f %x %r %% %c %-5s| %05d %+d %e %s" % ("a", 5, 3.14159, 255, "q", "z", "ab", 42, 7, 12345.678, [1]), "%(a)s %(b)03d" % {"a":1,"b":2}, "%s" % None, "%s %s" % (1, 2), "%.3s|%*d" % ("abcdef", 6, 3))
print("{} {} {0}".format(1,2) if 0 else "{0} {1} {0}".format(1,2), "{a} {b[0]} {c.real} {!r:>5}".format("x", a=1, b=[2], c=3), "{:>{w}}".format("a", w=4), "{{}}".format(), "{:%}".format(.5))
name, w, x = "bob", 10, 3.14159
print(f"{name!r:>{w}} {name=} {x=:.2f} {x!s} {'nested ' + f'{name}'} {{}} {w:#x} {name:_^9} { {'a':1}['a'] } {(lambda q: q*2)(3)} {x = }")
print(f"{'a' if w else 'b'}{name[0]}" f"{1}" "z", rf"\d{w}", F"{'"'}", f'''{
    w  # comment
}''')
print("abc" < "abd", "a" < "B", "a" in "abc", "" in "", "ab"*3, 0*"a", "a" "b", max("hello"), sorted("hello"), hash("abc")==hash("abc"), "a" == "a", "a" != "b")
print(str.maketrans("ab","xy","c"), "abcab".translate(str.maketrans("ab","xy","c")), "abc".translate({97:None, 98:"ZZ"}))
print(chr(9731), ord("☃"), [ord(c) for c in "aé☃𝄞"], "é" == "e\u0301", "ß".upper(), "İ".lower(), "ŉ".upper(), "Σ".lower(), "ΑΣ".lower())
for f in (lambda: "abc"[5], lambda: "abc".index("z"), lambda: "a"*"b", lambda: "%d" % "a", lambda: "%s %s" % 1, lambda: "%s" % (1,2), lambda: "{}".format(), lambda: "{a}".format(), lambda: "a".join([1]), lambda: "abc"["a"], lambda: chr(-1), lambda: ord("ab"), lambda: "é".encode("ascii"), lambda: b"\xff".decode(), lambda: f"{1:q}", lambda: f"{'a':d}", lambda: "x".foo, lambda: "a" in 5, lambda: 5 in "a"):
    try: print(f())
    except Exception as e: print(type(e).__name__, "|", e)
b = b"hello\x00\xff"; ba = bytearray(b"abc")
print(b, b[0], b[1:3], b.hex(), bytes.fromhex("0a ff"), list(b), b"a" in b, b"h" + b"i", b.find(b"l"), b.split(b"l"), b.upper(), bytes(3), bytes([1,2]), b"%d" % 5, b"a" < b"b", hash(b"a")==hash(b"a"), b"x".join([b"1", b"2"]))
ba.append(100); ba += b"ef"; ba[0] = 65; del ba[1]; ba.extend([1]); print(ba, len(ba), bytes(ba), ba == b"Acdef\x01", ba.pop(), ba)
m = memoryview(b"abcdef"); print(m[1], bytes(m[1:4]), len(m), m.tolist())
print("a\\b", r"a\b", b"\x41", "tab\there", """tri
ple""", 'cont\
inued')
print("%s" % "x" * 3, "ab" "cd"[1], str(b"abc"), str(b"abc", "utf-8"), str(), repr(str), str(object)[:7])
