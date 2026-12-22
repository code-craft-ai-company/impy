//! Builtin functions plus the private `_rt` module that lib/*.py builds on.
use crate::call::*;
use crate::classes::*;
use crate::dict::Dict;
use crate::ops::*;
use crate::{dd, strfmt};
use crate::value::*;
use crate::{err, host, intern, rt};
use num_bigint::BigInt;
use num_traits::{One, Signed, ToPrimitive, Zero};

fn fl(a: &[V], i: usize) -> R<f64> {
    match a.get(i) { None => err(TYPEERR, "missing argument".into()), Some(v) => match v.as_f64() { Some(f) => Ok(f), None => match dunder(*v, "__float__", &[]) { Some(r) => Ok(r?.as_f64().unwrap_or(f64::NAN)), None => err(TYPEERR, format!("must be real number, not {}", tname(*v))) } } }
}
pub fn dir(v: V) -> R {
    let mut d = Dict::new();
    let mut add = |x: &Dict| { for k in x.keys() { if !k.s().starts_with('\0') { let _ = d.set(k, NONE); } } };
    match v.k() { Some(K::Module(m)) => { if let Some(md) = mod_dict(m).as_dict() { add(md) } } Some(K::Class(c)) => for m in c.mro.iter() { add(&m.as_class().unwrap().d) },
        _ => { if let Some(i) = v.as_inst() { add(&i.d) } for m in type_of(v).as_class().unwrap().mro.iter() { add(&m.as_class().unwrap().d) } } }
    let mut l = d.keys(); sort(&mut l, NONE, false)?; Ok(V::list(l))
}
fn minmax(a: &[V], k: &Kw, op: u32, n: &str) -> R {
    let l = if a.len() == 1 { to_vec(a[0])? } else { a.to_vec() };
    if a.is_empty() { return err(TYPEERR, format!("{} expected at least 1 argument, got 0", n)) }
    if l.is_empty() { return match k.get("default") { Some(d) => Ok(d), None => err(VALUEERR, format!("{}() iterable argument is empty", n)) } }
    let key = k.get("key").unwrap_or(NONE); let f = |x: V| if key == NONE { Ok(x) } else { callv(key, &[x]) };
    let mut b = l[0]; let mut bk = f(b)?;
    for x in &l[1..] { let xk = f(*x)?; if truth(cmp(op, xk, bk)?)? { b = *x; bk = xk } }
    Ok(b)
}
fn base(a: &[V], pre: &str, r: u32) -> R { let v = match dunder(a[0], "__index__", &[]) { Some(r) => r?, None => a[0] }; match v.as_big() { Some(b) if !v.is_f() => Ok(V::string(format!("{}{}{}", if b.is_negative() { "-" } else { "" }, pre, strfmt::to_base(&b, r)))), _ => err(TYPEERR, format!("'{}' object cannot be interpreted as an integer", tname(a[0]))) } }
/// `sys.stdout` when a script has replaced it.
fn redirected() -> Option<V> {
    let m = match rt().modules.gets("sys").and_then(|m| m.k()) { Some(K::Module(m)) if m.state == 2 => m, _ => return None };
    let g = |n: &str| mod_get(m, intern(n)).ok().flatten(); let (now, orig) = (g("stdout")?, g("__stdout__")?); if now == orig { None } else { Some(now) }
}
pub fn print(a: &[V], k: &Kw) -> R {
    if let Some(n) = k.names.iter().find(|n| !matches!(n.s(), "sep" | "end" | "file" | "flush")) { return err(TYPEERR, format!("print() got an unexpected keyword argument '{}'", n.s())) }
    let opt = |n: &str, d: &str| -> R<String> { match k.get(n) { None | Some(NONE) => Ok(d.into()), Some(v) => sarg(v, n).map(|s| s.into()) } };
    let (sep, end) = (opt("sep", " ")?, opt("end", "\n")?); let mut s = String::new();
    for (i, x) in a.iter().enumerate() { if i > 0 { s.push_str(&sep) } match x.as_str() { Some(t) => s.push_str(t), None => s.push_str(&to_str(*x)?) } } s.push_str(&end);
    match k.get("file").filter(|f| *f != NONE).or_else(redirected) { None => host::out(&s), Some(f) => { call_method(f, "write", &[V::string(s)])?; } }
    if let Some(v) = k.get("flush") { if truth(v)? { host::flush() } }
    Ok(NONE)
}
pub fn round(a: &[V], k: &Kw) -> R {
    let nd = a.get(1).copied().or(k.get("ndigits")).unwrap_or(NONE);
    if let Some(r) = dunder(a[0], "__round__", if nd == NONE { &[] } else { std::slice::from_ref(&nd) }) { return r }
    let v = a[0].un();
    if v.is_f() {
        let f = v.fl();
        if nd == NONE { if !f.is_finite() { return construct(INT, &[v], &Kw::NONE) } let r = f.round(); let r = if (f - f.trunc()).abs() == 0.5 { 2.0 * (f / 2.0).round() } else { r }; return construct(INT, &[V::f(r)], &Kw::NONE) }
        let n = index(nd)?; if !f.is_finite() || n > 300 { return Ok(v) }
        if n >= 0 { return Ok(V::f(strfmt::fixed(f, n as usize).parse().unwrap())) }
        let p = 10f64.powi(-n as i32); let q = f / p; let r = q.round(); let r = if (q - q.trunc()).abs() == 0.5 { 2.0 * (q / 2.0).round() } else { r }; return Ok(V::f(r * p));
    }
    match v.as_big() { Some(b) => { if nd == NONE { return Ok(V::big(b)) } let n = index(nd)?; if n >= 0 { return Ok(V::big(b)) } let p = BigInt::from(10).pow(-n as u32); let half = &p / 2; use num_integer::Integer; let (q, r) = b.div_mod_floor(&p); let up = r > half || (r == half && q.is_odd()); Ok(V::big((if up { q + 1 } else { q }) * p)) } None => err(TYPEERR, format!("type {} doesn't define __round__ method", tname(v))) }
}
fn next_fn(a: &[V], _: &Kw) -> R { match next(a[0])? { Some(v) => Ok(v), None => match a.get(1) { Some(d) => Ok(*d), None => { let v = rt().stopval; stop(v) } } } }

