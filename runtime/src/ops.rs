//! Core object protocol: types, attributes, operators, iteration, repr.
use crate::classes::*;
use crate::call::{call, callv, gen_send, GenOut};
use crate::dict::Dict;
use crate::value::*;
use crate::{err, intern, rt};
use num_bigint::{BigInt, Sign};
use num_integer::Integer;
use num_traits::{Float, One, Pow, Signed, ToPrimitive, Zero};

pub fn type_of(v: V) -> V {
    let id = if v.is_i() { INT } else if v.is_f() { FLOAT } else if v.is_bool() { BOOL } else {
        match v.k() {
            None => match v { NONE => NONETYPE, NOTIMPL => NOTIMPLT, _ => ELLIPSIST },
            Some(k) => match k {
                K::Inst(i) => return i.cls,
                K::Class(c) => return c.meta,
                K::Str(_) => STR, K::Bytes(_, false) => BYTES, K::Bytes(..) => BYTEARRAY, K::Big(_) => INT, K::Complex(..) => COMPLEX,
                K::List(_) => LIST, K::Tuple(_) => TUPLE, K::Dict(_, false) => DICT, K::Dict(..) => FROZENDICT,
                K::Set(_, false) => SET, K::Set(..) => FROZENSET,
                K::View(_, 0) => DKEYS, K::View(_, 1) => DVALUES, K::View(..) => DITEMS,
                K::Func(_) => FUNCTION, K::Native(_) => BUILTINFN, K::Bound(f, _) => if let Some(K::Native(_)) = f.k() { BUILTINFN } else { METHOD },
                K::Gen(g) => match func(g.func).code.flags & 12 { 8 => COROUTINE, 12 => ASYNCGEN, _ => GENERATOR },
                K::Cell(_) => CELL, K::Iter(It::Coro(_)) => COROWRAP, K::Iter(It::Map(..)) => MAPT, K::Iter(It::Filter(..)) => FILTERT, K::Iter(It::Zip(..)) => ZIPT,
                K::Iter(It::Enum(..)) => ENUMT, K::Iter(It::Rev(..)) => REVT, K::Iter(_) => ITERATOR, K::Range(..) => RANGE, K::Slice(..) => SLICE, K::Module(_) => MODULE,
                K::Property(..) => PROPERTY, K::StaticM(_) => STATICMETHOD, K::ClassM(_) => CLASSMETHOD, K::Super(..) => SUPER, K::AgVal(_) => OBJECT, K::Lazy(..) => LAZY,
            },
        }
    };
    rt().classes[id as usize]
}
pub fn func(v: V) -> &'static mut Func { match v.k() { Some(K::Func(f)) => f, _ => panic!("not a function") } }
pub fn tname(v: V) -> &'static str { type_of(v).as_class().unwrap().name.s() }
pub fn is_sub(c: V, base: V) -> bool { c == base || c.as_class().map_or(false, |c| c.mro.contains(&base)) }

/// MRO lookup through a direct-mapped cache, invalidated by any class mutation.
#[inline(always)] pub fn lookup(cls: V, name: V) -> Option<V> {
    let r = rt();
    let ix = ((cls.0 >> 4) ^ (name.0 >> 3)) as usize & 2047;
    let e = &mut r.mcache[ix];
    if e.0 == cls && e.1 == name { return if e.2.null() { None } else { Some(e.2) } }
    lookup_slow(cls, name, e)
}
#[inline(never)] fn lookup_slow(cls: V, name: V, e: &mut (V, V, V)) -> Option<V> {
    let c = cls.as_class()?;
    let mut res = NULL;
    for m in &c.mro { if let Ok(Some(v)) = m.as_class().unwrap().d.get(name) { res = v; break } }
    if c.mro.is_empty() { if let Ok(Some(v)) = c.d.get(name) { res = v } }
    *e = (cls, name, res);
    if res.null() { None } else { Some(res) }
}
pub fn lookups(cls: V, name: &str) -> Option<V> { lookup(cls, intern(name)) }
fn user_dunder(v: V, name: &str) -> Option<V> {
    // Only instances and classes with a custom metaclass can override operators.
    match v.k() { Some(K::Inst(i)) => lookups(i.cls, name).filter(|f| !is_native(*f)), Some(K::Class(c)) if c.meta != cls(TYPE) => lookups(c.meta, name).filter(|f| !is_native(*f)), _ => None }
}
fn is_native(f: V) -> bool { matches!(f.k(), Some(K::Native(_))) }
pub fn cls(id: u32) -> V { rt().classes[id as usize] }
/// Call a user-defined dunder method if the type has one.
pub fn dunder(v: V, name: &str, args: &[V]) -> Option<R> {
    let f = user_dunder(v, name)?;
    if f == NONE { return Some(err(TYPEERR, format!("'{}' object does not support {}", tname(v), name))) }
    let mut a = vec![v]; a.extend_from_slice(args);
    Some(match f.k() { Some(K::Func(_)) => callv(f, &a), _ => bind(f, v, type_of(v)).and_then(|b| callv(b, args)) })
}

pub fn bind(a: V, o: V, c: V) -> R {
    // subclasses of property, staticmethod and classmethod carry the builtin one as payload
    if let Some(i) = a.as_inst() { if !i.payload.null() && user_dunder(a, "__get__").is_none() && matches!(i.payload.k(), Some(K::Property(..) | K::StaticM(_) | K::ClassM(_))) { let r = bind(i.payload, o, c)?; return Ok(if r == i.payload { a } else { r }) } }
    Ok(match a.k() {
        Some(K::Func(_)) | Some(K::Native(_)) => if o.null() { a } else { V::new(K::Bound(a, o)) },
        Some(K::ClassM(f)) => match f.k() { Some(K::Property(g, ..)) => callv(*g, &[c])?, _ => V::new(K::Bound(*f, c)) },
        Some(K::StaticM(f)) => *f,
        Some(K::Property(g, ..)) => if o.null() { a } else if *g == NONE { return err(ATTRERR, "property has no getter".into()) } else { callv(*g, &[o])? },
        Some(K::Inst(_)) => match dunder(a, "__get__", &[if o.null() { NONE } else { o }, c]) { Some(r) => r?, None => a },
        _ => a,
    })
}
fn is_data_desc(a: V) -> bool { matches!(a.un().k(), Some(K::Property(..))) || a.as_inst().map_or(false, |i| lookups(i.cls, "__set__").is_some()) }

