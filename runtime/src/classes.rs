//! Builtin type table, constructors, special attributes and builtin methods.
#![allow(dead_code)]
use crate::call::*;
use crate::dict::Dict;
use crate::ops::*;
use crate::value::*;
use crate::{err, intern, rt};
use num_bigint::BigInt;
use num_traits::{FromPrimitive, Num, Signed, ToPrimitive, Zero};

macro_rules! ids { ($($n:ident $s:literal $b:expr),* $(,)?) => {
    #[allow(non_camel_case_types, clippy::upper_case_acronyms)] #[repr(u32)] enum Id { $($n),* }
    $(pub const $n: u32 = Id::$n as u32;)*
    pub const TYPES: &[(&str, u32)] = &[$(($s, $b)),*];
} }
ids! {
    OBJECT "object" 0, TYPE "type" 0, INT "int" 0, BOOL "bool" INT, FLOAT "float" 0, COMPLEX "complex" 0, STR "str" 0, BYTES "bytes" 0, BYTEARRAY "bytearray" 0,
    LIST "list" 0, TUPLE "tuple" 0, DICT "dict" 0, FROZENDICT "frozendict" 0, SET "set" 0, FROZENSET "frozenset" 0, RANGE "range" 0, SLICE "slice" 0,
    FUNCTION "function" 0, BUILTINFN "builtin_function_or_method" 0, METHOD "method" 0, MODULE "module" 0, GENERATOR "generator" 0, COROUTINE "coroutine" 0, ASYNCGEN "async_generator" 0, COROWRAP "coroutine_wrapper" 0,
    NONETYPE "NoneType" 0, ELLIPSIST "ellipsis" 0, NOTIMPLT "NotImplementedType" 0, PROPERTY "property" 0, STATICMETHOD "staticmethod" 0, CLASSMETHOD "classmethod" 0, SUPER "super" 0, CELL "cell" 0,
    ITERATOR "iterator" 0, MAPT "map" 0, FILTERT "filter" 0, ZIPT "zip" 0, ENUMT "enumerate" 0, REVT "reversed" 0, DKEYS "dict_keys" 0, DVALUES "dict_values" 0, DITEMS "dict_items" 0, LAZY "lazy_import" 0,
    ALIAS "GenericAlias" 0, UNION "Union" 0, TRACEBACKT "traceback" 0, FRAMET "frame" 0, CODET "code" 0,
    BASEEXC "BaseException" 0, EXC "Exception" BASEEXC, GENEXIT "GeneratorExit" BASEEXC, SYSEXIT "SystemExit" BASEEXC, KBINT "KeyboardInterrupt" BASEEXC,
    ARITH "ArithmeticError" EXC, ZERODIV "ZeroDivisionError" ARITH, OVERFLOW "OverflowError" ARITH, FPERR "FloatingPointError" ARITH, ASSERTERR "AssertionError" EXC, ATTRERR "AttributeError" EXC,
    BUFFERERR "BufferError" EXC, EOFERR "EOFError" EXC, IMPORTERR "ImportError" EXC, MODNOTFOUND "ModuleNotFoundError" IMPORTERR, LOOKUPERR "LookupError" EXC, INDEXERR "IndexError" LOOKUPERR, KEYERR "KeyError" LOOKUPERR,
    MEMERR "MemoryError" EXC, NAMEERR "NameError" EXC, UNBOUNDERR "UnboundLocalError" NAMEERR, OSERR "OSError" EXC, FNFERR "FileNotFoundError" OSERR, FEXISTS "FileExistsError" OSERR, PERMERR "PermissionError" OSERR, TIMEOUTERR "TimeoutError" OSERR,
    ISDIRERR "IsADirectoryError" OSERR, NOTDIRERR "NotADirectoryError" OSERR, CONNERR "ConnectionError" OSERR, REFERR "ReferenceError" EXC, RUNTIMEERR "RuntimeError" EXC, NOTIMPLERR "NotImplementedError" RUNTIMEERR, RECERR "RecursionError" RUNTIMEERR,
    STOPITER "StopIteration" EXC, STOPASYNC "StopAsyncIteration" EXC, SYNTAXERR "SyntaxError" EXC, INDENTERR "IndentationError" SYNTAXERR, SYSERR "SystemError" EXC, TYPEERR "TypeError" EXC, VALUEERR "ValueError" EXC,
    UNICODEERR "UnicodeError" VALUEERR, UNIDECERR "UnicodeDecodeError" UNICODEERR, UNIENCERR "UnicodeEncodeError" UNICODEERR, WARNING "Warning" EXC, USERWARN "UserWarning" WARNING, DEPWARN "DeprecationWarning" WARNING, RTWARN "RuntimeWarning" WARNING, SYNWARN "SyntaxWarning" WARNING, FUTWARN "FutureWarning" WARNING,
    BASEEXCGROUP "BaseExceptionGroup" BASEEXC, EXCGROUP "ExceptionGroup" EXC,
}

pub fn init_types() {
    let r = rt();
    for (i, (n, b)) in TYPES.iter().enumerate() {
        let name = intern(n);
        let kind = if i as u32 >= BASEEXC { BASEEXC } else { i as u32 };
        let c = V::new(K::Class(Box::new(Class { name, qualname: name, bases: vec![], mro: vec![], d: Dict::new(), kind, meta: NULL, builtin: true, ver: 0, info: Info::NONE, room: 0 })));
        r.classes.push(c);
        let cl = c.as_class().unwrap();
        cl.mro.push(c);
        if i > 0 { let b = r.classes[*b as usize]; cl.bases.push(b); cl.mro.extend_from_slice(&b.as_class().unwrap().mro) }
    }
    let g = cls(EXCGROUP).as_class().unwrap(); g.bases.insert(0, cls(BASEEXCGROUP)); g.mro.insert(1, cls(BASEEXCGROUP));
    for c in r.classes.clone() { c.as_class().unwrap().meta = r.classes[TYPE as usize] }
    for (t, n, f) in crate::more::MORE.iter().flat_map(|m| m.iter()).chain(METHODS).chain(crate::strfmt::STR_METHODS) {
        cls(*t).as_class().unwrap().d.sets(n, V::new(K::Native(Native::new(n, *f, !matches!(*t, OBJECT | TYPE | BASEEXC), true))));
    }
    for (t, n) in [(DICT, "fromkeys"), (INT, "from_bytes"), (BYTES, "fromhex"), (FLOAT, "fromhex"), (FROZENDICT, "fromkeys"), (OBJECT, "__init_subclass__")] {
        let d = &mut cls(t).as_class().unwrap().d;
        if let Some(f) = d.gets(n) { if let Some(K::Native(nf)) = f.k() { nf.unwrap = false } d.sets(n, V::new(K::ClassM(f))) }
    }
    for (t, n) in [(STR, "maketrans"), (BYTES, "maketrans")] { let d = &mut cls(t).as_class().unwrap().d; if let Some(f) = d.gets(n) { d.sets(n, V::new(K::StaticM(f))) } }
    let ob = &mut cls(OBJECT).as_class().unwrap().d;
    let seqs = [STR, BYTES, BYTEARRAY, LIST, TUPLE, DICT, FROZENDICT, SET, FROZENSET, RANGE, DKEYS, DVALUES, DITEMS];
    for (n, skip) in [("__len__", &[][..]), ("__contains__", &[]), ("__iter__", &[]), ("__getitem__", &[SET, FROZENSET, DKEYS, DVALUES, DITEMS]), ("__setitem__", &[STR, BYTES, TUPLE, FROZENDICT, SET, FROZENSET, RANGE, DKEYS, DVALUES, DITEMS]), ("__delitem__", &[STR, BYTES, TUPLE, FROZENDICT, SET, FROZENSET, RANGE, DKEYS, DVALUES, DITEMS])] {
        let f = ob.del(intern(n)).ok().flatten().unwrap();
        if let Some(K::Native(nf)) = f.k() { nf.unwrap = true }
        for t in seqs { if !skip.contains(&t) { cls(t).as_class().unwrap().d.sets(n, f) } }
        if n == "__iter__" { for t in [ITERATOR, MAPT, FILTERT, ZIPT, ENUMT, REVT, COROWRAP] { cls(t).as_class().unwrap().d.sets(n, f) } }
    }
    for t in [LIST, DICT, SET, BYTEARRAY] { cls(t).as_class().unwrap().d.sets("__hash__", NONE) }
}
pub fn make_exc(id: u32, args: Vec<V>) -> V { let mut d = Dict::new(); d.sets("args", V::tuple(args)); V::new(K::Inst(Inst { cls: cls(id), d: d.into(), payload: NULL })) }

