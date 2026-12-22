//! Calls, argument binding, generators/coroutines and class construction.
use crate::classes::*;
use crate::dict::Dict;
use crate::ops::*;
use crate::value::*;
use crate::{err, intern, rt};

type Compiled = extern "C" fn(*mut V, u64, u32) -> u64;
#[inline(always)] fn compiled(ix: u32) -> Compiled { unsafe { core::mem::transmute::<usize, Compiled>(ix as usize) } }

pub fn run_code(code: &Code, frame: *mut V, f: V, state: u32) -> R {
    let r = V(compiled(code.fnidx)(frame, f.0, state));
    if r.null() { Err(Pending) } else { Ok(r) }
}
/// Reserve a zeroed frame on the shadow stack.
fn push_frame(n: usize) -> R<*mut V> {
    let r = rt();
    if r.depth >= r.reclimit || r.sp + n > r.stack.len() { return err(RECERR, "maximum recursion depth exceeded".into()) }
    r.depth += 1;
    let p = unsafe { r.stack.as_mut_ptr().add(r.sp) };
    // volatile, or LLVM makes it a memory.fill, which leaves compiled code and costs more than the call itself
    if n <= 32 { for i in 0..n { unsafe { p.add(i).write_volatile(NULL) } } } else { unsafe { core::ptr::write_bytes(p, 0, n) } }
    r.sp += n;
    Ok(p)
}
fn pop_frame(n: usize) { let r = rt(); r.sp -= n; r.depth -= 1 }

/// Call from native code: values held by native frames are invisible to the
/// collector, so collection is suspended for the duration.
pub fn callv(f: V, a: &[V]) -> R { callk(f, a, &Kw::NONE) }
pub fn callk(f: V, a: &[V], kw: &Kw) -> R { rt().nogc += 1; let r = call(f, a, kw); rt().nogc -= 1; r }

