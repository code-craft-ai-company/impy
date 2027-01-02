# Impy: the "Did you mean" part of CPython's Lib/traceback.py, which lib/traceback.py loads when an error may need it.
import sys
from contextlib import suppress
_Module = type(sys)
class _Lazy: pass  # Impy: a lazy import has no type of its own here
_sentinel = object()
_STDLIB = frozenset("""
__future__ abc annotationlib antigravity argparse array ast asyncio atexit base64 bdb binascii bisect builtins
bz2 cProfile calendar cmath cmd code codecs codeop collections colorsys compileall compression concurrent
configparser contextlib contextvars copy copyreg csv ctypes curses dataclasses datetime dbm decimal difflib
dis doctest email encodings ensurepip enum errno faulthandler fcntl filecmp fileinput fnmatch fractions ftplib
functools gc genericpath getopt getpass gettext glob graphlib grp gzip hashlib heapq hmac html http idlelib
imaplib importlib inspect io ipaddress itertools json keyword linecache locale logging lzma mailbox marshal
math mimetypes mmap modulefinder msvcrt multiprocessing netrc nt ntpath nturl2path numbers opcode operator
optparse os pathlib pdb pickle pickletools pkgutil platform plistlib poplib posix posixpath pprint profile
profiling pstats pty pwd py_compile pyclbr pydoc pydoc_data pyexpat queue quopri random re readline reprlib
resource rlcompleter runpy sched secrets select selectors shelve shlex shutil signal site smtplib socket
socketserver sqlite3 ssl stat statistics string stringprep struct subprocess symtable sys sysconfig syslog
tabnanny tarfile tempfile termios textwrap this threading time timeit tkinter token tokenize tomllib trace
traceback tracemalloc tty turtle turtledemo types typing unicodedata unittest urllib uuid venv warnings wave
weakref webbrowser winreg winsound wsgiref xml xmlrpc zipapp zipfile zipimport zlib zoneinfo
_abc _ast _asyncio _bisect _blake2 _bz2 _codecs _collections _collections_abc _contextvars _csv _ctypes _curses
_datetime _decimal _elementtree _functools _hashlib _heapq _hmac _imp _interpreters _io _json _locale _lsprof
_lzma _markupbase _md5 _multiprocessing _opcode _operator _osx_support _pickle _posixshmem _posixsubprocess
_py_abc _pydatetime _pydecimal _pyio _pylong _pyrepl _queue _random _sha1 _sha2 _sha3 _signal _sitebuiltins
_socket _sqlite3 _sre _ssl _stat _string _strptime _struct _suggestions _symtable _sysconfig _thread
_threading_local _tkinter _tokenize _tracemalloc _typing _uuid _warnings _weakref _weakrefset _winapi _zoneinfo
""".split())  # Impy: sys.stdlib_module_names

_WINDOWS_ONLY = frozenset(("_overlapped", "_winapi", "_wmi", "msvcrt", "nt", "winreg", "winsound"))
_MAX_CANDIDATE_ITEMS = 750
_MAX_STRING_SIZE = 40
_MOVE_COST = 2
_CASE_COST = 1

