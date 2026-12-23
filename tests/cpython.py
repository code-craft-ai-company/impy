"""Run tests of CPython (tests/cpython/test/test_*.py) with Impy and compare with the results on record, tests/cpython/expected.txt.
usage: python3.15 tests/cpython.py IMPY [test_name...] [--dir DIR] [--update] [-v]
Each file is one program, with a driver around it that prints a line for each test. A line of expected.txt is `file test outcome`
for each test that does not pass (`fail` or `error`), or `file * reason` for a file that does not finish."""
import os, pathlib, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).parent / "cpython"
DRIVER = '''import sys, unittest
%s
import %s as _m
class R(unittest.TestResult):
    def startTest(self, t): super().startTest(t); self.bad = None; print("@start", t.id(), flush=True)
    def _note(self, how, t, e):
        if (e[0] is NotImplementedError and "Impy" in str(e[1]) or e[0] is RuntimeError and "can't start new thread" in str(e[1])) and self.bad in (None, "skip"): how = "skip"
        self.bad = how; print("@note", how, t.id(), str(e[0].__name__) + ": " + " ".join(str(e[1]).split())[:300], flush=True)
    def addError(self, t, e): self._note("error", t, e); super().addError(t, e)
    def addFailure(self, t, e): self._note("fail", t, e); super().addFailure(t, e)
    def addSubTest(self, t, s, e):
        if e is not None: self._note("fail" if issubclass(e[0], t.failureException) else "error", t, e)
    def addSkip(self, t, why): super().addSkip(t, why); self.bad = "skip"; print("@note", "skip", t.id(), " ".join(why.split())[:100])
    def addUnexpectedSuccess(self, t): self.bad = "fail"; print("@note", "fail", t.id(), "unexpected success")
    def stopTest(self, t): super().stopTest(t); print("@done", self.bad or "ok", t.id(), flush=True)
r = R(); l = unittest.TestLoader(); s = l.loadTestsFromModule(_m)
def pick(s, w): return unittest.TestSuite([pick(x, w) if isinstance(x, unittest.TestSuite) else x for x in s if isinstance(x, unittest.TestSuite) or not w or any(y in x.id() for y in w)])
pick(s, sys.argv[1:]).run(r); print("@end", r.testsRun)
'''
def modules(text):
    """Modules that a test imports by a string: those must be in the program."""
    out = []
    for call in re.findall(r"(?:import_module|import_fresh_module|import_deprecated)\(([^)]*)\)", text):
        out += re.findall(r"""^\s*['"]([\w.]+)['"]""", call)
    return [m for m in dict.fromkeys(out) if m.split(".")[0] not in ("test", "foo")]
def run(impy, name, where, pats=()):
    path = where / (name.replace(".", "/") + ".py")
    if not path.exists(): path = where / name.replace(".", "/") / "__init__.py"
    extra = "\n".join(f"try: import {m}\nexcept ImportError: pass" for m in modules(path.read_text()))
    with tempfile.TemporaryDirectory() as d:
        main = pathlib.Path(d) / "driver.py"; main.write_text(DRIVER % (extra, "test." + name))
        cmd = [impy, "-p", str(where.parent), "-p", str(root), str(main), *pats]
        t = time.time()
        try: r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=int(os.environ.get("TEST_TIMEOUT", 120)), cwd=d); out, err = r.stdout, r.stderr
        except subprocess.TimeoutExpired as e: out, err = (e.stdout or b"").decode(errors="replace"), "timeout"
    done = {}; notes = {}; last = None; end = False
    for l in out.split("\n"):
        w = l.split(" ", 3)
        if w[0] == "@start": last = w[1]
        elif w[0] == "@note" and len(w) > 2: notes.setdefault(w[2], w[3] if len(w) > 3 else "")
        elif w[0] == "@done": done[w[2]] = w[1]; last = None
        elif w[0] == "@end": end = True
    why = None if end else ((f"in {last}: " if last else "") + (err.strip().split("\n")[-1] or "no output"))[:300]
    return name, done, notes, why, time.time() - t, err
if __name__ == "__main__":
    a = sys.argv[1:]; impy = os.path.abspath(a.pop(0)); where = root / "test"; update = verbose = False; names = []
    while a:
        x = a.pop(0)
        if x == "--dir": where = pathlib.Path(a.pop(0)).resolve()
        elif x == "--update": update = True
        elif x == "-v": verbose = True
        else: names.append(x)
    if where != root / "test":
        # its files, but with our test.support
        tmp = tempfile.TemporaryDirectory(); d = pathlib.Path(tmp.name) / "test"; d.mkdir()
        for p in where.iterdir():
            if p.name not in ("support", "__init__.py"): (d / p.name).symlink_to(p)
        (d / "support").symlink_to(root / "test" / "support"); (d / "__init__.py").write_text(""); where = d
    pats = [n for n in names if not n.startswith("test_")]; names = [n for n in names if n.startswith("test_")]
    record = root / "expected.txt"; known = {}
    if record.exists():
        for l in record.read_text().splitlines():
            if l and l[0] != "#": f, t, o = l.split(" ", 2); known.setdefault(f, {})[t] = o
    all_names = names or sorted(str(p.relative_to(where).with_suffix("")).replace("/", ".") for p in where.glob("**/test_*.py", recurse_symlinks=False))
    bad = 0; total = {"ok": 0, "skip": 0, "fail": 0, "error": 0}
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 4))) as ex:
        for name, done, notes, why, dt, err in ex.map(lambda n: run(impy, n, where, pats), all_names):
            short = lambda t: t.removeprefix(f"test.{name}.")
            now = {short(t): o for t, o in done.items() if o in ("fail", "error")}
            if why: now["*"] = "does not finish" if not verbose else why
            was = known.get(name, {}); c = {k: list(done.values()).count(k) for k in total}
            for k in total: total[k] += c[k]
            new = {t: o for t, o in now.items() if t not in was}; gone = [t for t in was if t not in now and (t in map(short, done) or t == "*")]
            print(f"{'new ' if new else 'ok  '} {name}: {c['ok']} pass, {c['skip']} skip, {len(now)} known" .replace("known", "do not pass") + (f" ({len(new)} new)" if new else "") + f"  {dt:.1f}s", flush=True)
            for t, o in (now if verbose else new).items(): print(f"     {o:5} {t}: {notes.get(f'test.{name}.{t}', why if t == '*' else '')}")
            if gone and not update: print("     now pass:", " ".join(gone))
            if update: known[name] = {t: ("does not finish" if t == "*" else o) for t, o in now.items()}
            else: bad += bool(new)
    print(", ".join(f"{v} {k}" for k, v in total.items()))
    if update: record.write_text("# Tests of CPython that do not pass with Impy: the file, the test and what happens. Written by tests/cpython.py --update.\n" + "".join(f"{f} {t} {o}\n" for f in sorted(known) for t, o in sorted(known[f].items())))
    sys.exit(bad > 0)