pub fn call(f: V, a: &[V], kw: &Kw) -> R {
    match f.k() {
        Some(K::Func(fu)) => call_func(f, fu, a, kw),
        Some(K::Native(n)) => {
            if a.len() < n.lo as usize || a.len() > n.hi as usize && n.hi != 255 { return crate::more::bad_arity(n, a) }
            if n.unwrap && !a.is_empty() { if let Some(i) = a[0].as_inst() { if !i.payload.null() { let mut b = a.to_vec(); b[0] = i.payload; return (n.f)(&b, kw) } } }
            (n.f)(a, kw)
        }
        Some(K::Bound(g, s)) => {
            let mut buf = [NULL; 8];
            if a.len() < 8 { buf[0] = *s; buf[1..=a.len()].copy_from_slice(a); call(*g, &buf[..=a.len()], kw) }
            else { let mut b = Vec::with_capacity(a.len() + 1); b.push(*s); b.extend_from_slice(a); call(*g, &b, kw) }
        }
        Some(K::Class(c)) => {
            let inf = info(f);
            if inf.simple && inf.init.null() && a.is_empty() && kw.names.is_empty() { return Ok(V::new(K::Inst(Inst { cls: f, d: Dict::new().into(), payload: NULL }))) }
            if inf.simple && !inf.init.null() {
                let ob = V::new(K::Inst(Inst { cls: f, d: Dict::with_room(c.room).into(), payload: NULL }));
                let r = rt(); r.roots.push(ob);
                let res = call_with_self(inf.init, ob, a, kw);
                rt().roots.pop();
                let v = res?;
                let n = ob.as_inst().unwrap().d.len as u32; if n > c.room && n <= 8 { c.room = n } // the next one gets its table at full size
                return if v == NONE { Ok(ob) } else { err(TYPEERR, format!("__init__() should return None, not '{}'", tname(v))) }
            }
            if c.meta != cls(TYPE) { if let Some(m) = lookups(c.meta, "__call__") { if !matches!(m.k(), Some(K::Native(_))) { let mut b = vec![f]; b.extend_from_slice(a); return call(m, &b, kw) } } }
            instantiate(f, a, kw)
        }
        Some(K::Inst(i)) => {
            if i.cls == cls(ALIAS) { return call(i.d.gets("__origin__").unwrap(), a, kw) }
            match lookups(i.cls, "__call__") {
                Some(m) => { let b = bind(m, f, i.cls)?; call(b, a, kw) }
                None => err(TYPEERR, format!("'{}' object is not callable", tname(f))),
            }
        }
        Some(K::StaticM(g)) => call(*g, a, kw),
        _ => err(TYPEERR, format!("'{}' object is not callable", tname(f))),
    }
}
/// Call a Python function with one more argument in front, straight into its frame where that is all it takes.
fn call_with_self(f: V, s: V, a: &[V], kw: &Kw) -> R {
    if let Some(K::Func(fu)) = f.k() {
        let c = fu.code;
        if c.flags & 15 == 0 && c.nkw == 0 && kw.names.is_empty() && a.len() + 1 == c.npos as usize {
            let n = c.nslots as usize; let p = push_frame(n)?;
            unsafe { *p = s; for (i, v) in a.iter().enumerate() { p.add(i + 1).write_volatile(*v) } }
            let r = run_code(c, p, f, 0);
            pop_frame(n);
            return r;
        }
    }
    let mut b = Vec::with_capacity(a.len() + 1); b.push(s); b.extend_from_slice(a); call(f, &b, kw)
}
pub fn call_func(f: V, fu: &Func, a: &[V], kw: &Kw) -> R {
    let c = fu.code;
    let n = c.nslots as usize;
    if c.flags & 12 != 0 {
        let mut fr = vec![NULL; n].into_boxed_slice();
        if c.flags & 3 == 0 && kw.names.is_empty() && a.len() == c.npos as usize && c.nkw == 0 { fr[..a.len()].copy_from_slice(a) } else { bind_args(fu, c, a, kw, fr.as_mut_ptr())? }
        return Ok(V::new(K::Gen(Gen { frame: fr, func: f, state: 0, running: false })));
    }
    let p = push_frame(n)?;
    let r = if c.flags & 3 == 0 && kw.names.is_empty() && a.len() == c.npos as usize && c.nkw == 0 {
        for (i, v) in a.iter().enumerate() { unsafe { p.add(i).write_volatile(*v) } }
        Ok(())
    } else { bind_args(fu, c, a, kw, p) };
    let r = match r { Ok(()) => run_code(c, p, f, 0), Err(e) => Err(e) };
    pop_frame(n);
    r
}
fn bind_args(fu: &Func, c: &Code, a: &[V], kw: &Kw, p: *mut V) -> R<()> {
    let slot = |i: usize| unsafe { &mut *p.add(i) };
    let np = c.npos as usize; let nk = c.nkw as usize;
    let nm = fu.qualname.s();
    let take = a.len().min(np);
    for i in 0..take { *slot(i) = a[i] }
    let star = np + nk;
    if c.flags & 1 != 0 { *slot(star) = V::tuple(a[take..].to_vec()) }
    let kwslot = star + (c.flags & 1) as usize;
    let mut extra = Dict::new();
    for (k, v) in kw.names.iter().zip(kw.vals) {
        match (c.nposonly as usize..star).find(|i| c.params[*i] == *k || c.params[*i].s() == k.s()) {
            Some(i) => { if !slot(i).null() { return err(TYPEERR, format!("{}() got multiple values for argument '{}'", nm, k.s())) } *slot(i) = *v }
            None => if c.flags & 2 != 0 { extra.set(*k, *v)? } else {
                if (0..c.nposonly as usize).any(|i| c.params[i].s() == k.s()) { return err(TYPEERR, format!("{}() got some positional-only arguments passed as keyword arguments: '{}'", nm, k.s())) }
                return err(TYPEERR, format!("{}() got an unexpected keyword argument '{}'", nm, k.s()))
            },
        }
    }
    if a.len() > np && c.flags & 1 == 0 {
        let nd = fu.defaults.seq().map_or(0, |d| d.len());
        let takes = if nd > 0 { format!("from {} to {}", np - nd, np) } else { np.to_string() };
        let ko = (np..star).filter(|i| !slot(*i).null()).count(); let s = |n: usize| if n == 1 { "" } else { "s" };
        let given = if ko > 0 { format!("{} positional argument{} (and {} keyword-only argument{}) were", a.len(), s(a.len()), ko, s(ko)) } else { format!("{} {}", a.len(), if a.len() == 1 { "was" } else { "were" }) };
        return err(TYPEERR, format!("{}() takes {} positional argument{} but {} given", nm, takes, if np == 1 && nd == 0 { "" } else { "s" }, given));
    }
    let def = fu.defaults.seq().unwrap_or(&[]);
    let mut miss = vec![];
    for i in 0..np { if slot(i).null() { if i + def.len() >= np { *slot(i) = def[i + def.len() - np] } else { miss.push(c.params[i].s()) } } }
    let kind = if miss.is_empty() { "keyword-only" } else { "positional" };
    if miss.is_empty() { for i in np..star { if slot(i).null() { match fu.kwdefaults.as_dict().and_then(|d| d.get(c.params[i]).ok().flatten()) { Some(v) => *slot(i) = v, None => miss.push(c.params[i].s()) } } } }
    if !miss.is_empty() {
        let q: Vec<String> = miss.iter().map(|m| format!("'{}'", m)).collect();
        let names = match q.len() { 1 => q[0].clone(), 2 => q.join(" and "), n => format!("{}, and {}", q[..n - 1].join(", "), q[n - 1]) };
        return err(TYPEERR, format!("{}() missing {} required {} argument{}: {}", nm, q.len(), kind, if q.len() == 1 { "" } else { "s" }, names));
    }
    if c.flags & 2 != 0 { *slot(kwslot) = V::dict(extra) }
    Ok(())
}

