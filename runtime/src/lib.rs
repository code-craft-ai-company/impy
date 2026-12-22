//! Impy object runtime. Compiled scripts call the `rt_*` exports below.
#![allow(clippy::missing_safety_doc, clippy::not_unsafe_ptr_arg_deref)]
mod builtins; mod call; mod classes; mod dd; mod dict; mod host; mod more; mod ops; mod pool; mod strfmt; mod value;
use call::*; use classes::*; use dict::Dict; use ops::*; use value::*;
use std::{collections::HashMap, hash::{BuildHasherDefault, Hasher}};

#[global_allocator] static POOL: pool::Pool = pool::Pool;
pub struct Rt {
    pub ver: u32,
    pub heap: Vec<*mut Obj>, pub nalloc: usize, pub threshold: usize, pub nogc: u32, pub roots: Vec<V>,
    pub exc: V, pub handled: V, pub stopval: V, pub sent: V, pub ystate: i32, pub yfdone: i32,
    pub stack: Vec<V>, pub sp: usize, pub depth: usize, pub reclimit: usize, pub budget: i64,
    pub classes: Vec<V>, pub codes: Vec<&'static Code>, pub modules: Dict, pub builtins: Dict, pub argv: V,
    pub sbase: u32, pub slen: u32, pub mcache: Vec<(V, V, V)>, pub reprs: Vec<V>, interned: HashMap<Box<str>, V, BuildHasherDefault<Fnv>>, names: Vec<(usize, usize, V)>,
}
static mut RT: Option<Rt> = None;
#[inline(always)] #[allow(static_mut_refs)] pub fn rt() -> &'static mut Rt { unsafe { RT.as_mut().unwrap_unchecked() } }
pub struct Fnv(u64);
impl Default for Fnv { fn default() -> Fnv { Fnv(0xcbf2_9ce4_8422_2325) } }
impl Hasher for Fnv {
    fn write(&mut self, b: &[u8]) { for x in b { self.0 = (self.0 ^ *x as u64).wrapping_mul(0x100_0000_01b3) } }
    fn finish(&self) -> u64 { self.0 ^ self.0 >> 32 }
}
extern "C" { static __global_base: u8; static __data_end: u8; }
/// The one object for this name. Literals never move, so those are found by address.
pub fn intern(s: &str) -> V {
    let p = s.as_ptr() as usize;
    if p < unsafe { &raw const __global_base } as usize || p >= unsafe { &raw const __data_end } as usize { return intern_slow(s) }
    let ix = (p ^ p >> 9 ^ s.len() << 4) & 511;
    let e = rt().names[ix]; if e.0 == p && e.1 == s.len() { return e.2 }
    let v = intern_slow(s); rt().names[ix] = (p, s.len(), v); v
}
fn intern_slow(s: &str) -> V { if let Some(v) = rt().interned.get(s) { return *v } let v = V::str(s); rt().interned.insert(s.into(), v); v }
pub fn err<T>(id: u32, m: String) -> R<T> {
    let e = make_exc(id, if m.is_empty() { vec![] } else { vec![V::string(m)] });
    if id == STOPITER { e.as_inst().unwrap().d.sets("value", NONE) }
    rt().exc = e; Err(Pending)
}
fn collect() {
    let r = rt();
    let mut w: Vec<V> = r.stack[..r.sp].to_vec();
    w.extend_from_slice(&r.roots); w.extend_from_slice(&r.classes); w.extend_from_slice(&r.reprs);
    w.extend([r.exc, r.handled, r.stopval, r.sent, r.argv]);
    for i in 0..r.slen { w.push(unsafe { *((r.sbase + i * 8) as *const V) }) }
    for (_, v) in r.interned.iter() { w.push(*v) }
    for d in [&r.modules, &r.builtins] { w.extend(d.keys()); w.extend(d.vals()) }
    for c in &r.codes { w.extend([c.name, c.qualname, c.file, c.doc]); w.extend_from_slice(&c.params) }
    for e in r.mcache.iter_mut() { *e = (NULL, NULL, NULL) }
    mark_all(w); sweep(&mut r.heap);
    r.nalloc = 0; r.threshold = r.heap.len().max(100_000);
}

#[inline(always)] fn o(r: R) -> u64 { match r { Ok(v) => v.0, Err(_) => 0 } }
#[inline(always)] fn u(r: R<()>) -> u64 { match r { Ok(()) => NONE.0, Err(_) => 0 } }
#[inline(always)] fn t(r: R<bool>) -> i32 { match r { Ok(b) => b as i32, Err(_) => -1 } }
#[inline(always)] fn sl(p: *const V, n: u32) -> &'static [V] { unsafe { core::slice::from_raw_parts(p, n as usize) } }
fn text(p: *const u8, n: u32) -> &'static str { unsafe { core::str::from_utf8_unchecked(core::slice::from_raw_parts(p, n as usize)) } }

