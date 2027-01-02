"""Annotation formats (PEP 749). STRING is the source text of each annotation. An annotation in a string is evaluated by a small
reader of its own, since there is no eval(): all of an expression but lambda, comprehensions, `await` and f-strings."""
import builtins, enum, keyword, sys, types
__all__ = ["Format", "ForwardRef", "call_annotate_function", "call_evaluate_function", "get_annotate_from_class_namespace", "get_annotations", "annotations_to_string", "type_repr"]
class Format(enum.IntEnum): VALUE = 1; VALUE_WITH_FAKE_GLOBALS = 2; FORWARDREF = 3; STRING = 4
_none = object()
class ForwardRef:
    __slots__ = ("__forward_is_argument__", "__forward_is_class__", "__forward_module__", "__weakref__", "__forward_arg__", "__owner__", "__globals__", "__cell__", "__extra_names__", "__resolved_str_cache__", "_text")
    def __init__(self, arg, *, module=None, owner=None, is_argument=True, is_class=False):
        if not isinstance(arg, str): raise TypeError(f"Forward reference must be a string -- got {arg!r}")
        self.__forward_arg__ = arg; self.__forward_is_argument__ = is_argument; self.__forward_is_class__ = is_class; self.__forward_module__ = module; self.__owner__ = owner
        self.__globals__ = self.__cell__ = self.__extra_names__ = self.__resolved_str_cache__ = self._text = None
    def __init_subclass__(cls, /, *args, **kwds): raise TypeError("Cannot subclass ForwardRef")
    @property
    def __arg__(self): return self.__forward_arg__
    @property
    def __resolved_str__(self):
        if self.__resolved_str_cache__ is None: self.__resolved_str_cache__ = self._text or self.__forward_arg__
        return self.__resolved_str_cache__
    @property
    def __forward_code__(self):
        """No code: only a look at whether the text can be an expression."""
        try: l = _words(self.__forward_arg__)
        except SyntaxError: l = []
        d = []; bad = not l; operand = False
        for w in l:
            name, num, s, op = w; word = name and keyword.iskeyword(name) and name not in ("None", "True", "False")
            if word: operand = False
            elif name or num or s:
                bad = bad or operand and not s; operand = True
            elif op in ("(", "[", "{"): d.append({"(": ")", "[": "]", "{": "}"}[op]); operand = False
            elif op in (")", "]", "}"): bad = bad or not d or d.pop() != op; operand = True
            elif op == "...": operand = True
            else: bad = bad or not operand and op not in ("*", "-", "+", "~", "=", "<", ">", ":"); operand = False
        if bad or d or not operand and op != ",": raise SyntaxError(f"Forward reference must be an expression -- got {self.__forward_arg__!r}")
        return self.__forward_arg__
    def evaluate(self, *, globals=None, locals=None, type_params=None, owner=None, format=Format.VALUE):
        if format == Format.STRING: return self.__resolved_str__
        if format not in (Format.VALUE, Format.FORWARDREF): raise NotImplementedError(format)
        if owner is None: owner = self.__owner__
        if globals is None and self.__forward_module__ is not None: globals = getattr(sys.modules.get(self.__forward_module__), "__dict__", None)
        if globals is None and owner is not None:
            if isinstance(owner, type): globals = getattr(sys.modules.get(getattr(owner, "__module__", None)), "__dict__", None)
            elif isinstance(owner, types.ModuleType): globals = owner.__dict__
            elif callable(owner): globals = getattr(owner, "__globals__", None)
        if globals is None: globals = self.__globals__ or {}
        if type_params is None and owner is not None: type_params = getattr(owner, "__type_params__", None)
        l = dict(owner.__dict__) if locals is None and isinstance(owner, type) else {}
        if type_params is not None:
            for p in type_params: globals.get(p.__name__, _none) is _none and l.setdefault(p.__name__, p)
            if isinstance(owner, type) or self.__forward_is_class__: l = {p.__name__: p for p in type_params} | l
        if (c := self.__cell__) is not None: l = {k: c.cell_contents for k, c in (c if isinstance(c, dict) else {self.__forward_arg__: c}).items() if _full(c)} | l
        if self.__extra_names__: l = {**l, **self.__extra_names__}
        if locals is not None: l = _Both(locals, l)
        try: return _evaluate_text(self.__forward_arg__, globals, l)
        except Exception:
            if format != Format.FORWARDREF: raise
        mine = []
        try: r = _evaluate_text(self.__forward_arg__, globals, l, mine)
        except Exception: return self
        if any([r is x for x in mine]) and r.__forward_arg__ == self.__forward_arg__: return self
        for x in mine: x.__forward_module__ = self.__forward_module__; x.__globals__ = self.__globals__; x.__cell__ = self.__cell__; x.__owner__ = owner; x.__forward_is_class__ = self.__forward_is_class__
        return r
    def __eq__(self, o):
        if not isinstance(o, ForwardRef): return NotImplemented
        return self.__forward_arg__ == o.__forward_arg__ and self.__forward_module__ == o.__forward_module__ and self.__forward_is_class__ == o.__forward_is_class__ and self.__owner__ == o.__owner__ \
            and self.__globals__ is o.__globals__ and _cells(self) == _cells(o) and (self.__extra_names__ or {}) == (o.__extra_names__ or {})
    def __hash__(self): return hash((self.__forward_arg__, self.__forward_module__, self.__forward_is_class__, self.__owner__, id(self.__globals__) if self.__globals__ is not None else None, _cells(self)))
    def __or__(self, o): return types.UnionType[self, o]
    def __ror__(self, o): return types.UnionType[o, self]
    def __repr__(self):
        m = f", module={self.__forward_module__!r}" if self.__forward_module__ is not None else ""; c = ", is_class=True" if self.__forward_is_class__ else ""
        return f"ForwardRef({self.__resolved_str__!r}{m}{c}{f', owner={self.__owner__!r}' if self.__owner__ is not None else ''})"