type F = (&'static str, NFn);
pub const BUILTINS: &[F] = &[
    ("print", print), ("len", |a, _| { nargs("len", a, 1, 1)?; len(a[0]).map(|n| V::int(n as i64)) }), ("repr", |a, _| Ok(V::string(repr(a[0])?))), ("ascii", |a, _| Ok(V::string(strfmt::ascii(&repr(a[0])?)))),
    ("abs", |a, _| { nargs("abs", a, 1, 1)?; if let Some(r) = dunder(a[0], "__abs__", &[]) { return r } let v = a[0].un(); if v.is_f() { return Ok(V::f(v.fl().abs())) } if let Some(K::Complex(x, y)) = v.k() { return Ok(V::f(x.hypot(*y))) } match v.as_big() { Some(b) => Ok(V::big(b.abs())), None => err(TYPEERR, format!("bad operand type for abs(): '{}'", tname(v))) } }),
    ("min", |a, k| minmax(a, k, 2, "min")), ("max", |a, k| minmax(a, k, 4, "max")),
    ("sum", |a, k| { let mut s = a.get(1).copied().or(k.get("start")).unwrap_or(V::int32(0)); if s.as_str().is_some() { return err(TYPEERR, "sum() can't sum strings [use ''.join(seq) instead]".into()) } let l = to_vec(a[0])?;
        if l.iter().all(|x| x.is_f() || x.is_i()) && l.iter().any(|x| x.is_f()) && (s.is_i() || s.is_f()) { let (mut t, mut c) = (s.as_f64().unwrap(), 0.0); for x in l { let x = x.as_f64().unwrap(); let u = t + x; if t.abs() >= x.abs() { c += (t - u) + x } else { c += (x - u) + t } t = u } return Ok(V::f(if c.is_finite() { t + c } else { t })) }
        for x in l { s = binop(0, s, x)? } Ok(s) }),
    ("sorted", |a, k| { let mut l = to_vec(a[0])?; let rev = match k.get("reverse") { Some(v) => truth(v)?, None => false }; sort(&mut l, k.get("key").unwrap_or(NONE), rev)?; Ok(V::list(l)) }),
    ("any", |a, _| { let it = iter(a[0])?; while let Some(v) = next(it)? { if truth(v)? { return Ok(TRUE) } } Ok(FALSE) }), ("all", |a, _| { let it = iter(a[0])?; while let Some(v) = next(it)? { if !truth(v)? { return Ok(FALSE) } } Ok(TRUE) }),
    ("isinstance", |a, _| { nargs("isinstance", a, 2, 2)?; isinstance(a[0], a[1]).map(V::b) }), ("issubclass", |a, _| { nargs("issubclass", a, 2, 2)?; issubclass(a[0], a[1]).map(V::b) }),
    ("hasattr", |a, _| match getattr_opt(a[0], a[1]) { Ok(o) => Ok(V::b(o.is_some())), Err(p) => if exc_is(ATTRERR) { rt().exc = NULL; Ok(FALSE) } else { Err(p) } }),
    ("getattr", |a, _| { nargs("getattr", a, 2, 3)?; sarg(a[1], "attribute name")?; match getattr_opt(a[0], a[1]) { Ok(Some(v)) => Ok(v), Ok(None) => if a.len() > 2 { Ok(a[2]) } else { getattr(a[0], a[1]) }, Err(p) => if a.len() > 2 && exc_is(ATTRERR) { rt().exc = NULL; Ok(a[2]) } else { Err(p) } } }),
    ("setattr", |a, _| { nargs("setattr", a, 3, 3)?; setattr(a[0], a[1], a[2])?; Ok(NONE) }), ("delattr", |a, _| { setattr(a[0], a[1], NULL)?; Ok(NONE) }),
    ("ord", |a, _| { if let Some(K::Bytes(b, _)) = a[0].k() { if b.len() == 1 { return Ok(V::int32(b[0] as i32)) } } let s = sarg(a[0], "ord() argument")?; let mut c = s.chars(); match (c.next(), c.next()) { (Some(x), None) => Ok(V::int32(x as i32)), _ => err(TYPEERR, format!("ord() expected a character, but string of length {} found", s.chars().count())) } }),
    ("chr", |a, _| match u32::try_from(index(a[0])?).ok().and_then(char::from_u32) { Some(c) => Ok(V::str(c.encode_utf8(&mut [0; 4]))), None => err(VALUEERR, "chr() arg not in range(0x110000)".into()) }),
    ("hex", |a, _| base(a, "0x", 16)), ("oct", |a, _| base(a, "0o", 8)), ("bin", |a, _| base(a, "0b", 2)), ("round", round),
    ("divmod", |a, _| { if let Some(r) = dunder(a[0], "__divmod__", &[a[1]]) { return r } let q = binop(12, a[0], a[1])?; Ok(V::tuple(vec![q, binop(5, a[0], a[1])?])) }),
    ("pow", |a, k| { let m = a.get(2).copied().or(k.get("mod")).unwrap_or(NONE); if m == NONE { return binop(6, a[0], a[1]) } match (a[0].as_big(), a[1].as_big(), m.as_big()) { (Some(b), Some(e), Some(m)) => { if m.is_zero() { return err(VALUEERR, "pow() 3rd argument cannot be 0".into()) } use num_integer::Integer; let (b, e) = if e.is_negative() { let g = b.mod_floor(&m).extended_gcd(&m); if !g.gcd.is_one() { return err(VALUEERR, "base is not invertible for the given modulus".into()) } (g.x.mod_floor(&m), -e) } else { (b, e) }; Ok(V::big(b.modpow(&e, &m))) } _ => err(TYPEERR, "pow() 3rd argument not allowed unless all arguments are integers".into()) } }),
    ("hash", |a, _| hash(a[0]).map(V::int)), ("id", |a, _| Ok(V::int(a[0].0 as i64 & 0xFFFF_FFFF_FFFF))),
    ("iter", |a, _| if a.len() == 2 { Ok(V::iter(It::Call(a[0], a[1]))) } else { nargs("iter", a, 1, 2)?; iter(a[0]) }), ("next", next_fn),
    ("callable", |a, _| Ok(V::b(match a[0].k() { Some(K::Func(_) | K::Native(_) | K::Bound(..) | K::Class(_) | K::StaticM(_)) => true, Some(K::Inst(i)) => i.cls == cls(ALIAS) || lookups(i.cls, "__call__").is_some(), _ => false }))),
    ("format", |a, _| strfmt::format(a[0], a.get(1).copied().unwrap_or(intern("")))),
    ("vars", |a, _| if a.is_empty() { err(TYPEERR, "vars() without arguments is not supported".into()) } else { match getattr_opt(a[0], intern("__dict__"))? { Some(d) => Ok(d), None => err(TYPEERR, "vars() argument must have __dict__ attribute".into()) } }), ("dir", |a, _| if a.is_empty() { err(TYPEERR, "dir() without arguments is not supported".into()) } else { dir(a[0]) }),
    ("aiter", |a, _| call_method(a[0], "__aiter__", &[])), ("anext", |a, _| call_method(a[0], "__anext__", &[])),
    ("exit", |a, _| { let e = callv(cls(SYSEXIT), &a[..a.len().min(1)])?; rt().exc = e; Err(Pending) }),
    ("input", |a, _| { if let Some(p) = a.first() { host::out(&to_str(*p)?) } host::flush(); match host::read_line() { Some(s) => Ok(V::str(s.strip_suffix('\n').unwrap_or(&s))), None => err(EOFERR, "EOF when reading a line".into()) } }),
    ("__import__", |a, _| import(a[0])), ("eval", noeval), ("exec", noeval), ("compile", noeval),
];
fn noeval(_: &[V], _: &Kw) -> R { err(NOTIMPLERR, "eval/exec/compile need the compiler inside the Wasm sandbox, which Impy does not ship".into()) }
fn mathf(a: &[V], f: fn(f64) -> f64) -> R { let x = fl(a, 0)?; let r = f(x); if r.is_nan() && !x.is_nan() { return err(VALUEERR, if x.is_infinite() && x > 0.0 { "expected a finite input, got inf".into() } else { "math domain error".into() }) } if r.is_infinite() && x.is_finite() { return err(OVERFLOW, "math range error".into()) } Ok(V::f(r)) }
fn toint(v: V, n: &str, f: fn(f64) -> f64) -> R { if let Some(r) = dunder(v, n, &[]) { return r } if v.un().as_big().is_some() { return Ok(v.un()) } construct(INT, &[V::f(f(fl(&[v], 0)?))], &Kw::NONE) }
fn logarithm(v: V, f: fn(f64) -> f64) -> R<f64> { if let Some(b) = v.as_big() { if !b.is_positive() { return err(VALUEERR, "expected a positive input".into()) } if b.bits() > 1000 { let s = b.bits() - 60; let m = (&b >> s as usize).to_f64().unwrap(); return Ok(f(m) + s as f64 * f(2.0)) } } let x = fl(&[v], 0)?; if x <= 0.0 { return err(VALUEERR, "expected a positive input".into()) } Ok(f(x)) }

pub const RT: &[F] = &[
    ("sin", |a, _| mathf(a, dd::sin)), ("cos", |a, _| mathf(a, dd::cos)), ("tan", |a, _| mathf(a, dd::tan)), ("asin", |a, _| { let x = fl(a, 0)?; if x.abs() > 1.0 { return err(VALUEERR, format!("expected a number in range from -1 up to 1, got {}", frepr(x))) } mathf(a, dd::asin) }), ("acos", |a, _| { let x = fl(a, 0)?; if x.abs() > 1.0 { return err(VALUEERR, format!("expected a number in range from -1 up to 1, got {}", frepr(x))) } mathf(a, dd::acos) }), ("atan", |a, _| mathf(a, dd::atan)),
    ("sinh", |a, _| mathf(a, dd::sinh)), ("cosh", |a, _| mathf(a, dd::cosh)), ("tanh", |a, _| mathf(a, dd::tanh)), ("asinh", |a, _| mathf(a, dd::asinh)), ("acosh", |a, _| mathf(a, dd::acosh)), ("atanh", |a, _| mathf(a, dd::atanh)),
    ("exp", |a, _| mathf(a, dd::exp)), ("expm1", |a, _| mathf(a, f64::exp_m1)), ("log1p", |a, _| mathf(a, f64::ln_1p)), ("sqrt", |a, _| { let x = fl(a, 0)?; if x < 0.0 { return err(VALUEERR, format!("expected a nonnegative input, got {}", frepr(x))) } mathf(a, f64::sqrt) }), ("cbrt", |a, _| mathf(a, dd::cbrt)), ("fabs", |a, _| mathf(a, f64::abs)),
    ("atan2", |a, _| Ok(V::f(dd::atan2(fl(a, 0)?, fl(a, 1)?)))), ("copysign", |a, _| Ok(V::f(fl(a, 0)?.copysign(fl(a, 1)?)))), ("fmod", |a, _| { let y = fl(a, 1)?; if y == 0.0 { return err(VALUEERR, "math domain error".into()) } Ok(V::f(fl(a, 0)? % y)) }), ("mpow", |a, _| Ok(V::f(dd::pow(fl(a, 0)?, fl(a, 1)?)))),
    ("log", |a, _| { let x = logarithm(a[0], dd::log)?; if a.len() > 1 { let b = logarithm(a[1], dd::log)?; if b == 0.0 { return err(ZERODIV, "division by zero".into()) } return Ok(V::f(x / b)) } Ok(V::f(x)) }), ("log2", |a, _| logarithm(a[0], dd::log2).map(V::f)), ("log10", |a, _| logarithm(a[0], dd::log10).map(V::f)),
    ("floor", |a, _| toint(a[0], "__floor__", f64::floor)), ("ceil", |a, _| toint(a[0], "__ceil__", f64::ceil)), ("trunc", |a, _| toint(a[0], "__trunc__", f64::trunc)),
    ("isnan", |a, _| Ok(V::b(fl(a, 0)?.is_nan()))), ("isinf", |a, _| Ok(V::b(fl(a, 0)?.is_infinite()))), ("isfinite", |a, _| Ok(V::b(fl(a, 0)?.is_finite()))),
    ("hypot2", |a, _| Ok(V::f(dd::hypot(fl(a, 0)?, fl(a, 1)?)))), ("isqrt", |a, _| match a[0].as_big() { Some(b) if !b.is_negative() => Ok(V::big(b.sqrt())), _ => err(VALUEERR, "isqrt() argument must be nonnegative".into()) }),
    ("frexp", |a, _| { let f = fl(a, 0)?; if f == 0.0 || !f.is_finite() { return Ok(V::tuple(vec![V::f(f), V::int32(0)])) } let (mut m, mut e) = (f, 0); while m.abs() >= 1.0 { m /= 2.0; e += 1 } while m.abs() < 0.5 { m *= 2.0; e -= 1 } Ok(V::tuple(vec![V::f(m), V::int32(e)])) }),
    ("gcd2", |a, _| { use num_integer::Integer; Ok(V::big(match (a[0].as_big(), a[1].as_big()) { (Some(x), Some(y)) => x.gcd(&y), _ => return err(TYPEERR, "gcd() arguments must be integers".into()) })) }),
    ("float_bits", |a, _| Ok(V::big(BigInt::from(fl(a, 0)?.to_bits())))), ("bits_float", |a, _| Ok(V::f(f64::from_bits(a[0].as_big().and_then(|b| b.to_u64()).unwrap_or(0))))),
    // host
    ("clock", |a, _| Ok(V::int(host::clock(index(a[0])?)))), ("sleep_ns", |a, _| { host::flush(); host::sleep(index(a[0])?); Ok(NONE) }), ("flush", |_, _| { host::flush(); Ok(NONE) }),
    ("out", |a, _| { host::out(sarg(a[0], "text")?); Ok(NONE) }), ("readline", |_, _| Ok(V::string(host::read_line().unwrap_or_default()))),
    ("read_text", |a, _| { host::flush(); match host::read(sarg(a[0], "path")?) { Ok(b) => match String::from_utf8(b) { Ok(s) => Ok(V::string(s)), Err(e) => Ok(V::string(String::from_utf8_lossy(e.as_bytes()).into_owned())) }, Err(m) => oserr(m, a[0]) } }),
    ("read_bytes", |a, _| match host::read(sarg(a[0], "path")?) { Ok(b) => Ok(V::new(K::Bytes(b, false))), Err(m) => oserr(m, a[0]) }),
    ("write_text", |a, _| match host::write(sarg(a[0], "path")?, sarg(a[1], "data")?) { Ok(()) => Ok(NONE), Err(m) => oserr(m, a[0]) }),
    ("read_packed", |a, _| { host::flush(); match host::read_packed(sarg(a[0], "path")?) { Ok(b) => Ok(V::string(String::from_utf8_lossy(&b).into_owned())), Err(m) => oserr(m, a[0]) } }),
    ("remove", |a, _| match host::remove(sarg(a[0], "path")?) { Ok(()) => Ok(NONE), Err(m) => oserr(m, a[0]) }),
    ("exists", |a, _| Ok(V::b(host::exists(sarg(a[0], "path")?)))), ("env", |a, _| Ok(host::env(sarg(a[0], "name")?).map_or(NONE, V::string))), ("eprint", |a, _| { host::eprint(a[0].s()); Ok(NONE) }),
    // introspection used by the library
    ("argv", |_, _| Ok(rt().argv)), ("modules", |_, _| Ok(V::dict(rt().modules.clone()))), ("exc_info", |_, _| Ok(if rt().handled.null() { NONE } else { rt().handled })), ("tb_lines", |a, _| Ok(V::string(crate::format_exc(a[0], false)))),
    ("setrecursionlimit", |a, _| { rt().reclimit = index(a[0])?.clamp(10, 20000) as usize; Ok(NONE) }), ("getrecursionlimit", |_, _| Ok(V::int(rt().reclimit as i64))), ("set_budget", |a, _| { rt().budget = index(a[0])?; Ok(NONE) }), ("intern", |a, _| Ok(intern(a[0].s()))),
    ("gc_collect", |_, _| { let n = rt().heap.len(); rt().threshold = 0; Ok(V::int(n as i64)) }), ("heap_size", |_, _| Ok(V::int(rt().heap.len() as i64))), ("awaitable", |a, _| awaitable(a[0])),
    ("step", |a, _| { let r = if a.len() > 2 && a[2] != NONE { throw_into(a[0], a[2])? } else { send_any(a[0], a[1])? }; Ok(match r { GenOut::Yield(v) => V::tuple(vec![TRUE, v]), GenOut::Return(v) => V::tuple(vec![FALSE, v]) }) }),
    ("type_new", |a, k| new_type(a[0], a[1], a[2].seq().unwrap(), a[3].un().as_dict().unwrap(), k)), ("class_ns", |a, _| Ok(V::list(a[0].as_class().unwrap().d.keys()))), ("union", |a, _| { let mut u = a[0]; for x in &a[1..] { u = make_union(u, *x) } Ok(u) }), ("alias", |a, _| Ok(make_alias(a[0], a[1]))),
    ("isfunc", |a, _| Ok(V::b(matches!(a[0].k(), Some(K::Func(_)))))), ("funcflags", |a, _| Ok(V::int32(match a[0].k() { Some(K::Func(f)) => (f.code.flags & 12) as i32, _ => 0 }))), ("inst_dict", |a, _| getattrs(a[0], "__dict__")), ("obj_new", |a, k| object_new(a[0], &a[1..], k)),
    ("is_abstract", |a, _| Ok(V::b(lookups(a[0], "__abstractmethods__").map_or(false, |x| len(x).unwrap_or(0) > 0)))), ("getattr_static", |a, _| Ok(lookup(a[0], a[1]).unwrap_or(NOTIMPL))), ("set_typelike", |a, _| { a[0].as_class().unwrap().d.sets("\0typelike", TRUE); Ok(NONE) }),
];
fn oserr(m: String, path: V) -> R {
    let (id, no, t) = if m.contains("No such file") { (FNFERR, 2, "No such file or directory") } else if m.contains("ermission") { (PERMERR, 13, "Permission denied") } else if m.contains("s a directory") { (ISDIRERR, 21, "Is a directory") } else { (OSERR, 5, "I/O error") };
    let d = if id == OSERR { m } else { t.to_string() };
    let e = make_exc(id, vec![V::int32(no), V::string(d.clone())]);
    let i = e.as_inst().unwrap(); i.d.sets("errno", V::int32(no)); i.d.sets("strerror", V::string(d)); i.d.sets("filename", path);
    rt().exc = e; Err(Pending)
}