#[no_mangle] pub extern "C" fn rt_init(sbase: u32, slen: u32) {
    unsafe { RT = Some(Rt { ver: 1, heap: vec![], nalloc: 0, threshold: 100_000, nogc: 0, roots: vec![], exc: NULL, handled: NULL, stopval: NONE, sent: NULL, ystate: -1, yfdone: 0,
        stack: vec![NULL; 1 << 19], sp: 0, depth: 0, reclimit: 1000, budget: i64::MAX, classes: vec![], codes: vec![], modules: Dict::new(), builtins: Dict::new(), argv: NONE, sbase, slen, mcache: vec![(NULL, NULL, NULL); 2048], reprs: vec![], interned: HashMap::default(), names: vec![(0, 0, NULL); 512] }) }
    init_types();
    let r = rt();
    for (i, (n, _)) in TYPES.iter().enumerate() { if !matches!(i as u32, FUNCTION..=ELLIPSIST | NOTIMPLT | CELL | ITERATOR | DKEYS..=CODET) { r.builtins.sets(n, r.classes[i]) } }
    for (n, f) in builtins::BUILTINS { r.builtins.sets(n, V::new(K::Native(Native::new(n, *f, false, false)))) }
    for (n, v) in [("NotImplemented", NOTIMPL), ("Ellipsis", ELLIPSIS), ("__debug__", TRUE), ("quit", r.builtins.gets("exit").unwrap()), ("EnvironmentError", cls(OSERR)), ("IOError", cls(OSERR))] { r.builtins.sets(n, v) }
    let mut d = Dict::new();
    for (n, f) in builtins::RT { d.sets(n, V::new(K::Native(Native::new(n, *f, false, false)))) }
    for (n, id) in [("function", FUNCTION), ("method", METHOD), ("builtin", BUILTINFN), ("module", MODULE), ("generator", GENERATOR), ("coroutine", COROUTINE), ("async_generator", ASYNCGEN), ("NoneType", NONETYPE), ("ellipsis", ELLIPSIST), ("notimpl", NOTIMPLT), ("cell", CELL), ("GenericAlias", ALIAS), ("Union", UNION), ("dict_keys", DKEYS), ("dict_values", DVALUES), ("dict_items", DITEMS), ("iterator", ITERATOR)] { d.sets(n, cls(id)) }
    let m = |n: &str, d: Dict| V::new(K::Module(Box::new(Module { name: intern(n), file: NONE, slots: Dict::new(), base: 0, d, state: 2, code: 0 })));
    r.modules.sets("_rt", m("_rt", d)); let b = r.builtins.clone(); r.modules.sets("builtins", m("builtins", b));
}
#[no_mangle] pub extern "C" fn rt_str(p: *const u8, n: u32, intr: u32) -> u64 { let s = text(p, n); if intr != 0 { intern(s) } else { V::str(s) }.0 }
#[no_mangle] pub extern "C" fn rt_bytes(p: *const u8, n: u32) -> u64 { V::new(K::Bytes(text(p, n).as_bytes().to_vec(), false)).0 }
#[no_mangle] pub extern "C" fn rt_bigint(p: *const u8, n: u32) -> u64 { V::big(text(p, n).parse().unwrap()).0 }
#[no_mangle] pub extern "C" fn rt_complex(a: f64, b: f64) -> u64 { V::new(K::Complex(a, b)).0 }
/// Code descriptor: 9 u32s (fn, nslots, npos, nposonly, nkw, flags, line, nparams, 0) then V slots name, qualname, file, doc, params.
#[no_mangle] pub extern "C" fn rt_code(p: *const u32, v: *const V) {
    let w = unsafe { core::slice::from_raw_parts(p, 9) }; let v = sl(v, 4 + w[7]);
    let c = Code { fnidx: w[0], nslots: w[1], npos: w[2], nposonly: w[3], nkw: w[4], flags: w[5], line: w[6], name: v[0], qualname: v[1], file: v[2], doc: v[3], params: v[4..].to_vec() };
    rt().codes.push(Box::leak(Box::new(c)));
}
#[no_mangle] pub extern "C" fn rt_module(name: u64, file: u64, code: u32, base: u32, names: u64) -> u64 {
    let mut s = Dict::new(); for (i, n) in V(names).seq().unwrap().iter().enumerate() { let _ = s.set(*n, V::int32(i as i32)); }
    let m = V::new(K::Module(Box::new(Module { name: V(name), file: V(file), slots: s, base, d: Dict::new(), state: 0, code }))); let _ = rt().modules.set(V(name), m); m.0
}
#[no_mangle] pub extern "C" fn rt_main(argv: u64, name: u64) {
    rt().argv = V(argv);
    let code = match import(V(name)) { Ok(_) => 0, Err(_) => {
        let e = rt().exc; rt().exc = NULL;
        if is_sub(type_of(e), cls(SYSEXIT)) { match e.as_inst().unwrap().d.gets("code").unwrap_or(NONE) { NONE => 0, c => match c.as_i64() { Some(i) => i, None => { host::eprint(&(to_str(c).unwrap_or_default() + "\n")); 1 } } } }
        else { host::eprint(&format_exc(e, true)); 1 }
    } };
    host::exit(code)
}
pub fn format_exc(e: V, src: bool) -> String {
    let mut s = String::new(); let i = match e.as_inst() { Some(i) => i, None => return s };
    let cause = i.d.gets("__cause__").filter(|c| *c != NONE); let ctx = i.d.gets("__context__").filter(|c| *c != NONE && i.d.gets("__suppress_context__") != Some(TRUE));
    if rt().reprs.len() < 20 { rt().reprs.push(NONE); if let Some(c) = cause { s = format_exc(c, src) + "\nThe above exception was the direct cause of the following exception:\n\n" } else if let Some(c) = ctx { s = format_exc(c, src) + "\nDuring handling of the above exception, another exception occurred:\n\n" } rt().reprs.pop(); }
    if let Some(tb) = i.d.gets("\0tb") {
        s.push_str("Traceback (most recent call last):\n"); let l = tb.as_list().unwrap(); let mut last = String::new(); let mut n = 0;
        for t in l.chunks(2).rev() {
            let c = rt().codes[t[0].i() as usize]; let mut x = format!("  File \"{}\", line {}, in {}\n", c.file.s(), t[1].i(), c.qualname.s());
            if src { if let Some(b) = source(c.file.s()) { if let Some(q) = b.lines().nth(t[1].i() as usize - 1) { x.push_str("    "); x.push_str(q.trim()); x.push('\n') } } }
            if x == last { n += 1; if n >= 3 { continue } } else { if n >= 3 { s.push_str(&format!("  [Previous line repeated {} more times]\n", n - 2)) } n = 0; last = x.clone() }
            s.push_str(&x);
        }
        if n >= 3 { s.push_str(&format!("  [Previous line repeated {} more times]\n", n - 2)) }
    }
    let c = type_of(e).as_class().unwrap(); let m = c.d.gets("__module__").map(|m| m.s()).unwrap_or("builtins");
    let t = match to_str(e) { Ok(t) => t, Err(_) => { rt().exc = NULL; "<exception str() failed>".into() } };
    if m != "builtins" && m != "__main__" { s.push_str(m); s.push('.') } s.push_str(c.qualname.s()); if !t.is_empty() { s.push_str(": "); s.push_str(&t) } s.push('\n');
    if let Some(l) = i.d.gets("__notes__").and_then(|l| l.as_list()) { for x in l.clone() { s.push_str(&to_str(x).unwrap_or_default()); s.push('\n') } }
    if let Some(l) = i.d.gets("exceptions").and_then(|l| l.seq()) { for (n, x) in l.iter().enumerate() { s.push_str(&format!("  +---------------- {} ----------------\n", n + 1)); for q in format_exc(*x, src).lines() { s.push_str("  | "); s.push_str(q); s.push('\n') } } }
    s
}
static mut SRC: Option<HashMap<String, Option<String>>> = None;
#[allow(static_mut_refs)] fn source(f: &str) -> Option<&'static String> { unsafe { SRC.get_or_insert_with(HashMap::new).entry(f.into()).or_insert_with(|| if f.starts_with('<') { None } else { host::read(f).ok().and_then(|b| String::from_utf8(b).ok()) }).as_ref() } }