# Cross-language method suggestions for builtin types.
# Consulted as a fallback when Levenshtein-based suggestions find no match.
#
# Inclusion criteria:
#
#   1. Must have evidence of real cross-language confusion (Stack Overflow
#      traffic, bug reports in production repos, developer survey data).
#   2. Must not be catchable by Levenshtein distance (too different from
#      the correct Python method name).
#
# Each entry maps a wrong method name to a list of (type, suggestion, is_raw)
# tuples. The lookup checks isinstance() so subclasses are also matched.
# If is_raw is False, the suggestion is wrapped in "Did you mean '.X'?".
# If is_raw is True, the suggestion is rendered as-is.
#
# See https://github.com/python/cpython/issues/146406.
_CROSS_LANGUAGE_HINTS = frozendict({
    # list -- JavaScript/Ruby equivalents
    "push": ((list, "append", False),),
    "concat": ((list, "extend", False),),
    # list -- Java/C# equivalents
    "addAll": ((list, "extend", False),),
    "contains": ((list, "Use 'x in list'.", True),),
    # list -- wrong-type suggestion (user expected a set)
    "add": ((list, "Did you mean to use a 'set' object?", True),
            (frozenset, "Did you mean to use a 'set' object?", True)),
    # str -- JavaScript equivalents
    "toUpperCase": ((str, "upper", False),),
    "toLowerCase": ((str, "lower", False),),
    "trimStart": ((str, "lstrip", False),),
    "trimEnd": ((str, "rstrip", False),),
    # dict -- Java/JavaScript equivalents
    "keySet": ((dict, "keys", False),),
    "entrySet": ((dict, "items", False),),
    "entries": ((dict, "items", False),),
    "putAll": ((dict, "update", False),),
    "put": ((dict, "Use d[k] = v.", True),),
    # tuple -- mutable method on immutable type (user expected a list)
    "append": ((tuple, "Did you mean to use a 'list' object?", True),),
    "extend": ((tuple, "Did you mean to use a 'list' object?", True),),
    "insert": ((tuple, "Did you mean to use a 'list' object?", True),),
    "remove": ((tuple, "Did you mean to use a 'list' object?", True),
               (frozenset, "Did you mean to use a 'set' object?", True)),
    # frozenset -- mutable method on immutable type (user expected a set)
    "discard": ((frozenset, "Did you mean to use a 'set' object?", True),),
    # frozendict -- mutable method on immutable type (user expected a dict)
    "update": ((frozenset, "Did you mean to use a 'set' object?", True),
               (frozendict, "Did you mean to use a 'dict' object?", True)),
    # float -- bitwise operators belong to int
    "__or__": ((float, "Did you mean to use an 'int' object? Bitwise operators are not supported by 'float'.", True),),
    "__and__": ((float, "Did you mean to use an 'int' object? Bitwise operators are not supported by 'float'.", True),),
    "__xor__": ((float, "Did you mean to use an 'int' object? Bitwise operators are not supported by 'float'.", True),),
    "__lshift__": ((float, "Did you mean to use an 'int' object? Bitwise operators are not supported by 'float'.", True),),
    "__rshift__": ((float, "Did you mean to use an 'int' object? Bitwise operators are not supported by 'float'.", True),),
})


def _substitution_cost(ch_a, ch_b):
    if ch_a == ch_b:
        return 0
    if ch_a.lower() == ch_b.lower():
        return _CASE_COST
    return _MOVE_COST


def _is_lazy_import(obj, attr_name):
    """Check if attr_name in obj's __dict__ is a lazy import.

    Returns True if obj is a module and the attribute is a LazyImportType,
    False otherwise. This avoids triggering module loading when computing
    suggestions for AttributeError.
    """
    if not isinstance(obj, _Module):
        return False
    obj_dict = getattr(obj, '__dict__', None)
    if obj_dict is None:
        return False
    attr_value = obj_dict.get(attr_name)
    return isinstance(attr_value, _Lazy)


def _check_for_nested_attribute(obj, wrong_name, attrs):
    """Check if any attribute of obj has the wrong_name as a nested attribute.

    Returns the first nested attribute suggestion found, or None.
    Limited to checking 20 attributes.
    Only considers non-descriptor outer attributes to avoid executing
    arbitrary code. Checks nested attributes statically so descriptors such
    as properties can still be suggested without invoking them.
    Skips lazy imports to avoid triggering module loading.
    """
    from inspect import getattr_static

    # Check for nested attributes (only one level deep)
    attrs_to_check = [x for x in attrs if not x.startswith('_')][:20]  # Limit number of attributes to check
    for attr_name in attrs_to_check:
        with suppress(Exception):
            # Check if attr_name is a descriptor - if so, skip it
            attr_from_class = getattr_static(type(obj), attr_name, _sentinel)
            if attr_from_class is not _sentinel and hasattr(attr_from_class, '__get__'):
                continue  # Skip descriptors to avoid executing arbitrary code

            # Skip lazy imports to avoid triggering module loading
            if _is_lazy_import(obj, attr_name):
                continue

            # Safe to get the attribute since it's not a descriptor
            attr_obj = getattr(obj, attr_name)

            if _is_lazy_import(attr_obj, wrong_name):
                continue

            if getattr_static(attr_obj, wrong_name, _sentinel) is not _sentinel:
                return f"{attr_name}.{wrong_name}"

    return None


