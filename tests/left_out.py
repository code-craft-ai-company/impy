"""Usage: python tests/left_out.py path/to/impy [WORKERS]

Impy leaves out the builtins and library functions that a program does not name (loup/compiler/src/reach.loup). This runs many tiny
programs that each use one method, builtin or library function, and compares their output with CPython's. A function that was
left out by mistake shows up here, since nothing else in the program names it. Run it with the CPython version Impy follows."""
import contextlib, io, os, subprocess, sys, warnings
from concurrent.futures import ThreadPoolExecutor

VALUES = ['"aB c1"', '" x "', '"%s-{}"', 'b"aB c1"', 'bytearray(b"aB c1")', '-7', '300', 'True', '2.5', '(1+2j)', '[3, 1, 2]', '(3, 1, 3)', '{1, 2, 3}', 'frozenset({1, 2})',
          '{"a": 1}', 'range(1, 9, 2)', 'slice(1, 9, 2)', 'iter([1, 2])', '(x for x in [1, 2])', 'ValueError("v", 2)', 'None', 'object', 'memoryview']
ARGS = ['', '1', '2.5', '"a"', '"B"', 'b"a"', 'b"B"', '[1, 2]', '["x", "y"]', '[b"x"]', '{1, 5}', '{"k": 2}', '{97: "z"}', 'int', '(1, 9)', '0, 5', '"a", "b"', 'b"a", b"b"', '9, "*"', '9, b"*"', '2, "big"', '0, 1, 2', '"a", 3', '3, 5', '[("q", 1)]']
SKIP = {"__sizeof__", "__reduce__", "__reduce_ex__", "__getstate__", "__setstate__", "__getnewargs__", "__dir__", "__doc__", "__subclasses__", "__hash__", "__class_getitem__", "__buffer__", "__release_buffer__",
        "__alloc__", "as_integer_ratio", "bit_count", "is_integer", "from_number", "__getformat__", "__length_hint__", "__copy__", "__deepcopy__", "take_bytes", "resize", "__init_subclass__", "__subclasshook__", "__getattribute__"}