fn instantiate(c: V, a: &[V], kw: &Kw) -> R {
    let cl = c.as_class().unwrap();
    if c == cls(OSERR) && a.len() >= 2 && a[0].is_i() { // OSError(errno, ...) picks the matching subclass
        let id = match a[0].i() { 2 => FNFERR, 17 => FEXISTS, 1 | 13 => PERMERR, 110 => TIMEOUTERR, 21 => ISDIRERR, 20 => NOTDIRERR, _ => OSERR };
        if id != OSERR { return call(cls(id), a, kw) }
    }
    if cl.builtin && cl.kind != BASEEXC && cl.kind != OBJECT { return construct(cl.kind, a, kw) }
    let new = lookups(c, "__new__");
    let o = match new {
        Some(n) => { let f = if let Some(K::StaticM(g)) = n.k() { *g } else { n }; let mut b = vec![c]; b.extend_from_slice(a); call(f, &b, kw)? }
        None => {
            object_new(c, a, kw)?
        }
    };
    if !is_sub(type_of(o), c) { return Ok(o) }
    if let Some(i) = lookups(type_of(o), "__init__") {
        let r = rt(); r.roots.push(o);
        let mut b = Vec::with_capacity(a.len() + 1); b.push(o); b.extend_from_slice(a);
        let res = call(i, &b, kw);
        rt().roots.pop();
        let v = res?;
        if v != NONE { return err(TYPEERR, format!("__init__() should return None, not '{}'", tname(v))) }
    }
    Ok(o)
}
pub fn object_new(c: V, a: &[V], kw: &Kw) -> R {
    let cl = c.as_class().unwrap();
    if let Some(ab) = lookups(c, "__abstractmethods__") { if len(ab)? > 0 {
        let mut n: Vec<&str> = to_vec(ab)?.iter().map(|x| x.s()).collect(); n.sort();
        let q: Vec<String> = n.iter().map(|x| format!("'{}'", x)).collect();
        return err(TYPEERR, format!("Can't instantiate abstract class {} without an implementation for abstract method{} {}", cl.name.s(), if q.len() == 1 { "" } else { "s" }, q.join(", ")));
    } }
    let native = |n: &str| lookups(c, n).map_or(true, |f| matches!(f.k(), Some(K::Native(_))));
    if cl.kind == OBJECT && (!a.is_empty() || !kw.names.is_empty()) && native("__init__") && native("__new__") { return err(TYPEERR, format!("{}() takes no arguments", cl.name.s())) }
    let mut d = Dict::new();
    let payload = match cl.kind {
        OBJECT => NULL,
        BASEEXC => { d.sets("args", V::tuple(a.to_vec())); NULL }
        LIST | DICT | SET | BYTEARRAY => construct(cl.kind, &[], &Kw::NONE)?,
        k => construct(k, a, if lookups(c, "__init__").map_or(false, |f| !matches!(f.k(), Some(K::Native(_)))) { &Kw::NONE } else { kw })?,
    };
    Ok(V::new(K::Inst(Inst { cls: c, d: d.into(), payload })))
}

// ---------------------------------------------------------------- generators