def _full(c):
    try: c.cell_contents; return True
    except ValueError: return False
def _cells(r): c = r.__cell__; return tuple(sorted([(k, id(v)) for k, v in c.items()])) if isinstance(c, dict) else id(c)
def _missing(text):
    """What the runtime makes of an annotation that raises: `_complete` sees to the rest."""
    r = ForwardRef(text); r.__cell__ = _none; return r
def _complete(r, annotate, owner):
    """What FORWARDREF gives for such an annotation: its value with a reference for what is not there, if that can be had."""
    g = getattr(annotate, "__globals__", None); code = getattr(annotate, "__code__", None); text = r.__forward_arg__; cls = isinstance(owner, type)
    cells = {n: c for n, c in zip(code.co_freevars, annotate.__closure__ or ())} if code else {}
    l = {k: c.cell_contents for k, c in cells.items() if _full(c)}
    for p in getattr(owner, "__type_params__", ()): l.setdefault(p.__name__, p)
    if cls: l = {**owner.__dict__, **l}
    mine = []
    try: v = _evaluate_text(text, g or {}, l, mine)
    except Exception:
        mine = []; l = {}
        try: v = _evaluate_text(text, None, (), mine)
        except Exception: v = r; mine = [r]
    for x in mine: x.__owner__ = owner; x.__forward_is_class__ = cls; x.__cell__ = None
    for x in mine:
        x.__globals__ = g; t = x._text = x.__forward_arg__; names = [w[0] for w in _words(t)]
        x.__cell__ = cells[t] if t in cells else {n: c for n, c in cells.items() if n in names} or None; known = {}
        for w in names:
            if w in cells and w in l: known[f"__annotationlib_name_{len(known) + 1}__"] = l[w]; t = _renamed(t, w, f"__annotationlib_name_{len(known)}__")
        if known: x.__extra_names__ = known; x.__forward_arg__ = t
        else: x._text = None
    return v
def _renamed(text, old, new):
    r = []; at = 0
    for w, i, j in _spans(text):
        r.append(text[at:i]); r.append(new if w[0] == old else text[i:j]); at = j
    return "".join(r) + text[at:]
class _Both:
    def __init__(self, a, b): self._a = a; self._b = b
    def __contains__(self, k): return k in self._a or k in self._b
    def __getitem__(self, k): return self._a[k] if k in self._a else self._b[k]
def _escapes(v):
    r = []; i = 0
    while i < len(v):
        c = v[i]; i += 1
        if c == "\\" and i < len(v): c = {"n": "\n", "t": "\t", "r": "\r"}.get(v[i], v[i]); i += 1
        r.append(c)
    return "".join(r)