LIBRARY = r"""
import abc; print(abc.ABC.__name__)
from abc import ABC, abstractmethod; A = type("A", (ABC,), {"f": abstractmethod(lambda s: 1)}); print(A.__name__)
from bisect import bisect_left; print(bisect_left([1, 3, 5], 3))
from bisect import insort; a = [1, 5]; insort(a, 3); print(a)
from collections import deque; d = deque([1, 2, 3], maxlen=3); d.append(4); print(d)
from collections import deque; d = deque([1, 2, 3]); d.rotate(1); print(d.popleft(), d)
from collections import deque; d = deque([1, 2, 3]); d.extendleft([7, 8]); print(list(d), len(d), d[1])
from collections import Counter; print(Counter("abca").most_common(1))
from collections import Counter; print(Counter("abca") + Counter("b"))
from collections import Counter; c = Counter("aab"); c.subtract("ab"); print(c, list(c.elements()))
from collections import defaultdict; d = defaultdict(list); d["a"].append(1); print(d)
from collections import OrderedDict; d = OrderedDict(a=1, b=2); d.move_to_end("a"); print(d)
from collections import namedtuple; P = namedtuple("P", "x y"); p = P(1, 2); print(p, p._replace(x=5), p._asdict())
from collections import ChainMap; print(ChainMap({"a": 1}, {"b": 2})["b"])
from collections.abc import Mapping, Sequence; print(isinstance({}, Mapping), isinstance([], Sequence), isinstance(3, Sequence))
from collections.abc import MutableMapping\nclass M(MutableMapping):\n    def __init__(s): s.d = {}\n    def __getitem__(s, k): return s.d[k]\n    def __setitem__(s, k, v): s.d[k] = v\n    def __delitem__(s, k): del s.d[k]\n    def __iter__(s): return iter(s.d)\n    def __len__(s): return len(s.d)\nm = M(); m["a"] = 1; m.update(b=2); print(m.pop("a"), dict(m), "b" in m, m.get("z", 9))
from collections.abc import Sequence\nclass S(Sequence):\n    def __getitem__(s, i): return [4, 5, 6][i]\n    def __len__(s): return 3\ns = S(); print(list(reversed(s)), 5 in s, s.index(6), list(s))
from collections.abc import Set\nclass S(Set):\n    def __init__(s, i): s.i = list(i)\n    def __contains__(s, x): return x in s.i\n    def __iter__(s): return iter(s.i)\n    def __len__(s): return len(s.i)\nprint(sorted(S([1, 2]) | S([3])), S([1]) <= S([1, 2]), sorted(S([1, 2]) & S([2])))
from contextlib import contextmanager\n@contextmanager\ndef c():\n    print("in"); yield 5; print("out")\nwith c() as x: print(x)
from contextlib import suppress\nwith suppress(ValueError): int("x")\nprint("ok")
from contextlib import redirect_stdout; import io; f = io.StringIO()\nwith redirect_stdout(f): print("hid")\nprint(repr(f.getvalue()))
from contextlib import closing\nclass C:\n    def close(s): print("closed")\nwith closing(C()): print("in")
from contextlib import nullcontext\nwith nullcontext(4) as x: print(x)
from contextlib import ExitStack\nwith ExitStack() as s: s.callback(print, "bye"); print("hi")
import copy; a = [[1], {2: 3}]; b = copy.deepcopy(a); b[0].append(5); print(a, b)
import copy\nclass A:\n    def __init__(s): s.x = [1]\na = A(); b = copy.copy(a); print(a.x is b.x)
from dataclasses import dataclass, field\n@dataclass(order=True, frozen=True)\nclass P:\n    x: int\n    y: list = field(default_factory=list)\nprint(P(1), P(1) < P(2), P(1) == P(1))
from dataclasses import dataclass, asdict, replace\n@dataclass\nclass P:\n    x: int = 3\nprint(asdict(P()), replace(P(), x=4))
from dataclasses import dataclass, fields, astuple\n@dataclass(slots=True)\nclass P:\n    x: int = 3\nprint(astuple(P()), [f.name for f in fields(P)])
from enum import Enum, auto\nclass C(Enum):\n    A = auto()\n    B = auto()\nprint(C.A, C["B"], C(1), list(C), C.B.value, C.B.name)
from enum import Flag\nclass F(Flag):\n    A = 1\n    B = 2\nprint(F.A | F.B, F.A in F(3), ~F.A)
from enum import IntEnum\nclass I(IntEnum):\n    A = 1\nprint(I.A + 1, I.A == 1, I.A)
from enum import StrEnum, auto\nclass S(StrEnum):\n    AB = auto()\nprint(S.AB, S.AB == "ab")
from enum import Enum\nclass C(Enum):\n    A = 1\ntry: C(9)\nexcept ValueError as e: print(e)
from functools import reduce; print(reduce(lambda a, b: a * b, [1, 2, 3, 4]))
from functools import partial; print(partial(int, base=2)("101"))
from functools import lru_cache\n@lru_cache(maxsize=2)\ndef f(x): print("run"); return x\nf(1); f(1); print(f.cache_info())
from functools import cache\n@cache\ndef f(x): return x if x < 2 else f(x - 1) + f(x - 2)\nprint(f(30))
from functools import wraps\ndef d(f):\n    @wraps(f)\n    def g(*a): return f(*a)\n    return g\n@d\ndef h(): "doc"\nprint(h.__name__, h.__doc__)
from functools import total_ordering\n@total_ordering\nclass T:\n    def __init__(s, v): s.v = v\n    def __eq__(s, o): return s.v == o.v\n    def __lt__(s, o): return s.v < o.v\nprint(T(1) >= T(0), T(1) <= T(0), T(1) > T(0))
from functools import cmp_to_key; print(sorted([1, 3, 2], key=cmp_to_key(lambda a, b: b - a)))
from functools import cached_property\nclass A:\n    @cached_property\n    def p(s): print("once"); return 4\na = A(); print(a.p, a.p)
from functools import singledispatch\n@singledispatch\ndef f(x): return "any"\n@f.register\ndef _(x: int): return "int"\n@f.register(str)\ndef _(x): return "str"\nprint(f(1), f("a"), f(2.5))
import heapq; h = [3, 1, 2]; heapq.heapify(h); heapq.heappush(h, 0); print(heapq.heappop(h), heapq.nsmallest(2, h), heapq.nlargest(1, h))
import heapq; print(list(heapq.merge([1, 4], [2, 3])))
import inspect; print(inspect.isfunction(print), inspect.isfunction(lambda: 1), inspect.isclass(int))
import io; s = io.StringIO("a\\nb\\n"); print(s.readline(), s.read(), list(io.StringIO("x\\ny")))
import io; s = io.StringIO(); s.write("abc"); print(s.getvalue(), s.tell())
import itertools; print(list(itertools.chain([1], [2, 3])), list(itertools.chain.from_iterable([[1], [2]])))
import itertools; print(list(itertools.product("ab", repeat=2)))
import itertools; print(list(itertools.permutations([1, 2, 3], 2)), list(itertools.combinations([1, 2, 3], 2)))
import itertools; print([(k, list(g)) for k, g in itertools.groupby("aabbc")])
import itertools; print(list(itertools.islice(itertools.count(5, 2), 3)), list(itertools.accumulate([1, 2, 3])))
import itertools; print(list(itertools.zip_longest([1, 2], [3], fillvalue=0)), list(itertools.pairwise([1, 2, 3])))
import itertools; print(list(itertools.takewhile(lambda x: x < 3, [1, 2, 3])), list(itertools.dropwhile(lambda x: x < 3, [1, 2, 3])))
import itertools; print(list(itertools.batched([1, 2, 3], 2)), list(itertools.starmap(pow, [(2, 3)])), list(itertools.compress("abc", [1, 0, 1])))
import itertools; a, b = itertools.tee([1, 2]); print(list(a), list(b), list(itertools.repeat(1, 2)), list(itertools.filterfalse(None, [0, 1])))
import itertools; c = itertools.cycle([1, 2]); print([next(c) for _ in range(5)])
import json; print(json.dumps({"a": [1, 2.5, None, True, "x\\ny"]}, indent=2, sort_keys=True))
import json; print(json.loads('{"a": [1, 2.5, null, true, "\\\\u00e9"]}'))
import json\ntry: json.loads("{bad")\nexcept json.JSONDecodeError as e: print(e)
import math; print(math.sqrt(2), math.floor(2.5), math.gcd(12, 18), math.pi, math.isclose(0.1 + 0.2, 0.3))
import math; print(math.factorial(10), math.comb(5, 2), math.hypot(3, 4), math.log(8, 2), math.isqrt(17), math.prod([2, 3]))
import math; print(math.fsum([0.1] * 10), math.frexp(8.0), math.modf(2.5), math.copysign(1, -0.0), math.degrees(math.pi))
import operator; print(operator.add(1, 2), operator.itemgetter(1)([5, 6]), operator.attrgetter("real")(3), operator.methodcaller("upper")("a"))
import operator; print(operator.mul(3, 4), operator.contains([1], 1), operator.not_(1), operator.neg(3))
import os; print(os.path.join("a", "b"), os.path.basename("/x/y.txt"), os.path.splitext("y.txt"), os.path.exists("/nonexistent"))
import os; print(os.environ.get("NO_SUCH_THING", "none"), os.sep)
import random; r = random.Random(1); print(r.random(), r.randint(1, 6), r.choice("abc"))
import random; random.seed(3); a = [1, 2, 3, 4]; random.shuffle(a); print(a, random.sample(range(9), 3), random.uniform(1, 2))
import random; random.seed(4); print(random.gauss(0, 1), random.choices([1, 2, 3], k=4), random.randrange(10), random.getrandbits(8))
import string; print(string.ascii_lowercase, string.digits, string.capwords("ab cd"))
from string import Template; print(Template("$a ${b}").substitute(a=1, b=2))
import sys; print(sys.version_info[:2], sys.maxsize); sys.stdout.write("w\\n"); sys.exit(0)
import time; t = time.perf_counter(); time.sleep(0.001); print(time.perf_counter() > t, time.time() > 0)
import traceback\ntry: 1 / 0\nexcept ZeroDivisionError as e: print("".join(traceback.format_exception_only(e)))
import types; n = types.SimpleNamespace(a=1); n.b = 2; print(n, n == types.SimpleNamespace(a=1, b=2))
import types; m = types.MappingProxyType({"a": 1}); print(m["a"], len(m), "a" in m)
from typing import NamedTuple\nclass P(NamedTuple):\n    x: int\n    y: int = 2\nprint(P(1), P(1).y)
from typing import Protocol, runtime_checkable\n@runtime_checkable\nclass C(Protocol):\n    def close(self): ...\nclass D:\n    def close(self): pass\nprint(isinstance(D(), C), isinstance(3, C))
from typing import TypedDict, get_type_hints\nclass T(TypedDict):\n    a: int\nprint(T(a=1), get_type_hints(T))
from typing import Optional, get_args, get_origin; print(Optional[int], get_args(dict[str, int]), get_origin(list[int]))
from typing import TypeVar, Generic\nT = TypeVar("T")\nclass B(Generic[T]):\n    def __init__(s, x: T): s.x = x\nprint(B[int](3).x, B[int])
import warnings\nwith warnings.catch_warnings(record=True) as w: warnings.simplefilter("always"); warnings.warn("careful"); print(len(w), w[0].message)
import asyncio\nasync def f(x): await asyncio.sleep(0); return x\nasync def m(): print(await asyncio.gather(f(1), f(2)))\nasyncio.run(m())
import asyncio\nasync def w(q): print(await q.get())\nasync def m(): q = asyncio.Queue(); t = asyncio.create_task(w(q)); await q.put(5); await t\nasyncio.run(m())
import asyncio\nasync def m():\n    try: await asyncio.wait_for(asyncio.sleep(9), 0.01)\n    except TimeoutError: print("late")\nasyncio.run(m())
import asyncio\nasync def f(x): return x\nasync def m():\n    async with asyncio.TaskGroup() as g: a = g.create_task(f(1)); b = g.create_task(f(2))\n    print(a.result() + b.result())\nasyncio.run(m())
import asyncio\nasync def m():\n    l = asyncio.Lock()\n    async with l: print(l.locked())\n    e = asyncio.Event(); e.set(); await e.wait(); print(e.is_set())\nasyncio.run(m())
type A[T] = list[T]; print(A, A.__value__)
class B[T]:\n    def f(s, x: T) -> T: return x\nprint(B[int]().f(3), B.__type_params__)
n = 5; t = t"a{n:>3}b"; print(t.strings, t.interpolations[0].value)
def g():\n    x = yield 1; print(x)\n    try: yield 2\n    except ValueError: print("got")\n    yield 3\ni = g(); print(next(i), i.send("s"), i.throw(ValueError)); i.close()
def g(): yield from [1, 2]; return 3\ndef h(): r = yield from g(); print(r)\nprint(list(h()))
class A:\n    @property\n    def p(s): return s._p\n    @p.setter\n    def p(s, v): s._p = v\n    @p.deleter\n    def p(s): print("del")\na = A(); a.p = 3; print(a.p); del a.p
class A(int): pass\nprint(A(3) + 4, A(3) * 2, -A(3), A(7) // 2, divmod(A(7), 3), 5 - A(2), f"{A(3):>4}")
class A(str): pass\nprint(A("ab") + "c", A("ab") * 2, len(A("ab")), A("ab")[0], "b" in A("ab"), A("ab") < "b")
class A(list): pass\na = A([3, 1]); a += [2]; print(a, a[1], len(a), a == [3, 1, 2], a * 2, sorted(a))
class A(dict):\n    def __missing__(s, k): return k * 2\na = A(x=1); print(a["x"], a["q"], a | {"y": 2}, len(a))
class A(float): pass\nprint(A(2.5) + 1, A(2.5) * 2, round(A(2.5)), int(A(2.5)), A(2.5) > 2, abs(A(-1.5)))
class A(set): pass\nprint(A({1, 2}) | {3}, A({1, 2}) & {2}, 1 in A({1}), len(A()))
class A(tuple): pass\nprint(A((1, 2)) + (3,), A((1, 2))[1], len(A((1,))), A((1, 2)) == (1, 2))
class A(bytes): pass\nprint(A(b"ab") + b"c", A(b"ab")[0], len(A(b"ab")))
class A(Exception):\n    def __init__(s, x): super().__init__(x); s.x = x\ntry: raise A(4)\nexcept A as e: print(e, e.x, e.args, repr(e))
class M(type):\n    def __call__(c, *a): print("make"); return super().__call__(*a)\n    def __instancecheck__(c, x): return x == 1\nclass A(metaclass=M): pass\nA(); print(isinstance(1, A), isinstance(2, A))
class D:\n    def __set_name__(s, o, n): s.n = n\n    def __get__(s, i, o): return s.n\nclass A: field = D()\nprint(A().field)
class A:\n    def __getattr__(s, n): return "dyn_" + n\n    def __setattr__(s, n, v): print(n, v); object.__setattr__(s, n, v)\na = A(); a.z = 1; print(a.z, a.q)
class A:\n    def __format__(s, f): return "F" + f\n    def __str__(s): return "S"\n    def __repr__(s): return "R"\nprint(f"{A():x} {A()!s} {A()!r}", [A()], "{:y}".format(A()), "%s %r" % (A(), A()))
class A:\n    def __enter__(s): print("in"); return s\n    def __exit__(s, *a): print("out", a[0]); return True\nwith A(): raise KeyError(1)
class A: pass\na = A(); a.x = 1; print(hasattr(a, "x"), getattr(a, "x"), getattr(a, "y", 0)); setattr(a, "y", 2); delattr(a, "x"); print(a.y)
class A:\n    __slots__ = ("x",)\na = A(); a.x = 1; print(a.x)\ntry: a.y = 2\nexcept AttributeError as e: print("no")
class A:\n    def __init_subclass__(c, **k): print(c.__name__, k)\nclass B(A, z=1): pass
class A:\n    __match_args__ = ("x",)\n    def __init__(s, x): s.x = x\nmatch A(3):\n    case A(v): print(v)
match {"a": [1, 2, 3]}:\n    case {"a": [1, *r]}: print(r)
try: raise ExceptionGroup("g", [ValueError(1), TypeError(2)])\nexcept* ValueError as e: print(e.exceptions)\nexcept* TypeError as e: print(repr(e))
try:\n    try: 1 / 0\n    except ZeroDivisionError as e: raise KeyError("k") from e\nexcept KeyError as e: print(repr(e.__cause__), e.add_note("n"), e.__notes__)
print("%5d|%-5s|%05.1f|%x|%r|%c" % (3, "a", 2.25, 255, "q", "z"), "{0:>4}{1!r}{k}".format(1, "a", k=2))
print(f"{3.14159:.2f} {1234567:,} {255:#x} {5:08b} {'a':^5} {0.25:%} {1e10:g} {-3:+d}")
print("a\\tb".expandtabs(4), "x".join(["a", "b"]), "\\x1b[0m".encode())
print("".join(["up", "per"]), "\\x41b", "\\u00e9 \\101")
x = [5, 3, 9]; x.sort(reverse=True); print(x, max(x), min(x), sum(x), any(x), all(x), sorted(x))
print(*zip([1, 2], "ab"), *map(str, [1]), *filter(None, [0, 1]), *enumerate("a"), *reversed([1, 2]), sep=";", end="!\\n")
with open("/dev/null") as f: print(repr(f.read()))
import builtins; print(builtins.len([1]))
print(getattr("a", "up" + "per")())
from operator import attrgetter as g; print(g("up" + "per")("a")())
f = getattr; print(f("ab", input() if 0 else "tit" + "le")())
print(vars(str)["low" + "er"]("AB"))
print("\\x75pper", getattr("a", "\\x75pper")())
"""