pub enum GenOut { Yield(V), Return(V) }
const DONE: u32 = u32::MAX;
/// Resume with a value, or with NULL when an exception is pending (throw).
pub fn gen_send(gv: V, sent: V) -> R<GenOut> {
    let g = match gv.k() { Some(K::Gen(g)) => g, _ => return err(TYPEERR, "not a generator".into()) };
    if g.running { return err(VALUEERR, "generator already executing".into()) }
    if g.state == DONE { return if sent.null() { Err(Pending) } else if func(g.func).code.flags & 12 == 8 { err(RUNTIMEERR, "cannot reuse already awaited coroutine".into()) } else { Ok(GenOut::Return(NONE)) } }
    if g.state == 0 {
        if sent.null() { g.state = DONE; return Err(Pending) }
        if sent != NONE { return err(TYPEERR, "can't send non-None value to a just-started generator".into()) }
    }
    let r = rt();
    if r.depth >= r.reclimit { return err(RECERR, "maximum recursion depth exceeded".into()) }
    r.depth += 1;
    r.sent = sent; r.ystate = -1;
    r.roots.push(gv);
    g.running = true;
    let handled = r.handled;
    let res = run_code(func(g.func).code, g.frame.as_mut_ptr(), g.func, g.state);
    let r = rt();
    r.handled = handled;
    g.running = false;
    r.roots.pop();
    r.depth -= 1;
    let ys = core::mem::replace(&mut r.ystate, -1);
    match res {
        Ok(v) if ys >= 0 => { g.state = ys as u32; Ok(GenOut::Yield(v)) }
        Ok(v) => { g.state = DONE; for s in g.frame.iter_mut() { *s = NULL } Ok(GenOut::Return(v)) }
        Err(p) => {
            g.state = DONE; for s in g.frame.iter_mut() { *s = NULL }
            if exc_is(STOPITER) { let e = rt().exc; rt().exc = NULL; let _ = err::<V>(RUNTIMEERR, format!("{} raised StopIteration", tname(gv))); if let Some(i) = rt().exc.as_inst() { i.d.sets("__cause__", e) } }
            Err(p)
        }
    }
}
pub fn throw_into(it: V, e: V) -> R<GenOut> {
    match it.k() {
        Some(K::Gen(_)) => { rt().exc = e; gen_send(it, NULL) }
        Some(K::Iter(It::Coro(g))) => throw_into(*g, e),
        Some(K::Iter(It::AStep(..))) => { rt().exc = e; astep(it, NULL) }
        _ => match getattr_opt(it, intern("throw"))? { Some(f) => send_result(callv(f, &[e])), None => { rt().exc = e; Err(Pending) } },
    }
}
fn send_result(r: R) -> R<GenOut> {
    match r { Ok(v) => Ok(GenOut::Yield(v)), Err(p) => if exc_is(STOPITER) { let e = rt().exc; rt().exc = NULL; Ok(GenOut::Return(stop_value(e))) } else { Err(p) } }
}
pub fn send_any(it: V, v: V) -> R<GenOut> {
    match it.k() {
        Some(K::Gen(_)) => gen_send(it, v),
        Some(K::Iter(It::Coro(g))) => gen_send(*g, v),
        Some(K::Iter(It::AStep(..))) => astep(it, v),
        _ if v == NONE => { rt().stopval = NONE; match next(it)? { Some(v) => Ok(GenOut::Yield(v)), None => Ok(GenOut::Return(rt().stopval)) } }
        _ => { let f = getattrs(it, "send")?; send_result(callv(f, &[v])) }
    }
}
/// One step of `yield from` / `await`. Sets yfdone when the inner iterator returned.
pub fn yf_step(it: V) -> R {
    let r = rt();
    r.yfdone = 0;
    let s = r.sent;
    let o = if s.null() {
        let e = r.exc; r.exc = NULL;
        if is_sub(type_of(e), cls(GENEXIT)) { gen_close(it)?; rt().exc = e; return Err(Pending) }
        throw_into(it, e)?
    } else { send_any(it, s)? };
    Ok(match o { GenOut::Yield(v) => { rt().yfdone = 0; v }  GenOut::Return(v) => { rt().yfdone = 1; v } })
}
pub fn gen_close(it: V) -> R<()> {
    let g = match it.k() { Some(K::Gen(_)) => it, Some(K::Iter(It::Coro(g))) => *g, _ => { if let Some(f) = getattr_opt(it, intern("close"))? { callv(f, &[])?; } return Ok(()) } };
    if let Some(K::Gen(g)) = g.k() { if g.state == 0 || g.state == DONE { g.state = DONE; return Ok(()) } }
    rt().exc = make_exc(GENEXIT, vec![]);
    match gen_send(g, NULL) {
        Ok(GenOut::Yield(_)) => err(RUNTIMEERR, "generator ignored GeneratorExit".into()),
        Ok(_) => Ok(()),
        Err(p) => if exc_is(GENEXIT) || exc_is(STOPITER) { rt().exc = NULL; Ok(()) } else { Err(p) },
    }
}
/// Async-generator step object: It::AStep(agen, value, mode, started); mode 0 send, 1 throw, 2 close
pub fn astep(st: V, sent: V) -> R<GenOut> {
    let (g, v, mode, started) = match st.k() { Some(K::Iter(It::AStep(g, v, m, s))) => { let o = (*g, *v, *m, *s); *s = true; o } _ => unreachable!() };
    let r = if started || sent.null() { gen_send(g, sent) } else if mode == 0 { gen_send(g, v) } else {
        if mode == 2 { if let Some(K::Gen(x)) = g.k() { if x.state == 0 || x.state == DONE { x.state = DONE; return Ok(GenOut::Return(NONE)) } } }
        rt().exc = v; gen_send(g, NULL) };
    match r {
        Ok(GenOut::Yield(y)) => match y.k() {
            Some(K::AgVal(x)) => if mode == 2 { err(RUNTIMEERR, "async generator ignored GeneratorExit".into()) } else { Ok(GenOut::Return(*x)) },
            _ => Ok(GenOut::Yield(y)),
        },
        Ok(GenOut::Return(_)) => if mode == 2 { Ok(GenOut::Return(NONE)) } else { err(STOPASYNC, String::new()) },
        Err(p) => if mode == 2 && (exc_is(GENEXIT) || exc_is(STOPASYNC)) { rt().exc = NULL; Ok(GenOut::Return(NONE)) } else { Err(p) },
    }
}
pub fn awaitable(v: V) -> R {
    match v.k() {
        Some(K::Gen(g)) if func(g.func).code.flags & 12 == 8 => return Ok(v),
        Some(K::Iter(It::AStep(..))) | Some(K::Iter(It::Coro(_))) => return Ok(v),
        _ => {}
    }
    match dunder(v, "__await__", &[]) { Some(r) => iter(r?), None => err(TYPEERR, format!("'{}' object can't be awaited", tname(v))) }
}