def _words(t): return [w for w, i, j in _spans(t)]
_TWO = ("**", "//", "<<", ">>", "==", "!=", "<=", ">=", ":=", "->")
def _spans(t):
    """The words of an expression, each a name, a number, a string or an operator in a tuple of these four, and where it is."""
    r = []; i = 0; n = len(t)
    while i < n:
        c = t[i]; a = i
        if c.isspace(): i += 1; continue
        if c.isidentifier():
            while i < n and (t[i] == "_" or t[i].isalnum()): i += 1
            if not (i < n and t[i] in "'\"" and i - a < 3 and t[a:i].lower() in ("r", "b", "u", "rb", "br")): r.append(((t[a:i], "", "", ""), a, i)); continue
        elif c.isdigit() or c == "." and t[i + 1:i + 2].isdigit():
            while i < n and (t[i] in "._" or t[i].isalnum() or t[i] in "+-" and t[i - 1] in "eE" and t[a:a + 2].lower() != "0x"): i += 1
            r.append((("", t[a:i], "", ""), a, i)); continue
        if t[i] in "'\"":
            q = t[i]; i += 1
            while i < n and t[i] != q: i += 2 if t[i] == "\\" else 1
            if i >= n: raise SyntaxError(f"Forward reference must be an expression -- got {t!r}")
            i += 1; r.append((("", "", t[a:i], ""), a, i)); continue
        i += 3 if t.startswith("...", i) else 2 if t[i:i + 2] in _TWO else 1; r.append((("", "", "", t[a:i]), a, i))
    return r
_LEVEL = {"|": 1, "^": 2, "&": 3, "<<": 4, ">>": 4, "+": 5, "-": 5, "*": 6, "/": 6, "//": 6, "%": 6, "@": 6}
def _binary(op, a, b):
    if op == "|": return a | b
    import operator as o
    return {"^": o.xor, "&": o.and_, "<<": o.lshift, ">>": o.rshift, "+": o.add, "-": o.sub, "*": o.mul, "/": o.truediv, "//": o.floordiv, "%": o.mod, "@": o.matmul, "**": o.pow,
        "==": o.eq, "!=": o.ne, "<": o.lt, "<=": o.le, ">": o.gt, ">=": o.ge, "is": o.is_, "is not": o.is_not, "in": lambda a, b: a in b, "not in": lambda a, b: a not in b}[op](a, b)
