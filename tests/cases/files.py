import os, io
P = "impy_files_case.tmp"
with open(P, "w") as f:
    print(f.write("one\ntwo\nthr\u00e9e\n"), f.closed)
print(f.closed, os.path.exists(P), os.path.exists("no/such/file"))
with open(P) as f: print(f.read())
with open(P) as f: print([l for l in f])
with open(P) as f: print(repr(f.readline()), repr(f.readline()), f.readlines(), repr(f.read()))
with open(P, "a") as f: f.write("four"); print("five", file=f)
print(open(P).read().splitlines())
for p, m in (("no/such/file", "r"), (P, "q"), (P, "x")):
    try: open(p, m)
    except (OSError, ValueError) as e: print(type(e).__name__, e)
f = open(P); f.close()
try: f.read()
except ValueError as e: print(e)
print(os.environ.get("IMPY_SURELY_UNSET"), os.environ.get("IMPY_SURELY_UNSET", "d"), os.getenv("IMPY_CASE_VAR"), "IMPY_CASE_VAR" in os.environ, os.environ["IMPY_CASE_VAR"])
try: os.environ["IMPY_SURELY_UNSET"]
except KeyError as e: print(repr(e))
print(os.path.join("a", "b", "/c", "d"), os.path.split("/a/b"), os.path.splitext("x/y.tar.gz"), os.path.basename("a/"), os.path.dirname("/a"))
b = io.BytesIO(b"ab\ncd"); print(b.readline(), b.read(1), b.tell(), b.seek(0), b.write(b"ZZ"), b.getvalue())
os.remove(P); print(os.path.exists(P))
