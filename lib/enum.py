"""Enumerations."""
class auto:
    def __init__(self, value=None): self.value = value
class _Prop(property): pass
property_ = _Prop
def member(f): return _Mark(f, True)
def nonmember(f): return _Mark(f, False)
class _Mark:
    def __init__(self, v, m): self.value = v; self.m = m
def _isdesc(v): return hasattr(type(v), "__get__")
def _dunder(n): return n[:2] == "__" == n[-2:] and len(n) > 4
class EnumType(type):
    def __new__(m, name, bases, ns, *, boundary=None, **k):
        if "_enum_root" in ns: return type.__new__(m, name, bases, ns)
        ign = ns.pop("_ignore_", ()); ign = ign.replace(",", " ").split() if isinstance(ign, str) else ign; order = ns.pop("_order_", None)
        for b in bases:
            if isinstance(b, EnumType) and b._member_map_: raise TypeError(f"<enum '{name}'> cannot extend {b!r}")
        mem = {}; rest = {}
        gen = next((x for b in bases for x in [getattr(b, "_generate_next_value_", None)] if x), None)
        if "_generate_next_value_" in ns: gen = ns["_generate_next_value_"]; gen = getattr(gen, "__func__", gen); ns["_generate_next_value_"] = staticmethod(gen)
        last = []
        priv = f"_{name.lstrip('_')}__"
        for n, v in ns.items():
            if isinstance(v, _Mark):
                if not v.m: rest[n] = v.value; continue
                v = v.value
            elif n in ign: continue
            elif _dunder(n) or n.startswith(priv) or n[:1] == "_" == n[-1:] or _isdesc(v) : rest[n] = v; continue
            if isinstance(v, auto): v = gen(n, 1, len(last), last[:]) if v.value is None else v.value
            elif isinstance(v, tuple) and any(isinstance(x, auto) for x in v): v = tuple([gen(n, 1, len(last), last[:]) if isinstance(x, auto) else x for x in v])
            last.append(v); mem[n] = v
        for n in ("name", "value"):
            if n in mem: pass
        new = rest.get("__new__") ; 
        c = type.__new__(m, name, bases, {**rest, "_member_map_": {}, "_member_names_": [], "_value2member_map_": {}, "_unhashable_": []}, **k)
        dt = next((x for x in c.__mro__ if not isinstance(x, EnumType) and x not in (object, ReprEnum) and "__new__" in dir(x) and x in (int, str, float, bytes, tuple, complex)), None)
        c._member_type_ = dt or object; base_new = None
        for x in c.__mro__:
            f = x.__dict__.get("__new__")
            if isinstance(x, EnumType) and x not in _roots and f is not None: base_new = getattr(f, "__func__", f); break
        flag = Flag is not None and issubclass(c, Flag); mask = 0
        for n, v in mem.items():
            args = v if isinstance(v, tuple) and dt is not tuple else (v,)
            if base_new: o = base_new(c, *args); v = getattr(o, "_value_", v)
            elif dt: o = dt.__new__(c, *args); v = getattr(o, "_value_", dt(*args))
            else: o = object.__new__(c)
            o._value_ = v; o._name_ = n; o.__objclass__ = c; o._sort_order_ = len(c._member_names_)
            init = next((x.__dict__["__init__"] for x in c.__mro__ if isinstance(x, EnumType) and x not in _roots and "__init__" in x.__dict__), None)
            if init: init(o, *args)
            v = o._value_; al = None
            for x in c._member_map_.values():
                if x._value_ == v: al = x; break
            if al is not None: o = al
            elif not flag or v and v & v - 1 == 0: c._member_names_.append(n)
            if flag: mask |= v
            c._member_map_[n] = o
            try: c._value2member_map_.setdefault(v, o)
            except TypeError: c._unhashable_.append(v)
            type.__setattr__(c, n, o)
        if flag: c._flag_mask_ = mask; c._boundary_ = boundary or next((b._boundary_ for b in bases if hasattr(b, "_boundary_")), None); c._all_bits_ = (1 << mask.bit_length()) - 1
        return c
    def __call__(cls, value, names=None, *more, module=None, qualname=None, type=None, start=1, boundary=None):
        if names is None and cls._member_map_ or cls._member_map_:
            if more or names is not None: value = (value, names, *more)
            return cls.__new__(cls, value)
        return cls._create(value, names, type, start, module)
    def _create(cls, name, names, typ, start, module):
        if isinstance(names, str): names = names.replace(",", " ").split()
        ns = {"__module__": module or "__main__"}; last = []
        for i, x in enumerate(names.items() if isinstance(names, dict) else names):
            if isinstance(x, str): v = cls._generate_next_value_(x, start, i, last[:]); last.append(v); ns[x] = v
            else: ns[x[0]] = x[1]; last.append(x[1])
        return type(cls)(name, (cls,) if typ is None else (typ, cls), ns)
    def __iter__(cls): return (cls._member_map_[n] for n in cls._member_names_)
    def __reversed__(cls): return (cls._member_map_[n] for n in reversed(cls._member_names_))
    def __len__(cls): return len(cls._member_names_)
    def __bool__(cls): return True
    def __getitem__(cls, n): return cls._member_map_[n]
    def __contains__(cls, v):
        if isinstance(v, cls): return True
        try: cls(v); return True
        except ValueError: return False
    @property
    def __members__(cls): return dict(cls._member_map_)
    def __setattr__(cls, n, v):
        if n in cls.__dict__.get("_member_map_", {}): raise AttributeError(f"cannot reassign member {n!r}")
        type.__setattr__(cls, n, v)
    def __repr__(cls): return f"<{'flag' if Flag is not None and issubclass(cls, Flag) else 'enum'} {cls.__name__!r}>"
