//! Value representation, heap objects and the mark-sweep collector.
//!
//! A value is 64 bits, NaN-boxed: a double offset by 2^49, an i32 tagged with
//! 0xFFFE, a heap pointer (high bits zero) or a small immediate. Zero is NULL:
//! "unbound", "exhausted" or "exception pending" depending on where it appears.
use crate::dict::Dict;
use num_bigint::BigInt;
use num_traits::ToPrimitive;

#[derive(Clone, Copy, PartialEq, Eq)]
#[repr(transparent)]
pub struct V(pub u64);

pub struct Pending; // an exception is stored in rt().exc
pub type R<T = V> = Result<T, Pending>;

pub const TAG: u64 = 0xFFFE_0000_0000_0000;
const DBL: u64 = 0x0002_0000_0000_0000;
pub const NULL: V = V(0);
pub const NONE: V = V(2);
pub const FALSE: V = V(6);
pub const TRUE: V = V(7);
pub const NOTIMPL: V = V(10);
pub const ELLIPSIS: V = V(14);

pub struct Str { pub s: Box<str>, pub ascii: bool, pub n: u32, pub hash: u32 }
pub struct Code {
    pub fnidx: u32, pub nslots: u32, pub npos: u32, pub nposonly: u32, pub nkw: u32,
    pub flags: u32, // 1 *args, 2 **kwargs, 4 generator, 8 coroutine, 16 class body
    pub name: V, pub qualname: V, pub file: V, pub doc: V, pub line: u32, pub params: Vec<V>,
}
pub struct Func { pub code: &'static Code, pub defaults: V, pub kwdefaults: V, pub closure: V, pub module: V, pub d: Dict, pub annotate: V, pub name: V, pub qualname: V }
pub type NFn = fn(&[V], &Kw) -> R;
pub struct Native { pub name: &'static str, pub f: NFn, pub unwrap: bool, pub method: bool, pub lo: u8, pub hi: u8 }
impl Native { pub fn new(name: &'static str, f: NFn, unwrap: bool, method: bool) -> Native { let (lo, hi) = crate::more::arity(name, method); Native { name, f, unwrap, method, lo, hi } } }
pub struct Kw<'a> { pub names: &'a [V], pub vals: &'a [V] }
impl<'a> Kw<'a> {
    pub const NONE: Kw<'static> = Kw { names: &[], vals: &[] };
    pub fn get(&self, n: &str) -> Option<V> { self.names.iter().position(|k| k.s() == n).map(|i| self.vals[i]) }
}
pub struct Class { pub name: V, pub qualname: V, pub bases: Vec<V>, pub mro: Vec<V>, pub d: Dict, pub kind: u32, pub meta: V, pub builtin: bool, pub ver: u32, pub info: Info, pub room: u32 }
/// What the fast paths want to know about a class; recomputed when any class has changed (see `ops::info`).
#[derive(Clone, Copy)]
pub struct Info { pub getattr: bool, pub setattr: bool, pub simple: bool, pub init: V, pub slots: V }
impl Info { pub const NONE: Info = Info { getattr: false, setattr: false, simple: false, init: NULL, slots: NULL }; }
/// An instance namespace. `obj.__dict__` moves it into a dict object that both sides then share.
pub struct NS { own: Dict, ext: V }
impl From<Dict> for NS { fn from(own: Dict) -> NS { NS { own, ext: NULL } } }
impl core::ops::Deref for NS { type Target = Dict; #[inline(always)] fn deref(&self) -> &Dict { if self.ext.null() { &self.own } else { self.ext.as_dict().unwrap() } } }
impl core::ops::DerefMut for NS { #[inline(always)] fn deref_mut(&mut self) -> &mut Dict { if self.ext.null() { &mut self.own } else { self.ext.as_dict().unwrap() } } }
impl NS {
    pub fn share(&mut self) -> V { if self.ext.null() { self.ext = V::dict(core::mem::take(&mut self.own)) } self.ext }
    pub fn assign(&mut self, d: V) { self.own = Dict::new(); self.ext = d }
}
pub struct Inst { pub cls: V, pub d: NS, pub payload: V }
pub struct Gen { pub frame: Box<[V]>, pub func: V, pub state: u32, pub running: bool }
pub struct Module { pub name: V, pub file: V, pub slots: Dict, pub base: u32, pub d: Dict, pub state: u8, pub code: u32 }
pub enum It {
    Seq(V, usize), Str(V, usize), Range(i64, i64, i64), Dict(V, usize, u8, usize), Rev(V, isize), RevDict(V, isize, u8),
    Map(V, Vec<V>), Filter(V, V), Zip(Vec<V>, bool), Enum(V, V), Call(V, V), Get(V, i64), AStep(V, V, u8, bool), Coro(V),
}
pub enum K {
    Str(Str), Bytes(Vec<u8>, bool), Big(BigInt), Complex(f64, f64), List(Vec<V>), Tuple(Box<[V]>),
    Dict(Dict, bool), Set(Dict, bool), View(V, u8), Func(Box<Func>), Native(Native), Bound(V, V), Class(Box<Class>), Inst(Inst),
    Gen(Gen), Cell(V), Iter(It), Range(i64, i64, i64), Slice(V, V, V), Module(Box<Module>), Property(V, V, V, V),
    StaticM(V), ClassM(V), Super(V, V, V), AgVal(V), Lazy(V, V),
}
pub struct Obj { pub mark: bool, pub k: K }

impl V {
    #[inline(always)] pub fn int32(i: i32) -> V { V(TAG | i as u32 as u64) }
    #[inline(always)] pub fn int(i: i64) -> V { if i as i32 as i64 == i { V::int32(i as i32) } else { V::new(K::Big(BigInt::from(i))) } }
    pub fn big(b: BigInt) -> V { match b.to_i32() { Some(i) => V::int32(i), None => V::new(K::Big(b)) } }
    #[inline(always)] pub fn f(d: f64) -> V { if d != d { V(0x7FF8_0000_0000_0000 + DBL) } else { V(d.to_bits() + DBL) } }
    #[inline(always)] pub fn b(b: bool) -> V { V(6 + b as u64) }
    #[inline(always)] pub fn is_i(self) -> bool { self.0 >= TAG }
    #[inline(always)] pub fn i(self) -> i32 { self.0 as i32 }
    #[inline(always)] pub fn is_f(self) -> bool { self.0 < TAG && self.0 >= DBL }
    #[inline(always)] pub fn fl(self) -> f64 { f64::from_bits(self.0 - DBL) }
    #[inline(always)] pub fn is_obj(self) -> bool { self.0 >= 1024 && self.0 < DBL }
    #[inline(always)] pub fn is_bool(self) -> bool { self.0 == 6 || self.0 == 7 }
    #[inline(always)] pub fn null(self) -> bool { self.0 == 0 }
    #[inline(always)] pub fn obj(self) -> &'static mut Obj { unsafe { &mut *(self.0 as u32 as *mut Obj) } }
    #[inline(always)] pub fn k(self) -> Option<&'static mut K> { if self.is_obj() { Some(&mut self.obj().k) } else { None } }
    pub fn new(k: K) -> V {
        let r = crate::rt();
        r.nalloc += 1;
        let p = Box::into_raw(Box::new(Obj { mark: false, k }));
        r.heap.push(p);
        V(p as usize as u64)
    }
    pub fn str(s: &str) -> V { V::string(s.to_string()) }
    pub fn string(s: String) -> V {
        let ascii = s.is_ascii();
        let n = if ascii { s.len() } else { s.chars().count() } as u32;
        V::new(K::Str(Str { s: s.into_boxed_str(), ascii, n, hash: 0 }))
    }
    pub fn list(v: Vec<V>) -> V { V::new(K::List(v)) }
    pub fn tuple(v: Vec<V>) -> V { V::new(K::Tuple(v.into_boxed_slice())) }
    pub fn dict(d: Dict) -> V { V::new(K::Dict(d, false)) }
    pub fn iter(i: It) -> V { V::new(K::Iter(i)) }
    /// String contents; empty for non-strings (use as_str to test).
    pub fn s(self) -> &'static str { self.as_str().unwrap_or("") }
    #[inline] pub fn as_str(self) -> Option<&'static str> { match self.k() { Some(K::Str(s)) => Some(&s.s), _ => None } }
    pub fn as_class(self) -> Option<&'static mut Class> { match self.k() { Some(K::Class(c)) => Some(&mut **c), _ => None } }
    pub fn as_inst(self) -> Option<&'static mut Inst> { match self.k() { Some(K::Inst(c)) => Some(c), _ => None } }
    pub fn as_list(self) -> Option<&'static mut Vec<V>> { match self.k() { Some(K::List(c)) => Some(c), _ => None } }
    pub fn as_dict(self) -> Option<&'static mut Dict> { match self.k() { Some(K::Dict(c, _)) => Some(c), _ => None } }
    pub fn as_set(self) -> Option<&'static mut Dict> { match self.k() { Some(K::Set(c, _)) => Some(c), _ => None } }
    /// Elements of a list or tuple.
    pub fn seq(self) -> Option<&'static [V]> { match self.k() { Some(K::List(c)) => Some(c), Some(K::Tuple(t)) => Some(t), _ => None } }
    /// Payload of an instance of a builtin subclass, or the value itself.
    #[inline] pub fn un(self) -> V { match self.k() { Some(K::Inst(i)) if !i.payload.null() => i.payload, _ => self } }
    /// Integer value if this is an int/bool that fits i64.
    pub fn as_i64(self) -> Option<i64> {
        let u = self.un();
        if u.is_i() { Some(u.i() as i64) } else if u.is_bool() { Some((u == TRUE) as i64) }
        else if let Some(K::Big(b)) = u.k() { b.to_i64() } else { None }
    }
    pub fn as_big(self) -> Option<BigInt> { if let Some(i) = self.as_i64() { Some(BigInt::from(i)) } else if let Some(K::Big(b)) = self.un().k() { Some(b.clone()) } else { None } }
    pub fn as_f64(self) -> Option<f64> {
        if self.is_f() { return Some(self.fl()) }
        if let Some(i) = self.as_i64() { return Some(i as f64) }
        let u = self.un();
        if u.is_f() { return Some(u.fl()) }
        if let Some(K::Big(b)) = u.k() { return b.to_f64() }
        None
    }
}

fn mark_dict(d: &Dict, w: &mut Vec<V>) { for e in &d.e { if !e.k.null() { w.push(e.k); w.push(e.v) } } }
pub fn mark_all(mut w: Vec<V>) {
    while let Some(v) = w.pop() {
        if !v.is_obj() { continue }
        let o = v.obj();
        if o.mark { continue }
        o.mark = true;
        match &o.k {
            K::Str(_) | K::Bytes(..) | K::Big(_) | K::Complex(..) | K::Native(_) | K::Range(..) => {}
            K::List(l) => w.extend_from_slice(l),
            K::Tuple(l) => w.extend_from_slice(l),
            K::Dict(d, _) | K::Set(d, _) => mark_dict(d, &mut w),
            K::View(a, _) | K::Cell(a) | K::StaticM(a) | K::ClassM(a) | K::AgVal(a) => w.push(*a),
            K::Func(f) => { mark_dict(&f.d, &mut w); w.extend([f.defaults, f.kwdefaults, f.closure, f.module, f.annotate, f.name, f.qualname]) }
            K::Bound(a, b) | K::Lazy(a, b) => w.extend([*a, *b]),
            K::Class(c) => { mark_dict(&c.d, &mut w); w.extend_from_slice(&c.bases); w.extend_from_slice(&c.mro); w.extend([c.name, c.qualname, c.meta]) }
            K::Inst(i) => { if i.d.ext.null() { mark_dict(&i.d.own, &mut w) } else { w.push(i.d.ext) } w.push(i.cls); w.push(i.payload) }
            K::Gen(g) => { w.extend_from_slice(&g.frame); w.push(g.func) }
            K::Slice(a, b, c) | K::Super(a, b, c) => w.extend([*a, *b, *c]),
            K::Property(a, b, c, d) => w.extend([*a, *b, *c, *d]),
            K::Module(m) => { mark_dict(&m.slots, &mut w); mark_dict(&m.d, &mut w); w.push(m.name); w.push(m.file) }
            K::Iter(i) => match i {
                It::Seq(a, _) | It::Str(a, _) | It::Dict(a, ..) | It::Rev(a, _) | It::RevDict(a, ..) | It::Get(a, _) | It::Coro(a) => w.push(*a),
                It::Range(..) => {}
                It::Map(a, l) => { w.push(*a); w.extend_from_slice(l) }
                It::Zip(l, _) => w.extend_from_slice(l),
                It::Filter(a, b) | It::Enum(a, b) | It::Call(a, b) | It::AStep(a, b, ..) => w.extend([*a, *b]),
            },
        }
    }
}
pub fn sweep(heap: &mut Vec<*mut Obj>) {
    heap.retain(|&p| unsafe {
        if (*p).mark { (*p).mark = false; true } else { drop(Box::from_raw(p)); false }
    });
}