#[no_mangle] pub extern "C" fn rt_poll() -> i32 {
    let r = rt();
    if r.nalloc >= r.threshold && r.nogc == 0 { collect() }
    r.budget -= 1;
    if r.budget < 0 { r.budget = 100_000; let _ = err::<V>(KBINT, "runaway script: too many steps in one tic".into()); return 1 }
    0
}
#[no_mangle] pub extern "C" fn rt_binop(op: u32, a: u64, b: u64) -> u64 { o(binop(op, V(a), V(b))) }
#[no_mangle] pub extern "C" fn rt_cmp(op: u32, a: u64, b: u64) -> u64 { o(cmp(op, V(a), V(b))) }
#[no_mangle] pub extern "C" fn rt_cmpb(op: u32, a: u64, b: u64) -> i32 { match cmp(op, V(a), V(b)) { Ok(TRUE) => 1, Ok(FALSE) => 0, Ok(v) => t(truth(v)), Err(_) => -1 } }
/// Build constants, code objects and modules from the compiler's packed table.
#[no_mangle] pub extern "C" fn rt_load(p: *const u8) {
    let base = rt().sbase; let mut p = p;
    let mut w = || unsafe { let v = core::ptr::read_unaligned(p as *const u32); p = p.add(4); v };
    let slot = |i: u32| unsafe { &mut *((base + i * 8) as *mut V) };
    let nc = w();
    for _ in 0..nc {
        let (ix, tag, n) = (w(), w(), w());
        if tag == 5 || tag == 6 { let l: Vec<V> = (0..n).map(|_| { let (a, b) = (w(), w()); if b == u32::MAX { *slot(a) } else { V(a as u64 | (b as u64) << 32) } }).collect(); *slot(ix) = if tag == 5 { V::tuple(l) } else { V(rt_set(l.as_ptr(), l.len() as u32)) }; continue }
        if tag == 7 { let (nm, file, code, gbase, names) = (w(), w(), w(), w(), w()); *slot(ix) = V(rt_module(slot(nm).0, slot(file).0, code, base + gbase * 8, slot(names).0)); continue }
        let q = w() as *const u8;
        *slot(ix) = V(match tag { 0 => rt_str(q, n, 1), 1 => rt_str(q, n, 0), 2 => rt_bytes(q, n), 3 => rt_bigint(q, n), 4 => unsafe { rt_complex(core::ptr::read_unaligned(q as *const f64), core::ptr::read_unaligned(q.add(8) as *const f64)) }, _ => rt_builtin(rt_str(q, n, 1)) });
    }
    let nk = w();
    for _ in 0..nk {
        let mut d = [0u32; 9]; for x in d[..8].iter_mut() { *x = w() }
        let v: Vec<V> = (0..4 + d[7]).map(|_| { let i = w(); if i == u32::MAX { NULL } else { *slot(i) } }).collect();
        rt_code(d.as_ptr(), v.as_ptr());
    }
}
/// Annotation format of a running `__annotate__`: 1 VALUE, 3 FORWARDREF, 4 STRING.
#[no_mangle] pub extern "C" fn rt_ann_format(f: u64) -> i32 { V(f).as_i64().unwrap_or(1) as i32 }
/// An annotation raised: under FORWARDREF a NameError becomes a ForwardRef, anything else propagates.
#[no_mangle] pub extern "C" fn rt_ann_fwd(f: u64, s: u64) -> u64 {
    if V(f).as_i64() != Some(3) || !exc_is(NAMEERR) { return 0 } let e = rt().exc; rt().exc = NULL;
    match import(intern("annotationlib")).and_then(|m| getattrs(m, "ForwardRef")).and_then(|c| callv(c, &[V(s)])) { Ok(v) => v.0, Err(_) => { rt().exc = e; 0 } }
}
#[no_mangle] pub extern "C" fn rt_unary(op: u32, a: u64) -> u64 { o(unary(op, V(a))) }
#[no_mangle] pub extern "C" fn rt_truth(a: u64) -> i32 { t(truth(V(a))) }
#[no_mangle] pub extern "C" fn rt_getattr(a: u64, n: u64) -> u64 {
    let (v, n) = (V(a), V(n));
    if let Some(K::Inst(i)) = v.k() { if !info(i.cls).getattr && lookup(i.cls, n).is_none() { if let Some(r) = i.d.quick(n) { return r.0 } } }
    o(getattr(v, n))
}
#[no_mangle] pub extern "C" fn rt_setattr(a: u64, n: u64, v: u64) -> u64 {
    let (a, n, v) = (V(a), V(n), V(v));
    if let Some(K::Inst(i)) = a.k() { let f = info(i.cls); if !f.setattr && !v.null() && lookup(i.cls, n).is_none() {
        if let Some(s) = i.d.quick_mut(n) { *s = v; return NONE.0 }
        if !n.s().starts_with("__") && (f.slots.null() || f.slots.seq().unwrap().contains(&n)) { return u(i.d.set(n, v)) }
    } }
    u(setattr(a, n, v))
}
#[no_mangle] pub extern "C" fn rt_getitem(a: u64, i: u64) -> u64 {
    let (a, i) = (V(a), V(i));
    if i.is_i() { if let Some(K::List(l)) = a.k() { let k = i.i(); let k = if k < 0 { k + l.len() as i32 } else { k }; if let Some(v) = l.get(k as usize) { return v.0 } } }
    o(getitem(a, i))
}
#[no_mangle] pub extern "C" fn rt_setitem(a: u64, i: u64, v: u64) -> u64 { u(setitem(V(a), V(i), V(v))) }
#[no_mangle] pub extern "C" fn rt_iter(a: u64) -> u64 { o(iter(V(a))) }
#[no_mangle] pub extern "C" fn rt_next(a: u64) -> u64 { match next(V(a)) { Ok(Some(v)) => v.0, _ => 0 } }
#[no_mangle] pub extern "C" fn rt_pending() -> i32 { !rt().exc.null() as i32 }
#[no_mangle] pub extern "C" fn rt_call(f: u64, a: *const V, n: u32, kw: u64) -> u64 {
    if kw == 0 { return o(call(V(f), sl(a, n), &Kw::NONE)) }
    let names = V(kw).seq().unwrap(); let np = n - names.len() as u32;
    o(call(V(f), sl(a, np), &Kw { names, vals: sl(unsafe { a.add(np as usize) }, names.len() as u32) }))
}
/// Method call without materialising the bound method; args[0] is self.
#[no_mangle] pub extern "C" fn rt_callm(name: u64, a: *mut V, n: u32, kw: u64) -> u64 {
    let s = unsafe { *a }; let name = V(name);
    if let Some(K::Inst(i)) = s.k() { if kw == 0 && !info(i.cls).getattr { if let Some(f) = lookup(i.cls, name) { if let Some(K::Func(fu)) = f.k() { if i.d.len == 0 || matches!(i.d.get(name), Ok(None)) { return o(call_func(f, fu, sl(a, n), &Kw::NONE)) } } } } }
    let c = match s.k() { Some(K::Inst(i)) => if lookups(i.cls, "__getattribute__").is_some_and(|f| !matches!(f.k(), Some(K::Native(_)))) || matches!(i.d.get(name), Ok(Some(_))) { NULL } else { i.cls }, Some(K::Class(_) | K::Module(_) | K::Super(..) | K::Func(_) | K::Bound(..)) => NULL, _ => type_of(s) };
    if !c.null() { if let Some(f) = lookup(c, name) { if let Some(K::Func(_) | K::Native(_)) = f.k() { return rt_call(f.0, a, n, kw) } } }
    match getattr(s, name) { Ok(f) => { unsafe { *a = f } rt_call(f.0, unsafe { a.add(1) }, n - 1, kw) } Err(_) => 0 }
}
#[no_mangle] pub extern "C" fn rt_call_ex(f: u64, a: u64, k: u64) -> u64 {
    let a = V(a).as_list().unwrap().clone();
    let it = if k == 0 { vec![] } else { V(k).as_dict().unwrap().items() };
    let (names, vals): (Vec<V>, Vec<V>) = it.into_iter().unzip();
    for n in &names { if n.as_str().is_none() { let _ = err::<V>(TYPEERR, "keywords must be strings".into()); return 0 } }
    o(call(V(f), &a, &Kw { names: &names, vals: &vals }))
}
#[no_mangle] pub extern "C" fn rt_list(a: *const V, n: u32) -> u64 { V::list(sl(a, n).to_vec()).0 }
#[no_mangle] pub extern "C" fn rt_tuple(a: *const V, n: u32) -> u64 { V::tuple(sl(a, n).to_vec()).0 }
#[no_mangle] pub extern "C" fn rt_set(a: *const V, n: u32) -> u64 { let mut d = Dict::new(); for k in sl(a, n) { if hashed(d.set(*k, NONE), *k, "a set element").is_err() { return 0 } } V::new(K::Set(d, false)).0 }
#[no_mangle] pub extern "C" fn rt_dict(a: *const V, n: u32) -> u64 { let mut d = Dict::new(); for p in sl(a, n * 2).chunks(2) { if hashed(d.set(p[0], p[1]), p[0], "a dict key").is_err() { return 0 } } V::dict(d).0 }
#[no_mangle] pub extern "C" fn rt_append(l: u64, v: u64) { V(l).as_list().unwrap().push(V(v)) }
#[no_mangle] pub extern "C" fn rt_set_add(l: u64, v: u64) -> u64 { u(hashed(V(l).as_set().unwrap().set(V(v), NONE), V(v), "a set element")) }
#[no_mangle] pub extern "C" fn rt_dict_set(d: u64, k: u64, v: u64) -> u64 { u(hashed(V(d).as_dict().unwrap().set(V(k), V(v)), V(k), "a dict key")) }
#[no_mangle] pub extern "C" fn rt_extend(l: u64, v: u64) -> u64 { match to_vec(V(v)) { Ok(x) => { V(l).as_list().unwrap().extend(x); NONE.0 } Err(_) => { if exc_is(TYPEERR) && iter(V(v)).is_err() { let _ = err::<V>(TYPEERR, format!("Value after * must be an iterable, not {}", tname(V(v)))); } 0 } } }
#[no_mangle] pub extern "C" fn rt_set_update(l: u64, v: u64) -> u64 { u((|| { for x in to_vec(V(v))? { V(l).as_set().unwrap().set(x, NONE)? } Ok(()) })()) }
/// mode 0: {**m}; mode 1: f(**m), duplicate keys raise
#[no_mangle] pub extern "C" fn rt_dict_update(d: u64, m: u64, mode: u32) -> u64 {
    u((|| { let m = V(m); if m.un().as_dict().is_none() && getattr_opt(m, intern("keys"))?.is_none() { return err(TYPEERR, format!("{} must be a mapping, not {}", if mode == 1 { "argument after **" } else { "value after **" }, tname(m))) }
        let mut n = Dict::new(); dict_update(&mut n, &[m], &Kw::NONE)?; let d = V(d).as_dict().unwrap();
        for (k, v) in n.items() { if mode == 1 && d.get(k)?.is_some() { return err(TYPEERR, format!("got multiple values for keyword argument '{}'", k.s())) } d.set(k, v)? } Ok(()) })())
}
#[no_mangle] pub extern "C" fn rt_to_tuple(l: u64) -> u64 { V::tuple(V(l).as_list().unwrap().clone()).0 }
#[no_mangle] pub extern "C" fn rt_slice(a: u64, b: u64, c: u64) -> u64 { V::new(K::Slice(V(a), V(b), V(c))).0 }
#[no_mangle] pub extern "C" fn rt_unpack(v: u64, n: u32, star: i32, dst: *mut V) -> u64 {
    let v = V(v); let n = n as usize;
    let l = if let (Some(s), true) = (v.seq(), v.as_inst().is_none()) { s.to_vec() } else {
        let it = match iter(v) { Ok(i) => i, Err(_) => { if exc_is(TYPEERR) { let _ = err::<V>(TYPEERR, format!("cannot unpack non-iterable {} object", tname(v))); } return 0 } };
        if star >= 0 { match to_vec(it) { Ok(l) => l, Err(_) => return 0 } } else { let mut l = vec![]; loop { match next(it) { Ok(Some(x)) => { l.push(x); if l.len() > n { break } } Ok(None) => break, Err(_) => return 0 } } l } };
    let d = |i: usize, x: V| unsafe { *dst.add(i) = x };
    if star < 0 {
        if l.len() != n { let _ = err::<V>(VALUEERR, if l.len() < n { format!("not enough values to unpack (expected {}, got {})", n, l.len()) } else { let got = if v.seq().is_some() || v.as_dict().is_some() { format!(", got {}", l.len()) } else { String::new() }; format!("too many values to unpack (expected {}{})", n, got) }); return 0 }
        for (i, x) in l.into_iter().enumerate() { d(i, x) }
    } else {
        let s = star as usize; let after = n - 1 - s;
        if l.len() < n - 1 { let _ = err::<V>(VALUEERR, format!("not enough values to unpack (expected at least {}, got {})", n - 1, l.len())); return 0 }
        for i in 0..s { d(i, l[i]) } d(s, V::list(l[s..l.len() - after].to_vec())); for i in 0..after { d(s + 1 + i, l[l.len() - after + i]) }
    }
    NONE.0
}
#[no_mangle] pub extern "C" fn rt_func(code: u32, def: u64, kwd: u64, clo: u64, module: u64, ann: u64) -> u64 { let c = rt().codes[code as usize]; V::new(K::Func(Box::new(Func { code: c, defaults: V(def), kwdefaults: V(kwd), closure: V(clo), module: V(module), d: Dict::new(), annotate: V(ann), name: c.name, qualname: c.qualname }))).0 }
/// Copy a function's closure cells into its frame.
#[no_mangle] pub extern "C" fn rt_closure(f: u64, dst: *mut V) { let c = func(V(f)).closure.seq().unwrap(); unsafe { core::ptr::copy_nonoverlapping(c.as_ptr(), dst, c.len()) } }
#[no_mangle] pub extern "C" fn rt_cell(v: u64) -> u64 { V::new(K::Cell(V(v))).0 }
#[no_mangle] pub extern "C" fn rt_cell_get(c: u64) -> u64 { match V(c).k() { Some(K::Cell(v)) => v.0, _ => 0 } }
#[no_mangle] pub extern "C" fn rt_cell_set(c: u64, v: u64) { if let Some(K::Cell(x)) = V(c).k() { *x = V(v) } }
#[no_mangle] pub extern "C" fn rt_build_class(name: u64, bases: u64, kw: u64, ns: u64) -> u64 { o(build_class(V(name), V(bases), V(kw), V(ns))) }
#[no_mangle] pub extern "C" fn rt_super(c: u64, s: u64) -> u64 { if s == 0 { let _ = err::<V>(RUNTIMEERR, "super(): no arguments".into()); return 0 } if c == 0 { let _ = err::<V>(RUNTIMEERR, "super(): empty __class__ cell".into()); return 0 } o(super_new(V(c), V(s))) }
#[no_mangle] pub extern "C" fn rt_raise(e: u64, cause: u64) {
    let mk = |v: V| -> R { if v.as_class().is_some() && is_sub(v, cls(BASEEXC)) { callv(v, &[]) } else if is_sub(type_of(v), cls(BASEEXC)) { Ok(v) } else { err(TYPEERR, "exceptions must derive from BaseException".into()) } };
    if let Ok(e) = mk(V(e)) {
        if cause != 0 { let c = if V(cause) == NONE { NONE } else { match mk(V(cause)) { Ok(c) => c, Err(_) => return } }; let d = &mut e.as_inst().unwrap().d; d.sets("__cause__", c); d.sets("__suppress_context__", TRUE) }
        rt().exc = e
    }
}
#[no_mangle] pub extern "C" fn rt_reraise(e: u64) { if e == 0 { let h = rt().handled; if h.null() { let _ = err::<V>(RUNTIMEERR, "No active exception to reraise".into()); } else { rt().exc = h } } else { rt().exc = V(e) } }
#[no_mangle] pub extern "C" fn rt_tb(line: u32, code: u32) {
    let e = rt().exc; let d = match e.as_inst() { Some(i) => &mut i.d, None => return };
    match d.gets("\0tb") { Some(l) => { let l = l.as_list().unwrap(); if l.len() < 4000 { l.extend([V::int32(code as i32), V::int32(line as i32)]) } } None => d.sets("\0tb", V::list(vec![V::int32(code as i32), V::int32(line as i32)])) }
}
fn context(e: V) { let h = rt().handled; if !h.null() && h != e { if let Some(i) = e.as_inst() { if i.d.gets("__context__").is_none() { let mut x = h; for _ in 0..50 { match x.as_inst().and_then(|i| i.d.gets("__context__")) { Some(c) if c == e => return, Some(c) if c != NONE => x = c, _ => break } } i.d.sets("__context__", h) } } } }
/// Begin handling: returns the exception; previous handled exception goes to *save.
#[no_mangle] pub extern "C" fn rt_catch(save: *mut V) -> u64 { let r = rt(); let e = r.exc; context(e); r.exc = NULL; unsafe { *save = r.handled } r.handled = e; e.0 }
#[no_mangle] pub extern "C" fn rt_uncatch(prev: u64) { let r = rt(); if !r.exc.null() { context(r.exc) } r.handled = V(prev) }
#[no_mangle] pub extern "C" fn rt_exc_match(e: u64, c: u64) -> i32 {
    let ok = |c: V| c.as_class().is_some() && is_sub(c, cls(BASEEXC)); let c = V(c);
    if !(ok(c) || matches!(c.k(), Some(K::Tuple(t)) if t.iter().all(|x| ok(*x)))) { let _ = err::<V>(TYPEERR, "catching classes that do not inherit from BaseException is not allowed".into()); return -1 }
    t(isinstance(V(e), c))
}
/// except*: dst[0] = matching group or None, dst[1] = the rest or None
#[no_mangle] pub extern "C" fn rt_eg_match(e: u64, c: u64, dst: *mut V) -> i32 {
    let e = V(e); if e == NONE { return 0 }
    match eg_split(e, V(c)) { Err(_) => -1, Ok((m, r)) => { if m == NONE { return 0 } let m = if is_sub(type_of(m), cls(BASEEXCGROUP)) { m } else { match callv(cls(EXCGROUP), &[intern(""), V::tuple(vec![m])]) { Ok(g) => g, Err(_) => return -1 } }; unsafe { *dst = m; *dst.add(1) = r } 1 } }
}
/// except* epilogue: combine exceptions raised by handlers with the unhandled rest.
#[no_mangle] pub extern "C" fn rt_eg_finish(rest: u64, raised: u64) -> i32 {
    let mut l = V(raised).as_list().unwrap().clone(); let rest = V(rest);
    if l.is_empty() { if rest == NONE { return 0 } rt().exc = rest; return 1 }
    if rest != NONE { l.push(rest) }
    if l.len() == 1 { rt().exc = l[0] } else if let Ok(g) = callv(cls(EXCGROUP), &[intern(""), V::list(l)]) { rt().exc = g } 1
}
#[no_mangle] pub extern "C" fn rt_format(v: u64, spec: u64, conv: u32) -> u64 {
    let v = V(v); if spec == 0 && conv == 0 && v.as_str().is_some() { return v.0 }
    o(strfmt::convert(v, conv).and_then(|v| if spec == 0 { if v.as_inst().is_some() { strfmt::format(v, intern("")) } else { vstr(v) } } else { strfmt::format(v, V(spec)) }))
}
#[no_mangle] pub extern "C" fn rt_concat(a: *const V, n: u32) -> u64 { let a = sl(a, n); let mut s = String::with_capacity(a.iter().map(|x| x.un().s().len()).sum()); for x in a { s.push_str(x.un().s()) } V::string(s).0 }
#[no_mangle] pub extern "C" fn rt_yield(n: i32) { rt().ystate = n }
#[no_mangle] pub extern "C" fn rt_sent() -> u64 { core::mem::replace(&mut rt().sent, NULL).0 }
#[no_mangle] pub extern "C" fn rt_send_none() { rt().sent = NONE }
#[no_mangle] pub extern "C" fn rt_yf_step(it: u64) -> u64 { o(yf_step(V(it))) }
#[no_mangle] pub extern "C" fn rt_yf_done() -> i32 { rt().yfdone }
#[no_mangle] pub extern "C" fn rt_await(v: u64) -> u64 { o(awaitable(V(v))) }
#[no_mangle] pub extern "C" fn rt_agval(v: u64) -> u64 { V::new(K::AgVal(V(v))).0 }
#[no_mangle] pub extern "C" fn rt_dunder(v: u64, n: u64) -> u64 { let v = V(v); let name = V(n); o((|| match lookup(type_of(v), name) { Some(f) => bind(f, v, type_of(v)), None => if name.s().ends_with("iter__") || name.s().ends_with("next__") { err(TYPEERR, format!("'async for' requires an object with {} method, got {}", name.s(), tname(v))) } else { err(TYPEERR, format!("'{}' object does not support the {}context manager protocol (missed {} method)", tname(v), if name.s().starts_with("__a") { "asynchronous " } else { "" }, name.s())) } })()) }
#[no_mangle] pub extern "C" fn rt_stop_async() -> i32 { if exc_is(STOPASYNC) { rt().exc = NULL; 1 } else { 0 } }
#[no_mangle] pub extern "C" fn rt_unbound(name: u64, kind: u32) { let n = V(name).s(); let _ = match kind { 0 => err::<V>(NAMEERR, format!("name '{}' is not defined", n)), 1 => err(UNBOUNDERR, format!("cannot access local variable '{}' where it is not associated with a value", n)), _ => err(NAMEERR, format!("cannot access free variable '{}' where it is not associated with a value in enclosing scope", n)) };  let _ = named(V(name)); }
#[no_mangle] pub extern "C" fn rt_builtin(name: u64) -> u64 { let n = V(name); match rt().builtins.get(n) { Ok(Some(v)) => v.0, _ => { rt_unbound(name, 0); 0 } } }
/// Resolve a possibly lazy or missing global.
#[no_mangle] pub extern "C" fn rt_global(slot: *mut V, module: u64, name: u64) -> u64 {
    let v = unsafe { *slot }; if let Some(K::Lazy(..)) = v.k() { return o(force_lazy(v).inspect(|r| unsafe { *slot = *r })) } if !v.null() { return v.0 }
    if let Some(K::Module(m)) = V(module).k() { if let Ok(Some(v)) = m.d.get(V(name)) { return v.0 } match V(name).s() { "__builtins__" => return rt_import(intern("builtins").0), "__name__" => return m.name.0, "__file__" => return m.file.0, "__doc__" | "__spec__" | "__package__" => return NONE.0, _ => {} } }
    rt_builtin(name)
}
#[no_mangle] pub extern "C" fn rt_import(n: u64) -> u64 { o(import(V(n))) }
#[no_mangle] pub extern "C" fn rt_import_from(m: u64, n: u64) -> u64 { o(import_from(V(m), V(n))) }
#[no_mangle] pub extern "C" fn rt_import_star(m: u64, into: u64) -> u64 { u((|| { let m = V(m); let all = getattr_opt(m, intern("__all__"))?; let d = getattrs(m, "__dict__")?; let ks = match all { Some(a) => to_vec(a)?, None => d.as_dict().unwrap().keys().into_iter().filter(|k| !k.s().starts_with('_')).collect() }; for k in ks { setattr(V(into), k, getattr(m, k)?)? } Ok(()) })()) }
#[no_mangle] pub extern "C" fn rt_lazy(m: u64, n: u64) -> u64 { V::new(K::Lazy(V(m), V(n))).0 }
#[no_mangle] pub extern "C" fn rt_ns_get(ns: u64, n: u64) -> u64 { V(ns).as_dict().unwrap().get(V(n)).ok().flatten().unwrap_or(NULL).0 }
#[no_mangle] pub extern "C" fn rt_ns_del(ns: u64, n: u64) -> u64 { match V(ns).as_dict().unwrap().del(V(n)) { Ok(Some(_)) => NONE.0, _ => { rt_unbound(n, 0); 0 } } }
#[no_mangle] pub extern "C" fn rt_locals(d: u64, name: u64, v: u64) { if v != 0 { let _ = V(d).as_dict().unwrap().set(V(name), V(v)); } }
#[no_mangle] pub extern "C" fn rt_globals(m: u64) -> u64 { match V(m).k() { Some(K::Module(m)) => mod_dict(m).0, _ => 0 } }
// match statement support
#[no_mangle] pub extern "C" fn rt_match_seq(v: u64) -> i32 { let v = V(v); match v.un().k() { Some(K::List(_) | K::Tuple(_) | K::Range(..)) => len(v).map_or(-1, |n| n as i32), _ => match v.as_inst() { Some(i) if lookups(i.cls, "\0sequence").is_some() => len(v).map_or(-1, |n| n as i32), _ => -1 } } }
#[no_mangle] pub extern "C" fn rt_match_map(v: u64) -> i32 { let v = V(v); (v.un().as_dict().is_some() || v.as_inst().map_or(false, |i| lookups(i.cls, "\0mapping").is_some())) as i32 }
#[no_mangle] pub extern "C" fn rt_match_key(v: u64, k: u64) -> u64 { let v = V(v); match v.un().as_dict() { Some(d) => d.get(V(k)).ok().flatten().unwrap_or(NULL).0, None => match getitem(v, V(k)) { Ok(x) => x.0, Err(_) => { if exc_is(KEYERR) { rt().exc = NULL } 0 } } } }
#[no_mangle] pub extern "C" fn rt_match_rest(v: u64, keys: *const V, n: u32) -> u64 { let mut d = Dict::new(); if dict_update(&mut d, &[V(v)], &Kw::NONE).is_err() { return 0 } for k in sl(keys, n) { let _ = d.del(*k); } V::dict(d).0 }
#[no_mangle] pub extern "C" fn rt_match_class(v: u64, c: u64, npos: u32, names: u64, dst: *mut V) -> i32 {
    t((|| { let (v, c) = (V(v), V(c)); if c.as_class().is_none() { return err(TYPEERR, "called match pattern must be a class".into()) } if !isinstance(v, c)? { return Ok(false) }
        let mut i = 0; let n = npos as usize;
        if n > 0 { let kind = c.as_class().unwrap().kind; if matches!(kind, INT | BOOL | FLOAT | STR | BYTES | BYTEARRAY | LIST | TUPLE | DICT | FROZENDICT | SET | FROZENSET) && lookups(c, "__match_args__").is_none() { if n > 1 { return err(TYPEERR, format!("{}() accepts 1 positional sub-pattern ({} given)", c.as_class().unwrap().name.s(), n)) } unsafe { *dst = v } i = 1 }
            else { let ma = lookups(c, "__match_args__").map_or(Ok(vec![]), to_vec)?; if ma.len() < n { return err(TYPEERR, format!("{}() accepts {} positional sub-patterns ({} given)", c.as_class().unwrap().name.s(), ma.len(), n)) } for a in &ma[..n] { match getattr_opt(v, *a)? { Some(x) => unsafe { *dst.add(i) = x }, None => return Ok(false) } i += 1 } } }
        for a in V(names).seq().unwrap() { match getattr_opt(v, *a)? { Some(x) => unsafe { *dst.add(i) = x }, None => return Ok(false) } i += 1 } Ok(true) })())
}
