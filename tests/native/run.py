"""Usage: python tests/native/run.py path/to/impy

Calls into compiled Loup modules (docs/native-modules.md). IMPY_LOUP or PATH names the Loup toolchain. With one that lacks
`loup native-module` only the ways to do without a compiler are tested."""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
IMPY = os.path.abspath(sys.argv[1])
bad = 0

def check(name, got, want):
    global bad
    ok = want(got) if callable(want) else got == want
    print("ok  " if ok else "FAIL", name)
    if not ok:
        bad += 1
        print("  got:  ", got)
        if not callable(want): print("  want: ", want)

def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: f.write(text)

def run(path, *args, **env):
    r = subprocess.run([IMPY, path, *args], capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL, env={**os.environ, **env})
    return r.returncode, r.stdout, r.stderr

DUAL = "@mode(host.dual)\npub func add(a: int, b: int): int {\n    return a + b;\n}\n"
PY = "def add(a, b): return ('python', a + b)\n"
SHOW = "try:\n    import mod\n    print(mod.add(1, 2))\nexcept ImportError as e: print(e.name, e)\n"

with tempfile.TemporaryDirectory() as tmp:
    os.environ["XDG_CACHE_HOME"] = tmp + "/cache"
    def place(d, **files):
        for n, t in files.items(): write(f"{tmp}/{d}/{n.replace('_dot_', '.')}", t)
        return f"{tmp}/{d}/main.py"
    # A toolchain without a compiler: the launcher alone, and nothing on PATH.
    launcher = os.path.realpath(os.environ.get("IMPY_LOUP") or shutil.which("loup-launcher"))
    os.makedirs(tmp + "/bare")
    os.symlink(launcher, tmp + "/bare/loup-launcher")
    bare = {"IMPY_LOUP": tmp + "/bare/loup-launcher", "PATH": "/nowhere", "HOME": tmp}
    both = place("both", mod_dot_loup=DUAL, mod_dot_py=PY, main_dot_py=SHOW)
    only = place("only", mod_dot_loup=DUAL, main_dot_py=SHOW)
    script = place("script", mod_dot_loup="# a comment first\n@mode(host.script)\n" + DUAL.split("\n", 1)[1], mod_dot_py=PY, main_dot_py=SHOW)
    check("no compiler: the Python module serves", run(both, **bare), (0, "('python', 3)\n", ""))
    check("no compiler and no Python module", run(only, **bare), lambda r: r[0] == 0 and r[1].startswith("mod ") and "needs a Loup compiler" in r[1] and not r[2])
    check("a script module is not compiled", run(script), (0, "('python', 3)\n", ""))
    probe = run(only)
    if "cannot compile modules for Impy" in probe[1]:
        print("skipped the rest: this Loup toolchain has no `loup native-module`")
        sys.exit(bad != 0)
    check("compiled", probe, (0, "3\n", ""))
    check("compiled before the Python module beside it", run(both), (0, "3\n", ""))
    write(tmp + "/both/mod.loup", DUAL.replace("a + b", "a + b + 10"))
    check("compiled again after a change", run(both), (0, "13\n", ""))
    write(tmp + "/both/mod.loup", DUAL.replace("a + b", "a + nothing"))
    check("a module that does not compile", run(both), lambda r: r[:2] == (0, "('python', 3)\n") and "did not compile" in r[2] and "nothing" in r[2])
    write(tmp + "/only/mod.loup", DUAL.replace("a + b", "a + nothing"))
    check("the same without a Python module", run(only), lambda r: r[0] == 0 and "nothing" in r[1])
    package = place("pkg", main_dot_py="from pack import mod\nfrom pack.mod import add\nprint(mod.add(1, 2), add(3, 4), mod.__name__)\n")
    write(tmp + "/pkg/pack/__init__.py", ""); write(tmp + "/pkg/pack/mod.loup", DUAL)
    check("in a package", run(package), (0, "3 7 pack.mod\n", ""))
    port = place("port", mod_dot_loup=DUAL.replace("host.dual", "portable"), main_dot_py=SHOW)
    check("a portable module", run(port), (0, "3\n", ""))
    write(tmp + "/built/main.py", "import mod\nprint(mod.add(20, 3))\n"); write(tmp + "/built/mod.lphc", DUAL.replace("dual", "native"))
    b = subprocess.run([IMPY, "build", tmp + "/built/main.py", "-o", tmp + "/built/out.wasm"], capture_output=True, text=True)
    r = subprocess.run([launcher, "--run-bare", tmp + "/built/out.wasm"], capture_output=True, text=True)
    check("impy build, .lphc", (b.returncode, b.stderr, r.returncode, r.stdout, r.stderr), (0, "", 0, "23\n", ""))
    r = subprocess.run([launcher, "--run-bare", tmp + "/built/out.wasm", "--grant", "io,fs,time"], capture_output=True, text=True)
    check("without the right to run native code", (r.returncode, r.stdout, r.stderr), lambda r: r[0] != 0 and r[1] == "" and "E_CAPABILITY_DENIED" in r[2])
    shutil.copytree(HERE, tmp + "/all")
    write(tmp + "/all/leave.py", "import calls, os\ncalls.twice(lambda: (print('once', flush=True), os._exit(5)))\n")
    check("a function that Loup calls ends the program", run(tmp + "/all/leave.py"), (5, "once\n", ""))
    for name in ("use", "objects", "calls"):
        got = run(f"{tmp}/all/{name}.py")
        if "--write" in sys.argv: write(f"{HERE}/{name}.txt", got[1])
        with open(f"{HERE}/{name}.txt", encoding="utf-8") as f: want = f.read()
        check(f"everything in {name}.py", (got[0], got[2]), (3 if name == "calls" else 0, "")) # it ends with sys.exit in a function that Loup calls
        for a, w in zip(got[1].split("\n") + [None] * 99, want.split("\n")):
            if a != w: check(f"a line of {name}.txt", a, w)
print("failed:", bad)
sys.exit(bad != 0)