pub fn nargs(name: &str, a: &[V], lo: usize, hi: usize) -> R<()> {
    if a.len() < lo || a.len() > hi { return err(TYPEERR, if lo == hi { if lo == 1 && !matches!(name, "sorted") { format!("{}() takes exactly one argument ({} given)", name, a.len()) } else { format!("{} expected {} argument{}, got {}", name, lo, if lo == 1 { "" } else { "s" }, a.len()) } } else { let (w, c) = if a.len() < lo { ("least", lo) } else { ("most", hi) }; format!("{} expected at {} {} argument{}, got {}", name, w, c, if c == 1 { "" } else { "s" }, a.len()) }) }
    Ok(())
}
pub fn sarg(v: V, what: &str) -> R<&'static str> { match v.un().as_str() { Some(s) => Ok(s), None => err(TYPEERR, format!("{} must be str, not {}", what, tname(v))) } }

pub fn parse_int(s: &str, base: u32) -> Option<BigInt> {
    let t = s.trim(); let (neg, t) = if let Some(x) = t.strip_prefix('-') { (true, x) } else { (false, t.strip_prefix('+').unwrap_or(t)) };
    let l = t.to_ascii_lowercase();
    let (base, body) = match (base, l.get(..2)) { (0 | 16, Some("0x")) => (16, &l[2..]), (0 | 8, Some("0o")) => (8, &l[2..]), (0 | 2, Some("0b")) => (2, &l[2..]), (0, _) => { if l.len() > 1 && l.starts_with('0') && l.chars().any(|c| c != '0' && c != '_') { return None } (10, &l[..]) } (b, _) => (b, &l[..]) };
    if body.is_empty() || body.ends_with('_') || body.contains("__") || (body.starts_with('_') && body.len() == l.len()) || body.starts_with(['+', '-']) { return None }
    let b = BigInt::from_str_radix(&body.replace('_', ""), base).ok()?;
    Some(if neg { -b } else { b })
}
pub fn parse_float(s: &str) -> Option<f64> {
    let t = s.trim().to_ascii_lowercase();
    let u = t.trim_start_matches(['+', '-']);
    if t.len() - u.len() > 1 { return None }
    match u { "inf" | "infinity" => return Some(if t.starts_with('-') { f64::NEG_INFINITY } else { f64::INFINITY }), "nan" => return Some(f64::NAN), _ => {} }
    if !u.starts_with(|c: char| c.is_ascii_digit() || c == '.') || t.ends_with('_') || t.contains("__") { return None }
    t.replace('_', "").parse().ok()
}
pub fn construct(kind: u32, a: &[V], kw: &Kw) -> R {
    let name = TYPES[kind as usize].0;
    let x = a.first().copied();
    if !matches!(kind, DICT | FROZENDICT | INT | STR | COMPLEX | PROPERTY | ENUMT | ZIPT | MAPT | BYTES | EXC | LIST | TUPLE | SUPER) && !kw.names.is_empty() { return err(TYPEERR, format!("{}() takes no keyword arguments", name)) }
    Ok(match kind {
        OBJECT => V::new(K::Inst(Inst { cls: cls(OBJECT), d: Dict::new().into(), payload: NULL })),
        TYPE => match a { [x] => type_of(*x), [n, b, d] => return new_type(cls(TYPE), *n, b.seq().unwrap_or(&[]), match d.un().as_dict() { Some(d) => d, None => return err(TYPEERR, "type() argument 3 must be dict".into()) }, kw), _ => return err(TYPEERR, "type() takes 1 or 3 arguments".into()) },
        BOOL => V::b(match x { Some(v) => truth(v)?, None => false }),
        INT => {
            nargs("int", a, 0, 2)?;
            let v = match x { None => return Ok(V::int32(0)), Some(v) => v };
            let base = a.get(1).copied().or(kw.get("base"));
            let u = v.un();
            if let Some(b) = base {
                let s = match u.k() { Some(K::Bytes(b, _)) => String::from_utf8_lossy(b).into_owned(), _ => match u.as_str() { Some(s) => s.into(), None => return err(TYPEERR, "int() can't convert non-string with explicit base".into()) } };
                let bn = index(b)?; if bn != 0 && !(2..=36).contains(&bn) { return err(VALUEERR, "int() base must be >= 2 and <= 36, or 0".into()) }
                return match parse_int(&s, bn as u32) { Some(b) => Ok(V::big(b)), None => err(VALUEERR, format!("invalid literal for int() with base {}: {}", bn, srepr(&s))) };
            }
            for n in ["__int__", "__index__", "__trunc__"] { if let Some(r) = dunder(v, n, &[]) { return r } }
            if u.is_f() { let f = u.fl(); if f.is_nan() { return err(VALUEERR, "cannot convert float NaN to integer".into()) } if f.is_infinite() { return err(OVERFLOW, "cannot convert float infinity to integer".into()) } return Ok(if f.abs() < 9e18 { V::int(f as i64) } else { V::big(BigInt::from_f64(f.trunc()).unwrap()) }) }
            if let Some(b) = u.as_i64() { return Ok(V::int(b)) }
            if let Some(b) = u.as_big() { return Ok(V::big(b)) }
            let s = match u.k() { Some(K::Bytes(b, _)) => String::from_utf8_lossy(b).into_owned(), _ => match u.as_str() { Some(s) => s.into(), None => return err(TYPEERR, format!("int() argument must be a string, a bytes-like object or a real number, not '{}'", tname(v))) } };
            match parse_int(&s, 10) { Some(b) => V::big(b), None => return err(VALUEERR, format!("invalid literal for int() with base 10: {}", srepr(&s))) }
        }
        FLOAT => {
            nargs("float", a, 0, 1)?;
            let v = match x { None => return Ok(V::f(0.0)), Some(v) => v };
            for n in ["__float__", "__index__"] { if let Some(r) = dunder(v, n, &[]) { let r = r?; return Ok(V::f(r.as_f64().unwrap_or(f64::NAN))) } }
            if let Some(f) = v.as_f64() { if f.is_infinite() && v.un().as_big().is_some() { return err(OVERFLOW, "int too large to convert to float".into()) } return Ok(V::f(f)) }
            match v.un().as_str() { Some(s) => match parse_float(s) { Some(f) => V::f(f), None => return err(VALUEERR, format!("could not convert string to float: {}", srepr(s))) }, None => return err(TYPEERR, format!("float() argument must be a string or a real number, not '{}'", tname(v))) }
        }
        COMPLEX => {
            let re = a.first().copied().or(kw.get("real")); let im = a.get(1).copied().or(kw.get("imag"));
            if let Some(s) = re.and_then(|v| v.un().as_str()) { return match parse_complex(s) { Some((a, b)) => Ok(V::new(K::Complex(a, b))), None => err(VALUEERR, "complex() arg is a malformed string".into()) } }
            if let Some(r) = re.and_then(|v| dunder(v, "__complex__", &[])) { return r }
            let g = |v: Option<V>| -> R<(f64, f64)> { match v { None => Ok((0.0, 0.0)), Some(v) => match to_c(v) { Some(c) => Ok(c), None => err(TYPEERR, format!("complex() argument must be a string or a number, not '{}'", tname(v))) } } };
            let (p, q) = g(re)?; let (r, s) = g(im)?; V::new(K::Complex(p - s, q + r))
        }
        STR => match x.or(kw.get("object")) { None => intern(""), Some(v) => if a.len() > 1 || kw.get("encoding").is_some() { { if let Some(e) = a.get(1) { sarg(*e, "str() argument 'encoding'")?; } return bytes_decode(a, kw) } } else { vstr(v)? } },
        BYTES | BYTEARRAY => {
            let b = match x { None => vec![], Some(v) => {
                if let Some(r) = dunder(v, "__bytes__", &[]) { return r }
                match v.un().k() { Some(K::Bytes(b, _)) => b.clone(), Some(K::Str(s)) => { if a.len() < 2 && kw.names.is_empty() { return err(TYPEERR, "string argument without an encoding".into()) } s.s.as_bytes().to_vec() }
                    _ => if let Some(n) = v.as_i64() { if n < 0 { return err(VALUEERR, "negative count".into()) } vec![0; n as usize] } else { let mut o = vec![]; for x in to_vec(v)? { let i = index(x)?; if !(0..256).contains(&i) { return err(VALUEERR, "bytes must be in range(0, 256)".into()) } o.push(i as u8) } o } } } };
            V::new(K::Bytes(b, kind == BYTEARRAY))
        }
        LIST => { nargs(name, a, 0, 1)?; V::list(match x { Some(v) => to_vec(v)?, None => vec![] }) }
        TUPLE => { nargs(name, a, 0, 1)?; match x { Some(v) => if let (Some(K::Tuple(_)), true) = (v.k(), true) { v } else { V::tuple(to_vec(v)?) }, None => V::tuple(vec![]) } }
        SET | FROZENSET => { nargs(name, a, 0, 1)?; let mut d = Dict::new(); if let Some(v) = x { if let (Some(K::Set(_, true)), FROZENSET) = (v.k(), kind) { return Ok(v) } for k in to_vec(v)? { d.set(k, NONE)? } } V::new(K::Set(d, kind == FROZENSET)) }
        DICT | FROZENDICT => { nargs(name, a, 0, 1)?; let mut d = Dict::new(); dict_update(&mut d, a, kw)?; V::new(K::Dict(d, kind == FROZENDICT)) }
        RANGE => { nargs(name, a, 1, 3)?; let v: Vec<i64> = { let mut o = vec![]; for x in a { o.push(index(*x)?) } o }; let (s, e, t) = match v[..] { [e] => (0, e, 1), [s, e] => (s, e, 1), _ => (v[0], v[1], v[2]) }; if t == 0 { return err(VALUEERR, "range() arg 3 must not be zero".into()) } V::new(K::Range(s, e, t)) }
        SLICE => { nargs(name, a, 1, 3)?; match a { [e] => V::new(K::Slice(NONE, *e, NONE)), [s, e] => V::new(K::Slice(*s, *e, NONE)), _ => V::new(K::Slice(a[0], a[1], a[2])) } }
        PROPERTY => { let g = |i: usize, n: &str| a.get(i).copied().or(kw.get(n)).unwrap_or(NONE); V::new(K::Property(g(0, "fget"), g(1, "fset"), g(2, "fdel"), g(3, "doc"))) }
        STATICMETHOD => { nargs(name, a, 1, 1)?; V::new(K::StaticM(a[0])) } CLASSMETHOD => { nargs(name, a, 1, 1)?; V::new(K::ClassM(a[0])) }
        SUPER => { nargs(name, a, 2, 2)?; return super_new(a[0], a[1]) }
        MAPT => { if a.len() < 2 { return err(TYPEERR, "map() must have at least two arguments.".into()) } let mut l = vec![]; for x in &a[1..] { l.push(iter(*x)?) } V::iter(It::Map(a[0], l)) }
        FILTERT => { nargs(name, a, 2, 2)?; V::iter(It::Filter(a[0], iter(a[1])?)) }
        ZIPT => { let mut l = vec![]; for x in a { l.push(iter(*x)?) } let st = match kw.get("strict") { Some(v) => truth(v)?, None => false }; V::iter(It::Zip(l, st)) }
        ENUMT => { let n = a.get(1).copied().or(kw.get("start")).unwrap_or(V::int32(0)); match x.or(kw.get("iterable")) { Some(v) => V::iter(It::Enum(iter(v)?, n)), None => return err(TYPEERR, "enumerate() missing required argument 'iterable'".into()) } }
        REVT => {
            nargs(name, a, 1, 1)?; let v = a[0];
            if let Some(r) = dunder(v, "__reversed__", &[]) { return r }
            match v.un().k() { Some(K::Dict(d, _)) => V::iter(It::RevDict(v.un(), d.e.len() as isize - 1, 0)), Some(K::View(dv, w)) => V::iter(It::RevDict(*dv, dv.as_dict().unwrap().e.len() as isize - 1, *w)), Some(K::Set(..)) | Some(K::Gen(_)) | Some(K::Iter(_)) => return err(TYPEERR, format!("'{}' object is not reversible", tname(v))), _ => { if v.seq().is_none() && !matches!(v.un().k(), Some(K::Str(_) | K::Bytes(..) | K::Range(..) | K::List(_) | K::Tuple(_))) && getattr_opt(v, intern("__getitem__"))?.is_none() { return err(TYPEERR, format!("'{}' object is not reversible", tname(v))) } V::iter(It::Rev(v, len(v)? as isize - 1)) } }
        }
        NONETYPE => NONE,
        METHOD => { nargs("method", a, 2, 2)?; V::new(K::Bound(a[0], a[1])) }
        MODULE => V::new(K::Module(Box::new(Module { name: a[0], file: NONE, slots: Dict::new(), base: 0, d: Dict::new(), state: 2, code: 0 }))),
        _ => return err(TYPEERR, format!("cannot create '{}' instances", name)),
    })
}
fn parse_complex(s: &str) -> Option<(f64, f64)> {
    let t = s.trim().trim_start_matches('(').trim_end_matches(')');
    if !t.ends_with(['j', 'J']) { return parse_float(t).map(|f| (f, 0.0)) }
    let t = &t[..t.len() - 1];
    let sp = t.char_indices().skip(1).filter(|(i, c)| matches!(c, '+' | '-') && !matches!(t.as_bytes()[i - 1], b'e' | b'E')).last().map(|(i, _)| i);
    let im = |x: &str| match x { "" | "+" => Some(1.0), "-" => Some(-1.0), x => parse_float(x) };
    match sp { Some(i) => Some((parse_float(&t[..i])?, im(&t[i..])?)), None => Some((0.0, im(t)?)) }
}
pub fn dict_update(d: &mut Dict, a: &[V], kw: &Kw) -> R<()> {
    if let Some(&x) = a.first() {
        if let (Some(o), None) = (x.un().as_dict(), dunder_f(x, "keys")) { for (k, v) in o.items() { d.set(k, v)? } }
        else if let Some(f) = getattr_opt(x, intern("keys"))? { for k in to_vec(callv(f, &[])?)? { let v = getitem(x, k)?; d.set(k, v)? } }
        else { for (i, p) in to_vec(x)?.into_iter().enumerate() { let q = match iter(p) { Ok(_) => to_vec(p)?, Err(_) if exc_is(TYPEERR) => return err(TYPEERR, "object is not iterable".into()), Err(e) => return Err(e) }; if q.len() != 2 { return err(VALUEERR, format!("dictionary update sequence element #{} has length {}; 2 is required", i, q.len())) } d.set(q[0], q[1])? } }
    }
    for (k, v) in kw.names.iter().zip(kw.vals) { d.set(*k, *v)? }
    Ok(())
}
fn dunder_f(v: V, n: &str) -> Option<V> { v.as_inst().and_then(|i| lookups(i.cls, n)).filter(|f| !matches!(f.k(), Some(K::Native(_)))) }