pub fn getattr(o: V, name: V) -> R {
    match getattr_opt(o, name)? {
        Some(v) => Ok(v),
        None => {
            let n = name.s();
            let m = if let Some(c) = o.as_class() { format!("type object '{}' has no attribute '{}'", c.name.s(), n) }
                else if let Some(K::Module(m)) = o.k() { format!("module '{}' has no attribute '{}'", m.name.s(), n) }
                else { format!("'{}' object has no attribute '{}'", tname(o), n) };
            let _ = err::<V>(ATTRERR, m); if let Some(i) = rt().exc.as_inst() { i.d.sets("name", name); i.d.sets("obj", o) } Err(Pending)
        }
    }
}
pub fn getattrs(o: V, name: &str) -> R { getattr(o, intern(name)) }
pub fn getattr_opt(o: V, name: V) -> R<Option<V>> {
    if let Some(i) = o.as_inst() {
        if let Some(f) = lookups(i.cls, "__getattribute__") { if !is_native(f) {
            return match callv(f, &[o, name]) { Ok(v) => Ok(Some(v)), Err(p) => if exc_is(ATTRERR) { if let Some(g) = lookups(i.cls, "__getattr__") { rt().exc = NULL; Ok(Some(callv(g, &[o, name])?)) } else { Err(p) } } else { Err(p) } };
        } }
        return match inst_getattr(o, name) {
            Ok(None) => match lookups(i.cls, "__getattr__") { Some(g) => Ok(Some(callv(g, &[o, name])?)), None => Ok(None) },
            Err(p) => if exc_is(ATTRERR) { if let Some(g) = lookups(i.cls, "__getattr__") { rt().exc = NULL; Ok(Some(callv(g, &[o, name])?)) } else { Err(p) } } else { Err(p) },
            r => r,
        };
    }
    match o.k() {
        Some(K::Class(c)) => {
            let ma = if c.meta != cls(TYPE) { lookup(c.meta, name) } else { None };
            if let Some(a) = ma { if is_data_desc(a) { return Ok(Some(bind(a, o, c.meta)?)) } }
            if let Some(v) = class_special(o, c, name.s())? { return Ok(Some(v)) }
            if let Some(a) = lookup(o, name) { return Ok(Some(bind(a, NULL, o)?)) }
            if let Some(a) = ma.or_else(|| lookup(cls(TYPE), name)) { return Ok(Some(bind(a, o, c.meta)?)) }
            if let Some(g) = lookups(c.meta, "__getattr__") { return Ok(Some(callv(g, &[o, name])?)) }
            return Ok(None);
        }
        Some(K::Module(m)) => {
            if let Some(v) = mod_get(m, name)? { return Ok(Some(v)) }
            return Ok(match name.s() { "__name__" => Some(m.name), "__file__" => Some(m.file), "__dict__" => Some(mod_dict(m)),
                n if !n.starts_with("__") => match mod_get(m, intern("__getattr__"))? { Some(g) => Some(callv(g, &[name])?), None => None }, _ => None });
        }
        Some(K::Super(c, ob, oc)) => {
            let mro = &oc.as_class().unwrap().mro;
            let st = mro.iter().position(|m| m == c).map_or(0, |i| i + 1);
            for m in &mro[st..] { if let Some(a) = m.as_class().unwrap().d.get(name)? {
                return Ok(Some(if *ob == *oc { bind(a, NULL, *oc)? } else { bind(a, *ob, *oc)? }));
            } }
            return if name.s() == "__class__" { Ok(Some(cls(SUPER))) } else { Ok(None) };
        }
        Some(K::Func(f)) => { if let Some(v) = f.d.get(name)? { return Ok(Some(v)) } }
        Some(K::Bound(f, s)) => match name.s() { "__self__" => return Ok(Some(*s)), "__func__" => return Ok(Some(*f)), n if n != "__call__" && n != "__class__" => { if let Some(v) = getattr_opt(*f, name)? { return Ok(Some(v)) } } _ => {} },
        _ => {}
    }
    let t = type_of(o);
    if let Some(a) = lookup(t, name) { return Ok(Some(bind(a, o, t)?)) }
    crate::classes::special_attr(o, name.s())
}
pub fn inst_getattr(o: V, name: V) -> R<Option<V>> {
    let i = o.as_inst().unwrap();
    let a = lookup(i.cls, name);
    if let Some(a) = a { if is_data_desc(a) { return Ok(Some(bind(a, o, i.cls)?)) } }
    if let Some(v) = i.d.get(name)? { return Ok(Some(v)) }
    if let Some(a) = a { return Ok(Some(bind(a, o, i.cls)?)) }
    match name.s() {
        "__class__" => Ok(Some(i.cls)),
        "__dict__" if lookups(i.cls, "\0slots").is_some_and(|s| s != NONE) => Ok(None),
        "__dict__" if !is_sub(i.cls, cls(BASEEXC)) => Ok(Some(i.d.share())),
        "__dict__" => { let mut d = Dict::new(); for (k, v) in i.d.items() { if !k.s().starts_with("\0") && !matches!(k.s(), "args" | "name" | "obj" | "value" | "code" | "errno" | "strerror" | "filename" | "message" | "exceptions" | "__cause__" | "__context__" | "__traceback__" | "__suppress_context__") { d.set(k, v)? } } Ok(Some(V::dict(d))) }
        "name" | "obj" | "path" if [ATTRERR, NAMEERR, IMPORTERR].iter().any(|t| is_sub(i.cls, cls(*t))) => Ok(Some(NONE)),
        "__traceback__" if is_sub(i.cls, cls(BASEEXC)) => Ok(Some(traceback(i))),
        "__cause__" | "__context__" if is_sub(i.cls, cls(BASEEXC)) => Ok(Some(NONE)),
        "__suppress_context__" => Ok(Some(FALSE)),
        n => if !i.payload.null() { special_attr(i.payload, n) } else { Ok(None) },
    }
}
pub fn mod_get(m: &Module, name: V) -> R<Option<V>> {
    if let Some(ix) = m.slots.get(name)? {
        let p = (m.base + ix.i() as u32 * 8) as *mut V;
        let v = unsafe { *p };
        if let Some(K::Lazy(..)) = v.k() { let r = crate::call::force_lazy(v)?; unsafe { *p = r }; return Ok(Some(r)) }
        if !v.null() { return Ok(Some(v)) }
    }
    m.d.get(name)
}
pub fn mod_dict(m: &Module) -> V {
    let mut d = Dict::new();
    d.sets("__name__", m.name);
    for (k, ix) in m.slots.items() { let v = unsafe { *((m.base + ix.i() as u32 * 8) as *const V) }; if !v.null() { let _ = d.set(k, v); } }
    for (k, v) in m.d.items() { let _ = d.set(k, v); }
    V::dict(d)
}
/// The class's fast-path facts, refreshed if any class was changed since they were worked out.
#[inline(always)] pub fn info(c: V) -> Info { let k = c.as_class().unwrap(); if k.ver == rt().ver { k.info } else { info_slow(c) } }
#[inline(never)] fn info_slow(c: V) -> Info {
    let k = c.as_class().unwrap();
    let user = |c: V, n: &str| lookups(c, n).filter(|f| !is_native(*f));
    let init = lookups(c, "__init__").filter(|f| matches!(f.k(), Some(K::Func(_)))).unwrap_or(NULL);
    k.info = Info {
        getattr: user(c, "__getattribute__").is_some(), // builtin types refuse new attributes and exceptions convert some, which is `object_setattr`'s business
        setattr: k.builtin || is_sub(c, cls(BASEEXC)) || user(c, "__setattr__").is_some() || user(c, "__delattr__").is_some(),
        slots: lookups(c, "\0slots").filter(|s| *s != NONE).unwrap_or(NULL), init,
        // calling it only makes an empty instance and runs a Python __init__
        simple: k.kind == OBJECT && !k.builtin && (!init.null() || lookups(c, "__init__").is_some_and(is_native)) && user(c, "__new__").is_none() && (k.meta == cls(TYPE) || user(k.meta, "__call__").is_none())
            && lookups(c, "__abstractmethods__").is_none_or(|a| a.seq().is_some_and(|l| l.is_empty())),
    };
    k.ver = rt().ver; k.info
}
fn bump() { rt().ver += 1; for e in rt().mcache.iter_mut() { *e = (NULL, NULL, NULL) } }

/// `type.__setattr__`: honours the metaclass's own data descriptors, never its `__setattr__`.
pub fn type_setattr(o: V, name: V, v: V) -> R<()> {
    let c = o.as_class().unwrap();
    if c.builtin { return err(TYPEERR, format!("cannot set '{}' attribute of immutable type '{}'", name.s(), c.name.s())) }
    bump();
    if c.meta != cls(TYPE) { if let Some(a) = lookup(c.meta, name) {
        if let Some(K::Property(_, s, d, _)) = a.un().k() {
            let f = if v.null() { *d } else { *s };
            if f == NONE { return err(ATTRERR, format!("property '{}' of '{}' object has no {}", name.s(), tname(o), if v.null() { "deleter" } else { "setter" })) }
            if v.null() { callv(f, &[o])?; } else { callv(f, &[o, v])?; }
            return Ok(())
        }
        if a.as_inst().is_some() { if v.null() { if let Some(r) = dunder(a, "__delete__", &[o]) { r?; return Ok(()) } } else if let Some(r) = dunder(a, "__set__", &[o, v]) { r?; return Ok(()) } }
    } }
    match name.s() { "__name__" => c.name = v, "__qualname__" => c.qualname = v, _ => if v.null() { if c.d.del(name)?.is_none() { return err(ATTRERR, format!("type object '{}' has no attribute '{}'", c.name.s(), name.s())) } } else { c.d.set(name, v)? } }
    Ok(())
}
pub fn setattr(o: V, name: V, v: V) -> R<()> {
    match o.k() {
        Some(K::Inst(i)) => {
            if let Some(f) = lookups(i.cls, if v.null() { "__delattr__" } else { "__setattr__" }) { if !is_native(f) {
                if v.null() { callv(f, &[o, name])?; } else { callv(f, &[o, name, v])?; } return Ok(()) } }
            object_setattr(o, name, v)
        }
        Some(K::Class(c)) => {
            if c.builtin { return err(TYPEERR, format!("cannot set '{}' attribute of immutable type '{}'", name.s(), c.name.s())) }
            if c.meta != cls(TYPE) {
                if let Some(f) = lookups(c.meta, if v.null() { "__delattr__" } else { "__setattr__" }) { if !is_native(f) {
                    if v.null() { callv(f, &[o, name])?; } else { callv(f, &[o, name, v])?; } return Ok(()) } }
            }
            type_setattr(o, name, v)
        }
        Some(K::Module(m)) => {
            if let Some(ix) = m.slots.get(name)? { unsafe { *((m.base + ix.i() as u32 * 8) as *mut V) = v } } else if v.null() { m.d.del(name)?; } else { m.d.set(name, v)? }
            Ok(())
        }
        Some(K::Func(f)) => {
            match name.s() { "__name__" => f.name = v, "__qualname__" => f.qualname = v, "__defaults__" => f.defaults = if v == NONE { NULL } else { v }, "__dict__" => if let Some(d) = v.as_dict() { f.d = d.clone() },
                _ => if v.null() { f.d.del(name)?; } else { f.d.set(name, v)? } }
            Ok(())
        }
        _ => err(ATTRERR, format!("'{}' object has no attribute '{}' and no __dict__ for setting new attributes", tname(o), name.s())),
    }
}
/// Traceback objects, outermost frame first, built on demand from the recorded (code, line) pairs.
fn traceback(i: &Inst) -> V {
    let mk = |id: u32, l: &[(&str, V)]| { let mut d = Dict::new(); for (k, v) in l { d.sets(k, *v) } V::new(K::Inst(Inst { cls: cls(id), d: d.into(), payload: NULL })) };
    let mut next = NONE;
    if let Some(l) = i.d.gets("\0tb").and_then(|t| t.as_list()) { for t in l.chunks(2) {
        let c = rt().codes[t[0].i() as usize];
        let code = mk(CODET, &[("co_name", c.name), ("co_qualname", c.qualname), ("co_filename", c.file), ("co_firstlineno", V::int32(c.line as i32))]);
        next = mk(TRACEBACKT, &[("tb_next", next), ("tb_lineno", t[1]), ("tb_frame", mk(FRAMET, &[("f_code", code), ("f_lineno", t[1])]))]);
    } }
    next
}
pub fn object_setattr(o: V, name: V, v: V) -> R<()> {
    let i = match o.as_inst() { Some(i) => i, None => return setattr(o, name, v) };
    if let Some(a) = lookup(i.cls, name) {
        let a = if user_dunder(a, "__set__").is_some() { a } else { a.un() };
        match a.k() {
            Some(K::Property(_, s, d, _)) => {
                let f = if v.null() { *d } else { *s };
                if f == NONE { return err(ATTRERR, format!("property '{}' of '{}' object has no {}", name.s(), tname(o), if v.null() { "deleter" } else { "setter" })) }
                if v.null() { callv(f, &[o])?; } else { callv(f, &[o, v])?; }
                return Ok(());
            }
            Some(K::Inst(_)) => if v.null() { if let Some(r) = dunder(a, "__delete__", &[o]) { r?; return Ok(()) } } else if let Some(r) = dunder(a, "__set__", &[o, v]) { r?; return Ok(()) },
            _ => {}
        }
    }
    if name.s() == "__class__" && !v.null() {
        let Some(n) = v.as_class() else { return err(TYPEERR, format!("__class__ must be set to a class, not '{}' object", tname(v))) };
        if n.builtin || i.cls.as_class().unwrap().builtin { return err(TYPEERR, "__class__ assignment only supported for mutable types or ModuleType subclasses".into()) }
        i.cls = v; return Ok(())
    }
    if name.s() == "__dict__" && !v.null() {
        if v.as_dict().is_none() { return err(TYPEERR, format!("__dict__ must be set to a dictionary, not a '{}'", tname(v))) }
        i.d.assign(v); return Ok(())
    }
    if !v.null() && is_sub(i.cls, cls(BASEEXC)) {
        let exc = v == NONE || is_sub(type_of(v), cls(BASEEXC));
        match name.s() {
            "args" => { let t = V::tuple(to_vec(v)?); return i.d.set(name, t) }
            "__cause__" if !exc => return err(TYPEERR, "exception cause must be None or derive from BaseException".into()),
            "__context__" if !exc => return err(TYPEERR, "exception context must be None or derive from BaseException".into()),
            "__traceback__" if v != NONE && tname(v) != "traceback" => return err(TYPEERR, "__traceback__ must be a traceback or None".into()),
            _ => {}
        }
    }
    if v.null() { if i.d.del(name)?.is_none() { return err(ATTRERR, format!("'{}' object has no attribute '{}'{}", tname(o), name.s(), if i.cls == cls(OBJECT) { " and no __dict__ for setting new attributes" } else { "" })) } Ok(()) }
    else {
        if [OBJECT, ALIAS, UNION].iter().any(|t| i.cls == cls(*t)) { return err(ATTRERR, format!("'{}' object has no attribute '{}' and no __dict__ for setting new attributes", tname(o), name.s())) }
        if i.d.len == 0 || i.d.get(name)?.is_none() { if let Some(sl) = lookups(i.cls, "\0slots").filter(|s| *s != NONE) { if !contains(sl, name)? { return err(ATTRERR, format!("'{}' object has no attribute '{}' and no __dict__ for setting new attributes", tname(o), name.s())) } } }
        i.d.set(name, v)
    }
}