// ---------------------------------------------------------------- classes

fn mro_merge(name: &str, bases: &[V]) -> R<Vec<V>> {
    let mut seqs: Vec<Vec<V>> = bases.iter().map(|b| b.as_class().unwrap().mro.clone()).collect();
    seqs.push(bases.to_vec());
    let mut out = vec![];
    loop {
        seqs.retain(|s| !s.is_empty());
        if seqs.is_empty() { return Ok(out) }
        let h = seqs.iter().map(|s| s[0]).find(|h| !seqs.iter().any(|s| s[1..].contains(h)));
        match h { Some(h) => { out.push(h); for s in seqs.iter_mut() { if s[0] == h { s.remove(0); } } } None => return err(TYPEERR, { let _ = name; format!("Cannot create a consistent method resolution order (MRO) for bases {}", bases.iter().map(|b| b.as_class().unwrap().name.s()).collect::<Vec<_>>().join(", ")) }) }
    }
}
/// Replace generic aliases and `__mro_entries__` objects by the classes they stand for.
fn resolve_bases(bases: &[V]) -> R<(Vec<V>, bool)> {
    let mut bs = vec![];
    let mut orig = false;
    for b in bases {
        if b.as_class().is_some() { bs.push(*b); continue }
        if let Some(i) = b.as_inst() { if i.cls == cls(ALIAS) { orig = true; let o = i.d.gets("__origin__").unwrap(); if !bs.contains(&o) { bs.push(o) } continue } }
        match getattr_opt(*b, intern("__mro_entries__"))? { Some(f) => { orig = true; bs.extend(to_vec(callv(f, &[V::tuple(bases.to_vec())])?)?) } None => return err(TYPEERR, "bases must be types".into()) }
    }
    Ok((bs, orig))
}
pub fn new_type(meta: V, name: V, bases: &[V], ns: &Dict, kw: &Kw) -> R {
    let (mut bs, orig) = resolve_bases(bases)?;
    if bs.is_empty() { bs.push(cls(OBJECT)) }
    for b in &bs { let c = b.as_class().unwrap(); if c.builtin && matches!(c.kind, BOOL | NONETYPE | FUNCTION | RANGE | SLICE | ELLIPSIST | GENERATOR) { return err(TYPEERR, format!("type '{}' is not an acceptable base type", c.name.s())) } }
    let kind = bs.iter().map(|b| b.as_class().unwrap().kind).find(|k| *k != OBJECT).unwrap_or(OBJECT);
    if kind == OBJECT { for i in 0..bs.len() { if bs[..i].contains(&bs[i]) { return err(TYPEERR, format!("duplicate base class {}", bs[i].as_class().unwrap().name.s())) } } }
    let mut mro = mro_merge(name.s(), &bs)?;
    let mut d = ns.clone();
    if orig { d.sets("__orig_bases__", V::tuple(bases.to_vec())) }
    let qn = d.gets("__qualname__").unwrap_or(name);
    let _ = d.del(intern("__qualname__"));
    let cell = d.del(intern("__classcell__"))?;
    if d.gets("__eq__").is_some() && d.gets("__hash__").is_none() { d.sets("__hash__", NONE) }
    for n in ["__init_subclass__", "__class_getitem__"] { if let Some(f) = d.gets(n) { if let Some(K::Func(_)) = f.k() { d.sets(n, V::new(K::ClassM(f))) } } }
    if let Some(s) = d.gets("__slots__") { if bs.iter().all(|b| b.as_class().unwrap().builtin || lookups(*b, "\0slots").is_some_and(|s| s != NONE)) {
        let mut l = if s.as_str().is_some() { vec![s] } else { to_vec(s)? };
        for b in &bs { if let Some(x) = lookups(*b, "\0slots") { l.extend(to_vec(x)?) } }
        if !l.iter().any(|x| x.s() == "__dict__") { d.sets("\0slots", V::list(l)) } }
    } else if bs.iter().any(|b| lookups(*b, "\0slots").is_some()) { d.sets("\0slots", NONE) }
    let ab = abstract_names(&bs, &d)?;
    if !ab.is_empty() { d.sets("__abstractmethods__", V::tuple(ab)) } else if bs.iter().any(|b| lookups(*b, "__abstractmethods__").is_some()) { d.sets("__abstractmethods__", V::tuple(vec![])) }
    let c = V::new(K::Class(Box::new(Class { name, qualname: qn, bases: bs.clone(), mro: vec![], d, kind, meta, builtin: false, ver: 0, info: Info::NONE, room: 0 })));
    mro.insert(0, c);
    c.as_class().unwrap().mro = mro;
    if let Some(x) = cell { if let Some(K::Cell(x)) = x.k() { *x = c } }
    for (k, v) in c.as_class().unwrap().d.items() { if v.as_inst().is_some() { if let Some(r) = dunder(v, "__set_name__", &[c, k]) { r?; } } }
    for b in &c.as_class().unwrap().mro.clone()[1..] {
        if let Some(f) = b.as_class().unwrap().d.gets("__init_subclass__") { callk(bind(f, NULL, c)?, &[], kw)?; return Ok(c) }
    }
    if !kw.names.is_empty() { return err(TYPEERR, format!("{}.__init_subclass__() takes no keyword arguments", name.s())) }
    Ok(c)
}
fn abstract_names(bs: &[V], d: &Dict) -> R<Vec<V>> {
    let isab = |v: V| -> bool { match v.un().k() { Some(K::Func(f)) => f.d.gets("__isabstractmethod__") == Some(TRUE), Some(K::Property(g, s, _, _)) => [*g, *s].iter().any(|x| matches!(x.k(), Some(K::Func(f)) if f.d.gets("__isabstractmethod__") == Some(TRUE))), Some(K::ClassM(g)) | Some(K::StaticM(g)) => matches!(g.k(), Some(K::Func(f)) if f.d.gets("__isabstractmethod__") == Some(TRUE)), _ => false } };
    let mut out = vec![];
    for (k, v) in d.items() { if isab(v) { out.push(k) } }
    for b in bs { if let Some(a) = lookups(*b, "__abstractmethods__") { for k in to_vec(a)? { if d.get(k)?.is_none() && !out.contains(&k) { let still = bs.iter().filter_map(|c| lookup(*c, k)).next().map_or(true, isab); if still { out.push(k) } } } } }
    Ok(out)
}
pub fn build_class(name: V, bases: V, kwd: V, ns: V) -> R {
    let given = bases; let bases = given.seq().unwrap();
    let (bases, orig) = if bases.iter().all(|b| b.as_class().is_some()) { (bases.to_vec(), false) } else { resolve_bases(bases)? };
    if orig { ns.as_dict().unwrap().sets("__orig_bases__", given) }
    let mut meta = NULL;
    let mut ks = vec![]; let mut vs = vec![];
    if let Some(d) = kwd.as_dict() { for (k, v) in d.items() { if k.s() == "metaclass" { meta = v } else { ks.push(k); vs.push(v) } } }
    for b in &bases { if let Some(c) = b.as_class() { if meta.null() || meta.as_class().is_some() && is_sub(c.meta, meta) { meta = c.meta } else if meta.as_class().is_some() && !is_sub(meta, c.meta) { return err(TYPEERR, "metaclass conflict: the metaclass of a derived class must be a (non-strict) subclass of the metaclasses of all its bases".into()) } } }
    if meta.null() { meta = cls(TYPE) }
    let kw = Kw { names: &ks, vals: &vs };
    if meta == cls(TYPE) { return new_type(meta, name, &bases, ns.as_dict().unwrap(), &kw) }
    callk(meta, &[name, V::tuple(bases), ns], &kw)
}
pub fn super_new(c: V, ob: V) -> R {
    if ob.null() { return err(RUNTIMEERR, "super(): no arguments".into()) }
    let oc = if ob.as_class().is_some() && is_sub(ob, c) { ob } else { type_of(ob) };
    if !is_sub(oc, c) { return err(TYPEERR, "super(type, obj): obj must be an instance or subtype of type".into()) }
    Ok(V::new(K::Super(c, ob, oc)))
}

