# Files from CPython

Python source of the standard library of CPython 3.15.3 (https://github.com/python/cpython, tag `v3.15.3`, directory `Lib`), under
the licence in `LICENSE`. `lib/` next to this has the modules that Impy has in its own version.

Most files are as they were. These have changes, marked with a comment `Impy:` where they are not cuts:

| File | Change |
|---|---|
| `_collections_abc.py` | no frame proxy; `memoryview` registers itself when a program has it |
| `_py_warnings.py` | no frames: the caller comes from the runtime; no `-W` options |
| `_pyio.py` | only what works without file descriptors |
| `bisect.py`, `heapq.py`, `operator.py` | functions do not become methods, as those written in C do not |
| `cmath.py` | written from `Modules/cmathmodule.c`; not a file of `Lib` |
| `collections/__init__.py`, `collections/abc.py` | `OrderedDict`, `defaultdict`, `deque` and `namedtuple` are in `lib/_collections.py`; no `exec` |
| `copyreg.py` | does what `object.__reduce_ex__` does in C |
| `dataclasses.py` | closures in place of source text given to `exec` |
| `decimal.py`, `functools.py`, `json/decoder.py`, `random.py`, `re/_compiler.py`, `warnings.py` | no fallback for a C module |
| `enum.py`, `typing.py` | small differences in what a class keeps |
| `genericpath.py`, `random.py`, `unittest/mock.py` | some imports are lazy, for a faster start |
| `inspect.py` | signatures, members and the kinds of objects; nothing that needs source text, bytecode or frames |
| `linecache.py` | files are UTF-8 |

To see the changes to one of them: `diff CPYTHON/Lib/enum.py cpython/enum.py`.
