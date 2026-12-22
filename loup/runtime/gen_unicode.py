"""Write unidata.lpfree, the character tables of the runtime, from the Unicode data of the Python running this.

    python3.15 gen_unicode.py > unidata.lpfree

A table is a string of numbers in base 32, lowest digit first, one character per digit: 48 + digit, plus 32 when
more digits follow (`~` stands for the backslash that would give). Sets are pairs (gap since the last range,
length). Case mappings are (gap, count, step, zigzag difference); those to several characters are
(gap, count, characters).
"""
import sys

N = 0x110000
SETS = {
    "alpha": str.isalpha, "numeric": str.isnumeric, "digit": str.isdigit, "decimal": str.isdecimal, "space": str.isspace,
    "upper": str.isupper, "lower": str.islower, "title": lambda c: c.istitle() and not c.isupper(), "hidden": lambda c: not c.isprintable(),
    "idstart": str.isidentifier, "idmore": lambda c: ("a" + c).isidentifier() and not c.isidentifier(),
}
chars = [chr(i) if not 0xD800 <= i < 0xE000 else None for i in range(N)]


def num(n):
    out = ""
    while True:
        d = n & 31
        n >>= 5
        c = chr(48 + d + (32 if n else 0))
        out += "~" if c == "\\" else c
        if not n:
            return out


def ranges(test):
    out, last, i = "", 0, 0
    member = [c is not None and test(c) for c in chars] + [False]
    while i < N:
        if member[i]:
            j = i
            while member[j]:
                j += 1
            out += num(i - last) + num(j - i)
            last = i = j
        else:
            i += 1
    return out


def mapping(pairs):
    one = [(a, ord(b)) for a, b in pairs if len(b) == 1]
    many = [(a, b) for a, b in pairs if len(b) > 1]
    runs = []
    for a, b in one:
        if runs:
            r = runs[-1]
            if r[3] == b - a and (r[1] == 1 and a - r[0] in (1, 2) or r[1] > 1 and a == r[0] + r[1] * r[2]):
                if r[1] == 1:
                    r[2] = a - r[0]
                r[1] += 1
                continue
        runs.append([a, 1, 1, b - a])
    out, last = "", 0
    for a, n, step, d in runs:
        out += num(a - last) + num(n) + num(step) + num(d * 2 if d >= 0 else -d * 2 - 1)
        last = a
    more, last = "", 0
    for a, b in many:
        more += num(a - last) + num(len(b)) + "".join(num(ord(c)) for c in b)
        last = a
    return out, more


def main():
    tables = {name: ranges(test) for name, test in SETS.items()}
    maps = {
        "to_upper": [(i, c.upper()) for i, c in enumerate(chars) if c and c.upper() != c],
        "to_lower": [(i, c.lower()) for i, c in enumerate(chars) if c and c.lower() != c],
        "to_title": [(i, c.title()) for i, c in enumerate(chars) if c and c.title() != c.upper()],
        "to_fold": [(i, c.casefold()) for i, c in enumerate(chars) if c and c.casefold() != c.lower()],
    }
    for name, pairs in maps.items():
        tables[name], tables[name + "_more"] = mapping(pairs)
    print("@mode(freestanding)\n# Character tables for unicode.lpfree. Written by gen_unicode.py from Unicode %s; do not edit." % __import__("unicodedata").unidata_version)
    for name, text in tables.items():
        print("\npub func table_%s(): string {\n    return \"%s\";\n}" % (name, text))
    print(sum(map(len, tables.values())), file=sys.stderr)


main()