// ---------------------------------------------------------------- modules

pub fn import(name: V) -> R {
    let r = rt();
    let m = match r.modules.get(name)? { Some(m) => m, None => { let _ = err::<V>(MODNOTFOUND, format!("No module named '{}'", name.s())); return named(name) } };
    let mo = match m.k() { Some(K::Module(m)) => m, _ => return Ok(m) };
    if mo.state == 0 {
        if let Some((p, _)) = name.s().rsplit_once('.') { import(intern(p))?; }
        mo.state = 1;
        let code = r.codes[mo.code as usize];
        let f = V::new(K::Func(Box::new(Func { code, defaults: NULL, kwdefaults: NULL, closure: NULL, module: m, d: Dict::new(), annotate: NULL, name: code.name, qualname: code.name })));
        rt().roots.push(f);
        let res = call(f, &[], &Kw::NONE);
        rt().roots.pop();
        if let Err(p) = res { mo.state = 0; return Err(p) }
        mo.state = 2;
        if let Some((p, c)) = name.s().rsplit_once('.') { if let Some(pm) = rt().modules.get(intern(p))? { setattr(pm, intern(c), m)? } }
    }
    Ok(m)
}
pub fn import_from(m: V, name: V) -> R {
    if let Some(v) = getattr_opt(m, name)? { return Ok(v) }
    if let Some(K::Module(mo)) = m.k() {
        let full = format!("{}.{}", mo.name.s(), name.s());
        if rt().modules.gets(&full).is_some() { return import(intern(&full)) }
        return err(IMPORTERR, format!("cannot import name '{}' from '{}'", name.s(), mo.name.s()));
    }
    err(IMPORTERR, format!("cannot import name '{}'", name.s()))
}
/// Attach `.name` to the pending exception.
pub fn named(n: V) -> R { if let Some(i) = rt().exc.as_inst() { i.d.sets("name", n) } Err(Pending) }
pub fn force_lazy(v: V) -> R {
    match v.k() {
        Some(K::Lazy(m, n)) => { let m2 = import(*m)?; if n.null() { Ok(m2) } else if *n == NONE { import(intern(m.s().split('.').next().unwrap())) } else { import_from(m2, *n) } }
        _ => Ok(v),
    }
}