def _get_cross_language_hint(obj, wrong_name):
    """Check if wrong_name is a common method name from another language,
    a mutable method on an immutable type, or a method tried on None.

    Uses isinstance() so subclasses of builtin types also get hints.
    Returns a formatted hint string, or None.
    """
    entries = _CROSS_LANGUAGE_HINTS.get(wrong_name)
    if entries is None:
        return None
    for check_type, hint, is_raw in entries:
        if isinstance(obj, check_type):
            if is_raw:
                return hint
            return f"Did you mean '.{hint}'?"
    return None


def _get_safe___dir__(obj):
    # Use obj.__dir__() to avoid a TypeError when calling dir(obj).
    # See gh-131001 and gh-139933.
    # Also filters out lazy imports to avoid triggering module loading.
    try:
        d = obj.__dir__()
    except TypeError:  # when obj is a class
        d = type(obj).__dir__(obj)
    return sorted(
        x for x in d if isinstance(x, str) and not _is_lazy_import(obj, x)
    )


def _compute_suggestion_error(exc_value, tb, wrong_name):
    if wrong_name is None or not isinstance(wrong_name, str):
        return None
    not_normalized = False
    if not wrong_name.isascii():
        from unicodedata import normalize
        normalized_name = normalize('NFKC', wrong_name)
        if normalized_name != wrong_name:
            not_normalized = True
            wrong_name = normalized_name
    if isinstance(exc_value, AttributeError):
        obj = exc_value.obj
        try:
            d = _get_safe___dir__(obj)
            hide_underscored = (wrong_name[:1] != '_')
            if hide_underscored and tb is not None:
                while tb.tb_next is not None:
                    tb = tb.tb_next
                frame = tb.tb_frame
                if 'self' in frame.f_locals and frame.f_locals['self'] is obj:
                    hide_underscored = False
            if hide_underscored:
                d = [x for x in d if x[:1] != '_']
        except Exception:
            return None
    elif isinstance(exc_value, ModuleNotFoundError):
        return None  # Impy: there are no finders to ask
    elif isinstance(exc_value, ImportError):
        try:
            mod = __import__(exc_value.name)
            d = _get_safe___dir__(mod)
            if wrong_name[:1] != '_':
                d = [x for x in d if x[:1] != '_']
        except Exception:
            return None
    else:
        assert isinstance(exc_value, NameError)
        try:
            # find most recent frame
            if tb is None:
                return None
            while tb.tb_next is not None:
                tb = tb.tb_next
            frame = tb.tb_frame
            d = (
                list(frame.f_locals)
                + list(frame.f_globals)
                + list(frame.f_builtins)
            )
            d = [x for x in d if isinstance(x, str)]
            if not_normalized and wrong_name in d:
                return wrong_name

            # Check first if we are in a method and the instance
            # has the wrong name as attribute
            if 'self' in frame.f_locals:
                self = frame.f_locals['self']
                try:
                    has_wrong_name = hasattr(self, wrong_name)
                except Exception:
                    has_wrong_name = False
                if has_wrong_name:
                    return f"self.{wrong_name}"
        except Exception:
            return None

    if not_normalized and wrong_name in d:
        return wrong_name
    # Compute closest match

    if len(d) > _MAX_CANDIDATE_ITEMS:
        return None
    wrong_name_len = len(wrong_name)
    if wrong_name_len > _MAX_STRING_SIZE:
        return None
    best_distance = sys.maxsize  # Impy: as Python/suggestions.c has it, which CPython uses
    suggestion = None
    for possible_name in d:
        if possible_name == wrong_name:
            # A missing attribute is "found". Don't suggest it (see GH-88821).
            continue
        # No more than 1/3 of the involved characters should need changed.
        max_distance = (len(possible_name) + wrong_name_len + 3) * _MOVE_COST // 6
        # Don't take matches we've already beaten.
        max_distance = min(max_distance, best_distance - 1)
        current_distance = _levenshtein_distance(wrong_name, possible_name, max_distance)
        if current_distance > max_distance:
            continue
        if not suggestion or current_distance < best_distance:
            suggestion = possible_name
            best_distance = current_distance

    # If no direct attribute match found, check for nested attributes
    if not suggestion and isinstance(exc_value, AttributeError):
        with suppress(Exception):
            nested_suggestion = _check_for_nested_attribute(exc_value.obj, wrong_name, d)
            if nested_suggestion:
                return nested_suggestion

    return suggestion