def _evaluate_text(text, globals, locals=(), mine=None):
    """The value of an expression as annotations have it. With a list `mine`, a name that is not there gives a ForwardRef, as does
    what is done with one; they are added to the list. Without globals that is so for every name."""
    spans = _spans(text); toks = [w for w, i, j in spans]; words = ["".join(w) for w in toks]; words.append("")
    bad = SyntaxError(f"Forward reference must be an expression -- got {text!r}"); at = 0
    def take(want=None):
        nonlocal at
        t = words[at]
        if not t or want is not None and t != want: raise bad
        at += 1; return t
    def is_op(): return at < len(toks) and not toks[at][2]
    def ref(start): r = ForwardRef(text[spans[start][1]:spans[at - 1][2]]); mine.append(r); return r
    def open_(*v): return mine and any([x is y for x in v for y in mine])
    def items(end):
        l = []; comma = False
        while words[at] != end:
            if words[at] == "*": take(); l.extend(either())
            else: l.append(either())
            comma = words[at] == ","
            if not comma: break
            take()
        take(end); return l, comma
    def piece():
        """One part of a subscript."""
        p = [None]
        if words[at] != ":": p = [either()]
        if words[at] != ":": return p[0]
        while words[at] == ":" and len(p) < 3: take(); p.append(None if words[at] in (":", ",", "]") else either())
        return slice(*p)
    def either():
        v = some()
        if words[at] == "if":
            take(); c = some(); take("else"); w = either(); return v if c else w
        return v
    def some():
        v = every()
        while words[at] == "or": take(); w = every(); v = v or w
        return v
    def every():
        v = negated()
        while words[at] == "and": take(); w = negated(); v = v and w
        return v
    def negated():
        if words[at] == "not": take(); return not negated()
        start = at; v = binary(1); r = None
        while (op := words[at]) in ("==", "!=", "<", "<=", ">", ">=", "is", "in", "not") and is_op():
            take()
            if op == "is" and words[at] == "not": take(); op = "is not"
            elif op == "not": take("in"); op = "not in"
            w = binary(1); x = ref(start) if open_(v, w) else _binary(op, v, w); r = x if r is None else r and x; v = w
        return v if r is None else r
    def binary(level):
        start = at; v = unary()
        while is_op() and (n := _LEVEL.get(words[at], 0)) >= level: op = take(); w = binary(n + 1); v = ref(start) if open_(v, w) else _binary(op, v, w)
        return v
    def unary():
        start = at; op = words[at]
        if op in ("-", "+", "~") and is_op():
            take(); v = unary()
            return ref(start) if open_(v) else -v if op == "-" else +v if op == "+" else ~v
        v = primary()
        if words[at] == "**" and is_op(): take(); w = unary(); v = ref(start) if open_(v, w) else v ** w
        return v
    def primary():
        start = at; v = atom()
        while is_op():
            t = words[at]
            if t == ".": take(); n = take(); v = ref(start) if open_(v) else getattr(v, n)
            elif t == "[":
                take(); l = []; comma = False
                while words[at] != "]":
                    if words[at] == "*": take(); l.extend(either()); comma = True
                    else: l.append(piece())
                    if words[at] != ",": break
                    take(); comma = True
                take("]")
                if not l: raise bad
                v = ref(start) if open_(v) else v[tuple(l) if comma else l[0]]
            elif t == "(":
                take(); a = []; k = {}
                while words[at] != ")":
                    if words[at] == "**": take(); k.update(either())
                    elif words[at] == "*": take(); a.extend(either())
                    elif toks[at][0] and words[at + 1] == "=": n = take(); take(); k[n] = either()
                    else: a.append(either())
                    if words[at] != ",": break
                    take()
                take(")"); v = ref(start) if open_(v) else v(*a, **k)
            else: break
        return v
    def atom():
        if at >= len(toks): raise bad
        start = at; name, num, s, op = toks[at]; take()
        if name:
            if name in ("None", "True", "False"): return {"None": None, "True": True, "False": False}[name]
            if keyword.iskeyword(name): raise bad
            if name in locals: return locals[name]
            if globals is not None:
                if name in globals: return globals[name]
                if hasattr(builtins, name): return getattr(builtins, name)
            if mine is not None: return ref(start)
            raise NameError(f"name '{name}' is not defined", name=name)
        if num:
            try: return int(num, 0) if num.isdigit() or num[:1] == "0" and num[1:2] in "xXoObB" else complex(num) if num[-1] in "jJ" else float(num)
            except ValueError: raise bad from None
        if s:
            v = text_of(s)
            while at < len(toks) and toks[at][2]: v += text_of(take())
            return v
        if op == "...": return ...
        if op == "(":
            l, c = items(")"); return l[0] if len(l) == 1 and not c else tuple(l)
        if op == "[": return items("]")[0]
        if op == "{":
            d = {}; l = []
            while words[at] != "}":
                if words[at] == "**": take(); d.update(either())
                elif words[at] == "*": take(); l.extend(either())
                else:
                    k = either()
                    if words[at] == ":": take(); d[k] = either()
                    else: l.append(k)
                if words[at] != ",": break
                take()
            take("}"); return set(l) if l else d
        raise bad
    def text_of(s):
        q = min([i for i in (s.find("'"), s.find('"')) if i >= 0]); raw = "r" in s[:q].lower(); v = s[q + 1:-1]
        if not raw and "\\" in v: v = _escapes(v)
        return v.encode("latin-1") if "b" in s[:q].lower() else v
    if words[at] == "*":
        take(); v = binary(1)
        for v in v: pass
    else:
        v = either()
        if words[at] == ",":
            v = [v]
            while words[at] == ",":
                take()
                if words[at]: v.append(either())
            v = tuple(v)
    if at != len(toks): raise bad
    return v
