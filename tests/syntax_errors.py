"""Extract every source snippet CPython's own syntax tests feed to the compiler and
compare accept/reject verdicts.   usage: python3.15 tests/syntax_errors.py IMPY CPYTHON/Lib/test"""
import ast, sys, subprocess, pathlib, tempfile, warnings, doctest, textwrap
from concurrent.futures import ThreadPoolExecutor
warnings.simplefilter("ignore")
impy, root = sys.argv[1], pathlib.Path(sys.argv[2])
FILES = "test_syntax test_exceptions test_named_expressions test_patma test_fstring test_tstring test_type_params test_type_aliases test_type_annotations test_grammar test_unpack_ex test_generators test_coroutines test_scope test_symtable test_lambda test_positional_only_arg test_keywordonlyarg test_except_star test_listcomps test_dictcomps test_setcomps test_genexps test_future_stmt/test_future test_global test_string_literals test_unparse test_ast/test_ast test_eof test_compile test_lazy_import/__init__ test_with test_decorators test_augassign test_asyncgen test_unpack test_extcall test_invalid test_numeric_tower test_int_literal test_ann_module test_peg_generator/test_c_parser test_exception_group test_nonlocal test_parser".split()
snip = set()
for f in FILES:
    p = root / (f + ".py")
    if not p.exists(): continue
    src = p.read_text(); tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and 0 < len(n.value) < 4000:
            for s in {n.value, textwrap.dedent(n.value)}: snip.add((f, s))
            if ">>>" in n.value:
                try:
                    for ex in doctest.DocTestParser().get_examples(n.value): snip.add((f, ex.source))
                except ValueError: pass
def verdict(s):
    try: compile(s.encode("utf-8", "surrogatepass"), "<s>", "exec", dont_inherit=True); return True, ""
    except (SyntaxError, ValueError, OverflowError, RecursionError, MemoryError) as e: return False, f"{type(e).__name__}: {e}"
d = tempfile.mkdtemp(); items = sorted(snip)
for i, (f, s) in enumerate(items): pathlib.Path(d, f"{i}.py").write_bytes(s.encode("utf-8", "surrogatepass"))
def run(lo):
    r = subprocess.run([impy, "check", "--verdicts", *[f"{d}/{i}.py" for i in range(lo, min(lo + 200, len(items)))]], capture_output=True, text=True); return r.stdout.splitlines()
with ThreadPoolExecutor(3) as ex: out = [l for ls in ex.map(run, range(0, len(items), 200)) for l in ls]
assert len(out) == len(items), (len(out), len(items))
acc = rej = 0; bad = []
for (f, s), o in zip(items, out):
    a, m = verdict(s); b = o.startswith("ok")
    acc += a; rej += not a
    if a != b: bad.append((f, s, m, o))
print(f"{len(items)} snippets: {acc} valid, {rej} invalid per CPython; {len(bad)} disagreements")
fa = [x for x in bad if x[2]]; fr = [x for x in bad if not x[2]]
print(f"  Impy accepts but CPython rejects: {len(fa)}\n  Impy rejects but CPython accepts: {len(fr)}")
if "-v" in sys.argv:
    for f, s, m, o in fr + fa: print("-" * 60, f"\n{s[:300]}\n  CPython: {m or 'ok'}\n  Impy: {o}")
sys.exit(bool(bad))
