//! Less central builtin methods: numeric dunders, the str-like half of bytes, codecs and arity checks.
use crate::call::*;
use crate::classes::*;
use crate::ops::*;
use crate::value::*;
use crate::{err, rt};

fn soft(r: R) -> R { match r { Err(_) if exc_is(TYPEERR) => { rt().exc = NULL; Ok(NOTIMPL) } r => r } }
fn plain(v: V) -> Option<V> { let u = v.un(); if u.as_inst().is_some() { None } else { Some(u) } }
fn ar<const OP: u32, const REV: bool>(a: &[V], _: &Kw) -> R {
    nargs("operator", &a[1..], 1, 2)?;
    if OP == 6 && a.len() == 3 && a[2] != NONE { return callv(rt().builtins.gets("pow").unwrap(), a) }
    let (x, y) = match (plain(a[0]), plain(a[1])) { (Some(x), Some(y)) => (x, y), _ => return Ok(NOTIMPL) };
    if x.is_f() != y.is_f() && !x.is_f() && x.as_f64().is_some() { return Ok(NOTIMPL) }
    soft(if REV { binop(OP, y, x) } else { binop(OP, x, y) })
}
fn un<const OP: u32>(a: &[V], _: &Kw) -> R { unary(OP, a[0].un()) }
fn bi(n: &str, a: &[V]) -> R { let u: Vec<V> = a.iter().map(|v| v.un()).collect(); callv(rt().builtins.gets(n).unwrap(), &u) }

// bytes borrow the str algorithms: bytes >= 0x80 travel as private-use characters, which have no case and no class
const PUA: u32 = 0xE000;
fn up(v: V, n: &str) -> R {
    Ok(match v.un().k() {
        Some(K::Bytes(b, _)) => V::string(b.iter().map(|c| if *c < 128 { *c as char } else { char::from_u32(PUA + *c as u32).unwrap() }).collect()),
        Some(K::Tuple(t)) => { let mut o = vec![]; for x in t.iter() { o.push(up(*x, n)?) } V::tuple(o) }
        Some(K::Str(_)) => return err(TYPEERR, "a bytes-like object is required, not 'str'".into()),
        _ if matches!(n, "find" | "rfind" | "index" | "rindex" | "count") && v.as_i64().is_some() => { let i = index(v)?; if !(0..256).contains(&i) { return err(VALUEERR, "byte must be in range(0, 256)".into()) } return up(V::new(K::Bytes(vec![i as u8], false)), n) }
        _ => v,
    })
}
fn down(v: V, m: bool) -> V {
    match v.k() {
        Some(K::Str(s)) => V::new(K::Bytes(s.s.chars().map(|c| { let u = c as u32; if u >= PUA { (u - PUA) as u8 } else { u as u8 } }).collect(), m)),
        Some(K::List(l)) => V::list(l.iter().map(|x| down(*x, m)).collect()), Some(K::Tuple(l)) => V::tuple(l.iter().map(|x| down(*x, m)).collect()), _ => v,
    }
}
fn via(n: &str, a: &[V], k: &Kw) -> R {
    let m = matches!(a[0].un().k(), Some(K::Bytes(_, true))); let mut b = vec![up(a[0], "")?];
    for x in &a[1..] { b.push(if b.len() == 1 || n == "replace" { up(*x, n)? } else if n.ends_with("just") || n == "center" { match x.un().k() { Some(K::Bytes(..)) => up(*x, n)?, _ => *x } } else { *x }) }
    let mut vs = vec![]; for v in k.vals { vs.push(up(*v, n)?) }
    match callk(lookups(cls(STR), n).unwrap(), &b, &Kw { names: k.names, vals: &vs }) {
        Ok(r) => Ok(down(r, m)),
        Err(p) => { if exc_is(VALUEERR) && n.ends_with("index") { return err(VALUEERR, "subsection not found".into()) } Err(p) }
    }
}
/// `bytes % args`
pub fn bytes_percent(f: V, arg: V) -> R {
    let m = matches!(f.k(), Some(K::Bytes(_, true))); let one = |v: V| -> R { match v.un().k() { Some(K::Bytes(..)) => up(v, ""), Some(K::Str(_)) if by(f).windows(2).any(|w| w == b"%s" || w == b"%b") => err(TYPEERR, "format argument: %b requires a bytes-like object, or an object that implements __bytes__, not str".into()), _ => Ok(v) } };
    let arg = match arg.k() { Some(K::Tuple(t)) => { let mut o = vec![]; for x in t.iter() { o.push(one(*x)?) } V::tuple(o) } _ => one(arg)? };
    Ok(down(crate::strfmt::percent(up(f, "")?.s(), arg)?, m))
}
fn by(v: V) -> &'static mut Vec<u8> { match v.un().k() { Some(K::Bytes(b, _)) => b, _ => panic!() } }
fn byte(v: V) -> R<u8> { let i = index(v)?; if (0..256).contains(&i) { Ok(i as u8) } else { err(VALUEERR, "byte must be in range(0, 256)".into()) } }