def _levenshtein_distance(a, b, max_cost):
    # A Python implementation of Python/suggestions.c:levenshtein_distance.

    # Both strings are the same
    if a == b:
        return 0

    # Trim away common affixes
    pre = 0
    while a[pre:] and b[pre:] and a[pre] == b[pre]:
        pre += 1
    a = a[pre:]
    b = b[pre:]
    post = 0
    while a[:post or None] and b[:post or None] and a[post-1] == b[post-1]:
        post -= 1
    a = a[:post or None]
    b = b[:post or None]
    if not a or not b:
        return _MOVE_COST * (len(a) + len(b))
    if len(a) > _MAX_STRING_SIZE or len(b) > _MAX_STRING_SIZE:
        return max_cost + 1

    # Prefer shorter buffer
    if len(b) < len(a):
        a, b = b, a

    # Quick fail when a match is impossible
    if (len(b) - len(a)) * _MOVE_COST > max_cost:
        return max_cost + 1

    # Instead of producing the whole traditional len(a)-by-len(b)
    # matrix, we can update just one row in place.
    # Initialize the buffer row
    row = list(range(_MOVE_COST, _MOVE_COST * (len(a) + 1), _MOVE_COST))

    result = 0
    for bindex in range(len(b)):
        bchar = b[bindex]
        distance = result = bindex * _MOVE_COST
        minimum = sys.maxsize
        for index in range(len(a)):
            # 1) Previous distance in this row is cost(b[:b_index], a[:index])
            substitute = distance + _substitution_cost(bchar, a[index])
            # 2) cost(b[:b_index], a[:index+1]) from previous row
            distance = row[index]
            # 3) existing result is cost(b[:b_index+1], a[index])

            insert_delete = min(result, distance) + _MOVE_COST
            result = min(insert_delete, substitute)

            # cost(b[:b_index+1], a[:index+1])
            row[index] = result
            if result < minimum:
                minimum = result
        if minimum > max_cost:
            # Everything in this row is too big, so bail early.
            return max_cost + 1
    return result


# Impy: what TracebackException.__init__ adds to the message
def added(exc_value, tb):
    if isinstance(exc_value, ImportError):
        wrong_name = getattr(exc_value, "name_from", None)
    else:
        wrong_name = getattr(exc_value, "name", None)
    if wrong_name is None:
        return ""
    if isinstance(exc_value, ModuleNotFoundError):  # Impy: here, where there is no extension module to find
        if wrong_name in _WINDOWS_ONLY:
            return f"\0Unsupported platform for Windows-only standard library module '{wrong_name}'"
        return f"\0Standard library module '{wrong_name}' was not found" if wrong_name in _STDLIB else ""
    attribute = isinstance(exc_value, AttributeError)
    if attribute and hasattr(exc_value, "obj"):
        hint = _get_cross_language_hint(exc_value.obj, wrong_name)
        if hint:
            return f". {hint}"
    suggestion = _compute_suggestion_error(exc_value, tb, wrong_name)
    r = ""
    if suggestion:
        shown = f"'{suggestion}'" if suggestion.isascii() else f"'{suggestion}' ({suggestion!a})"
        if attribute:
            shown = shown.replace("'", "'.", 1)
            wrong = f"'.{wrong_name}'" if suggestion.isascii() else f"'.{wrong_name}' ({wrong_name!a})"
            r = f". Did you mean {shown} instead of {wrong}?"
        else:
            r = f". Did you mean: {shown}?"
    if isinstance(exc_value, NameError) and wrong_name in _STDLIB:
        r += f" Or did you forget to import '{wrong_name}'?" if r else f". Did you forget to import '{wrong_name}'?"
    return r