EnumMeta = EnumType; Flag = None; ReprEnum = None; _roots = []
class _Name:
    def __init__(self, a, n): self.a = a; self.n = n
    def __get__(self, o, t=None):
        if o is None:
            m = t.__dict__.get("_member_map_", {}).get(self.n)
            if m is not None: return m
            raise AttributeError(f"{t!r} has no attribute {self.n!r}")
        return getattr(o, self.a)
    def __set__(self, o, v): raise AttributeError(f"<enum {type(o).__name__!r}> cannot set attribute {self.n!r}")
class Enum(metaclass=EnumType):
    _enum_root = True; _member_map_ = {}; _member_names_ = []; _value2member_map_ = {}; _unhashable_ = []; _member_type_ = object
    name = _Name("_name_", "name"); value = _Name("_value_", "value")
    def __new__(cls, value):
        if type(value) is cls: return value
        try:
            if (m := cls._value2member_map_.get(value)) is not None: return m
        except TypeError: pass
        for m in cls._member_map_.values():
            if m._value_ == value: return m
        r = cls._missing_(value)
        if isinstance(r, cls): return r
        if r is None: raise ValueError(f"{value!r} is not a valid {cls.__qualname__}")
        raise TypeError(f"error in {cls.__name__}._missing_: returned {r!r} instead of None or a valid member")
    @classmethod
    def _missing_(cls, v): return None
    @staticmethod
    def _generate_next_value_(name, start, count, last):
        if not last: return start
        try: return sorted(last)[-1] + 1
        except TypeError: raise TypeError("unable to sort non-numeric values") from None
    def __repr__(self): v = self._value_; return f"<{type(self).__name__}.{self._name_}: {v!r}>"
    def __str__(self): return f"{type(self).__name__}.{self._name_}"
    def __format__(self, s): return str.__format__(str(self), s)
    def __hash__(self): return hash(self._name_)
    def __eq__(self, o): return self is o or NotImplemented
    def __dir__(self): return ["name", "value"]
    def __copy__(self): return self
    def __deepcopy__(self, memo): return self
    def __reduce_ex__(self, p): return (type(self), (self._value_,))
class ReprEnum(Enum): _enum_root = True
class IntEnum(int, ReprEnum):
    _enum_root = True
    __str__ = lambda s: int.__repr__(s._value_); __format__ = lambda s, f: format(s._value_, f); __eq__ = lambda s, o: s._value_ == o; __hash__ = lambda s: hash(s._value_)
class StrEnum(str, ReprEnum):
    _enum_root = True
    __str__ = lambda s: s._value_; __format__ = lambda s, f: format(s._value_, f); __eq__ = lambda s, o: s._value_ == o; __hash__ = lambda s: hash(s._value_)
    @staticmethod
    def _generate_next_value_(name, start, count, last): return name.lower()
class FlagBoundary: 
    def __init__(self, n): self.n = n
    def __repr__(self): return f"<FlagBoundary.{self.n}: {self.n.lower()!r}>"
