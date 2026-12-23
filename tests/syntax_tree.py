#!/usr/bin/env python3
"""Compare the syntax trees of the Loup compiler (`impy ast FILE...`) with CPython's `ast`. Needs Python 3.15.
usage: syntax_tree.py IMPY DIR_OR_FILE... [--jobs N]   (run with -I on downloaded files; they are only parsed)"""
import ast, pathlib, struct, subprocess, sys, warnings, concurrent.futures as cf
warnings.simplefilter("ignore"); sys.setrecursionlimit(20000)
SKIP = {"type_comment", "kind", "type_ignores", "str"}
def q(b): return '"' + "".join(chr(c) if chr(c).isascii() and (chr(c).isalnum() or c in b"_ .") else "\\" + chr(65 + c // 16) + chr(65 + c % 16) for c in b) + '"'
def const(v):
    if v is None or v is True or v is False or v is Ellipsis: return "Ellipsis" if v is Ellipsis else str(v)
    if isinstance(v, int): return str(v)
    if isinstance(v, float): return str(struct.unpack("<q", struct.pack("<d", v))[0]) + "f"
    if isinstance(v, complex): return const(v.imag)[:-1] + "j"
    if isinstance(v, bytes): return "b" + q("".join(map(chr, v)).encode())
    # the parser writes a surrogate as two characters
    return q("".join("\U0010ffff" + chr(0x10F000 + ord(c) - 0xD800) if 0xD800 <= ord(c) < 0xE000 else c for c in v).encode())
def d(n):
    if isinstance(n, list): return "[" + " ".join(map(d, n)) + "]"
    if isinstance(n, ast.Constant): return f"(Constant {const(n.value)})"
    if isinstance(n, ast.MatchSingleton): return f"(MatchSingleton {const(n.value)})"
    if isinstance(n, ast.AST):
        f = [d(getattr(n, k)) for k in n._fields if k not in SKIP]
        return "(" + " ".join([type(n).__name__] + f) + ")"
    return "-" if n is None else str(int(n)) if isinstance(n, (int, bool)) else q(n.encode())
def one(p):
    src = p.read_bytes()
    try: want = [d(s) for s in ast.parse(src).body]
    except (SyntaxError, ValueError, RecursionError): return None
    r = subprocess.run([IMPY, "ast", str(p)], capture_output=True)
    got = r.stdout.decode(errors="replace").split("\n")[:-1]
    if got == want: return True
    for i, (a, b) in enumerate(zip(want, got)):
        if a != b:
            j = next((j for j, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            return f"{p}: statement {i}\n  cpython {a[max(0, j - 60):j + 100]}\n  impy    {b[max(0, j - 60):j + 100]}"
    return f"{p}: {len(want)} statements, impy {len(got)}: {r.stderr.decode()[-200:]}"
if __name__ == "__main__":
    a = sys.argv[1:]; jobs = 2
    if "--jobs" in a: i = a.index("--jobs"); jobs = int(a[i + 1]); del a[i:i + 2]
    IMPY = a[0]; files = []
    for x in a[1:]: x = pathlib.Path(x); files += sorted(x.rglob("*.py")) if x.is_dir() else [x]
    same = bad = skipped = 0
    with cf.ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(one, files):
            if r is None: skipped += 1
            elif r is True: same += 1
            else:
                bad += 1
                if bad <= 20: print(r)
    print(f"{same} trees equal, {bad} different, {skipped} not accepted by CPython"); sys.exit(bad > 0)