pub fn exc_is(id: u32) -> bool { let e = rt().exc; !e.null() && is_sub(type_of(e), cls(id)) }

// ---------------------------------------------------------------- truth, eq, hash

pub fn truth(v: V) -> R<bool> {
    if v.is_bool() { return Ok(v == TRUE) }
    if v.is_i() { return Ok(v.i() != 0) }
    if v.is_f() { return Ok(v.fl() != 0.0) }
    Ok(match v.k() {
        None => { if v == NOTIMPL { return err(TYPEERR, "NotImplemented should not be used in a boolean context".into()) } v != NONE }
        Some(K::Inst(i)) => {
            if let Some(r) = dunder(v, "__bool__", &[]) { let r = r?; return if r.is_bool() { Ok(r == TRUE) } else { err(TYPEERR, format!("__bool__ should return bool, returned {}", tname(r))) } }
            if let Some(r) = dunder(v, "__len__", &[]) { return truth(r?) }
            if i.payload.null() || is_sub(i.cls, cls(BASEEXC)) { true } else { truth(i.payload)? }
        }
        Some(K::Class(_)) => match dunder(v, "__bool__", &[]) { Some(r) => r? == TRUE, None => true },
        Some(K::Str(s)) => !s.s.is_empty(), Some(K::Bytes(b, _)) => !b.is_empty(), Some(K::List(l)) => !l.is_empty(), Some(K::Tuple(l)) => !l.is_empty(),
        Some(K::Dict(d, _)) | Some(K::Set(d, _)) => d.len > 0, Some(K::Range(..)) | Some(K::View(..)) => len(v)? > 0,
        Some(K::Complex(a, b)) => *a != 0.0 || *b != 0.0, _ => true,
    })
}
pub fn hash_str(s: &str) -> u32 {
    let mut h: u32 = 0x811C_9DC5;
    for b in s.bytes() { h = (h ^ b as u32).wrapping_mul(0x0100_0193) }
    if h == 0 { 1 } else { h }
}
const HM: u64 = (1 << 61) - 1;
pub fn hash_f(f: f64) -> i64 {
    if f.is_nan() { return 0 } if f.is_infinite() { return if f > 0.0 { 314159 } else { -314159 } }
    let (m, e, s) = Float::integer_decode(f);
    let mut x = m % HM;
    let e = (e as i32).rem_euclid(61) as u32;
    x = ((x << e) & HM) | x.checked_shr(61 - e).unwrap_or(0);
    let r = (x % HM) as i64 * s as i64;
    if r == -1 { -2 } else { r }
}
pub fn hash(v: V) -> R<i64> {
    let hi = |i: i64| { let r = (i.unsigned_abs() % HM) as i64 * i.signum(); if r == -1 { -2 } else { r } };
    if v.is_i() { return Ok(hi(v.i() as i64)) }
    if v.is_f() { return Ok(hash_f(v.fl())) }
    if v.is_bool() { return Ok((v == TRUE) as i64) }
    let combine = |h: i64, x: i64| (h ^ x).wrapping_mul(0x0000_0100_0000_01B3).rotate_left(23);
    Ok(match v.k() {
        None => v.0 as i64 * 7919,
        Some(K::Str(s)) => { if s.hash == 0 { s.hash = hash_str(&s.s) } s.hash as i64 }
        Some(K::Big(b)) => { let m = (b.magnitude() % HM).to_i64().unwrap(); let r = if b.sign() == Sign::Minus { -m } else { m }; if r == -1 { -2 } else { r } }
        Some(K::Complex(a, b)) => hash_f(*a).wrapping_add(hash_f(*b).wrapping_mul(1000003)),
        Some(K::Bytes(b, false)) => b.iter().fold(77, |h, x| combine(h, *x as i64)),
        Some(K::Tuple(t)) => { let mut h = 0x345678; for x in t.iter() { h = combine(h, hash(*x)?) } h }
        Some(K::Set(d, true)) => { let mut h = 1927868237; for k in d.keys() { h ^= hash(k)?.wrapping_mul(0x9E3779B97F4A7C1) } h }
        Some(K::Dict(d, true)) => { let mut h = 912451; for (k, x) in d.items() { h ^= combine(hash(k)?, hash(x)?) } h }
        Some(K::Range(a, b, c)) => combine(combine(*a, *b), *c),
        Some(K::Slice(a, b, c)) => combine(combine(hash(*a)?, hash(*b)?), hash(*c)?),
        Some(K::Bound(f, s)) => combine(f.0 as i64, s.0 as i64),
        Some(K::Inst(i)) => {
            if let Some(f) = lookups(i.cls, "__hash__") {
                if f == NONE { return err(TYPEERR, format!("unhashable type: '{}'", tname(v))) }
                if !is_native(f) { let r = callv(f, &[v])?; return match r.as_big() { Some(b) => hash(V::big(b)), None => err(TYPEERR, "__hash__ method should return an integer".into()) } }
            }
            if i.payload.null() || is_sub(i.cls, cls(BASEEXC)) { v.0 as i64 >> 3 } else { hash(i.payload)? }
        }
        Some(K::Class(_)) => match dunder(v, "__hash__", &[]) { Some(r) => r?.as_i64().unwrap_or(0), None => v.0 as i64 >> 3 },
        Some(K::List(_)) | Some(K::Dict(..)) | Some(K::Set(..)) | Some(K::Bytes(..)) => return err(TYPEERR, format!("unhashable type: '{}'", tname(v))),
        _ => v.0 as i64 >> 3,
    })
}
pub fn eq(a: V, b: V) -> R<bool> {
    if a == b { return Ok(!a.is_f() || !a.fl().is_nan()) }
    if let (Some(x), Some(y)) = (a.as_str(), b.as_str()) { return Ok(x == y) }
    if a.is_i() && b.is_i() { return Ok(false) }
    truth(cmp(0, a, b)?)
}
/// Identity-or-equality, as used by containers.
pub fn eqi(a: V, b: V) -> R<bool> { if a == b { Ok(true) } else { eq(a, b) } }

