"""Run tests of CPython with Impy and compare with the results on record, tests/cpython/expected.txt.
usage: python3.15 tests/cpython.py IMPY CPYTHON/Lib/test [test_name...] [--update] [-v]
Without names: the files in tests/cpython/files.txt. Each is one program, with a driver around it that prints a line for each test, and
with the `test.support` and the stand-ins for absent modules in tests/cpython. A line of expected.txt is `file test outcome` for each
test that does not pass (`fail` or `error`), or `file * does not finish`. Tests in skip.txt are not run."""
import os, pathlib, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).parent / "cpython"
DRIVER = '''import sys, unittest
%s
import %s as _m
class R(unittest.TestResult):
    def startTest(self, t): super().startTest(t); self.bad = None; print("@start", _id(t), flush=True)
    def _note(self, how, t, e):
        if (e[0] is NotImplementedError and "Impy" in str(e[1]) or e[0] is RuntimeError and "can't start new thread" in str(e[1])) and self.bad in (None, "skip"): how = "skip"
        self.bad = how; print("@note", how, _id(t), str(e[0].__name__) + ": " + ascii(" ".join(str(e[1]).split())[:300])[1:-1], flush=True)
        if not isinstance(t, unittest.TestCase): print("@done", how, _id(t)) # setUpModule or setUpClass
    def addError(self, t, e): self._note("error", t, e); super().addError(t, e)
    def addFailure(self, t, e): self._note("fail", t, e); super().addFailure(t, e)
    def addSubTest(self, t, s, e):
        if e is not None: self._note("fail" if issubclass(e[0], t.failureException) else "error", t, e)
    def addSkip(self, t, why): super().addSkip(t, why); self.bad = "skip"; print("@note", "skip", _id(t), " ".join(why.split())[:100]); isinstance(t, unittest.TestCase) or print("@done", "skip", _id(t))
    def addUnexpectedSuccess(self, t): self.bad = "fail"; print("@note", "fail", _id(t), "unexpected success")
    def stopTest(self, t): super().stopTest(t); print("@done", self.bad or "ok", _id(t), flush=True)
def _id(t): return t.id().replace(" (", "(")
r = R(); l = unittest.TestLoader(); s = l.loadTestsFromModule(_m)
SKIP = %r
def run_it(x, w): return not any(y in x.id() for y in SKIP) and (not w or any(y in x.id() for y in w))
def pick(s, w): return unittest.TestSuite([pick(x, w) if isinstance(x, unittest.TestSuite) else x for x in s if isinstance(x, unittest.TestSuite) or run_it(x, w)])
pick(s, sys.argv[1:]).run(r); print("@end", r.testsRun)
'''
# There is no exec() to run some of these. test_datetime imports its tests twice, for the module in C and the one in Python.
EDITS = {
    "test_datetime.py": [("TESTS = 'test.datetimetester'\n", "TESTS = 'test.datetimetester'\nfrom test.datetimetester import *\n"), ("def load_tests(", "def _load_tests(")],
    "test_decimal.py": [("def load_tests(", "def _load_tests("), ("C = import_fresh_module('decimal', fresh=['_decimal'])\n", "C = None\n")], # the files of cases are found by listing a directory
    "test_io/test_memoryio.py": [("import _pyio as pyio\n", "import io as pyio\n")], # there is one implementation
    "picklecommon.py": [("    exec('''\nclass use_metaclass(object, metaclass=metaclass):\n    pass\n''')\n", "    class use_metaclass(object, metaclass=metaclass): pass\n")],
    "test_class.py": [('statictests = """\n', ""), ('    return True\n"""\n', "    return True\n"),
        ('method_template = """\\\n@trackCall\ndef __%s__(self, *args):\n    pass\n"""\n', "def _method(name):\n    def f(self, *args): pass\n    f.__name__ = name; return trackCall(f)\n"),
        ("exec(statictests, globals(), d)\n", 'for _n in "hash str repr int index float eq ne lt le gt ge".split(): d[f"__{_n}__"] = globals().pop(f"__{_n}__")\n'),
        ("    exec(method_template % method, globals(), d)\n", '    d[f"__{method}__"] = _method(f"__{method}__")\n'), ("del d, statictests, method, method_template\n", "del d, method\n")],
}
def edited(path, name):
    text = path.read_text()
    for a, b in EDITS[name]:
        if text.count(a) != 1: sys.exit(f"{path}: not the text that this edits: {a!r}")
        text = text.replace(a, b)
    return text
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
        main = pathlib.Path(d) / "driver.py"; main.write_text(DRIVER % (extra, "test." + name, SKIP.get(name, [])))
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
    a = sys.argv[1:]; impy = os.path.abspath(a.pop(0)); where = pathlib.Path(a.pop(0)).resolve(); update = "--update" in a; verbose = "-v" in a
    names = [x for x in a if x[0] != "-"]; pats = [n for n in names if not n.startswith("test_")]; names = [n for n in names if n.startswith("test_")]
    SKIP = {}
    for l in (root / "skip.txt").read_text().splitlines():
        if l and l[0] != "#": SKIP.setdefault(l.split()[0], []).append(l.split()[1])
    # CPython's files, but with our test.support
    tmp = tempfile.TemporaryDirectory(); d = pathlib.Path(tmp.name) / "test"; d.mkdir()
    def link(a, b, at=""):
        for p in a.iterdir():
            n = at + p.name
            if n in EDITS: (b / p.name).write_text(edited(p, n))
            elif any(e.startswith(n + "/") for e in EDITS): (b / p.name).mkdir(); link(p, b / p.name, n + "/")
            elif n not in ("support", "__init__.py"): (b / p.name).symlink_to(p)
    link(where, d)
    (d / "support").symlink_to(root / "test" / "support"); (d / "__init__.py").write_text(""); where = d
    record = root / "expected.txt"; known = {}
    if record.exists():
        for l in record.read_text().splitlines():
            if l and l[0] != "#": f, t, o = l.split(" ", 2); known.setdefault(f, {})[t] = o
    all_names = names or (root / "files.txt").read_text().split()
    bad = 0; total = {"ok": 0, "skip": 0, "fail": 0, "error": 0}
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 4))) as ex:
        for name, done, notes, why, dt, err in ex.map(lambda n: run(impy, n, where, pats), all_names):
            short = lambda t: t.removeprefix(f"test.{name}.")
            if why and "SkipTest:" in why: done["*"] = "skip"; why = None # the whole file
            now = {short(t): o for t, o in done.items() if o in ("fail", "error")}
            if why: now["*"] = "does not finish"
            was = known.get(name, {}); c = {k: list(done.values()).count(k) for k in total}
            for k in total: total[k] += c[k]
            new = {t: o for t, o in now.items() if t not in was}; gone = [t for t in was if t not in now and (t in map(short, done) or t == "*")]
            print(f"{'new ' if new else 'ok  '} {name}: {c['ok']} pass, {c['skip']} skip, {len(now)} known" .replace("known", "do not pass") + (f" ({len(new)} new)" if new else "") + f"  {dt:.1f}s", flush=True)
            for t, o in (now if verbose else new).items(): print(f"     {o:5} {t}: {notes.get(f'test.{name}.{t}') or notes.get(t) or (why if t == '*' else '')}")
            if gone and not update: print("     now pass:", " ".join(gone))
            if update: known[name] = {t: ("does not finish" if t == "*" else o) for t, o in now.items()}
            else: bad += bool(new)
    print(", ".join(f"{v} {k}" for k, v in total.items()))
    if update: record.write_text("# Tests of CPython that do not pass with Impy: the file, the test and what happens. Written by tests/cpython.py --update.\n" + "".join(f"{f} {t} {o}\n" for f in sorted(known) for t, o in sorted(known[f].items())))
    sys.exit(bad > 0)
