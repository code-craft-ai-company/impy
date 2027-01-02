#!/usr/bin/env python3
"""Checks that `impy` runs a kept program only while nothing it was made from has changed.  usage: cache.py [IMPY]"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

impy = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "build/impy")
bad = 0

def check(what, got, want):
    global bad
    if got != want: bad += 1
    print("ok  " if got == want else "FAIL", what, "" if got == want else f"\n  got  {got!r}\n  want {want!r}")

def run(*a, cwd=None, stdin="", **env):
    e = {k: v for k, v in os.environ.items() if k not in ("IMPY_CACHE", "XDG_CACHE_HOME", "SUDO_UID")}
    r = subprocess.run([impy, *a], cwd=cwd or work, input=stdin, capture_output=True, text=True, env={**e, "IMPY_CACHE": str(kept), **env})
    return r.stdout + r.stderr

def programs(d=None): return {p.name for p in (d or kept).glob("*.wasm")}

def same(what, want, *a, **k):
    "It runs, and nothing new is kept."
    before = programs(); check(what, (run(*a, **k), programs() - before), (want, set()))

def new(what, want, *a, **k):
    "It runs, and was compiled anew."
    before = programs(); check(what, (run(*a, **k), len(programs() - before)), (want, 1))

with tempfile.TemporaryDirectory() as t:
    top = Path(t).resolve(); work = top / "work"; kept = top / "kept"; work.mkdir()
    def w(name, text): p = work / name; p.parent.mkdir(exist_ok=True, parents=True); p.write_text(text, encoding="utf-8", newline="")
    w("a.py", "import sys, m\nprint(m.x, sys.argv)\n"); w("m.py", "x = 1\n")
    new("first run", "1 ['a.py']\n", "a.py")
    check("the directory is private", kept.stat().st_mode & 0o777, 0o700)
    same("second run", "1 ['a.py']\n", "a.py")
    same("other arguments", "1 ['a.py', 'x y', '', 'é', \"'\\n\"]\n", "a.py", "x y", "", "é", "'\n")
    same("very many arguments", "1 " + repr(["a.py"] + ["abcdefgh"] * 5000) + "\n", "a.py", *["abcdefgh"] * 5000)
    # changes that leave size and time as they were
    s = (work / "m.py").stat(); w("m.py", "x = 2\n"); os.utime(work / "m.py", ns=(s.st_atime_ns, s.st_mtime_ns))
    new("a module changed", "2 ['a.py']\n", "a.py")
    w("m.py", "x = 2\n"); same("a module written again as it was", "2 ['a.py']\n", "a.py")
    w("a.py", "import sys, m\nprint(m.x, sys.argc if 0 else 'new')\n"); new("the script changed", "2 new\n", "a.py")
    w("m/__init__.py", "x = 3\n"); new("a package that goes before the module", "3 new\n", "a.py")
    os.remove(work / "m/__init__.py"); new("the package is gone, its directory is not", "2 new\n", "a.py")
    os.remove(work / "m.py"); w("m/n.py", ""); out = run("a.py")
    check("the module is gone, the directory is a package", "has no attribute 'x'" in out, True)
    os.remove(work / "m/n.py"); check("no module at all", "No module named 'm'" in run("a.py"), True)
    w("m.py", "x = 4\n"); new("the module is back", "4 new\n", "a.py")
    w("lib.py", "import textwrap; print(textwrap.dedent(' a'))\n"); new("a library module", "a\n", "lib.py")
    w("textwrap.py", "def dedent(s): return 'mine'\n"); new("a module of the same name as one in the library", "mine\n", "lib.py")
    os.remove(work / "textwrap.py"); new("and without it again", "a\n", "lib.py")
    w("p/__init__.py", ""); w("p/q.py", "x = 1"); w("pk.py", "from p import q\nimport p.q\nprint(q.x)\n"); new("a submodule", "1\n", "pk.py")
    w("p/q.py", "x = 5"); new("a submodule changed", "5\n", "pk.py")
    w("late.py", "try: import soon\nexcept ImportError: print('not yet')\n"); new("a module that is missing", "not yet\n", "late.py")
    same("still missing", "not yet\n", "late.py"); w("soon.py", "print('now')\n"); new("not missing any more", "now\n", "late.py")
    # the command
    w("one/k.py", "v = 1"); w("two/k.py", "v = 2"); w("k_.py", "import k; print(k.v)")
    new("a search directory", "1\n", "-p", "one", "k_.py"); new("another", "2\n", "-p", "two", "k_.py"); same("the first again", "1\n", "-p", "one", "k_.py")
    w("two/k_.py", "import k; print('two', k.v)"); new("the same name in another directory", "two 2\n", "k_.py", cwd=work / "two")
    w("two/w.py", "print(__file__)"); new("a relative name", str(work / "two/w.py") + "\n", "two/w.py"); same("the same file by another name", str(work / "two/w.py") + "\n", str(work / "two/w.py"))
    new("-c", "1 ['-c', 'z']\n", "-c", "import sys; print(1, sys.argv)", "z"); new("other code", "2\n", "-c", "print(2)"); same("-c again", "2\n", "-c", "print(2)")
    new("standard input", "7\n", "-", stdin="print(7)\n"); same("standard input again", "7\n", "-", stdin="print(7)\n"); new("other input", "8\n", "-", stdin="print(8)\n")
    w("in.py", "print(input(), input())"); new("a program that reads", "a b\n", "in.py", stdin="a\nb\n"); same("and reads other things", "c d\n", "in.py", stdin="c\nd\n")
    w("deep.py", "x = " + "(" * 900 + "1" + ")" * 900 + "\nprint(x)\n"); a = run("deep.py"); check("deep nesting, twice", run("deep.py"), a)
    w("e.py", "1 +\n"); check("a syntax error, twice", (run("e.py"), "SyntaxError" in run("e.py")), (run("e.py"), True))
    # encodings
    (work / "l.py").write_bytes(b"# coding: latin-1\nprint('\xe9')\n"); new("Latin-1", "é\n", "l.py"); (work / "l.py").write_bytes(b"# coding: latin-1\nprint('\xe8')\n"); new("Latin-1, changed", "è\n", "l.py")
    (work / "lm.py").write_bytes(b"# coding: latin-1\nx = '\xe9'\n"); w("li.py", "import lm; print(lm.x)")
    check("a Latin-1 module", run("li.py"), "é\n"); (work / "lm.py").write_bytes(b"# coding: latin-1\nx = '\xe8'\n"); check("a Latin-1 module, changed", run("li.py"), "è\n")
    w("nl\nx.py", "x = 6\n"); w("n.py", "print(9)"); new("a line break in a name", "9\n", "-p", "a\nb", "n.py"); w("a\nb/k.py", "v = 'nl'"); check("a line break in a directory", run("-p", "a\nb", "k_.py"), "nl\n")
    # damage
    w("d.py", "print('d')"); new("before the damage", "d\n", "d.py")
    def mine(): return next(p for p in kept.glob("*.txt") if f"\n{work / 'd.py'}\n" in p.read_text(encoding="utf-8"))
    good = mine().read_text(encoding="utf-8"); wasm = kept / good.split()[0]
    for what, text in ("empty", ""), ("cut", good[:-3]), ("no size", good.replace(" ", " x", 1)), ("another program", good.replace("print('d')", "print('D')")), ("no line", "\n\n"), ("not a path", good.replace("\n\n", "\nfile\n\n", 1)):
        mine_ = kept / (wasm.name.rsplit("-", 2)[0] + ".txt"); mine_.write_text(text, encoding="utf-8"); check(f"description: {what}", run("d.py"), "d\n")
    mine().write_bytes(b"\xff\xfe\n\n"); check("description: not text", run("d.py"), "d\n")
    wasm = kept / mine().read_text(encoding="utf-8").split()[0]; os.truncate(wasm, 1000); new("a program cut short", "d\n", "d.py")
    os.remove(kept / mine().read_text(encoding="utf-8").split()[0]); new("a program that is gone", "d\n", "d.py")
    check("one program for each description", len(programs()), len(list(kept.glob("*.txt"))))
    check("nothing left over", [p.name for p in kept.iterdir() if p.suffix not in (".txt", ".wasm", ".image")], [])
    # the library part, which the next compilation of the same script takes over (image.loup)
    def images(): return {(p.name, p.stat().st_ino) for p in kept.glob("*.image")}
    def over(what, want, text, name="i.py", took=True):
        "The script gets a new text. It runs, as it does without the library part, and took that over or made it anew."
        w(name, text); before = images(); got = run(name); alike = program() == scratch(name); check(what, (got, before == images(), alike), (want, took, True))
    def program(): return max(kept.glob("*.wasm"), key=lambda p: p.stat().st_mtime_ns).read_bytes()
    def scratch(name):
        d = top / "scratch"; run(name, IMPY_CACHE=str(d)); b = next(d.glob("*.wasm")).read_bytes()
        for p in d.iterdir(): p.unlink()
        return b
    head = "import textwrap, im\n"; w("im.py", "y = 1\n")
    over("a script with a library", "a1\n", head + "print(textwrap.dedent(' a') + str(im.y))\n", took=False)
    over("another number", "a2\n", head + "print(textwrap.dedent(' a') + str(im.y + 1))\n")
    over("a new name", "b1\n", head + "zzz = ' b'\nprint(textwrap.dedent(zzz) + str(im.y))\n")
    w("im.py", "y = 5\n"); over("a module of its own changed too", "b5\n", head + "print(textwrap.dedent(' b') + str(im.y))\n")
    w("im.py", "y = 6\ndef more(): return y\n"); over("only that module", "b6\n", head + "print(textwrap.dedent(' b') + str(im.y))\n")
    over("a name that needs more of the library", "a\nb\n", head + "print(textwrap.fill('a b', 1))\n", took=False)
    over("one more import", "a\nb\n1\n", head + "import json\nprint(textwrap.fill('a b', 1)); print(json.dumps(1))\n", took=False)
    over("the imports in another order", "a\nb\n1\n", "import json\n" + head + "print(textwrap.fill('a b', 1)); print(json.dumps(1))\n")
    w("re.py", "raise ImportError('mine')\n"); w("i.py", (work / "i.py").read_text() + "# 1\n"); check("a module that the library imports", "ImportError: mine" in run("i.py"), True)
    os.remove(work / "re.py"); over("and without it again", "a\nb\n1\n", (work / "i.py").read_text() + "# 2\n")
    picture = next(p for p in kept.glob("*.image") if f"\n{work / 'i.py'}".encode() in p.read_bytes()); good = picture.read_bytes(); n = 2
    for what, b in ("empty", b""), ("cut", good[:-1]), ("cut in the middle", good[:len(good) // 2]), ("for other imports", good.replace(b"json import", b"jsom import", 1)), ("longer", good + b"M"), ("of numbers too large", good[:3000] + b"\xff" * 3000 + good[6000:]):
        picture.write_bytes(b); n += 1; over(f"library part: {what}", "a\nb\n1\n", (work / "i.py").read_text() + f"# {n}\n", took=False)
        check("it is whole again", picture.read_bytes() == good, True)
    # many at once, while the module changes
    w("many.py", "import mm; print(mm.x)"); w("mm.py", "x = 0")
    with ThreadPoolExecutor(8) as pool: check("eight at once", {*pool.map(lambda i: run("many.py"), range(24))}, {"0\n"})
    same("and then", "0\n", "many.py")
    # the limit
    (kept / "other").write_text("mine"); big = kept / "1-1-1-1.wasm"; big.touch(); os.truncate(big, 200 << 20); os.utime(big, (1, 1)); n = len(programs())
    check("a full cache", (run("-c", "print('full')"), big.exists(), len(programs()), (kept / "other").read_text()), ("full\n", False, n, "mine"))
    # where it is
    before = programs(); check("off", (run("-c", "print('off')", "x", IMPY_CACHE="off"), programs() - before), ("off\n", set()))
    check("a relative directory", run("-c", "print('rel')", IMPY_CACHE="here"), "rel\nimpy: IMPY_CACHE is neither `off` nor an absolute path; nothing is kept\n")
    check("a directory that cannot be made", run("-c", "print('no')", IMPY_CACHE="/proc/none/x"), "no\n")
    shut = top / "file"; shut.write_text(""); check("a file in its place", (run("-c", "print('file')", IMPY_CACHE=str(shut)), shut.read_text()), ("file\n", ""))
    check("XDG_CACHE_HOME", (run("-c", "print('x')", IMPY_CACHE="", XDG_CACHE_HOME=str(top / "xdg")), len(programs(top / "xdg/impy"))), ("x\n", 1))
    check("HOME", (run("-c", "print('h')", IMPY_CACHE="", HOME=str(top / "home")), len(programs(top / "home/.cache/impy"))), ("h\n", 1))
    if os.getuid() == 0: # root may do anything, so another user has to try
        theirs = top / "theirs"; theirs.mkdir(); theirs.chmod(0o777); top.chmod(0o755)
        try: r = subprocess.run([impy, "-c", "print('t')"], cwd="/", user=12345, group=12345, extra_groups=[], capture_output=True, text=True, env={**os.environ, "IMPY_CACHE": str(theirs), "LOUP_WASM_CACHE": "off"}).stdout
        except PermissionError: r = None
        if r is None: print("skip a directory of someone else: another user cannot run impy here")
        else: check("a directory of someone else", (r, programs(theirs)), ("t\n", set()))
    # what `impy build` writes keeps its own arguments
    r = run("build", "a.py", "-o", "a.wasm"); w("ab.py", "import sys; print(sys.argv)"); r += run("build", "ab.py", "-o", "ab.wasm"); launcher = os.environ.get("IMPY_LOUP", "loup-launcher")
    check("a built program", r + subprocess.run([launcher, "--run-bare", work / "ab.wasm"], capture_output=True, text=True).stdout, "['ab.py']\n")
print("all ok" if not bad else f"{bad} failed"); sys.exit(bad != 0)