STRICT = FlagBoundary("STRICT"); CONFORM = FlagBoundary("CONFORM"); EJECT = FlagBoundary("EJECT"); KEEP = FlagBoundary("KEEP")
FlagBoundary.STRICT = STRICT; FlagBoundary.CONFORM = CONFORM; FlagBoundary.EJECT = EJECT; FlagBoundary.KEEP = KEEP
class Flag(Enum):
    _enum_root = True; _boundary_ = STRICT; _flag_mask_ = 0; _all_bits_ = 0
    @staticmethod
    def _generate_next_value_(name, start, count, last): return 1 << max(last).bit_length() if last and max(last) > 0 else start
    @classmethod
    def _missing_(cls, v):
        if not isinstance(v, int): raise ValueError(f"{v!r} is not a valid {cls.__qualname__}")
        b = cls._boundary_; bad = v & ~cls._flag_mask_ if v >= 0 else 0
        if v < 0: v = cls._all_bits_ + 1 + v if b is not KEEP else v & cls._all_bits_; v &= cls._flag_mask_
        if bad:
            if b is STRICT: n = max(v.bit_length(), cls._flag_mask_.bit_length()); raise ValueError(f"{cls!r} invalid value {v}\n    given 0b0 {v:0{n}b}\n  allowed 0b0 {cls._flag_mask_:0{n}b}")
            if b is CONFORM: v &= cls._flag_mask_
            elif b is EJECT: return v
        if v in cls._value2member_map_: return cls._value2member_map_[v]
        o = cls._member_type_.__new__(cls, v) if cls._member_type_ is not object else object.__new__(cls)
        ns = [m._name_ for m in cls if m._value_ & v]; rest = v & ~cls._flag_mask_
        o._name_ = "|".join(ns) + (f"|{rest}" if rest else "") if ns else None; o._value_ = v; cls._value2member_map_[v] = o; return o
    def __iter__(self): return (m for m in type(self) if m._value_ & self._value_)
    def __len__(self): return self._value_.bit_count()
    def __bool__(self): return bool(self._value_)
    def __contains__(self, o):
        if not isinstance(o, type(self)): raise TypeError(f"unsupported operand type(s) for 'in': {type(o).__qualname__!r} and {type(self).__qualname__!r}")
        return o._value_ & self._value_ == o._value_
    def _v(self, o): return o._value_ if isinstance(o, type(self)) else o if self._member_type_ is not object and isinstance(o, self._member_type_) else None
    def __or__(self, o): v = self._v(o); return NotImplemented if v is None else type(self)(self._value_ | v)
    def __and__(self, o): v = self._v(o); return NotImplemented if v is None else type(self)(self._value_ & v)
    def __xor__(self, o): v = self._v(o); return NotImplemented if v is None else type(self)(self._value_ ^ v)
    def __invert__(self): return type(self)(self._flag_mask_ & ~self._value_)
    __ror__ = __or__; __rand__ = __and__; __rxor__ = __xor__
    def __repr__(self): return f"<{type(self).__name__}: {self._value_!r}>" if self._name_ is None else f"<{type(self).__name__}.{self._name_}: {self._value_!r}>"
    def __str__(self): return f"{type(self).__name__}({self._value_!r})" if self._name_ is None else f"{type(self).__name__}.{self._name_}"
class IntFlag(int, Flag):
    _enum_root = True; _boundary_ = KEEP
    __str__ = lambda s: int.__repr__(s._value_); __format__ = lambda s, f: format(s._value_, f); __eq__ = lambda s, o: s._value_ == o; __hash__ = lambda s: hash(s._value_); __bool__ = lambda s: bool(s._value_)
    __or__ = Flag.__or__; __and__ = Flag.__and__; __xor__ = Flag.__xor__; __invert__ = Flag.__invert__; __ror__ = Flag.__or__; __rand__ = Flag.__and__; __rxor__ = Flag.__xor__
_roots += [Enum, ReprEnum, IntEnum, StrEnum, Flag, IntFlag]
def unique(c):
    d = [f"{a} -> {m._name_}" for a, m in c._member_map_.items() if a != m._name_]
    if d: raise ValueError(f"duplicate values found in {c!r}: {', '.join(d)}")
    return c
def verify(*a): return lambda c: c
def global_enum(c): return c
property = _Prop
