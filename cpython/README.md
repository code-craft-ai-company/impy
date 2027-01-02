# Files from CPython

Python source of the standard library of CPython 3.15.3 (https://github.com/python/cpython, tag `v3.15.3`, directory `Lib`), under
the licence in `LICENSE`. `lib/` next to this has the modules that Impy has in its own version.

Most files are as they were. These have changes, marked with a comment `Impy:` where they are not cuts:

| File | Change |
|---|---|
| `_collections_abc.py` | no frame proxy; `bytes` and `bytearray` are registered as buffers; `memoryview` registers itself when a program has it |
| `_py_warnings.py` | `linecache` is used only if the program has it; no `tracemalloc`; no `-W` options |
| `_codepages.py` | the tables of `Lib/encodings` in one file; not a file of `Lib` |
| `_localealias.py`, `locale.py` | the alias table is a module of its own, loaded when it is needed; there is only the C locale |
| `_punycode.py` | `Lib/encodings/punycode.py` |
| `encodings/__init__.py` | Impy's own: the names of `Lib/encodings`, over the codecs in `lib/_codecs.py` |
| `_pyio.py` | only what works without file descriptors |
| `_suggest.py` | the part of `traceback.py` that finds what a misspelt name was meant to be; not a file of `Lib` |
| `bisect.py`, `heapq.py`, `operator.py` | functions do not become methods, as those written in C do not |
| `cmath.py` | written from `Modules/cmathmodule.c`; not a file of `Lib` |
| `collections/__init__.py`, `collections/abc.py` | `OrderedDict`, `defaultdict`, `deque` and `namedtuple` are in `lib/_collections.py`; no `exec`; `namedtuple` asks for the caller's module first |
| `copyreg.py` | does what `object.__reduce_ex__` does in C |
| `dataclasses.py` | closures in place of source text given to `exec` |
| `decimal.py`, `functools.py`, `json/decoder.py`, `random.py`, `re/_compiler.py`, `warnings.py` | no fallback for a C module; the deprecation of keywords for `reduce` is not told |
| `enum.py`, `typing.py` | small differences in what a class keeps |
| `logging/config.py`, `logging/handlers.py` | sockets are imported when they are used, which fails |
| `pickle.py` | `PickleBuffer` is in `lib/_picklebuffer.py` |
| `platform.py`, `shutil.py`, `tempfile.py` | nothing that needs processes, file descriptors, links or archives |
| `genericpath.py`, `random.py`, `unittest/mock.py` | some imports are lazy, for a faster start |
| `inspect.py` | signatures, members and the kinds of objects; nothing that needs source text, bytecode or frames |
| `linecache.py` | files are UTF-8 |
| `zoneinfo/` | no package `tzdata` and no C version |

To see the changes to one of them: `diff CPYTHON/Lib/enum.py cpython/enum.py`.