fn ord_num(a: V, b: V) -> Option<Option<std::cmp::Ordering>> {
    if let (Some(x), Some(y)) = (a.as_i64(), b.as_i64()) { return Some(Some(x.cmp(&y))) }
    let isn = |v: V| v.is_i() || v.is_f() || v.is_bool() || matches!(v.k(), Some(K::Big(_)));
    if !isn(a) || !isn(b) { return None }
    if a.is_f() || b.is_f() {
        let (x, y) = (a.as_f64(), b.as_f64());
        let big = |v: V, f: f64| -> Option<BigInt> { if v.is_f() { if f.is_finite() && f.fract() == 0.0 { num_traits::FromPrimitive::from_f64(f) } else { None } } else { v.as_big() } };
        if let (Some(p), Some(q)) = (x, y) {
            if p.is_finite() && q.is_finite() && (p.abs() > 9e15 || q.abs() > 9e15) { if let (Some(m), Some(n)) = (big(a, p), big(b, q)) { return Some(Some(m.cmp(&n))) } }
            return Some(p.partial_cmp(&q));
        }
    }
    Some(Some(a.as_big()?.cmp(&b.as_big()?)))
}
const CMPN: [(&str, &str, &str); 6] = [("__eq__", "__eq__", "=="), ("__ne__", "__ne__", "!="), ("__lt__", "__gt__", "<"), ("__le__", "__ge__", "<="), ("__gt__", "__lt__", ">"), ("__ge__", "__le__", ">=")];
fn ordres(op: u32, o: Option<std::cmp::Ordering>) -> V {
    use std::cmp::Ordering::*;
    V::b(match (op, o) { (1, None) => true, (_, None) => false, (0, Some(o)) => o == Equal, (1, Some(o)) => o != Equal, (2, Some(o)) => o == Less, (3, Some(o)) => o != Greater, (4, Some(o)) => o == Greater, (_, Some(o)) => o != Less })
}
pub fn cmp(op: u32, a: V, b: V) -> R {
    match op { 6 => return Ok(V::b(a == b)), 7 => return Ok(V::b(a != b)), 8 => return Ok(V::b(contains(b, a)?)), 9 => return Ok(V::b(!contains(b, a)?)), _ => {} }
    if a.is_f() && b.is_f() { return Ok(ordres(op, a.fl().partial_cmp(&b.fl()))) }
    let ia = matches!(a.k(), Some(K::Inst(_)) | Some(K::Class(_)));
    let ib = matches!(b.k(), Some(K::Inst(_)) | Some(K::Class(_)));
    if ia || ib {
        let (n, rn, _) = CMPN[op as usize];
        let tryit = |x: V, y: V, n: &str| -> R<Option<V>> {
            if let Some(r) = dunder(x, n, &[y]) { let r = r?; if r != NOTIMPL { return Ok(Some(r)) } }
            else if op == 1 { if let Some(r) = dunder(x, "__eq__", &[y]) { let r = r?; if r != NOTIMPL { return Ok(Some(V::b(!truth(r)?))) } } }
            Ok(None)
        };
        let (ta, tb) = (type_of(a), type_of(b));
        let rfirst = ib && ta != tb && is_sub(tb, ta);
        if rfirst { if let Some(r) = tryit(b, a, rn)? { return Ok(r) } }
        if let Some(r) = tryit(a, b, n)? { return Ok(r) }
        if ib && !rfirst { if let Some(r) = tryit(b, a, rn)? { return Ok(r) } }
        let (ua, ub) = (a.un(), b.un());
        if (ua != a || ub != b) && !is_sub(ta, cls(BASEEXC)) { return cmp(op, ua, ub) }
        return cmp_default(op, a, b);
    }
    if let Some(o) = ord_num(a, b) { return Ok(ordres(op, o)) }
    match (a.k(), b.k()) {
        (Some(K::Str(x)), Some(K::Str(y))) => Ok(ordres(op, Some(x.s.cmp(&y.s)))),
        (Some(K::Bytes(x, _)), Some(K::Bytes(y, _))) => Ok(ordres(op, Some((*x).cmp(&*y)))),
        (Some(K::List(_)), Some(K::List(_))) | (Some(K::Tuple(_)), Some(K::Tuple(_))) => {
            let (la, lb) = (a.seq().unwrap().len(), b.seq().unwrap().len());
            if op < 2 && la != lb { return Ok(V::b(op == 1)) }
            let mut i = 0;
            loop {
                let (x, y) = (a.seq().unwrap(), b.seq().unwrap());
                if i >= x.len() || i >= y.len() { return Ok(ordres(op, Some(x.len().cmp(&y.len())))) }
                let (p, q) = (x[i], y[i]);
                if !eqi(p, q)? { return if op < 2 { Ok(V::b(op == 1)) } else { cmp(op, p, q) } }
                i += 1;
            }
        }
        (Some(K::Dict(x, _)), Some(K::Dict(y, _))) if op < 2 => {
            let mut same = x.len == y.len;
            if same { for (k, v) in x.items() { match y.get(k)? { Some(w) if eqi(v, w)? => {} _ => { same = false; break } } } }
            Ok(V::b(same == (op == 0)))
        }
        (Some(K::Set(..)) | Some(K::View(..)), Some(K::Set(..)) | Some(K::View(..))) if !matches!(a.k(), Some(K::View(_, 1))) => {
            let (x, y) = (to_vec(a)?, to_vec(b)?);
            let sub = |p: &Vec<V>, q: V| -> R<bool> { for k in p { if !contains(q, *k)? { return Ok(false) } } Ok(true) };
            let (l, m) = (x.len(), y.len());
            Ok(V::b(match op { 0 => l == m && sub(&x, b)?, 1 => !(l == m && sub(&x, b)?), 2 => l < m && sub(&x, b)?, 3 => l <= m && sub(&x, b)?, 4 => m < l && sub(&y, a)?, _ => m <= l && sub(&y, a)? }))
        }
        (Some(K::Complex(..)), _) | (_, Some(K::Complex(..))) if op < 2 => { let s = match (to_c(a), to_c(b)) { (Some(x), Some(y)) => x == y, _ => false }; Ok(V::b(s == (op == 0))) }
        (Some(K::Range(..)), Some(K::Range(..))) if op < 2 => Ok(V::b((to_vec(a)? == to_vec(b)?) == (op == 0))),
        (Some(K::Slice(a1, a2, a3)), Some(K::Slice(b1, b2, b3))) => cmp(op, V::tuple(vec![*a1, *a2, *a3]), V::tuple(vec![*b1, *b2, *b3])),
        (Some(K::Bound(f, s)), Some(K::Bound(g, t))) if op < 2 => Ok(V::b((f == g && s == t) == (op == 0))),
        _ => cmp_default(op, a, b),
    }
}
fn cmp_default(op: u32, a: V, b: V) -> R {
    match op { 0 => Ok(V::b(a == b)), 1 => Ok(V::b(a != b)), _ => err(TYPEERR, format!("'{}' not supported between instances of '{}' and '{}'", CMPN[op as usize].2, tname(a), tname(b))) }
}

pub fn contains(c: V, x: V) -> R<bool> {
    if let Some(r) = dunder(c, "__contains__", &[x]) { return truth(r?) }
    if let Some(i) = c.as_inst() { if user_dunder(c, "__iter__").is_none() && !i.payload.null() { return contains(i.payload, x) } }
    match c.k() {
        Some(K::Str(s)) => return match x.un().as_str() { Some(t) => Ok(s.s.contains(t)), None => err(TYPEERR, format!("'in <string>' requires string as left operand, not {}", tname(x))) },
        Some(K::Dict(d, _)) | Some(K::Set(d, _)) => { let x = if let Some(K::Set(q, false)) = x.k() { V::new(K::Set(q.clone(), true)) } else { x }; return Ok(hashed(d.get(x), x, if matches!(c.k(), Some(K::Dict(..))) { "a dict key" } else { "a set element" })?.is_some()) }
        Some(K::View(d, 0)) => return Ok(d.as_dict().unwrap().get(x)?.is_some()),
        Some(K::View(d, 2)) => return match x.seq() { Some([k, v]) => Ok(match d.as_dict().unwrap().get(*k)? { Some(w) => eqi(w, *v)?, None => false }), _ => Ok(false) },
        Some(K::Range(a, b, s)) => if let Some(i) = x.as_i64() { return Ok(if *s > 0 { i >= *a && i < *b } else { i <= *a && i > *b } && (i - *a) % *s == 0) },
        Some(K::Bytes(b, _)) => return if let Some(i) = x.as_i64() { Ok(b.iter().any(|y| *y as i64 == i)) } else if let Some(K::Bytes(n, _)) = x.k() { Ok(n.is_empty() || b.windows(n.len()).any(|w| w == &n[..])) } else { err(TYPEERR, "a bytes-like object is required".into()) },
        Some(K::List(_)) | Some(K::Tuple(_)) => { let mut i = 0; while let Some(&y) = c.seq().unwrap().get(i) { if eqi(y, x)? { return Ok(true) } i += 1 } return Ok(false) }
        _ => {}
    }
    let it = match iter(c) { Ok(i) => i, Err(e) => { if exc_is(TYPEERR) { rt().exc = NULL; return err(TYPEERR, format!("argument of type '{}' is not a container or iterable", tname(c))) } return Err(e) } };
    while let Some(y) = next(it)? { if eqi(y, x)? { return Ok(true) } }
    Ok(false)
}

// ---------------------------------------------------------------- arithmetic

pub const OPN: [(&str, &str, &str, &str); 13] = [("__add__", "__radd__", "__iadd__", "+"), ("__sub__", "__rsub__", "__isub__", "-"), ("__mul__", "__rmul__", "__imul__", "*"),
    ("__matmul__", "__rmatmul__", "__imatmul__", "@"), ("__truediv__", "__rtruediv__", "__itruediv__", "/"), ("__mod__", "__rmod__", "__imod__", "%"), ("__pow__", "__rpow__", "__ipow__", "** or pow()"),
    ("__lshift__", "__rlshift__", "__ilshift__", "<<"), ("__rshift__", "__rrshift__", "__irshift__", ">>"), ("__or__", "__ror__", "__ior__", "|"), ("__xor__", "__rxor__", "__ixor__", "^"),
    ("__and__", "__rand__", "__iand__", "&"), ("__floordiv__", "__rfloordiv__", "__ifloordiv__", "//")];

pub fn to_c(v: V) -> Option<(f64, f64)> { if let Some(K::Complex(a, b)) = v.un().k() { Some((*a, *b)) } else { v.as_f64().map(|f| (f, 0.0)) } }