pub fn make_alias(o: V, i: V) -> V {
    let mut d = Dict::new(); d.sets("__origin__", o);
    d.sets("__args__", if matches!(i.k(), Some(K::Tuple(_))) { i } else { V::tuple(vec![i]) });
    V::new(K::Inst(Inst { cls: cls(ALIAS), d: d.into(), payload: NULL }))
}
pub fn make_union(a: V, b: V) -> V {
    let mut l: Vec<V> = vec![];
    for x in [a, b] { let xs = match x.as_inst() { Some(i) if i.cls == cls(UNION) => i.d.gets("__args__").unwrap().seq().unwrap().to_vec(), _ => vec![if x == NONE { cls(NONETYPE) } else { x }] }; for y in xs { if !l.contains(&y) { l.push(y) } } }
    if l.len() == 1 { return l[0] }
    let mut d = Dict::new(); d.sets("__args__", V::tuple(l)); V::new(K::Inst(Inst { cls: cls(UNION), d: d.into(), payload: NULL }))
}
pub fn is_typelike(v: V) -> bool { v.as_inst().map_or(false, |i| i.cls == cls(ALIAS) || i.cls == cls(UNION) || lookups(i.cls, "\0typelike").is_some() || i.cls.as_class().unwrap().d.gets("__module__").map_or(false, |m| m.s() == "typing")) }
pub fn alias_repr(v: V) -> R<String> {
    let i = v.as_inst().unwrap();
    let one = |x: V| -> R<String> { if x == cls(NONETYPE) { return Ok("None".into()) } if x == ELLIPSIS { return Ok("...".into()) } match x.as_class() { Some(c) => { let m = c.d.gets("__module__").map(|m| m.s()).unwrap_or("builtins"); Ok(if m == "builtins" { c.qualname.s().into() } else { format!("{}.{}", m, c.qualname.s()) }) } None => if let Some(l) = x.as_list() { let mut o = vec![]; for y in l.clone() { o.push(y) } let mut s = vec![]; for y in o { s.push(match y.as_class() { Some(c) => c.name.s().to_string(), None => repr(y)? }) } Ok(format!("[{}]", s.join(", "))) } else { repr(x) } } };
    let mut p = vec![]; for x in i.d.gets("__args__").unwrap().seq().unwrap() { p.push(one(*x)?) }
    Ok(if i.cls == cls(UNION) { p.join(" | ") } else { format!("{}[{}]", one(i.d.gets("__origin__").unwrap())?, if p.is_empty() { "()".into() } else { p.join(", ") }) })
}
pub fn isinstance(v: V, c: V) -> R<bool> {
    if let Some(cl) = c.as_class() {
        if type_of(v) == c { return Ok(true) }
        if cl.meta != cls(TYPE) { if let Some(r) = dunder(c, "__instancecheck__", &[v]) { return truth(r?) } }
        return Ok(is_sub(type_of(v), c));
    }
    if let Some(K::Tuple(t)) = c.k() { for x in t.iter() { if isinstance(v, *x)? { return Ok(true) } } return Ok(false) }
    if let Some(i) = c.as_inst() { if i.cls == cls(UNION) { return isinstance(v, i.d.gets("__args__").unwrap()) } if let Some(r) = dunder(c, "__instancecheck__", &[v]) { return truth(r?) } }
    err(TYPEERR, "isinstance() arg 2 must be a type, a tuple of types, or a union".into())
}
pub fn issubclass(v: V, c: V) -> R<bool> {
    if v.as_class().is_none() { return err(TYPEERR, "issubclass() arg 1 must be a class".into()) }
    if let Some(cl) = c.as_class() { if cl.meta != cls(TYPE) { if let Some(r) = dunder(c, "__subclasscheck__", &[v]) { return truth(r?) } } return Ok(is_sub(v, c)) }
    if let Some(K::Tuple(t)) = c.k() { for x in t.iter() { if issubclass(v, *x)? { return Ok(true) } } return Ok(false) }
    if let Some(i) = c.as_inst() { if i.cls == cls(UNION) { return issubclass(v, i.d.gets("__args__").unwrap()) } }
    err(TYPEERR, "issubclass() arg 2 must be a class, a tuple of classes, or a union".into())
}
pub fn annotations(holder: &mut Dict) -> R {
    if let Some(a) = holder.gets("__annotations__") { return Ok(a) }
    let r = match holder.gets("__annotate__") { Some(f) if f != NONE => callv(f, &[V::int32(1)])?, _ => V::dict(Dict::new()) };
    holder.sets("__annotations__", r); Ok(r)
}
pub fn class_special(o: V, c: &mut Class, n: &str) -> R<Option<V>> {
    if !n.starts_with("__") { return Ok(None) }
    Ok(Some(match n {
        "__name__" => c.name, "__qualname__" => c.qualname, "__mro__" => V::tuple(c.mro.clone()), "__bases__" => V::tuple(c.bases.clone()), "__base__" => c.bases.first().copied().unwrap_or(NONE), "__class__" => c.meta,
        "__dict__" => { let mut d = Dict::new(); for (k, v) in c.d.items() { if !k.s().starts_with('\0') { d.set(k, v)? } } V::dict(d) }
        "__module__" => c.d.gets(n).unwrap_or(intern("builtins")), "__doc__" => c.d.gets(n).unwrap_or(NONE), "__annotations__" => annotations(&mut c.d)?, "__annotate__" => c.d.gets(n).unwrap_or(NONE), "__type_params__" => c.d.gets(n).unwrap_or(V::tuple(vec![])),
        _ => { let _ = o; return Ok(None) }
    }))
}
pub fn special_attr(o: V, n: &str) -> R<Option<V>> {
    if n == "__class__" { return Ok(Some(type_of(o))) }
    if n == "__doc__" && !matches!(o.k(), Some(K::Func(_) | K::Property(..))) { return Ok(Some(NONE)) }
    Ok(match o.k() {
        Some(K::Func(f)) => Some(match n { "__name__" => f.name, "__qualname__" => f.qualname, "__doc__" => if f.code.doc.null() { NONE } else { f.code.doc }, "__module__" => match f.module.k() { Some(K::Module(m)) => m.name, _ => NONE },
            "__dict__" => V::dict(f.d.clone()), "__defaults__" => if f.defaults.null() { NONE } else { f.defaults }, "__kwdefaults__" => if f.kwdefaults.null() { NONE } else { f.kwdefaults }, "__type_params__" => V::tuple(vec![]),
            "__annotations__" => { if f.d.gets("__annotate__").is_none() && !f.annotate.null() { f.d.sets("__annotate__", f.annotate) } annotations(&mut f.d)? }
            "__annotate__" => if f.annotate.null() { NONE } else { f.annotate }, "__globals__" => match f.module.k() { Some(K::Module(m)) => mod_dict(m), _ => NONE },
            "__closure__" => if f.closure.null() { NONE } else { f.closure }, "__code__" => o, "co_name" => f.code.name, "co_argcount" => V::int32(f.code.npos as i32), "co_varnames" => V::tuple(f.code.params.clone()), "co_firstlineno" => V::int32(f.code.line as i32), "co_flags" => V::int32(f.code.flags as i32), "co_filename" => f.code.file, "co_kwonlyargcount" => V::int32(f.code.nkw as i32), "co_posonlyargcount" => V::int32(f.code.nposonly as i32), _ => return Ok(None) }),
        Some(K::Native(nf)) => match n { "__name__" | "__qualname__" => Some(intern(nf.name)), "__module__" => Some(intern("builtins")), _ => None },
        Some(K::Slice(a, b, c)) => match n { "start" => Some(*a), "stop" => Some(*b), "step" => Some(*c), _ => None },
        Some(K::Range(a, b, c)) => match n { "start" => Some(V::int(*a)), "stop" => Some(V::int(*b)), "step" => Some(V::int(*c)), _ => None },
        Some(K::Complex(a, b)) => match n { "real" => Some(V::f(*a)), "imag" => Some(V::f(*b)), _ => None },
        Some(K::Property(a, b, c, d)) => match n { "fget" => Some(*a), "fset" => Some(*b), "fdel" => Some(*c), "__doc__" => if *d != NONE { Some(*d) } else { getattr_opt(*a, intern("__doc__"))? }, "__name__" => getattr_opt(*a, intern("__name__"))?, _ => None },
        Some(K::Cell(v)) => if n == "cell_contents" { if v.null() { return err(VALUEERR, "cell is empty".into()) } Some(*v) } else { None },
        Some(K::StaticM(f)) | Some(K::ClassM(f)) => match n { "__func__" | "__wrapped__" => Some(*f), _ => getattr_opt(*f, intern(n))? },
        Some(K::Gen(g)) => match n { "gi_running" | "cr_running" | "ag_running" => Some(V::b(g.running)), "__name__" => Some(func(g.func).name), "__qualname__" => Some(func(g.func).qualname), "gi_frame" | "cr_frame" => Some(if g.state == u32::MAX { NONE } else { TRUE }), _ => None },
        _ => if o.as_f64().is_some() { match n { "real" | "numerator" => Some(if o.is_bool() { V::int(o.as_i64().unwrap()) } else { o }), "imag" => Some(if o.is_f() { V::f(0.0) } else { V::int32(0) }), "denominator" => Some(V::int32(1)), _ => None } } else { None },
    })
}
fn exc_of(a: &[V]) -> R<V> {
    let e = a.get(1).copied().unwrap_or(NONE);
    if a.len() > 2 && a[2] != NONE && a[2].as_inst().is_some() { return Ok(a[2]) }
    if e.as_class().is_some() { return callv(e, if a.len() > 2 { &a[2..3] } else { &[] }) }
    Ok(e)
}
pub fn bytes_decode(a: &[V], k: &Kw) -> R { crate::more::decode(a, k) }
fn set_new(d: Dict, like: V) -> V { V::new(K::Set(d, matches!(like.un().k(), Some(K::Set(_, true))))) }
fn as_setv(v: V) -> R { if matches!(v.un().k(), Some(K::Set(..))) { Ok(v.un()) } else { construct(SET, &[v], &Kw::NONE) } }
fn setop(op: u32, a: &[V]) -> R { let mut r = a[0]; if a.len() == 1 { return Ok(set_new(r.as_set().unwrap().clone(), r)) } for x in &a[1..] { r = binop(op, r, as_setv(*x)?)? } Ok(r) }
fn setupd(op: u32, a: &[V]) -> R { let r = setop(op, a)?; *a[0].as_set().unwrap() = r.as_set().unwrap().clone(); Ok(NONE) }
pub fn sort(l: &mut [V], key: V, rev: bool) -> R<()> {
    let mut ks: Vec<(V, V)> = vec![];
    rt().nogc += 1;
    let r = (|| {
        for x in l.iter() { ks.push((if key == NONE { *x } else { callv(key, &[*x])? }, *x)) }
        if rev { ks.reverse() }
        let mut e = None;
        let num = ks.iter().all(|k| k.0.is_i() || k.0.is_f() && !k.0.fl().is_nan());
        if num { ks.sort_by(|a, b| a.0.as_f64().partial_cmp(&b.0.as_f64()).unwrap()) }
        else if ks.iter().all(|k| k.0.as_str().is_some()) { ks.sort_by(|a, b| a.0.s().cmp(b.0.s())) }
        else { ks = msort(ks, &mut e); }
        if e.is_some() { return Err(Pending) }
        if rev { ks.reverse() }
        for (i, k) in ks.iter().enumerate() { l[i] = k.1 }
        Ok(())
    })();
    rt().nogc -= 1; r
}
fn msort(mut v: Vec<(V, V)>, e: &mut Option<Pending>) -> Vec<(V, V)> {
    if v.len() < 2 || e.is_some() { return v }
    let r = v.split_off(v.len() / 2);
    let (l, r) = (msort(v, e), msort(r, e));
    let mut o = Vec::with_capacity(l.len() + r.len()); let (mut i, mut j) = (0, 0);
    while i < l.len() && j < r.len() {
        let lt = if e.is_some() { false } else { match cmp(2, r[j].0, l[i].0).and_then(truth) { Ok(b) => b, Err(p) => { *e = Some(p); false } } };
        if lt { o.push(r[j]); j += 1 } else { o.push(l[i]); i += 1 }
    }
    o.extend_from_slice(&l[i..]); o.extend_from_slice(&r[j..]); o
}
fn list(a: &[V]) -> &'static mut Vec<V> { a[0].as_list().unwrap() }
fn dict(a: &[V]) -> &'static mut Dict { a[0].as_dict().unwrap() }
fn set(a: &[V]) -> &'static mut Dict { a[0].as_set().unwrap() }
fn bytes(a: &[V]) -> &'static mut Vec<u8> { match a[0].k() { Some(K::Bytes(b, _)) => b, _ => panic!() } }
fn seq_index(a: &[V]) -> R { let n = a[0].seq().unwrap().len() as i64; let fix = |v: V| -> R<i64> { let i = index(v)?; Ok(if i < 0 { (i + n).max(0) } else { i }) }; let mut i = match a.get(2) { Some(v) => fix(*v)?, None => 0 }; let hi = match a.get(3) { Some(v) => fix(*v)?, None => i64::MAX };
    while let Some(&x) = a[0].seq().unwrap().get(i as usize) { if i >= hi { break } if eqi(x, a[1])? { return Ok(V::int(i)) } i += 1 } err(VALUEERR, format!("{}.index(x): x not in {}", tname(a[0]), tname(a[0]))) }