def works(code):
    try:
        with contextlib.redirect_stdout(io.StringIO()): exec(code, {"__name__": "__main__"})
        return True
    except BaseException: return False

warnings.simplefilter("ignore")

def methods():
    """One program for each method name, using it on every type that has it, with the first arguments that work."""
    calls = {}
    for v in VALUES:
        for n in dir(eval(v)):
            if n in SKIP or v in ("object", "memoryview") or not callable(getattr(eval(v), n)): continue
            for a in ARGS:
                show = f"x = {v}; r = x.{n}({a}); print(list(r) if hasattr(r, '__next__') else sorted(r) if isinstance(r, (set, frozenset)) else r, x if '<' not in repr(x) else '')"
                if works(show):
                    r = io.StringIO()
                    with contextlib.redirect_stdout(r): exec(show)
                    if " at 0x" not in r.getvalue() and "<" not in r.getvalue(): calls.setdefault(n, []).append(show); break
    return ["\n".join(c) for c in calls.values()]

def run(args, **env): return subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL, env={**os.environ, **env})

def main():
    impy = os.path.abspath(sys.argv[1]); workers = int(sys.argv[2]) if len(sys.argv) > 2 else os.cpu_count()
    programs = methods() + [l.replace("\\\\", "\0").replace("\\n", "\n").replace("\0", "\\") for l in LIBRARY.strip().split("\n")]
    def one(p):
        a = run([sys.executable, "-I", "-W", "ignore", "-c", p]); b = run([impy, "-c", p])
        if (a.stdout, a.returncode) == (b.stdout, b.returncode): return None
        c = run([impy, "-c", p], IMPY_WHOLE="1")
        return (b.stdout, b.returncode) != (c.stdout, c.returncode), p, a, b
    with ThreadPoolExecutor(workers) as ex: results = [r for r in ex.map(one, programs) if r]
    for wrong, p, a, b in results:
        print("--- WRONG: not the same with everything kept" if wrong else "--- known: Impy differs from CPython here, with or without functions left out")
        x, y = a.stdout.split("\n"), b.stdout.split("\n"); i = next((i for i, (v, w) in enumerate(zip(x, y)) if v != w), 0)
        print(p if wrong else (p.split("\n") + [""] * i)[i], f"\ncpython: {x[i]}\nimpy:    {y[i]} {b.stderr[-400:]}")
    bad = sum(r[0] for r in results)
    print(f"{len(programs)} programs, {bad} wrong, {len(results) - bad} known differences from CPython"); sys.exit(bool(bad or len(programs) < 250))

if __name__ == "__main__": main()