#[inline] fn word(v: V) -> Option<i64> { if v.is_i() { return Some(v.i() as i64) } if !v.is_obj() { return None } match v.k() { Some(K::Big(b)) => b.to_i64(), _ => None } }
pub fn binop(op: u32, a: V, b: V) -> R {
    if a.is_f() && b.is_f() || a.is_f() && b.is_i() || a.is_i() && b.is_f() {
        let x = if a.is_f() { a.fl() } else { a.i() as f64 };
        let y = if b.is_f() { b.fl() } else { b.i() as f64 };
        match op & 15 { 0 => return Ok(V::f(x + y)), 1 => return Ok(V::f(x - y)), 2 => return Ok(V::f(x * y)), 4 if y != 0.0 => return Ok(V::f(x / y)), _ => {} }
    }
    if let (Some(x), Some(y)) = (word(a), word(b)) { // integers that fit a machine word, without going through BigInt
        let r = match op & 15 {
            0 => x.checked_add(y), 1 => x.checked_sub(y), 2 => x.checked_mul(y), 9 => Some(x | y), 10 => Some(x ^ y), 11 => Some(x & y), 8 if y >= 0 => Some(x >> y.min(63)),
            5 if y != 0 && x != i64::MIN => { let r = x % y; Some(if r != 0 && (r < 0) != (y < 0) { r + y } else { r }) }
            12 if y != 0 && x != i64::MIN => { let q = x / y; Some(if x % y != 0 && (x < 0) != (y < 0) { q - 1 } else { q }) }
            _ => None,
        };
        if let Some(r) = r { return Ok(V::int(r)) }
    }
    let inplace = op & 16 != 0;
    let op = op & 15;
    let (n, rn, inn, sym) = OPN[op as usize];
    let ib = matches!(b.k(), Some(K::Inst(_)) | Some(K::Class(_)));
    let ia = matches!(a.k(), Some(K::Inst(_)) | Some(K::Class(_)));
    if ia || ib {
        if inplace { if let Some(r) = dunder(a, inn, &[b]) { let r = r?; if r != NOTIMPL { return Ok(r) } } }
        let (ta, tb) = (type_of(a), type_of(b));
        let rfirst = ib && ta != tb && is_sub(tb, ta);
        if rfirst { if let Some(r) = dunder(b, rn, &[a]) { let r = r?; if r != NOTIMPL { return Ok(r) } } }
        if let Some(r) = dunder(a, n, &[b]) { let r = r?; if r != NOTIMPL { return Ok(r) } }
        if ib && !rfirst { if let Some(r) = dunder(b, rn, &[a]) { let r = r?; if r != NOTIMPL { return Ok(r) } } }
        if op == 9 && (a.as_class().is_some() || is_typelike(a) || a == NONE) && (b.as_class().is_some() || is_typelike(b) || b == NONE) { return Ok(make_union(a, b)) }
        let (ua, ub) = (a.un(), b.un());
        if ua != a || ub != b { return binop(op | if inplace && ua == a { 16 } else { 0 }, ua, ub) }
        return err(TYPEERR, format!("unsupported operand type(s) for {}{}: '{}' and '{}'", sym, if inplace { "=" } else { "" }, tname(a), tname(b)));
    }
    if let Some(r) = num_op(op, a, b) { return r }
    let bad = || err(TYPEERR, format!("unsupported operand type(s) for {}{}: '{}' and '{}'", sym, if inplace { "=" } else { "" }, tname(a), tname(b)));
    match (op, a.k(), b.k()) {
        (0, Some(K::Str(x)), Some(K::Str(y))) => { let mut s = String::with_capacity(x.s.len() + y.s.len()); s.push_str(&x.s); s.push_str(&y.s); Ok(V::string(s)) }
        (0, Some(K::Str(_)), _) => err(TYPEERR, format!("can only concatenate str (not \"{}\") to str", tname(b))),
        (0, Some(K::List(x)), Some(K::List(y))) => if inplace { let t = y.clone(); x.extend(t); Ok(a) } else { let mut l = x.clone(); l.extend_from_slice(y); Ok(V::list(l)) },
        (0, Some(K::List(x)), _) if inplace => { let t = to_vec(b)?; x.extend(t); Ok(a) }
        (0, Some(K::List(_)), _) => err(TYPEERR, format!("can only concatenate list (not \"{}\") to list", tname(b))),
        (0, Some(K::Tuple(x)), Some(K::Tuple(y))) => { let mut l = x.to_vec(); l.extend_from_slice(y); Ok(V::tuple(l)) }
        (0, Some(K::Bytes(x, m)), Some(K::Bytes(y, _))) => { if inplace && *m { let t = y.clone(); x.extend(t); return Ok(a) } let mut l = x.clone(); l.extend_from_slice(y); Ok(V::new(K::Bytes(l, *m))) }
        (2, _, _) if a.as_i64().is_some() || b.as_i64().is_some() => {
            let (s, n) = if b.as_i64().is_some() { (a, b) } else { (b, a) };
            let n = n.as_i64().unwrap().max(0) as usize;
            if n.saturating_mul(len(s).unwrap_or(0)) > 200_000_000 { return err(MEMERR, String::new()) }
            match s.k() {
                Some(K::Str(x)) => Ok(V::string(x.s.repeat(n))), Some(K::Bytes(x, m)) => Ok(V::new(K::Bytes(x.repeat(n), *m))),
                Some(K::List(x)) => { let l = x.repeat(n); if inplace && s == a { *x = l; Ok(a) } else { Ok(V::list(l)) } } Some(K::Tuple(x)) => Ok(V::tuple(x.repeat(n))),
                _ => { rt().exc = NULL; bad() }
            }
        }
        (5, Some(K::Bytes(..)), _) => crate::more::bytes_percent(a, b),
        (0, Some(K::Bytes(..)), _) => err(TYPEERR, format!("can't concat {} to {}", tname(b), tname(a))),
        (0, Some(K::Tuple(_)), _) => err(TYPEERR, format!("can only concatenate tuple (not \"{}\") to tuple", tname(b))),
        (2, Some(K::Str(_) | K::Bytes(..) | K::List(_) | K::Tuple(_)), _) => err(TYPEERR, format!("can't multiply sequence by non-int of type '{}'", tname(b))),
        (2, _, Some(K::Str(_) | K::Bytes(..) | K::List(_) | K::Tuple(_))) => err(TYPEERR, format!("can't multiply sequence by non-int of type '{}'", tname(a))),
        (5, Some(K::Str(x)), _) => crate::strfmt::percent(&x.s, b),
        (1 | 9 | 10 | 11, Some(K::Set(..)) | Some(K::View(..)), Some(K::Set(..)) | Some(K::View(..))) => {
            let mut d = Dict::new();
            let (x, y) = (to_vec(a)?, to_vec(b)?);
            for k in &x { let i = op == 9 || contains(b, *k)?; if match op { 1 | 10 => !i, _ => i } { d.set(*k, NONE)? } }
            if op >= 9 && op != 11 { for k in &y { if op == 9 || !contains(a, *k)? { d.set(*k, NONE)? } } }
            if inplace { if let Some(K::Set(p, false)) = a.k() { *p = d; return Ok(a) } }
            Ok(V::new(K::Set(d, matches!(a.k(), Some(K::Set(_, true))))))
        }
        (9, Some(K::Dict(x, fz)), Some(K::Dict(y, _))) => { let items = y.items(); if inplace && !*fz { for (k, v) in items { x.set(k, v)? } return Ok(a) } let mut d = x.clone(); for (k, v) in items { d.set(k, v)? } Ok(V::new(K::Dict(d, *fz))) }
        _ => bad(),
    }
}
pub fn div_f(a: &BigInt, b: &BigInt) -> f64 {
    let sh = 66i64 - (a.bits() as i64 - b.bits() as i64);
    let (n, d) = if sh > 0 { (a.abs() << sh as usize, b.abs()) } else { (a.abs(), b.abs() << (-sh) as usize) };
    let (q, r) = n.div_rem(&d);
    let q = if r.is_zero() { q } else { q | BigInt::one() };
    let f = q.to_f64().unwrap();
    let f = if sh > 1000 { Float::powi(2.0, -1000) * f * Float::powi(2.0, -(sh - 1000) as i32) } else { f * Float::powi(2.0, -sh as i32) };
    if a.is_negative() != b.is_negative() { -f } else { f }
}
fn num_op(op: u32, a: V, b: V) -> Option<R> {
    let zdiv = |s: &str| Some(err(ZERODIV, s.into()));
    if let (Some(x), Some(y)) = (a.as_i64(), b.as_i64()) {
        let r = match op {
            0 => x.checked_add(y), 1 => x.checked_sub(y), 2 => x.checked_mul(y),
            4 => { if y == 0 { return zdiv("division by zero") } if x.unsigned_abs() < 1 << 53 && y.unsigned_abs() < 1 << 53 { return Some(Ok(V::f(x as f64 / y as f64))) } None }
            5 => { if y == 0 { return zdiv("division by zero") } if y == -1 { Some(0) } else { let m = x % y; Some(if m != 0 && (m < 0) != (y < 0) { m + y } else { m }) } }
            12 => { if y == 0 { return zdiv("division by zero") } if y == -1 { x.checked_neg() } else { let q = x / y; Some(if x % y != 0 && (x < 0) != (y < 0) { q - 1 } else { q }) } }
            6 => { if y < 0 { if x == 0 { return zdiv("zero to a negative power") } return Some(Ok(V::f(crate::dd::pow(x as f64, y as f64)))) } if y < 64 { x.checked_pow(y as u32) } else { None } }
            7 => { if y < 0 { return Some(err(VALUEERR, "negative shift count".into())) } if x == 0 { Some(0) } else if y < 62 && (x << y) >> y == x { Some(x << y) } else { None } }
            8 => { if y < 0 { return Some(err(VALUEERR, "negative shift count".into())) } Some(x >> y.min(63)) }
            9 | 10 | 11 => { if a.is_bool() && b.is_bool() { return Some(Ok(V::b(match op { 9 => x | y, 10 => x ^ y, _ => x & y } != 0))) } Some(match op { 9 => x | y, 10 => x ^ y, _ => x & y }) }
            _ => return None,
        };
        if let Some(r) = r { return Some(Ok(V::int(r))) }
    }
    if a.is_f() || b.is_f() {
        if let (Some(x), Some(y)) = (a.as_f64(), b.as_f64()) {
            return Some(Ok(V::f(match op {
                0 => x + y, 1 => x - y, 2 => x * y,
                4 => { if y == 0.0 { return zdiv("division by zero") } x / y }
                5 => { if y == 0.0 { return zdiv("division by zero") } fmod(x, y) }
                12 => { if y == 0.0 { return zdiv("division by zero") } ((x - fmod(x, y)) / y).round() }
                6 => {
                    if x == 0.0 && y < 0.0 { return zdiv("zero to a negative power") }
                    if x < 0.0 && x.is_finite() && y.is_finite() && y.fract() != 0.0 { let (r, t) = (crate::dd::pow(-x, y), core::f64::consts::PI * y); return Some(Ok(V::new(K::Complex(r * t.cos(), r * t.sin())))) }
                    let r = crate::dd::pow(x, y);
                    if r.is_infinite() && x.is_finite() && y.is_finite() { return Some(err(OVERFLOW, "(34, 'Numerical result out of range')".into())) }
                    r
                }
                _ => return None,
            })));
        }
    }
    if matches!(a.k(), Some(K::Complex(..))) || matches!(b.k(), Some(K::Complex(..))) {
        let ((p, q), (r, s)) = (to_c(a)?, to_c(b)?);
        let (x, y) = match op {
            0 => (p + r, q + s), 1 => (p - r, q - s), 2 => (p * r - q * s, p * s + q * r),
            4 => { let d = r * r + s * s; if d == 0.0 { return zdiv("division by zero") } ((p * r + q * s) / d, (q * r - p * s) / d) }
            6 => {
                if s == 0.0 && r.fract() == 0.0 && r.abs() < 100.0 { let (mut x, mut y) = (1.0, 0.0); for _ in 0..r.abs() as i32 { let t = x * p - y * q; y = x * q + y * p; x = t } if r < 0.0 { let d = x * x + y * y; (x / d, -y / d) } else { (x, y) } }
                else { let (m, t) = (p.hypot(q), q.atan2(p)); let l = m.ln(); let (e, an) = ((r * l - s * t).exp(), s * l + r * t); (e * an.cos(), e * an.sin()) }
            }
            _ => return None,
        };
        return Some(Ok(V::new(K::Complex(x, y))));
    }
    let (x, y) = (a.as_big()?, b.as_big()?);
    let shcount = || -> Option<usize> { y.to_usize().filter(|n| *n < 100_000_000) };
    Some(Ok(V::big(match op {
        0 => x + y, 1 => x - y, 2 => x * y,
        4 => { if y.is_zero() { return zdiv("division by zero") } let r = div_f(&x, &y); if r.is_infinite() { return Some(err(OVERFLOW, "integer division result too large for a float".into())) } return Some(Ok(V::f(r))) }
        5 => { if y.is_zero() { return zdiv("division by zero") } x.mod_floor(&y) }
        12 => { if y.is_zero() { return zdiv("division by zero") } x.div_floor(&y) }
        6 => { if y.is_negative() { return Some(Ok(V::f(x.to_f64()?.powf(y.to_f64()?)))) } match y.to_u32() { Some(e) if x.bits().saturating_mul(e as u64) < 400_000_000 => Pow::pow(x, e), _ => return Some(err(OVERFLOW, "exponent too large".into())) } }
        7 | 8 => { if y.is_negative() { return Some(err(VALUEERR, "negative shift count".into())) } match shcount() { Some(n) => if op == 7 { x << n } else { x >> n }, None if op == 8 => return Some(Ok(V::int32(if x.is_negative() { -1 } else { 0 }))), None => return Some(err(OVERFLOW, "too many digits in integer".into())) } }
        9 => x | y, 10 => x ^ y, 11 => x & y,
        _ => return None,
    })))
}
pub fn fmod(x: f64, y: f64) -> f64 { let m = x % y; if m != 0.0 { if (m < 0.0) != (y < 0.0) { m + y } else { m } } else { 0.0f64.copysign(y) } }
/// 0 neg, 1 pos, 2 invert, 3 not
pub fn unary(op: u32, a: V) -> R {
    if op == 3 { return Ok(V::b(!truth(a)?)) }
    if let Some(r) = dunder(a, ["__neg__", "__pos__", "__invert__"][op as usize], &[]) { return r }
    let u = a.un();
    if u.is_f() && op < 2 { return Ok(if op == 0 { V::f(-u.fl()) } else { u }) }
    if let Some(i) = u.as_i64() { if i != i64::MIN { return Ok(V::int(match op { 0 => -i, 1 => i, _ => !i })) } }
    if let Some(b) = u.as_big() { return Ok(V::big(match op { 0 => -b, 1 => b, _ => -b - 1 })) }
    if let Some(K::Complex(x, y)) = u.k() { if op < 2 { return Ok(if op == 0 { V::new(K::Complex(-*x, -*y)) } else { u }) } }
    err(TYPEERR, format!("bad operand type for unary {}: '{}'", ["-", "+", "~"][op as usize], tname(a)))
}