fn seq_count(a: &[V]) -> R { let mut n = 0; for x in a[0].seq().unwrap().to_vec() { if eqi(x, a[1])? { n += 1 } } Ok(V::int(n)) }
fn ob(n: u32) -> impl Fn(&[V]) -> R { move |a| { if a.len() < 2 { return err(TYPEERR, "expected 1 argument".into()) } let k = a[0].un(); cmp(n, k, a[1]) } }

type M = (u32, &'static str, NFn);
pub const METHODS: &[M] = &[
    (OBJECT, "__init__", |_, _| Ok(NONE)),
    (OBJECT, "__new__", |a, k| { let c = match a.first() { Some(c) if c.as_class().is_some() => *c, _ => return err(TYPEERR, "object.__new__(X): X is not a type object".into()) }; let cl = c.as_class().unwrap(); if cl.builtin && cl.kind != BASEEXC { if cl.kind == OBJECT && (a.len() > 1 || !k.names.is_empty()) { return err(TYPEERR, "object() takes no arguments".into()) } return construct(cl.kind, &a[1..], k) } object_new(c, &a[1..], k) }),
    (OBJECT, "__repr__", |a, _| { if let Some(i) = a[0].as_inst() { if i.payload.null() && !is_sub(i.cls, cls(BASEEXC)) { let c = i.cls.as_class().unwrap(); return Ok(V::string(format!("<{}.{} object at {:#x}>", c.d.gets("__module__").map_or("builtins", |m| m.s()), c.qualname.s(), a[0].0))) } if is_sub(i.cls, cls(BASEEXC)) { let l = i.d.gets("args").unwrap_or(NONE); let mut o = vec![]; for x in l.seq().unwrap_or(&[]) { o.push(repr(*x)?) } return Ok(V::string(format!("{}({})", tname(a[0]), o.join(", ")))) } } Ok(V::string(repr(a[0].un())?)) }),
    (OBJECT, "__str__", |a, _| { if let Some(i) = a[0].as_inst() { if is_sub(i.cls, cls(BASEEXC)) { let l = i.d.gets("args").unwrap_or(NONE); return match l.seq().unwrap_or(&[]) { [] => Ok(intern("")), [x] => vstr(*x), _ => Ok(V::string(repr(l)?)) } } if !i.payload.null() { return vstr(i.payload) } } Ok(V::string(repr(a[0])?)) }),
    (OBJECT, "__eq__", |a, _| if a[0].un() != a[0] { cmp(0, a[0].un(), a[1].un()) } else { Ok(if a[0] == a[1] { TRUE } else { NOTIMPL }) }),
    (OBJECT, "__ne__", |a, _| Ok(if a[0].un() != a[0] { cmp(1, a[0].un(), a[1].un())? } else if a[0] == a[1] { FALSE } else { NOTIMPL })),
    (OBJECT, "__hash__", |a, _| if a[0].as_inst().is_some() && a[0].un() == a[0] { Ok(V::int(a[0].0 as i64 >> 3)) } else { hash(a[0].un()).map(V::int) }),
    (OBJECT, "__setattr__", |a, _| { object_setattr(a[0], a[1], a[2])?; Ok(NONE) }), (OBJECT, "__delattr__", |a, _| { object_setattr(a[0], a[1], NULL)?; Ok(NONE) }),
    (OBJECT, "__getattribute__", |a, _| { let r = if a[0].as_inst().is_some() { inst_getattr(a[0], a[1])? } else { getattr_opt(a[0], a[1])? }; match r { Some(v) => Ok(v), None => err(ATTRERR, format!("'{}' object has no attribute '{}'", tname(a[0]), a[1].s())) } }),
    (OBJECT, "__init_subclass__", |a, k| if k.names.is_empty() { Ok(NONE) } else { err(TYPEERR, format!("{}.__init_subclass__() takes no keyword arguments", a[0].as_class().unwrap().name.s())) }),
    (OBJECT, "__format__", |a, _| crate::strfmt::format_builtin(a[0].un(), a[1].s())), (OBJECT, "__dir__", |a, _| crate::builtins::dir(a[0])),
    (OBJECT, "__reduce__", |a, _| Ok(V::tuple(vec![type_of(a[0]), V::tuple(vec![])]))), (OBJECT, "__sizeof__", |_, _| Ok(V::int32(16))),
    (TYPE, "mro", |a, _| Ok(V::list(a[0].as_class().unwrap().mro.clone()))),
    (TYPE, "__setattr__", |a, _| { type_setattr(a[0], a[1], a[2])?; Ok(NONE) }), (TYPE, "__delattr__", |a, _| { type_setattr(a[0], a[1], NULL)?; Ok(NONE) }),
    (TYPE, "__new__", |a, k| if a.len() == 2 { Ok(type_of(a[1])) } else { new_type(a[0], a[1], a[2].seq().unwrap(), a[3].un().as_dict().unwrap(), k) }),
    (TYPE, "__init__", |_, _| Ok(NONE)), (TYPE, "__call__", |a, k| { let c = a[0]; let m = c.as_class().unwrap(); let old = core::mem::replace(&mut m.meta, cls(TYPE)); let r = call(c, &a[1..], k); m.meta = old; r }),
    (TYPE, "__subclasses__", |a, _| { let mut o = vec![]; for p in rt().heap.clone() { let v = V(p as usize as u64); if let Some(c) = v.as_class() { if c.bases.contains(&a[0]) { o.push(v) } } } Ok(V::list(o)) }),
    (BASEEXC, "__init__", |a, _k| { if let Some(i) = a[0].as_inst() { i.d.sets("args", V::tuple(a[1..].to_vec())); for (n, v) in _k.names.iter().zip(_k.vals) { if matches!(n.s(), "name" | "obj" | "path" | "name_from") && [ATTRERR, NAMEERR, IMPORTERR].iter().any(|t| is_sub(i.cls, cls(*t))) { i.d.sets(n.s(), *v) } else if lookups(i.cls, "__init__").is_none_or(|f| matches!(f.k(), Some(K::Native(_)))) && !lookups(i.cls, "__new__").is_some_and(|f| !matches!(f.k(), Some(K::Native(_)))) { return err(TYPEERR, format!("{}() takes no keyword arguments", i.cls.as_class().unwrap().name.s())) } } if a.len() > 1 { if is_sub(i.cls, cls(STOPITER)) { i.d.sets("value", a[1]) } if is_sub(i.cls, cls(SYSEXIT)) { i.d.sets("code", a[1]) } if is_sub(i.cls, cls(OSERR)) && a.len() > 2 { i.d.sets("errno", a[1]); i.d.sets("strerror", a[2]); i.d.sets("filename", a.get(3).copied().unwrap_or(NONE)); if a.len() > 3 { i.d.sets("args", V::tuple(a[1..3].to_vec())) } } }
        if is_sub(i.cls, cls(STOPITER)) && a.len() == 1 { i.d.sets("value", NONE) } if is_sub(i.cls, cls(OSERR)) && a.len() < 3 { for n in ["errno", "strerror", "filename"] { i.d.sets(n, NONE) } } if is_sub(i.cls, cls(SYSEXIT)) && a.len() == 1 { i.d.sets("code", NONE) }
        if is_sub(i.cls, cls(BASEEXCGROUP)) { if a.len() != 3 { return err(TYPEERR, "BaseExceptionGroup.__new__() takes exactly 2 arguments".into()) } let e = to_vec(a[2])?; if e.is_empty() { return err(VALUEERR, "second argument (exceptions) must be a non-empty sequence".into()) } i.d.sets("message", a[1]); i.d.sets("exceptions", V::tuple(e)) } } Ok(NONE) }),
    (BASEEXC, "with_traceback", |a, _| Ok(a[0])), (BASEEXC, "add_note", |a, _| { let d = &mut a[0].as_inst().unwrap().d; match d.gets("__notes__") { Some(l) => l.as_list().unwrap().push(a[1]), None => d.sets("__notes__", V::list(vec![a[1]])) } Ok(NONE) }),
    (BASEEXCGROUP, "__str__", |a, _| { let d = &a[0].as_inst().unwrap().d; let n = d.gets("exceptions").and_then(|e| e.seq().map(|s| s.len())).unwrap_or(0); Ok(V::string(format!("{} ({} sub-exception{})", d.gets("message").map_or("", |m| m.s()), n, if n == 1 { "" } else { "s" }))) }),
    (BASEEXCGROUP, "derive", |a, _| callv(cls(EXCGROUP), &[a[0].as_inst().unwrap().d.gets("message").unwrap(), a[1]])),
    (BASEEXCGROUP, "split", |a, _| { let (m, r) = eg_split(a[0], a[1])?; Ok(V::tuple(vec![m, r])) }), (BASEEXCGROUP, "subgroup", |a, _| Ok(eg_split(a[0], a[1])?.0)),
    // list
    (LIST, "append", |a, _| { nargs("append", a, 2, 2)?; list(a).push(a[1]); Ok(NONE) }), (LIST, "extend", |a, _| { let v = to_vec(a[1])?; list(a).extend(v); Ok(NONE) }),
    (LIST, "insert", |a, _| { let l = list(a); let n = l.len() as i64; let i = index(a[1])?; let i = if i < 0 { (i + n).max(0) } else { i.min(n) }; l.insert(i as usize, a[2]); Ok(NONE) }),
    (LIST, "pop", |a, _| { let l = list(a); if l.is_empty() { return err(INDEXERR, "pop from empty list".into()) } if a.len() == 1 { return Ok(l.pop().unwrap()) } let n = l.len() as i64; let i = index(a[1])?; let i = if i < 0 { i + n } else { i }; if i < 0 || i >= n { return err(INDEXERR, "pop index out of range".into()) } Ok(l.remove(i as usize)) }),
    (LIST, "remove", |a, _| { let mut i = 0; while i < list(a).len() { if eqi(list(a)[i], a[1])? { list(a).remove(i); return Ok(NONE) } i += 1 } err(VALUEERR, "list.remove(x): x not in list".into()) }),
    (LIST, "clear", |a, _| { list(a).clear(); Ok(NONE) }), (LIST, "copy", |a, _| Ok(V::list(list(a).clone()))), (LIST, "reverse", |a, _| { list(a).reverse(); Ok(NONE) }),
    (LIST, "index", |a, _| seq_index(a)), (LIST, "count", |a, _| seq_count(a)),
    (LIST, "sort", |a, k| { let rev = match k.get("reverse") { Some(v) => truth(v)?, None => false }; let mut l = list(a).clone(); sort(&mut l, k.get("key").unwrap_or(NONE), rev)?; *list(a) = l; Ok(NONE) }),
    (LIST, "__init__", |a, _| { if a.len() > 1 { let v = to_vec(a[1])?; *list(a) = v } Ok(NONE) }), (LIST, "__iadd__", |a, _| binop(16, a[0], a[1])),
    (TUPLE, "index", |a, _| seq_index(a)), (TUPLE, "count", |a, _| seq_count(a)),
    (OBJECT, "__len__", |a, _| Ok(V::int(len(a[0].un())? as i64))), (OBJECT, "__iter__", |a, _| if a[0].as_inst().is_some() && a[0].un() == a[0] { err(TYPEERR, format!("'{}' object is not iterable", tname(a[0]))) } else { iter(a[0].un()) }),
    (OBJECT, "__getitem__", |a, _| getitem(a[0].un(), a[1])), (OBJECT, "__setitem__", |a, _| { setitem(a[0].un(), a[1], a[2])?; Ok(NONE) }), (OBJECT, "__delitem__", |a, _| { delitem(a[0].un(), a[1])?; Ok(NONE) }),
    (OBJECT, "__contains__", |a, _| Ok(V::b(contains(a[0].un(), a[1])?))),
    (OBJECT, "__lt__", |a, _| if a[0].un() != a[0] || a[0].as_inst().is_none() { ob(2)(a) } else { Ok(NOTIMPL) }), (OBJECT, "__le__", |a, _| if a[0].un() != a[0] || a[0].as_inst().is_none() { ob(3)(a) } else { Ok(NOTIMPL) }), (OBJECT, "__gt__", |a, _| if a[0].un() != a[0] || a[0].as_inst().is_none() { ob(4)(a) } else { Ok(NOTIMPL) }), (OBJECT, "__ge__", |a, _| if a[0].un() != a[0] || a[0].as_inst().is_none() { ob(5)(a) } else { Ok(NOTIMPL) }),
    // dict
    (DICT, "get", |a, _| Ok(dict(a).get(a[1])?.unwrap_or(a.get(2).copied().unwrap_or(NONE)))), (DICT, "keys", |a, _| Ok(V::new(K::View(a[0], 0)))), (DICT, "values", |a, _| Ok(V::new(K::View(a[0], 1)))), (DICT, "items", |a, _| Ok(V::new(K::View(a[0], 2)))),
    (DICT, "pop", |a, _| match dict(a).del(a[1])? { Some(v) => Ok(v), None => match a.get(2) { Some(d) => Ok(*d), None => key_err(a[1]) } }),
    (DICT, "popitem", |a, _| { let d = dict(a); match d.e.iter().rposition(|e| !e.k.null()) { Some(i) => { let k = d.e[i].k; let v = d.del_at(i); while d.e.last().map_or(false, |e| e.k.null()) && false { d.e.pop(); } Ok(V::tuple(vec![k, v])) } None => err(KEYERR, "popitem(): dictionary is empty".into()) } }),
    (DICT, "setdefault", |a, _| { let d = dict(a); if let Some(v) = d.get(a[1])? { return Ok(v) } let v = a.get(2).copied().unwrap_or(NONE); d.set(a[1], v)?; Ok(v) }),
    (DICT, "update", |a, k| { dict_update(dict(a), &a[1..], k)?; Ok(NONE) }), (DICT, "__init__", |a, k| { dict_update(dict(a), &a[1..], k)?; Ok(NONE) }), (DICT, "clear", |a, _| { dict(a).clear(); Ok(NONE) }), (DICT, "copy", |a, _| Ok(V::dict(dict(a).clone()))),
    (DICT, "fromkeys", |a, _| { let mut d = Dict::new(); let v = a.get(2).copied().unwrap_or(NONE); for k in to_vec(a[1])? { d.set(k, v)? } Ok(V::dict(d)) }),
    (FROZENDICT, "get", |a, _| Ok(dict(a).get(a[1])?.unwrap_or(a.get(2).copied().unwrap_or(NONE)))), (FROZENDICT, "keys", |a, _| Ok(V::new(K::View(a[0], 0)))), (FROZENDICT, "values", |a, _| Ok(V::new(K::View(a[0], 1)))), (FROZENDICT, "items", |a, _| Ok(V::new(K::View(a[0], 2)))), (FROZENDICT, "copy", |a, _| Ok(a[0])),
    (FROZENDICT, "fromkeys", |a, _| { let mut d = Dict::new(); let v = a.get(2).copied().unwrap_or(NONE); for k in to_vec(a[1])? { d.set(k, v)? } Ok(V::new(K::Dict(d, true))) }),
    // set
    (SET, "add", |a, _| { set(a).set(a[1], NONE)?; Ok(NONE) }), (SET, "discard", |a, _| { set(a).del(a[1])?; Ok(NONE) }), (SET, "remove", |a, _| if set(a).del(a[1])?.is_some() { Ok(NONE) } else { key_err(a[1]) }),
    (SET, "pop", |a, _| { let d = set(a); match d.e.iter().position(|e| !e.k.null()) { Some(i) => { let k = d.e[i].k; d.del_at(i); Ok(k) } None => err(KEYERR, "pop from an empty set".into()) } }),
    (SET, "clear", |a, _| { set(a).clear(); Ok(NONE) }), (SET, "copy", |a, _| Ok(set_new(set(a).clone(), a[0]))), (SET, "__init__", |a, _| { if a.len() > 1 { for k in to_vec(a[1])? { set(a).set(k, NONE)? } } Ok(NONE) }),
    (SET, "update", |a, _| { for x in &a[1..] { for k in to_vec(*x)? { set(a).set(k, NONE)? } } Ok(NONE) }), (SET, "intersection_update", |a, _| setupd(11, a)), (SET, "difference_update", |a, _| setupd(1, a)), (SET, "symmetric_difference_update", |a, _| setupd(10, a)),
    (SET, "union", |a, _| setop(9, a)), (SET, "intersection", |a, _| setop(11, a)), (SET, "difference", |a, _| setop(1, a)), (SET, "symmetric_difference", |a, _| setop(10, a)),
    (SET, "issubset", |a, _| cmp(3, a[0], as_setv(a[1])?)), (SET, "issuperset", |a, _| cmp(5, a[0], as_setv(a[1])?)), (SET, "isdisjoint", |a, _| { for k in to_vec(a[1])? { if set(a).get(k)?.is_some() { return Ok(FALSE) } } Ok(TRUE) }),
    (FROZENSET, "union", |a, _| setop(9, a)), (FROZENSET, "intersection", |a, _| setop(11, a)), (FROZENSET, "difference", |a, _| setop(1, a)), (FROZENSET, "symmetric_difference", |a, _| setop(10, a)), (FROZENSET, "copy", |a, _| Ok(a[0])),
    (FROZENSET, "issubset", |a, _| cmp(3, a[0], as_setv(a[1])?)), (FROZENSET, "issuperset", |a, _| cmp(5, a[0], as_setv(a[1])?)), (FROZENSET, "isdisjoint", |a, _| { for k in to_vec(a[1])? { if set(a).get(k)?.is_some() { return Ok(FALSE) } } Ok(TRUE) }),
    // numbers
    (INT, "bit_length", |a, _| Ok(V::int(a[0].as_big().unwrap().bits() as i64))), (INT, "bit_count", |a, _| Ok(V::int(a[0].as_big().unwrap().magnitude().count_ones() as i64))), (INT, "conjugate", |a, _| Ok(a[0])), (INT, "is_integer", |_, _| Ok(TRUE)), (INT, "as_integer_ratio", |a, _| Ok(V::tuple(vec![a[0], V::int32(1)]))),
    (INT, "__index__", |a, _| Ok(V::big(a[0].as_big().unwrap()))), (INT, "__int__", |a, _| Ok(V::big(a[0].as_big().unwrap()))), (INT, "__float__", |a, _| Ok(V::f(a[0].as_f64().unwrap()))), (INT, "__bool__", |a, _| Ok(V::b(truth(a[0])?))),
    (INT, "to_bytes", |a, k| { let n = match a.get(1).copied().or(k.get("length")) { Some(v) => index(v)? as usize, None => 1 }; let big = a.get(2).copied().or(k.get("byteorder")).map_or(true, |v| v.s() == "big"); let sg = match k.get("signed") { Some(v) => truth(v)?, None => false }; let b = a[0].as_big().unwrap(); if b.is_negative() && !sg { return err(OVERFLOW, "can't convert negative int to unsigned".into()) }
        let mut o = if sg { b.to_signed_bytes_le() } else { b.magnitude().to_bytes_le() }; if b.is_zero() { o.clear() } if o.len() > n { return err(OVERFLOW, "int too big to convert".into()) } o.resize(n, if b.is_negative() { 255 } else { 0 }); if big { o.reverse() } Ok(V::new(K::Bytes(o, false))) }),
    (INT, "from_bytes", |a, k| { let mut b = match construct(BYTES, &a[1..2], &Kw::NONE)?.k() { Some(K::Bytes(b, _)) => b.clone(), _ => vec![] }; let big = a.get(2).copied().or(k.get("byteorder")).map_or(true, |v| v.s() == "big"); if big { b.reverse() } let sg = match k.get("signed") { Some(v) => truth(v)?, None => false }; Ok(V::big(if sg { BigInt::from_signed_bytes_le(&b) } else { BigInt::from_bytes_le(num_bigint::Sign::Plus, &b) })) }),
    (FLOAT, "is_integer", |a, _| Ok(V::b(a[0].fl().fract() == 0.0))), (FLOAT, "conjugate", |a, _| Ok(a[0])), (FLOAT, "hex", |a, _| { let f = a[0].fl(); let b = f.to_bits(); let e = (b >> 52 & 2047) as i64; Ok(V::string(if f == 0.0 { format!("{}0x0.0p+0", if b >> 63 == 1 { "-" } else { "" }) } else { format!("{}0x{}.{:013x}p{:+}", if b >> 63 == 1 { "-" } else { "" }, (e > 0) as u8, b & ((1 << 52) - 1), if e > 0 { e - 1023 } else { -1022 }) })) }),
    (FLOAT, "fromhex", |a, _| {
        let s = sarg(a[1], "fromhex() argument")?; let bad = || err(VALUEERR, "invalid hexadecimal floating-point string".into());
        let t = s.trim().to_ascii_lowercase(); let (neg, t) = match t.strip_prefix('-') { Some(x) => (true, x.to_string()), None => (false, t.strip_prefix('+').unwrap_or(&t).to_string()) };
        if let "inf" | "infinity" | "nan" = t.as_str() { return Ok(V::f(parse_float(s).unwrap())) }
        let t = t.strip_prefix("0x").unwrap_or(&t); let (m, e) = t.split_once('p').unwrap_or((t, "0")); let (w, f) = m.split_once('.').unwrap_or((m, ""));
        let e: i64 = match e.parse() { Ok(e) => e, _ => return bad() }; let d = format!("{}{}", w, f); let n = match BigInt::from_str_radix(&d, 16) { Ok(n) if !d.is_empty() => n, _ => return bad() };
        let e = e - 4 * f.len() as i64; let r = if n.is_zero() { 0.0 } else if e >= 0 { if e > 2000 { f64::INFINITY } else { (n << e as usize).to_f64().unwrap() } } else if e < -20000 { 0.0 } else { div_f(&n, &(BigInt::from(1) << (-e) as usize)) };
        if r.is_infinite() { return err(OVERFLOW, "hexadecimal value too large to represent as a float".into()) } Ok(V::f(if neg { -r } else { r })) }),
    (FLOAT, "__int__", |a, k| construct(INT, a, k)), (FLOAT, "__float__", |a, _| Ok(a[0])),
    (FLOAT, "as_integer_ratio", |a, _| { let f = a[0].fl(); if !f.is_finite() { return err(VALUEERR, "cannot convert to integer ratio".into()) } let mut d = BigInt::from(1); let mut x = f; while x.fract() != 0.0 { x *= 2.0; d *= 2 } Ok(V::tuple(vec![V::big(BigInt::from_f64(x).unwrap()), V::big(d)])) }),
    (COMPLEX, "conjugate", |a, _| match a[0].k() { Some(K::Complex(x, y)) => Ok(V::new(K::Complex(*x, -*y))), _ => Ok(a[0]) }),
    (RANGE, "index", |a, _| match (a[0].k(), a[1].as_i64()) { (Some(K::Range(s, _, t)), Some(i)) if contains(a[0], a[1])? => Ok(V::int((i - *s) / *t)), _ => err(VALUEERR, format!("{} is not in range", repr(a[1])?)) }), (RANGE, "count", |a, _| Ok(V::int32(contains(a[0], a[1])? as i32))),
    (SLICE, "indices", |a, _| { let (x, y, z) = slice_ix(a[0], index(a[1])? as usize)?; Ok(V::tuple(vec![V::int(x), V::int(y), V::int(z)])) }),
    // descriptors
    (PROPERTY, "getter", |a, _| match a[0].k() { Some(K::Property(_, s, d, o)) => Ok(V::new(K::Property(a[1], *s, *d, *o))), _ => unreachable!() }), (PROPERTY, "setter", |a, _| match a[0].k() { Some(K::Property(g, _, d, o)) => Ok(V::new(K::Property(*g, a[1], *d, *o))), _ => unreachable!() }), (PROPERTY, "deleter", |a, _| match a[0].k() { Some(K::Property(g, s, _, o)) => Ok(V::new(K::Property(*g, *s, a[1], *o))), _ => unreachable!() }),
    (PROPERTY, "__get__", |a, _| if a[1] == NONE { Ok(a[0]) } else { bind(a[0], a[1], type_of(a[1])) }), (STATICMETHOD, "__get__", |a, _| bind(a[0], a[1], NONE)), (CLASSMETHOD, "__get__", |a, _| bind(a[0], a[1], a.get(2).copied().unwrap_or_else(|| type_of(a[1])))),
    (TYPE, "__instancecheck__", |a, _| { nargs("__instancecheck__", &a[1..], 1, 1)?; Ok(V::b(is_sub(type_of(a[1]), a[0]))) }), (TYPE, "__subclasscheck__", |a, _| { nargs("__subclasscheck__", &a[1..], 1, 1)?; Ok(V::b(is_sub(a[1], a[0]))) }),
    (FUNCTION, "__get__", |a, _| Ok(if a[1] == NONE { a[0] } else { V::new(K::Bound(a[0], a[1])) })), (FUNCTION, "__call__", |a, k| call(a[0], &a[1..], k)), (METHOD, "__call__", |a, k| call(a[0], &a[1..], k)), (BUILTINFN, "__call__", |a, k| call(a[0], &a[1..], k)),
    // generators and iterators
    (GENERATOR, "send", |a, _| gen_out(gen_send(a[0], a[1])?)), (GENERATOR, "throw", |a, _| { let e = exc_of(a)?; gen_out(throw_into(a[0], e)?) }), (GENERATOR, "close", |a, _| { gen_close(a[0])?; Ok(NONE) }), (GENERATOR, "__next__", |a, _| gen_out(gen_send(a[0], NONE)?)), (GENERATOR, "__iter__", |a, _| Ok(a[0])),
    (COROUTINE, "send", |a, _| gen_out(gen_send(a[0], a[1])?)), (COROUTINE, "throw", |a, _| { let e = exc_of(a)?; gen_out(throw_into(a[0], e)?) }), (COROUTINE, "close", |a, _| { gen_close(a[0])?; Ok(NONE) }), (COROUTINE, "__await__", |a, _| Ok(V::iter(It::Coro(a[0])))),
    (ITERATOR, "send", |a, _| gen_out(send_any(a[0], a[1])?)), (ITERATOR, "throw", |a, _| { let e = exc_of(a)?; gen_out(throw_into(a[0], e)?) }), (ITERATOR, "close", |_, _| Ok(NONE)), (COROWRAP, "send", |a, _| gen_out(send_any(a[0], a[1])?)), (COROWRAP, "throw", |a, _| { let e = exc_of(a)?; gen_out(throw_into(a[0], e)?) }), (COROWRAP, "close", |a, _| { gen_close(a[0])?; Ok(NONE) }),
    (ITERATOR, "__next__", nxt), (MAPT, "__next__", nxt), (FILTERT, "__next__", nxt), (ZIPT, "__next__", nxt), (ENUMT, "__next__", nxt), (REVT, "__next__", nxt), (COROWRAP, "__next__", nxt), (ITERATOR, "__await__", |a, _| Ok(a[0])),
    (ASYNCGEN, "__aiter__", |a, _| Ok(a[0])), (ASYNCGEN, "__anext__", |a, _| Ok(V::iter(It::AStep(a[0], NONE, 0, false)))), (ASYNCGEN, "asend", |a, _| Ok(V::iter(It::AStep(a[0], a[1], 0, false)))), (ASYNCGEN, "athrow", |a, _| { let e = exc_of(a)?; Ok(V::iter(It::AStep(a[0], e, 1, false))) }), (ASYNCGEN, "aclose", |a, _| Ok(V::iter(It::AStep(a[0], make_exc(GENEXIT, vec![]), 2, false)))),
    // bytes
    (BYTES, "decode", bytes_decode), (BYTEARRAY, "decode", bytes_decode), (BYTES, "hex", |a, _| Ok(V::string(bytes(a).iter().map(|b| format!("{:02x}", b)).collect()))), (BYTES, "fromhex", |a, _| { let s: String = sarg(a[1], "argument")?.split_whitespace().collect(); let mut o = vec![]; for i in (0..s.len()).step_by(2) { match s.get(i..i + 2).and_then(|x| u8::from_str_radix(x, 16).ok()) { Some(b) => o.push(b), None => return err(VALUEERR, "non-hexadecimal number found in fromhex()".into()) } } Ok(V::new(K::Bytes(o, false))) }),
    (BYTEARRAY, "append", |a, _| { bytes(a).push(index(a[1])? as u8); Ok(NONE) }), (BYTEARRAY, "extend", |a, _| { binop(16, a[0], construct(BYTES, &a[1..2], &Kw::NONE)?)?; Ok(NONE) }),
    (BYTES, "join", |a, _| { let mut o = vec![]; for (i, x) in to_vec(a[1])?.into_iter().enumerate() { if i > 0 { o.extend_from_slice(bytes(a)) } match x.k() { Some(K::Bytes(b, _)) => o.extend_from_slice(b), _ => return err(TYPEERR, "sequence item: expected a bytes-like object".into()) } } Ok(V::new(K::Bytes(o, false))) }),
];
fn nxt(a: &[V], _: &Kw) -> R { match next(a[0])? { Some(v) => Ok(v), None => { let v = rt().stopval; stop(v) } } }
pub fn stop(v: V) -> R { let e = make_exc(STOPITER, if v == NONE || v.null() { vec![] } else { vec![v] }); e.as_inst().unwrap().d.sets("value", if v.null() { NONE } else { v }); rt().stopval = NONE; rt().exc = e; Err(Pending) }
fn gen_out(o: GenOut) -> R { match o { GenOut::Yield(v) => Ok(v), GenOut::Return(v) => stop(v) } }
/// Split an exception (group) by type: (matching, rest); NONE for empty halves.
pub fn eg_split(e: V, t: V) -> R<(V, V)> {
    let hit = |e: V| -> R<bool> { if t.as_class().is_some() || t.seq().is_some() { isinstance(e, t) } else { truth(callv(t, &[e])?) } };
    if hit(e)? { return Ok((e, NONE)) }
    if !is_sub(type_of(e), cls(BASEEXCGROUP)) { return Ok((NONE, e)) }
    let (mut m, mut r) = (vec![], vec![]);
    for x in e.as_inst().unwrap().d.gets("exceptions").unwrap().seq().unwrap().to_vec() { let (a, b) = eg_split(x, t)?; if a != NONE { m.push(a) } if b != NONE { r.push(b) } }
    let mk = |l: Vec<V>| -> R { if l.is_empty() { Ok(NONE) } else { call_method(e, "derive", &[V::list(l)]) } };
    Ok((mk(m)?, mk(r)?))
}
#[allow(dead_code)] fn _u(b: &BigInt) -> Option<i64> { b.to_i64() }