macro_rules! arith { ($t:ident: $($op:literal $n:literal $r:literal),*) => { &[$(($t, $n, ar::<$op, false>), ($t, $r, ar::<$op, true>)),*] } }
macro_rules! asstr { ($($n:literal),*) => { &[$((BYTES, $n, |a, k| via($n, a, k)), (BYTEARRAY, $n, |a, k| via($n, a, k))),*] } }
type M = (u32, &'static str, NFn);
pub const MORE: &[&[M]] = &[
    arith!(INT: 0 "__add__" "__radd__", 1 "__sub__" "__rsub__", 2 "__mul__" "__rmul__", 4 "__truediv__" "__rtruediv__", 5 "__mod__" "__rmod__", 6 "__pow__" "__rpow__", 7 "__lshift__" "__rlshift__", 8 "__rshift__" "__rrshift__", 9 "__or__" "__ror__", 10 "__xor__" "__rxor__", 11 "__and__" "__rand__", 12 "__floordiv__" "__rfloordiv__"),
    arith!(FLOAT: 0 "__add__" "__radd__", 1 "__sub__" "__rsub__", 2 "__mul__" "__rmul__", 4 "__truediv__" "__rtruediv__", 5 "__mod__" "__rmod__", 6 "__pow__" "__rpow__", 12 "__floordiv__" "__rfloordiv__"),
    arith!(COMPLEX: 0 "__add__" "__radd__", 1 "__sub__" "__rsub__", 2 "__mul__" "__rmul__", 4 "__truediv__" "__rtruediv__", 6 "__pow__" "__rpow__"),
    arith!(SET: 1 "__sub__" "__rsub__", 9 "__or__" "__ror__", 10 "__xor__" "__rxor__", 11 "__and__" "__rand__"),
    arith!(FROZENSET: 1 "__sub__" "__rsub__", 9 "__or__" "__ror__", 10 "__xor__" "__rxor__", 11 "__and__" "__rand__"),
    arith!(DICT: 9 "__or__" "__ror__"),
    &[(STR, "__add__", ar::<0, false>), (STR, "__mul__", ar::<2, false>), (STR, "__rmul__", ar::<2, true>), (STR, "__mod__", ar::<5, false>), (BYTES, "__add__", ar::<0, false>), (BYTES, "__mul__", ar::<2, false>), (BYTES, "__rmul__", ar::<2, true>), (BYTES, "__mod__", ar::<5, false>), (BYTEARRAY, "__add__", ar::<0, false>), (BYTEARRAY, "__mul__", ar::<2, false>),
        (LIST, "__add__", ar::<0, false>), (LIST, "__mul__", ar::<2, false>), (LIST, "__rmul__", ar::<2, true>), (TUPLE, "__add__", ar::<0, false>), (TUPLE, "__mul__", ar::<2, false>), (TUPLE, "__rmul__", ar::<2, true>),
        (LIST, "__imul__", |a, _| binop(18, a[0], a[1])), (BYTEARRAY, "__iadd__", |a, _| binop(16, a[0], a[1])), (SET, "__ior__", |a, _| binop(25, a[0], a[1])), (SET, "__iand__", |a, _| binop(27, a[0], a[1])), (SET, "__isub__", |a, _| binop(17, a[0], a[1])), (SET, "__ixor__", |a, _| binop(26, a[0], a[1])), (DICT, "__ior__", |a, _| binop(25, a[0], a[1])),
        (INT, "__neg__", un::<0>), (INT, "__pos__", un::<1>), (INT, "__invert__", un::<2>), (FLOAT, "__neg__", un::<0>), (FLOAT, "__pos__", un::<1>), (COMPLEX, "__neg__", un::<0>), (COMPLEX, "__pos__", un::<1>),
        (INT, "__abs__", |a, _| bi("abs", a)), (FLOAT, "__abs__", |a, _| bi("abs", a)), (COMPLEX, "__abs__", |a, _| bi("abs", a)), (INT, "__divmod__", |a, _| bi("divmod", a)), (FLOAT, "__divmod__", |a, _| bi("divmod", a)), (INT, "__round__", |a, _| bi("round", a)), (FLOAT, "__round__", |a, _| bi("round", a)),
        (INT, "__trunc__", |a, k| construct(INT, a, k)), (INT, "__floor__", |a, k| construct(INT, a, k)), (INT, "__ceil__", |a, k| construct(INT, a, k)), (FLOAT, "__trunc__", |a, k| construct(INT, a, k)), (FLOAT, "__bool__", |a, _| Ok(V::b(truth(a[0])?))), (COMPLEX, "__bool__", |a, _| Ok(V::b(truth(a[0])?))),
        (FLOAT, "__floor__", |a, k| construct(INT, &[V::f(a[0].fl().floor())], k)), (FLOAT, "__ceil__", |a, k| construct(INT, &[V::f(a[0].fl().ceil())], k)),
        (LIST, "__reversed__", |a, k| construct(REVT, a, k)), (DICT, "__reversed__", |a, k| construct(REVT, a, k)), (DKEYS, "isdisjoint", |a, _| { for k in to_vec(a[1])? { if contains(a[0], k)? { return Ok(FALSE) } } Ok(TRUE) }),
    ],
    asstr!("split", "rsplit", "splitlines", "strip", "lstrip", "rstrip", "find", "rfind", "index", "rindex", "count", "replace", "upper", "lower", "title", "capitalize", "swapcase", "isalpha", "isdigit", "isalnum", "isspace", "isupper", "islower", "istitle", "isascii", "startswith", "endswith", "removeprefix", "removesuffix", "partition", "rpartition", "center", "ljust", "rjust", "zfill", "expandtabs"),
    &[
        (BYTES, "translate", |a, k| { let del = match a.get(2).copied().or(k.get("delete")) { Some(v) => by(v).clone(), None => vec![] }; let t = if a[1] == NONE { None } else { Some(by(a[1])) }; if t.as_ref().is_some_and(|t| t.len() != 256) { return err(VALUEERR, "translation table must be 256 characters long".into()) } Ok(V::new(K::Bytes(by(a[0]).iter().filter(|c| !del.contains(c)).map(|c| t.as_ref().map_or(*c, |t| t[*c as usize])).collect(), false))) }),
        (BYTES, "maketrans", |a, _| { let mut t: Vec<u8> = (0..=255).collect(); let (x, y) = (by(a[0]), by(a[1])); if x.len() != y.len() { return err(VALUEERR, "maketrans arguments must have same length".into()) } for (i, j) in x.iter().zip(y.iter()) { t[*i as usize] = *j } Ok(V::new(K::Bytes(t, false))) }),
        (BYTEARRAY, "hex", |a, k| callk(lookups(cls(BYTES), "hex").unwrap(), a, k)), (BYTEARRAY, "join", |a, _| { let r = callv(lookups(cls(BYTES), "join").unwrap(), a)?; Ok(V::new(K::Bytes(by(r).clone(), true))) }),
        (BYTEARRAY, "pop", |a, _| { let b = by(a[0]); if b.is_empty() { return err(INDEXERR, "pop from empty bytearray".into()) } let i = match a.get(1) { Some(v) => index(*v)?, None => -1 }; let i = if i < 0 { i + b.len() as i64 } else { i }; if i < 0 || i >= b.len() as i64 { return err(INDEXERR, "pop index out of range".into()) } Ok(V::int32(b.remove(i as usize) as i32)) }),
        (BYTEARRAY, "insert", |a, _| { let b = by(a[0]); let n = b.len() as i64; let i = index(a[1])?; let i = if i < 0 { (i + n).max(0) } else { i.min(n) }; b.insert(i as usize, byte(a[2])?); Ok(NONE) }),
        (BYTEARRAY, "remove", |a, _| { let c = byte(a[1])?; let b = by(a[0]); match b.iter().position(|x| *x == c) { Some(i) => { b.remove(i); Ok(NONE) } None => err(VALUEERR, "value not found in bytearray".into()) } }),
        (BYTEARRAY, "clear", |a, _| { by(a[0]).clear(); Ok(NONE) }), (BYTEARRAY, "reverse", |a, _| { by(a[0]).reverse(); Ok(NONE) }), (BYTEARRAY, "copy", |a, _| Ok(V::new(K::Bytes(by(a[0]).clone(), true)))),
    ],
];

/// "name min max" (arguments after self; `-` is unbounded). Natives index their arguments, so the
/// minimum must be enforced before they run.
const ARITY: &str = "append 1 1 extend 1 1 insert 2 2 remove 1 1 pop 0 2 index 1 3 count 1 3 clear 0 0 copy 0 0 reverse 0 0 get 1 2 setdefault 1 2 keys 0 0 values 0 0 items 0 0 popitem 0 0 fromkeys 1 2 \
 add 1 1 discard 1 1 issubset 1 1 issuperset 1 1 isdisjoint 1 1 symmetric_difference 1 1 symmetric_difference_update 1 1 bit_length 0 0 bit_count 0 0 from_bytes 1 2 fromhex 1 1 indices 1 1 getter 1 1 setter 1 1 deleter 1 1 \
 send 1 1 throw 1 3 close 0 0 asend 1 1 athrow 1 3 join 1 1 replace 2 3 find 1 3 rfind 1 3 rindex 1 3 startswith 1 3 endswith 1 3 removeprefix 1 1 removesuffix 1 1 partition 1 1 rpartition 1 1 ljust 1 2 rjust 1 2 center 1 2 zfill 1 1 \
 translate 1 2 format_map 1 1 maketrans 1 3 upper 0 0 lower 0 0 title 0 0 capitalize 0 0 swapcase 0 0 casefold 0 0 strip 0 1 lstrip 0 1 rstrip 0 1 split 0 2 rsplit 0 2 splitlines 0 1 with_traceback 1 1 add_note 1 1 derive 1 1 \
 __getitem__ 1 1 __setitem__ 2 2 __delitem__ 1 1 __contains__ 1 1 __eq__ 1 1 __ne__ 1 1 __lt__ 1 1 __le__ 1 1 __gt__ 1 1 __ge__ 1 1 __setattr__ 2 2 __getattribute__ 1 1 __delattr__ 1 1 __format__ 1 1 __get__ 1 2 __iadd__ 1 1 __imul__ 1 1 __ior__ 1 1 __iand__ 1 1 __isub__ 1 1 __ixor__ 1 1 __divmod__ 1 1";
const FN_ARITY: &str = "repr 1 1 ascii 1 1 sum 1 2 sorted 1 1 any 1 1 all 1 1 hasattr 2 2 delattr 2 2 ord 1 1 chr 1 1 hex 1 1 oct 1 1 bin 1 1 round 0 2 divmod 2 2 pow 0 3 hash 1 1 id 1 1 next 1 2 callable 1 1 format 1 2 vars 0 1 dir 0 1 aiter 1 1 anext 1 2 input 0 1 __import__ 1 5 min 0 - max 0 - \
 sin 1 1 cos 1 1 tan 1 1 asin 1 1 acos 1 1 atan 1 1 atan2 2 2 sqrt 1 1 exp 1 1 log 1 2 log2 1 1 log10 1 1 floor 1 1 ceil 1 1 trunc 1 1 isnan 1 1 isinf 1 1 isfinite 1 1 copysign 2 2 fmod 2 2 fabs 1 1 isqrt 1 1 frexp 1 1";
pub fn arity(n: &str, method: bool) -> (u8, u8) {
    if n == "maketrans" { return (1, 3) }
    let mut it = (if method { ARITY } else { FN_ARITY }).split_whitespace(); let s = method as u8;
    while let Some(k) = it.next() { let (a, b) = (it.next().unwrap(), it.next().unwrap()); if k == n { return (a.parse::<u8>().unwrap() + s, b.parse::<u8>().map_or(255, |b| b + s)) } }
    (s, 255)
}
#[cold] pub fn bad_arity(n: &Native, a: &[V]) -> R {
    let m = n.method as usize; let (lo, hi, got) = (n.lo as usize - m, n.hi as usize - m, a.len().saturating_sub(m));
    if m == 1 && a.is_empty() { return err(TYPEERR, format!("unbound method {}() needs an argument", n.name)) }
    let own = if m == 1 { format!("{}.{}", tname(a[0].un()), n.name) } else { n.name.to_string() };
    err(TYPEERR, if lo == hi && lo == 1 && n.name != "sorted" { format!("{}() takes exactly one argument ({} given)", own, got) } else if hi == 0 { format!("{}() takes no arguments ({} given)", own, got) }
        else if matches!(n.name, "replace") && got < lo { format!("replace() takes at least {} positional arguments ({} given)", lo, got) }
        else { let (w, c) = if lo == hi { ("", lo) } else if got < lo { ("at least ", lo) } else { ("at most ", hi) }; format!("{} expected {}{} argument{}, got {}", n.name, w, c, if c == 1 { "" } else { "s" }, got) })
}