// ---------------------------------------------------------------- containers

pub fn len(v: V) -> R<usize> {
    if let Some(r) = dunder(v, "__len__", &[]) { let r = r?; return match r.as_i64() { Some(n) if n >= 0 => Ok(n as usize), Some(_) => err(VALUEERR, "__len__() should return >= 0".into()), None => err(TYPEERR, format!("'{}' object cannot be interpreted as an integer", tname(r))) } }
    match v.un().k() {
        Some(K::Str(s)) => Ok(s.n as usize), Some(K::Bytes(b, _)) => Ok(b.len()), Some(K::List(l)) => Ok(l.len()), Some(K::Tuple(l)) => Ok(l.len()),
        Some(K::Dict(d, _)) | Some(K::Set(d, _)) => Ok(d.len), Some(K::View(d, _)) => Ok(d.as_dict().unwrap().len),
        Some(K::Range(a, b, s)) => Ok(range_len(*a, *b, *s)),
        _ => err(TYPEERR, format!("object of type '{}' has no len()", tname(v))),
    }
}
pub fn range_len(a: i64, b: i64, s: i64) -> usize { if s > 0 { if b > a { ((b - a - 1) / s + 1) as usize } else { 0 } } else if a > b { ((a - b - 1) / -s + 1) as usize } else { 0 } }
pub fn slice_ix(sl: V, n: usize) -> R<(i64, i64, i64)> {
    let (a, b, c) = match sl.k() { Some(K::Slice(a, b, c)) => (*a, *b, *c), _ => unreachable!() };
    let n = n as i64;
    let ix = |v: V| -> R<Option<i64>> { if v == NONE { return Ok(None) } if v.as_i64().is_none() { if let Some(b) = v.as_big() { return Ok(Some(if b.sign() == num_bigint::Sign::Minus { i64::MIN } else { i64::MAX })) } if user_dunder(v, "__index__").is_none() { return err(TYPEERR, "slice indices must be integers or have an __index__ method".into()) } } index(v).map(Some) };
    let st = ix(c)?.unwrap_or(1);
    if st == 0 { return err(VALUEERR, "slice step cannot be zero".into()) }
    let cl = |v: Option<i64>, d: i64| match v { None => d, Some(x) => { let x = if x < 0 { x.saturating_add(n) } else { x }; if st > 0 { x.clamp(0, n) } else { x.clamp(-1, n - 1) } } };
    Ok(if st > 0 { (cl(ix(a)?, 0), cl(ix(b)?, n), st) } else { (cl(ix(a)?, n - 1), cl(ix(b)?, -1), st) })
}
pub fn index(v: V) -> R<i64> {
    if v.is_i() { return Ok(v.i() as i64) }
    if let Some(r) = dunder(v, "__index__", &[]) { return index(r?) }
    match v.as_i64() { Some(i) => Ok(i), None => if v.as_big().is_some() { err(OVERFLOW, "Python int too large to convert to C ssize_t".into()) } else { err(TYPEERR, format!("'{}' object cannot be interpreted as an integer", tname(v))) } }
}
fn pick<T: Clone>(l: &[T], (a, b, s): (i64, i64, i64)) -> Vec<T> {
    if s == 1 { return if a < b { l[a as usize..b as usize].to_vec() } else { vec![] } }
    let n = range_len(a, b, s); (0..n).map(|i| l[(a + i as i64 * s) as usize].clone()).collect()
}
pub fn getitem(o: V, i: V) -> R {
    if let Some(r) = dunder(o, "__getitem__", &[i]) { return r }
    if let Some(ins) = o.as_inst() {
        if ins.payload.null() || is_sub(ins.cls, cls(BASEEXC)) { return err(TYPEERR, format!("'{}' object is not subscriptable", tname(o))) }
        if let K::Dict(d, _) = &ins.payload.obj().k { return match d.get(i)? { Some(v) => Ok(v), None => match dunder(o, "__missing__", &[i]) { Some(r) => r, None => key_err(i) } } }
        return getitem(ins.payload, i);
    }
    let sl = matches!(i.k(), Some(K::Slice(..)));
    let ix = |n: usize, what: &str| -> R<usize> {
        if !i.is_i() && !sl && i.as_i64().is_none() && user_dunder(i, "__index__").is_none() { return err(TYPEERR, if what == "string" { format!("string indices must be integers, not '{}'", tname(i)) } else { format!("{} indices must be integers or slices, not {}", match what { "index" | "bytearray" => "byte", "range object" => "range", w => w }, tname(i)) }) }
        let k = index(i)?; let k = if k < 0 { k + n as i64 } else { k };
        if k < 0 || k >= n as i64 { err(INDEXERR, format!("{} index out of range", what)) } else { Ok(k as usize) }
    };
    match o.k() {
        Some(K::List(l)) => if sl { Ok(V::list(pick(l, slice_ix(i, l.len())?))) } else { Ok(l[ix(l.len(), "list")?]) },
        Some(K::Tuple(l)) => if sl { Ok(V::tuple(pick(l, slice_ix(i, l.len())?))) } else { Ok(l[ix(l.len(), "tuple")?]) },
        Some(K::Dict(d, _)) => match hashed(d.get(i), i, "a dict key")? { Some(v) => Ok(v), None => key_err(i) },
        Some(K::Str(s)) => {
            if sl { let r = slice_ix(i, s.n as usize)?;
                if s.ascii { return Ok(V::string(String::from_utf8(pick(s.s.as_bytes(), r)).unwrap())) }
                let c: Vec<char> = s.s.chars().collect(); return Ok(V::string(pick(&c, r).into_iter().collect())) }
            let k = ix(s.n as usize, "string")?;
            if s.ascii { let b = s.s.as_bytes()[k] as char; Ok(intern(b.encode_utf8(&mut [0; 4]))) } else { let c = s.s.chars().nth(k).unwrap(); Ok(V::str(c.encode_utf8(&mut [0; 4]))) }
        }
        Some(K::Bytes(b, m)) => if sl { Ok(V::new(K::Bytes(pick(b, slice_ix(i, b.len())?), *m))) } else { Ok(V::int32(b[ix(b.len(), if *m { "bytearray" } else { "index" })?] as i32)) },
        Some(K::Range(a, b, s)) => { let (a, b, s) = (*a, *b, *s); let n = range_len(a, b, s); if sl { let (x, y, z) = slice_ix(i, n)?; Ok(V::new(K::Range(a + x * s, a + y * s, s * z))) } else { Ok(V::int(a + ix(n, "range object")? as i64 * s)) } }
        Some(K::Class(c)) => {
            if let Some(f) = lookups(o, "__class_getitem__") { return callv(bind(f, NULL, o)?, &[i]) }
            if c.builtin || c.d.gets("__type_params__").is_some() || c.d.gets("__parameters__").is_some() { return Ok(make_alias(o, i)) }
            err(TYPEERR, format!("type '{}' is not subscriptable", c.name.s()))
        }
        _ => err(TYPEERR, format!("'{}' object is not subscriptable", tname(o))),
    }
}
pub fn key_err<T>(k: V) -> R<T> { let e = make_exc(KEYERR, vec![k]); rt().exc = e; Err(Pending) }
/// Reword "unhashable type" the way CPython does for container keys.
pub fn hashed<T>(r: R<T>, k: V, what: &str) -> R<T> {
    if r.is_err() && exc_is(TYPEERR) { let m = to_str(rt().exc).unwrap_or_default(); if m.starts_with("unhashable type") { return err(TYPEERR, format!("cannot use '{}' as {} ({})", tname(k), what, m)) } }
    r
}
pub fn setitem(o: V, i: V, v: V) -> R<()> {
    if v.null() { return delitem(o, i) }
    if let Some(r) = dunder(o, "__setitem__", &[i, v]) { r?; return Ok(()) }
    match o.un().k() {
        Some(K::List(l)) => {
            if let Some(K::Slice(..)) = i.k() {
                let (a, b, s) = slice_ix(i, l.len())?;
                let new = to_vec(v)?;
                if s == 1 { l.splice(a as usize..b.max(a) as usize, new); }
                else { let n = range_len(a, b, s); if n != new.len() { return err(VALUEERR, format!("attempt to assign sequence of size {} to extended slice of size {}", new.len(), n)) } for (j, x) in new.into_iter().enumerate() { l[(a + j as i64 * s) as usize] = x } }
                return Ok(());
            }
            if i.as_i64().is_none() && user_dunder(i, "__index__").is_none() { return err(TYPEERR, format!("list indices must be integers or slices, not {}", tname(i))) }
            let k = index(i)?; let n = l.len() as i64; let k = if k < 0 { k + n } else { k };
            if k < 0 || k >= n { return err(INDEXERR, "list assignment index out of range".into()) }
            l[k as usize] = v; Ok(())
        }
        Some(K::Dict(d, false)) => hashed(d.set(i, v), i, "a dict key"),
        Some(K::Bytes(b, true)) if matches!(i.k(), Some(K::Slice(..))) => {
            let (x, y, s) = slice_ix(i, b.len())?; let new = match construct(BYTES, &[v], &Kw::NONE)?.k() { Some(K::Bytes(n, _)) => n.clone(), _ => vec![] };
            if s == 1 { b.splice(x as usize..y.max(x) as usize, new); return Ok(()) } let n = range_len(x, y, s);
            if n != new.len() { return err(VALUEERR, format!("attempt to assign bytes of size {} to extended slice of size {}", new.len(), n)) } for (j, c) in new.into_iter().enumerate() { b[(x + j as i64 * s) as usize] = c } Ok(())
        }
        Some(K::Bytes(b, true)) => { let k = index(i)?; let k = if k < 0 { k + b.len() as i64 } else { k }; let x = index(v)?; if k < 0 || k >= b.len() as i64 { return err(INDEXERR, "bytearray index out of range".into()) } if !(0..256).contains(&x) { return err(VALUEERR, "byte must be in range(0, 256)".into()) } b[k as usize] = x as u8; Ok(()) }
        _ => err(TYPEERR, format!("'{}' object does not support item assignment", tname(o))),
    }
}
pub fn delitem(o: V, i: V) -> R<()> {
    if let Some(r) = dunder(o, "__delitem__", &[i]) { r?; return Ok(()) }
    match o.un().k() {
        Some(K::Bytes(l, true)) => {
            if let Some(K::Slice(..)) = i.k() { let (a, b, s) = slice_ix(i, l.len())?; let mut ix: Vec<usize> = (0..range_len(a, b, s)).map(|j| (a + j as i64 * s) as usize).collect(); ix.sort(); for j in ix.into_iter().rev() { l.remove(j); } return Ok(()) }
            let k = index(i)?; let n = l.len() as i64; let k = if k < 0 { k + n } else { k };
            if k < 0 || k >= n { return err(INDEXERR, "bytearray index out of range".into()) } l.remove(k as usize); Ok(())
        }
        Some(K::List(l)) => {
            if let Some(K::Slice(..)) = i.k() {
                let (a, b, s) = slice_ix(i, l.len())?;
                let mut ix: Vec<usize> = (0..range_len(a, b, s)).map(|j| (a + j as i64 * s) as usize).collect(); ix.sort();
                for j in ix.into_iter().rev() { l.remove(j); }
                return Ok(());
            }
            let k = index(i)?; let n = l.len() as i64; let k = if k < 0 { k + n } else { k };
            if k < 0 || k >= n { return err(INDEXERR, "list assignment index out of range".into()) }
            l.remove(k as usize); Ok(())
        }
        Some(K::Dict(d, false)) => match d.del(i)? { Some(_) => Ok(()), None => key_err(i) },
        _ => err(TYPEERR, format!("'{}' object doesn't support item deletion", tname(o))),
    }
}

