"""Compare Impy's accept/reject verdict with CPython's own compiler.
usage: python3.15 tests/syntax_corpus.py IMPY DIR...   (every .py under DIR)"""
import sys, subprocess, pathlib, warnings
from concurrent.futures import ThreadPoolExecutor
warnings.simplefilter("ignore")
impy, *dirs = sys.argv[1:]
files = sorted(p for d in dirs for p in pathlib.Path(d).rglob("*.py"))
def one(p):
    try: src = p.read_bytes(); src.decode("utf-8")
    except UnicodeDecodeError: return None
    try: compile(src, str(p), "exec", dont_inherit=True); a = True; m = ""
    except (SyntaxError, ValueError) as e: a = False; m = str(e)
    r = subprocess.run([impy, "check", str(p)], capture_output=True, text=True)
    return p, a, r.returncode == 0, m, r.stderr.strip().splitlines()[-1:] 
with ThreadPoolExecutor(3) as ex: res = [r for r in ex.map(one, files) if r]
bad = [r for r in res if r[1] != r[2]]
print(f"{len(res)} files, {sum(r[1] for r in res)} valid per CPython, {len(bad)} disagreements")
for p, a, b, m, e in bad[:40]: print(" ", p, "CPython:", "ok" if a else m, "| Impy:", "ok" if b else e)
sys.exit(bool(bad))
