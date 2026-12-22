"""Run every tests/cases/*.py under CPython and Impy and compare stdout, exit code and the last
stderr line.   usage: python3.15 tests/differential.py IMPY [name-substring...]"""
import os, sys, subprocess, pathlib, difflib, time
from concurrent.futures import ThreadPoolExecutor
import os
LINES = int(os.environ.get("LINES_SHOWN", 14))
impy, pats = sys.argv[1], sys.argv[2:]
if subprocess.run([impy, "-c", "print(1)"], capture_output=True).stdout != b"1\n": sys.exit("impy does not run: is IMPY_LOUP set?")
here = pathlib.Path(__file__).parent / "cases"
cases = [p for p in sorted(here.glob("*.py")) if not pats or any(x in p.name for x in pats)]
def go(cmd, p):
    inp = p.with_suffix(".in"); inp = inp.read_text() if inp.exists() else ""
    t = time.time()
    try: r = subprocess.run([*cmd, p.name, "a1", "b 2"], input=inp, capture_output=True, text=True, timeout=60, cwd=here, env={**os.environ, "IMPY_CASE_VAR": "caf\u00e9"})
    except subprocess.TimeoutExpired: return ("TIMEOUT", -1, ""), 60
    return (r.stdout, r.returncode, r.stderr.strip().split("\n")[-1]), time.time() - t
def one(p): return p, go([sys.executable, "-I", "-W", "ignore"], p), go([impy], p)
bad = 0
with ThreadPoolExecutor(3) as ex:
    for p, (a, ta), (b, tb) in ex.map(one, cases):
        ok = a == b; bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {p.name}  ({len(a[0].splitlines())} lines, impy {tb:.2f}s)")
        if not ok:
            for l in list(difflib.unified_diff(a[0].splitlines(), b[0].splitlines(), "cpython", "impy", lineterm="", n=0))[2:2 + LINES]: print("    ", l[:300])
            if a[1:] != b[1:]: print("     exit/stderr:", a[1], a[2][:150], "vs", b[1], b[2][:150])
print(f"{len(cases) - bad}/{len(cases)} match"); sys.exit(bad > 0)