// ---------------------------------------------------------------- iteration

pub fn iter(v: V) -> R {
    if let Some(f) = user_dunder(v, "__iter__") {
        if f == NONE { return err(TYPEERR, format!("'{}' object is not iterable", tname(v))) }
        return dunder(v, "__iter__", &[]).unwrap();
    }
    if user_dunder(v, "__getitem__").is_some() && v.as_inst().map_or(false, |i| i.payload.null()) { return Ok(V::iter(It::Get(v, 0))) }
    let u = if is_sub(type_of(v), cls(BASEEXC)) { v } else { v.un() };
    Ok(match u.k() {
        Some(K::List(_)) | Some(K::Tuple(_)) | Some(K::Bytes(..)) => V::iter(It::Seq(u, 0)),
        Some(K::Str(_)) => V::iter(It::Str(u, 0)),
        Some(K::Dict(d, _)) | Some(K::Set(d, _)) => V::iter(It::Dict(u, 0, 0, d.len)),
        Some(K::View(d, w)) => V::iter(It::Dict(*d, 0, *w, d.as_dict().unwrap().len)),
        Some(K::Range(a, b, c)) => V::iter(It::Range(*a, *b, *c)),
        Some(K::Iter(_)) => u,
        Some(K::Gen(g)) if func(g.func).code.flags & 8 == 0 => u,
        _ => return err(TYPEERR, format!("'{}' object is not iterable", tname(v))),
    })
}
/// Advance an iterator. Ok(None) means exhausted.
pub fn next(it: V) -> R<Option<V>> {
    match it.k() {
        Some(K::Iter(i)) => match i {
            It::Range(a, b, s) => { if if *s > 0 { *a < *b } else { *a > *b } { let r = *a; *a += *s; Ok(Some(V::int(r))) } else { Ok(None) } }
            It::Seq(l, i) => { let r = match l.k() { Some(K::List(l)) => l.get(*i).copied(), Some(K::Tuple(l)) => l.get(*i).copied(), Some(K::Bytes(b, _)) => b.get(*i).map(|x| V::int32(*x as i32)), _ => None }; if r.is_some() { *i += 1 } else { *i = usize::MAX } Ok(r) }
            It::Str(s, i) => { match s.s()[*i..].chars().next() { Some(c) => { *i += c.len_utf8(); Ok(Some(intern(c.encode_utf8(&mut [0; 4])))) } None => Ok(None) } }
            It::Dict(d, i, w, n) => {
                let d = match d.k() { Some(K::Dict(d, _)) | Some(K::Set(d, _)) => d, _ => unreachable!() };
                if d.len != *n { return err(RUNTIMEERR, "dictionary changed size during iteration".into()) }
                while *i < d.e.len() { let e = d.e[*i]; *i += 1; if !e.k.null() { return Ok(Some(match *w { 0 => e.k, 1 => e.v, _ => V::tuple(vec![e.k, e.v]) })) } }
                Ok(None)
            }
            It::Rev(l, i) => { if *i < 0 { return Ok(None) } let k = V::int(*i as i64); *i -= 1; getitem(*l, k).map(Some) }
            It::RevDict(d, i, w) => { let d = d.as_dict().unwrap(); while *i >= 0 { let e = d.e.get(*i as usize).copied(); *i -= 1; if let Some(e) = e { if !e.k.null() { return Ok(Some(match *w { 0 => e.k, 1 => e.v, _ => V::tuple(vec![e.k, e.v]) })) } } } Ok(None) }
            It::Map(f, its) => { let mut a = vec![]; for x in its.clone() { match next(x)? { Some(v) => a.push(v), None => return Ok(None) } } callv(*f, &a).map(Some) }
            It::Filter(f, x) => { while let Some(v) = next(*x)? { if truth(if *f == NONE { v } else { callv(*f, &[v])? })? { return Ok(Some(v)) } } Ok(None) }
            It::Zip(its, strict) => {
                if its.is_empty() { return Ok(None) }
                let mut a = vec![];
                for (n, x) in its.clone().into_iter().enumerate() { match next(x)? { Some(v) => a.push(v), None => {
                    if *strict { if n > 0 { return err(VALUEERR, format!("zip() argument {} is shorter than argument{}", n + 1, if n > 1 { format!("s 1-{}", n) } else { " 1".into() })) }
                        for (m, y) in its.clone().into_iter().enumerate().skip(1) { if next(y)?.is_some() { return err(VALUEERR, format!("zip() argument {} is longer than argument{}", m + 1, if m > 1 { format!("s 1-{}", m) } else { " 1".into() })) } } }
                    return Ok(None) } } }
                Ok(Some(V::tuple(a)))
            }
            It::Enum(x, n) => match next(*x)? { Some(v) => { let r = V::tuple(vec![*n, v]); *n = binop(0, *n, V::int32(1))?; Ok(Some(r)) } None => Ok(None) },
            It::Call(f, s) => { if s.null() { return Ok(None) } let v = callv(*f, &[])?; if eqi(v, *s)? { *s = NULL; Ok(None) } else { Ok(Some(v)) } }
            It::Get(o, i) => { let k = V::int(*i); *i += 1; match getitem(*o, k) { Ok(v) => Ok(Some(v)), Err(p) => if exc_is(INDEXERR) || exc_is(STOPITER) { rt().exc = NULL; Ok(None) } else { Err(p) } } }
            It::Coro(g) => match gen_send(*g, NONE)? { GenOut::Yield(v) => Ok(Some(v)), GenOut::Return(v) => stop_with(v) },
            It::AStep(..) => match crate::call::astep(it, NONE)? { GenOut::Yield(v) => Ok(Some(v)), GenOut::Return(v) => stop_with(v) },
        },
        Some(K::Gen(_)) => match gen_send(it, NONE)? { GenOut::Yield(v) => Ok(Some(v)), GenOut::Return(v) => stop_with(v) },
        _ => match dunder(it, "__next__", &[]) {
            Some(Ok(v)) => Ok(Some(v)),
            Some(Err(p)) => if exc_is(STOPITER) { let e = rt().exc; rt().exc = NULL; rt().stopval = stop_value(e); Ok(None) } else { Err(p) },
            None => err(TYPEERR, format!("'{}' object is not an iterator", tname(it))),
        },
    }
}
fn stop_with(v: V) -> R<Option<V>> { rt().stopval = v; Ok(None) }
pub fn stop_value(e: V) -> V { e.as_inst().and_then(|i| i.d.gets("args")).and_then(|a| a.seq().and_then(|s| s.first().copied())).unwrap_or(NONE) }
pub fn to_vec(v: V) -> R<Vec<V>> {
    if v.as_inst().is_none() { match v.k() {
        Some(K::List(l)) => return Ok(l.clone()), Some(K::Tuple(l)) => return Ok(l.to_vec()), Some(K::Set(d, _)) | Some(K::Dict(d, _)) => return Ok(d.keys()),
        _ => {} } }
    let it = iter(v)?;
    rt().nogc += 1;
    let mut r = vec![];
    let e = loop { match next(it) { Ok(Some(x)) => r.push(x), Ok(None) => break Ok(r), Err(p) => break Err(p) } };
    rt().nogc -= 1;
    e
}