def call_evaluate_function(evaluate, format, *, owner=None): return call_annotate_function(evaluate, format, owner=owner, _is_evaluate=True)
def call_annotate_function(annotate, format, *, owner=None, _is_evaluate=False):
    if format == Format.VALUE_WITH_FAKE_GLOBALS: raise ValueError("The VALUE_WITH_FAKE_GLOBALS format is for internal use only")
    try: r = annotate(format)
    except NotImplementedError:
        if format == Format.VALUE: raise RuntimeError("annotate function does not support VALUE format") from None
        if format not in (Format.FORWARDREF, Format.STRING): raise ValueError(f"Invalid format: {format!r}") from None
    else:
        if format == Format.FORWARDREF:
            if isinstance(r, dict):
                for k, v in r.items():
                    if type(v) is ForwardRef and v.__cell__ is _none: r[k] = _complete(v, annotate, owner)
            elif type(r) is ForwardRef and r.__cell__ is _none: r = _complete(r, annotate, owner)
        return r
    v = annotate(Format.VALUE); return v if format == Format.FORWARDREF else type_repr(v) if _is_evaluate else annotations_to_string(v)
def get_annotate_from_class_namespace(obj):
    try: return obj["__annotate__"]
    except KeyError: return obj.get("__annotate_func__", None)
def _of(obj):
    if isinstance(obj, type):
        try: a = type.__getattribute__(obj, "__annotations__")
        except AttributeError: return None
    else: a = getattr(obj, "__annotations__", None)
    if a is not None and not isinstance(a, dict): raise ValueError(f"{obj!r}.__annotations__ is neither a dict nor None")
    return a
def _call(obj, format):
    f = getattr(obj, "__annotate__", None)
    if f is None: return None
    a = call_annotate_function(f, format, owner=obj)
    if not isinstance(a, dict): raise ValueError(f"{obj!r}.__annotate__ returned a non-dict")
    return a
def get_annotations(obj, *, globals=None, locals=None, eval_str=False, format=Format.VALUE):
    if eval_str and format != Format.VALUE: raise ValueError("eval_str=True is only supported with format=Format.VALUE")
    if format == Format.VALUE: a = _of(obj); a = _call(obj, format) if a is None else a
    elif format == Format.FORWARDREF:
        try: a = _of(obj)
        except Exception: a = None
        if a is None: a = _call(obj, format)
        if a is None: a = _of(obj)
    elif format == Format.STRING:
        a = _call(obj, format)
        if a is None: a = _of(obj); a = None if a is None else annotations_to_string(a)
    elif format == Format.VALUE_WITH_FAKE_GLOBALS: raise ValueError("The VALUE_WITH_FAKE_GLOBALS format is for internal use only")
    else: raise ValueError(f"Unsupported format {format!r}")
    if a is None:
        if isinstance(obj, (type, types.ModuleType)) or callable(obj): return {}
        raise TypeError(f"{obj!r} does not have annotations")
    if not a or not eval_str: return dict(a)
    if globals is None or locals is None:
        g = l = u = None
        if isinstance(obj, type): g = getattr(sys.modules.get(getattr(obj, "__module__", None)), "__dict__", None); l = dict(obj.__dict__); u = obj
        elif isinstance(obj, types.ModuleType): g = obj.__dict__
        elif callable(obj): g = getattr(obj, "__globals__", None); u = obj
        seen = set()
        while u is not None and id(u) not in seen:
            seen.add(id(u)); f = sys.modules.get("functools"); n = getattr(u, "__wrapped__", None)
            if n is None and f and isinstance(u, f.partial): n = u.func
            if n is None: break
            u = n
        g = getattr(u, "__globals__", g); globals = g if globals is None else globals; locals = l if locals is None else locals
    if p := getattr(obj, "__type_params__", ()): locals = {x.__name__: x for x in p} | (locals or {})
    return {k: _evaluate_text(v, globals or {}, locals or ()) if isinstance(v, str) else v for k, v in a.items()}
def type_repr(value):
    if isinstance(value, (type, types.FunctionType, types.BuiltinFunctionType)):
        m = value.__module__
        if m is None and (o := getattr(value, "__self__", None)) is not None: m = (o if isinstance(o, type) else type(o)).__module__
        return value.__qualname__ if m is None or m == "builtins" else f"{m}.{value.__qualname__}"
    return "..." if value is ... else repr(value)
def annotations_to_string(annotations): return {n: t if isinstance(t, str) else type_repr(t) for n, t in annotations.items()}