fn norm(e: &str) -> String { e.to_ascii_lowercase().replace(['_', ' '], "-") }
fn codec(e: &str) -> Option<&'static str> {
    Some(match norm(e).as_str() { "utf-8" | "utf8" | "u8" => "utf-8", "ascii" | "us-ascii" | "646" => "ascii", "latin-1" | "latin1" | "iso-8859-1" | "iso8859-1" | "l1" | "8859" | "latin" => "latin-1", "utf-16" | "utf16" => "utf-16", "utf-16-le" | "utf-16le" => "utf-16-le", "utf-16-be" | "utf-16be" => "utf-16-be", "utf-32" | "utf32" => "utf-32", "utf-32-le" | "utf-32le" => "utf-32-le", "utf-32-be" | "utf-32be" => "utf-32-be", "utf-8-sig" => "utf-8-sig", _ => return None })
}
fn args(a: &[V], k: &Kw) -> R<(&'static str, &'static str)> {
    let g = |i: usize, n: &str, d: &'static str| -> R<&'static str> { match a.get(i).copied().or(k.get(n)) { Some(v) => sarg(v, n), None => Ok(d) } };
    let e = g(1, "encoding", "utf-8")?; let er = g(2, "errors", "strict")?;
    match codec(e) { Some(c) => Ok((c, er)), None => err(LOOKUPERR, format!("unknown encoding: {}", e)) }
}
pub fn encode(a: &[V], k: &Kw) -> R {
    let (c, er) = args(a, k)?; let s = a[0].un().s(); let mut o: Vec<u8> = vec![];
    match c {
        "utf-8" => o.extend(s.as_bytes()), "utf-8-sig" => { o.extend([0xef, 0xbb, 0xbf]); o.extend(s.as_bytes()) }
        "ascii" | "latin-1" => { let lim = if c == "ascii" { 128 } else { 256 };
            let cs: Vec<char> = s.chars().collect(); let mut i = 0;
            while i < cs.len() { let u = cs[i] as u32; if u < lim { o.push(u as u8); i += 1; continue } let mut j = i; while j < cs.len() && cs[j] as u32 >= lim { j += 1 }
                match er { "ignore" => {} "replace" => o.extend((i..j).map(|_| b'?')), "backslashreplace" => for q in &cs[i..j] { o.extend(crate::strfmt::ascii(&q.to_string()).bytes()) }, "xmlcharrefreplace" => for q in &cs[i..j] { o.extend(format!("&#{};", *q as u32).bytes()) },
                    _ => { let e = if j - i == 1 { format!("character '{}' in position {}", crate::strfmt::ascii(&cs[i].to_string()), i) } else { format!("characters in position {}-{}", i, j - 1) }; return err(UNIENCERR, format!("'{}' codec can't encode {}: ordinal not in range({})", c, e, lim)) } }
                i = j } }
        _ => { let be = c.ends_with("be"); if !c.ends_with('e') { o.extend(if c == "utf-16" { &[0xff, 0xfe][..] } else { &[0xff, 0xfe, 0, 0] }) }
            if c.starts_with("utf-16") { for u in s.encode_utf16() { o.extend(if be { u.to_be_bytes() } else { u.to_le_bytes() }) } } else { for u in s.chars() { o.extend(if be { (u as u32).to_be_bytes() } else { (u as u32).to_le_bytes() }) } } }
    }
    Ok(V::new(K::Bytes(o, false)))
}
pub fn decode(a: &[V], k: &Kw) -> R {
    let (c, er) = args(a, k)?; let b = match a[0].un().k() { Some(K::Bytes(b, _)) => b, _ => return err(TYPEERR, format!("decoding to str: need a bytes-like object, {} found", tname(a[0]))) };
    let fix = |o: &mut String, bad: &[u8]| -> bool { match er { "ignore" => {} "replace" => o.push('\u{fffd}'), "backslashreplace" => for x in bad { o.push_str(&format!("\\x{:02x}", x)) }, _ => return false } true };
    let mut o = String::with_capacity(b.len());
    match c {
        "latin-1" => o.extend(b.iter().map(|x| *x as char)),
        "ascii" => for (i, x) in b.iter().enumerate() { if *x < 128 { o.push(*x as char) } else if !fix(&mut o, &[*x]) { return err(UNIDECERR, format!("'ascii' codec can't decode byte {:#04x} in position {}: ordinal not in range(128)", x, i)) } },
        "utf-8" | "utf-8-sig" => { let b = if c == "utf-8-sig" { b.strip_prefix(&[0xef, 0xbb, 0xbf]).unwrap_or(b) } else { b }; let mut p = 0;
            while p < b.len() { match std::str::from_utf8(&b[p..]) { Ok(s) => { o.push_str(s); break } Err(e) => {
                let v = e.valid_up_to(); o.push_str(std::str::from_utf8(&b[p..p + v]).unwrap()); let at = p + v; let n = e.error_len().unwrap_or(b.len() - at);
                if !fix(&mut o, &b[at..at + n]) { let why = if e.error_len().is_none() { "unexpected end of data" } else if !(0xc2..0xf5).contains(&b[at]) { "invalid start byte" } else { "invalid continuation byte" }; return err(UNIDECERR, if n == 1 { format!("'utf-8' codec can't decode byte {:#04x} in position {}: {}", b[at], at, why) } else { format!("'utf-8' codec can't decode bytes in position {}-{}: {}", at, at + n - 1, why) }) }
                p = at + n } } } }
        _ => { let w = if c.starts_with("utf-16") { 2 } else { 4 }; let mut b = &b[..]; let mut be = c.ends_with("be");
            if !c.ends_with('e') { if w == 2 { if b.starts_with(&[0xff, 0xfe]) { b = &b[2..] } else if b.starts_with(&[0xfe, 0xff]) { b = &b[2..]; be = true } } else if b.starts_with(&[0xff, 0xfe, 0, 0]) { b = &b[4..] } else if b.starts_with(&[0, 0, 0xfe, 0xff]) { b = &b[4..]; be = true } }
            let trunc = b.len() % w != 0;
            if w == 2 { let u = b.chunks_exact(2).map(|x| if be { u16::from_be_bytes([x[0], x[1]]) } else { u16::from_le_bytes([x[0], x[1]]) }); let mut i = 0; for r in char::decode_utf16(u) { match r { Ok(ch) => { i += ch.len_utf16() * 2; o.push(ch) } Err(_) => { if !fix(&mut o, &[]) { return err(UNIDECERR, format!("'{}' codec can't decode bytes in position {}-{}: illegal encoding", c, i, i + 1)) } i += 2 } } } }
            else { for (i, x) in b.chunks_exact(4).enumerate() { let u = if be { u32::from_be_bytes([x[0], x[1], x[2], x[3]]) } else { u32::from_le_bytes([x[0], x[1], x[2], x[3]]) }; match char::from_u32(u) { Some(ch) => o.push(ch), None => if !fix(&mut o, x) { return err(UNIDECERR, format!("'{}' codec can't decode bytes in position {}-{}: code point not in range(0x110000)", c, i * 4, i * 4 + 3)) } } } }
            if trunc && !fix(&mut o, &[]) { return err(UNIDECERR, format!("'{}' codec can't decode byte {:#04x} in position {}: truncated data", c, b[b.len() - 1], b.len() - 1)) } }
    }
    Ok(V::string(o))
}