// ---------------------------------------------------------------- repr / str

pub fn frepr(f: f64) -> String {
    if f.is_nan() { return "nan".into() } if f.is_infinite() { return if f > 0.0 { "inf".into() } else { "-inf".into() } }
    if f == 0.0 { return if f.is_sign_negative() { "-0.0".into() } else { "0.0".into() } }
    let s = format!("{:e}", f.abs());
    let (m, e) = s.split_once('e').unwrap();
    let e: i32 = e.parse().unwrap();
    let dig: String = m.chars().filter(|c| *c != '.').collect();
    let sg = if f < 0.0 { "-" } else { "" };
    if e < -4 || e >= 16 { return format!("{}{}{}{}e{}{:02}", sg, &dig[..1], if dig.len() > 1 { "." } else { "" }, &dig[1..], if e < 0 { "-" } else { "+" }, e.abs()) }
    if e < 0 { return format!("{}0.{}{}", sg, "0".repeat((-e - 1) as usize), dig) }
    let p = e as usize + 1;
    if dig.len() <= p { format!("{}{}{}.0", sg, dig, "0".repeat(p - dig.len())) } else { format!("{}{}.{}", sg, &dig[..p], &dig[p..]) }
}
pub fn srepr(s: &str) -> String {
    let q = if s.contains('\'') && !s.contains('"') { '"' } else { '\'' };
    let mut r = String::with_capacity(s.len() + 2);
    r.push(q);
    for c in s.chars() { match c {
        '\\' => r.push_str("\\\\"), '\n' => r.push_str("\\n"), '\r' => r.push_str("\\r"), '\t' => r.push_str("\\t"),
        c if c == q => { r.push('\\'); r.push(c) }
        c if (c as u32) < 32 || (c as u32) >= 127 && (c as u32) < 161 || c as u32 == 173 => r.push_str(&format!("\\x{:02x}", c as u32)),
        c if matches!(c as u32, 0x2028 | 0x2029 | 0x200b..=0x200f | 0xfeff) => r.push_str(&format!("\\u{:04x}", c as u32)),
        c => r.push(c) } }
    r.push(q); r
}
fn crepr(a: f64, b: f64) -> String {
    let p = |f: f64| { let s = frepr(f); s.strip_suffix(".0").map(|x| x.to_string()).unwrap_or(s) };
    if a == 0.0 && !a.is_sign_negative() { format!("{}j", p(b)) } else { format!("({}{}{}j)", p(a), if b.is_sign_negative() { "" } else { "+" }, p(b)) }
}
pub fn repr(v: V) -> R<String> {
    if v.is_i() { return Ok(v.i().to_string()) }
    if v.is_f() { return Ok(frepr(v.fl())) }
    let k = match v.k() { None => return Ok(match v { NONE => "None", TRUE => "True", FALSE => "False", ELLIPSIS => "Ellipsis", NOTIMPL => "NotImplemented", _ => "<NULL>" }.into()), Some(k) => k };
    if let Some(r) = dunder(v, "__repr__", &[]) { let r = r?; return match r.un().as_str() { Some(s) => Ok(s.into()), None => err(TYPEERR, format!("__repr__ returned non-string (type {})", tname(r))) } }
    let joined = |l: &[V]| -> R<String> { let mut s = String::new(); for (i, x) in l.iter().enumerate() { if i > 0 { s.push_str(", ") } s.push_str(&repr(*x)?) } Ok(s) };
    let container = matches!(k, K::List(_) | K::Dict(..) | K::Tuple(_) | K::Set(..) | K::View(..));
    if container { if rt().reprs.contains(&v) { return Ok(match k { K::List(_) => "[...]", K::Dict(..) => "{...}", _ => "(...)" }.into()) } if rt().reprs.len() > 200 { return err(RECERR, "maximum recursion depth exceeded while getting the repr of an object".into()) } rt().reprs.push(v) }
    let r = (|| Ok(match k {
        K::Str(s) => srepr(&s.s), K::Big(b) => b.to_string(), K::Complex(a, b) => crepr(*a, *b),
        K::Bytes(b, m) => { let q = if b.contains(&b'\'') && !b.contains(&b'"') { '"' } else { '\'' }; let mut s = format!("b{}", q); for c in b.iter() { match c { b'\\' => s.push_str("\\\\"), b'\n' => s.push_str("\\n"), b'\r' => s.push_str("\\r"), b'\t' => s.push_str("\\t"), c if *c as char == q => { s.push('\\'); s.push(q) } 32..=126 => s.push(*c as char), c => s.push_str(&format!("\\x{:02x}", c)) } } s.push(q); if *m { format!("bytearray({})", s) } else { s } }
        K::List(l) => format!("[{}]", joined(&l.clone())?),
        K::Tuple(l) => if l.len() == 1 { format!("({},)", repr(l[0])?) } else { format!("({})", joined(l)?) },
        K::Dict(d, fz) => { let mut s = String::from("{"); for (i, (k, x)) in d.items().into_iter().enumerate() { if i > 0 { s.push_str(", ") } s.push_str(&repr(k)?); s.push_str(": "); s.push_str(&repr(x)?) } s.push('}'); if *fz { if d.len == 0 { "frozendict()".into() } else { format!("frozendict({})", s) } } else { s } }
        K::Set(d, fz) => if d.len == 0 { if *fz { "frozenset()".into() } else { "set()".into() } } else { let s = joined(&d.keys())?; if *fz { format!("frozenset({{{}}})", s) } else { format!("{{{}}}", s) } },
        K::View(_, w) => format!("{}([{}])", ["dict_keys", "dict_values", "dict_items"][*w as usize], joined(&to_vec(v)?)?),
        K::Range(a, b, c) => if *c == 1 { format!("range({}, {})", a, b) } else { format!("range({}, {}, {})", a, b, c) },
        K::Slice(a, b, c) => format!("slice({}, {}, {})", repr(*a)?, repr(*b)?, repr(*c)?),
        K::Class(c) => { let m = c.d.gets("__module__").map(|m| m.s()).unwrap_or("builtins"); if m == "builtins" { format!("<class '{}'>", c.qualname.s()) } else { format!("<class '{}.{}'>", m, c.qualname.s()) } }
        K::Func(f) => format!("<function {} at {:#x}>", f.qualname.s(), v.0),
        K::Native(n) => format!("<built-in function {}>", n.name),
        K::Bound(f, s) => if let Some(K::Native(n)) = f.k() { format!("<built-in method {} of {} object at {:#x}>", n.name, tname(*s), s.0) } else { format!("<bound method {} of {}>", getattrs(*f, "__qualname__").map(|q| q.s()).unwrap_or("?"), repr(*s)?) },
        K::Module(m) => format!("<module '{}' from '{}'>", m.name.s(), m.file.s()),
        K::Gen(g) => format!("<{} object {} at {:#x}>", tname(v), func(g.func).qualname.s(), v.0),
        K::Super(c, o, _) => format!("<super: {}, <{} object>>", repr(*c)?, tname(*o)),
        K::Inst(i) => {
            if is_sub(i.cls, cls(BASEEXC)) { let a = i.d.gets("args").unwrap_or(NONE); let l = a.seq().unwrap_or(&[]); return Ok(format!("{}({})", tname(v), joined(l)?)) }
            if i.cls == cls(ALIAS) { return alias_repr(v) }
            if i.cls == cls(UNION) { return alias_repr(v) }
            if !i.payload.null() { return repr(i.payload).map(|s| if matches!(i.payload.k(), Some(K::Set(..)) | Some(K::Dict(_, true)) ) { format!("{}({})", tname(v), s.trim_start_matches("frozenset(").trim_end_matches(')')) } else { s }) }
            let c = i.cls.as_class().unwrap(); let m = c.d.gets("__module__").map(|m| m.s()).unwrap_or("builtins");
            format!("<{}{}{} object at {:#x}>", if m == "builtins" { "" } else { m }, if m == "builtins" { "" } else { "." }, c.qualname.s(), v.0)
        }
        _ => format!("<{} object at {:#x}>", tname(v), v.0),
    }))();
    if container { rt().reprs.pop(); }
    r
}
pub fn to_str(v: V) -> R<String> {
    if let Some(s) = v.as_str() { return Ok(s.into()) }
    if let Some(r) = dunder(v, "__str__", &[]) { let r = r?; return match r.un().as_str() { Some(s) => Ok(s.into()), None => err(TYPEERR, format!("__str__ returned non-string (type {})", tname(r))) } }
    if let Some(i) = v.as_inst() {
        if is_sub(i.cls, cls(BASEEXC)) {
            if user_dunder(v, "__repr__").is_some() && false { return repr(v) }
            let a = i.d.gets("args").unwrap_or(NONE);
            if is_sub(i.cls, cls(BASEEXCGROUP)) { let n = i.d.gets("exceptions").and_then(|e| e.seq().map(|s| s.len())).unwrap_or(0); return Ok(format!("{} ({} sub-exception{})", i.d.gets("message").map_or("", |m| m.s()), n, if n == 1 { "" } else { "s" })) }
            if is_sub(i.cls, cls(OSERR)) { if let (Some(n), Some(m)) = (i.d.gets("errno").filter(|n| *n != NONE), i.d.gets("strerror")) { let mut s = format!("[Errno {}] {}", to_str(n)?, to_str(m)?); if let Some(f) = i.d.gets("filename").filter(|f| *f != NONE) { s += &format!(": {}", repr(f)?) } return Ok(s) } }
            return match a.seq().unwrap_or(&[]) { [] => Ok(String::new()), [x] => if is_sub(i.cls, cls(KEYERR)) { repr(*x) } else { to_str(*x) }, _ => repr(a) };
        }
        if user_dunder(v, "__repr__").is_none() { if let Some(s) = i.payload.as_str() { return Ok(s.into()) } }
    }
    repr(v)
}
pub fn vstr(v: V) -> R { if v.as_str().is_some() { return Ok(v) } Ok(V::string(to_str(v)?)) }
pub fn call_method(o: V, name: &str, args: &[V]) -> R { let f = getattrs(o, name)?; call(f, args, &Kw::NONE) }
