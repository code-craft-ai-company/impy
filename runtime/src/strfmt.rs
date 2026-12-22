//! str methods, format specs and %-formatting.
use crate::classes::*;
use crate::dict::Dict;
use crate::ops::*;
use crate::value::*;
use crate::{err, intern};
use num_bigint::BigInt;
use num_traits::Signed;

fn st(a: &[V]) -> &'static Str { match a[0].k() { Some(K::Str(s)) => s, _ => panic!("str method on non-str") } }
fn s(a: &[V]) -> &'static str { a[0].s() }
fn list(it: impl Iterator<Item = String>) -> R { Ok(V::list(it.map(V::string).collect())) }
/// Byte offset of a character index.
fn off(t: &Str, i: usize) -> usize { if t.ascii { i.min(t.s.len()) } else { t.s.char_indices().nth(i).map_or(t.s.len(), |x| x.0) } }
fn chr_ix(t: &Str, b: usize) -> usize { if t.ascii { b } else { t.s[..b].chars().count() } }
fn bounds(a: &[V]) -> R<Option<(usize, usize)>> {
    let t = st(a); let n = t.n as i64;
    let f = |v: Option<&V>, d: i64| -> R<i64> { match v { Some(v) if *v != NONE => { let i = index(*v)?; Ok(if i < 0 { (i + n).max(0) } else { i }) } _ => Ok(d) } };
    let (lo, hi) = (f(a.get(2), 0)?, f(a.get(3), n)?.min(n));
    Ok(if lo > hi || lo > n { None } else { Some((off(t, lo as usize), off(t, hi as usize))) })
}
fn find(a: &[V], rev: bool) -> R<i64> {
    let sub = sarg(a[1], "find() argument")?;
    Ok(match bounds(a)? { None => -1, Some((lo, hi)) => { let h = &s(a)[lo..hi]; match if rev { h.rfind(sub) } else { h.find(sub) } { Some(p) => chr_ix(st(a), p + lo) as i64, None => -1 } } })
}
fn affix(a: &[V], f: fn(&str, &str) -> bool, n: &str) -> R {
    let b = bounds(a)?; let h = match b { Some((l, h)) => &s(a)[l..h], None => return Ok(FALSE) };
    if let Some(K::Tuple(t)) = a[1].k() { for x in t.iter() { if f(h, sarg(*x, n)?) { return Ok(TRUE) } } return Ok(FALSE) }
    match a[1].un().as_str() { Some(p) => Ok(V::b(f(h, p))), None => err(TYPEERR, format!("{} first arg must be str or a tuple of str, not {}", n, tname(a[1]))) }
}
fn strip(a: &[V], l: bool, r: bool) -> R {
    let mut t = s(a);
    match a.get(1).copied().filter(|v| *v != NONE) {
        None => { if l { t = t.trim_start() } if r { t = t.trim_end() } }
        Some(c) => { let cs: Vec<char> = sarg(c, "strip arg")?.chars().collect(); if l { t = t.trim_start_matches(&cs[..]) } if r { t = t.trim_end_matches(&cs[..]) } }
    }
    Ok(if t.len() == s(a).len() { a[0] } else { V::str(t) })
}
fn split(a: &[V], k: &Kw, rev: bool) -> R {
    let sep = a.get(1).copied().or(k.get("sep")).unwrap_or(NONE); if sep != NONE && sep.un().as_str().is_none() { return err(TYPEERR, format!("must be str or None, not {}", tname(sep))) }
    let max = match a.get(2).copied().or(k.get("maxsplit")) { Some(v) => index(v)?, None => -1 };
    let t = s(a);
    if sep == NONE {
        if max < 0 { return list(t.split_whitespace().map(|x| x.to_string())) }
        let mut o = vec![]; let mut r = if rev { t.trim_end() } else { t.trim_start() };
        while !r.is_empty() && (o.len() as i64) < max {
            if rev { match r.rfind(char::is_whitespace) { Some(i) => { let c = r[i..].chars().next().unwrap().len_utf8(); o.push(r[i + c..].to_string()); r = r[..i].trim_end() } None => { break } } }
            else { match r.find(char::is_whitespace) { Some(i) => { o.push(r[..i].to_string()); r = r[i..].trim_start() } None => { break } } }
        }
        if !r.is_empty() { o.push(if rev { r.to_string() } else { r.to_string() }) }
        if rev { o.reverse() }
        return list(o.into_iter());
    }
    let sp = sarg(sep, "separator")?;
    if sp.is_empty() { return err(VALUEERR, "empty separator".into()) }
    if max < 0 { return list(t.split(sp).map(|x| x.to_string())) }
    if rev { let mut v: Vec<String> = t.rsplitn(max as usize + 1, sp).map(|x| x.to_string()).collect(); v.reverse(); list(v.into_iter()) } else { list(t.splitn(max as usize + 1, sp).map(|x| x.to_string())) }
}
fn just(a: &[V], m: char) -> R { let c = match a.get(2) { Some(c) => sarg(*c, "fill")?.chars().next().unwrap_or(' '), None => ' ' }; Ok(V::string(pad(s(a), index(a[1])?.max(0) as usize, c, m))) }
fn pad(t: &str, w: usize, c: char, al: char) -> String {
    let n = t.chars().count(); if n >= w { return t.into() } let p = w - n;
    let (l, r) = match al { '<' => (0, p), '>' => (p, 0), _ => (p / 2, p - p / 2) };
    let f = |k: usize| std::iter::repeat(c).take(k).collect::<String>();
    f(l) + t + &f(r)
}
fn all(a: &[V], f: impl Fn(char) -> bool) -> R { Ok(V::b(!s(a).is_empty() && s(a).chars().all(f))) }
fn title(t: &str) -> String { let mut p = false; let mut o = String::new(); for c in t.chars() { if c.is_alphabetic() { if p { o.extend(c.to_lowercase()) } else { o.extend(c.to_uppercase()) } p = true } else { o.push(c); p = false } } o }
fn is_ident(t: &str) -> bool { let mut c = t.chars(); c.next().map_or(false, |x| x == '_' || x.is_alphabetic()) && c.all(|x| x == '_' || x.is_alphanumeric()) }

pub const STR_METHODS: &[(u32, &str, NFn)] = &[
    (STR, "upper", |a, _| Ok(V::string(s(a).to_uppercase()))), (STR, "lower", |a, _| Ok(V::string(s(a).to_lowercase()))), (STR, "casefold", |a, _| Ok(V::string(s(a).to_lowercase().replace('ß', "ss")))), (STR, "title", |a, _| Ok(V::string(title(s(a))))),
    (STR, "capitalize", |a, _| { let mut c = s(a).chars(); Ok(V::string(match c.next() { Some(x) => x.to_uppercase().collect::<String>() + &c.as_str().to_lowercase(), None => String::new() })) }),
    (STR, "swapcase", |a, _| Ok(V::string(s(a).chars().flat_map(|c| if c.is_uppercase() { c.to_lowercase().collect::<Vec<_>>() } else { c.to_uppercase().collect() }).collect()))),
    (STR, "strip", |a, _| strip(a, true, true)), (STR, "lstrip", |a, _| strip(a, true, false)), (STR, "rstrip", |a, _| strip(a, false, true)), (STR, "split", |a, k| split(a, k, false)), (STR, "rsplit", |a, k| split(a, k, true)),
    (STR, "splitlines", |a, k| { let keep = match a.get(1).copied().or(k.get("keepends")) { Some(v) => truth(v)?, None => false }; let mut o = vec![]; let t = s(a); let b = t.as_bytes(); let (mut i, mut st) = (0, 0); while i < b.len() { if b[i] == b'\n' || b[i] == b'\r' { let e = i; i += if b[i] == b'\r' && b.get(i + 1) == Some(&b'\n') { 2 } else { 1 }; o.push(t[st..if keep { i } else { e }].to_string()); st = i } else { i += 1 } } if st < t.len() { o.push(t[st..].to_string()) } list(o.into_iter()) }),
    (STR, "join", |a, _| { if iter(a[1]).is_err() && exc_is(TYPEERR) { return err(TYPEERR, "can only join an iterable".into()) } let mut o = String::new(); for (i, x) in to_vec(a[1])?.into_iter().enumerate() { if i > 0 { o.push_str(s(a)) } match x.un().as_str() { Some(t) => o.push_str(t), None => return err(TYPEERR, format!("sequence item {}: expected str instance, {} found", i, tname(x))) } } Ok(V::string(o)) }),
    (STR, "replace", |a, k| { nargs("replace", a, 3, 4)?; let (p, q) = (sarg(a[1], "replace() argument 1")?, sarg(a[2], "replace() argument 2")?); let n = match a.get(3).copied().or(k.get("count")) { Some(v) => index(v)?, None => -1 }; Ok(V::string(if n < 0 { s(a).replace(p, q) } else { s(a).replacen(p, q, n as usize) })) }),
    (STR, "find", |a, _| find(a, false).map(V::int)), (STR, "rfind", |a, _| find(a, true).map(V::int)), (STR, "index", |a, _| match find(a, false)? { -1 => err(VALUEERR, "substring not found".into()), i => Ok(V::int(i)) }), (STR, "rindex", |a, _| match find(a, true)? { -1 => err(VALUEERR, "substring not found".into()), i => Ok(V::int(i)) }),
    (STR, "count", |a, _| { let p = sarg(a[1], "count() argument")?; Ok(V::int(match bounds(a)? { None => 0, Some((l, h)) => if p.is_empty() { s(a)[l..h].chars().count() + 1 } else { s(a)[l..h].matches(p).count() } } as i64)) }),
    (STR, "startswith", |a, _| affix(a, |h, p| h.starts_with(p), "startswith")), (STR, "endswith", |a, _| affix(a, |h, p| h.ends_with(p), "endswith")),
    (STR, "removeprefix", |a, _| Ok(V::str(s(a).strip_prefix(sarg(a[1], "argument")?).unwrap_or(s(a))))), (STR, "removesuffix", |a, _| Ok(V::str(s(a).strip_suffix(sarg(a[1], "argument")?).unwrap_or(s(a))))),
    (STR, "partition", |a, _| { let p = sarg(a[1], "separator")?; if p.is_empty() { return err(VALUEERR, "empty separator".into()) } Ok(V::tuple(match s(a).split_once(p) { Some((x, y)) => vec![V::str(x), a[1], V::str(y)], None => vec![a[0], intern(""), intern("")] })) }),
    (STR, "rpartition", |a, _| { let p = sarg(a[1], "separator")?; if p.is_empty() { return err(VALUEERR, "empty separator".into()) } Ok(V::tuple(match s(a).rsplit_once(p) { Some((x, y)) => vec![V::str(x), a[1], V::str(y)], None => vec![intern(""), intern(""), a[0]] })) }),
    (STR, "ljust", |a, _| just(a, '<')), (STR, "rjust", |a, _| just(a, '>')), (STR, "center", |a, _| { let w = index(a[1])?.max(0) as usize; let c = match a.get(2) { Some(c) => sarg(*c, "fill")?.chars().next().unwrap_or(' '), None => ' ' }; let n = st(a).n as usize; if n >= w { return Ok(a[0]) } let p = w - n; let l = p / 2 + (p & w & 1); let f = |k: usize| std::iter::repeat(c).take(k).collect::<String>(); Ok(V::string(f(l) + s(a) + &f(p - l))) }),
    (STR, "zfill", |a, _| { let w = index(a[1])?.max(0) as usize; let t = s(a); let (g, b) = if t.starts_with(['+', '-']) { t.split_at(1) } else { ("", t) }; let n = t.chars().count(); Ok(V::string(if n >= w { t.into() } else { format!("{}{}{}", g, "0".repeat(w - n), b) })) }),
    (STR, "expandtabs", |a, k| { let n = match a.get(1).copied().or(k.get("tabsize")) { Some(v) => index(v)?.max(0) as usize, None => 8 }; let mut o = String::new(); let mut c = 0; for x in s(a).chars() { match x { '\t' => { if n > 0 { let p = n - c % n; o.push_str(&" ".repeat(p)); c += p } } '\n' | '\r' => { o.push(x); c = 0 } _ => { o.push(x); c += 1 } } } Ok(V::string(o)) }),
    (STR, "isdigit", |a, _| all(a, |c| c.is_ascii_digit() || c.is_numeric() && !c.is_alphabetic() && c.to_digit(10).is_none() && matches!(c as u32, 0xb2 | 0xb3 | 0xb9 | 0x660..=0x669 | 0x2070..=0x2089))), (STR, "isdecimal", |a, _| all(a, |c| c.is_ascii_digit() || matches!(c as u32, 0x660..=0x669))), (STR, "isnumeric", |a, _| all(a, char::is_numeric)),
    (STR, "isalpha", |a, _| all(a, char::is_alphabetic)), (STR, "isalnum", |a, _| all(a, char::is_alphanumeric)), (STR, "isspace", |a, _| all(a, char::is_whitespace)), (STR, "isascii", |a, _| Ok(V::b(s(a).is_ascii()))), (STR, "isprintable", |a, _| Ok(V::b(s(a).chars().all(|c| !c.is_control())))), (STR, "isidentifier", |a, _| Ok(V::b(is_ident(s(a))))),
    (STR, "isupper", |a, _| Ok(V::b(s(a).chars().any(char::is_uppercase) && !s(a).chars().any(char::is_lowercase)))), (STR, "islower", |a, _| Ok(V::b(s(a).chars().any(char::is_lowercase) && !s(a).chars().any(char::is_uppercase)))), (STR, "istitle", |a, _| Ok(V::b(s(a).chars().any(char::is_alphabetic) && title(s(a)) == s(a)))),
    (STR, "encode", |a, k| crate::more::encode(a, k)),
    (STR, "format", |a, k| format_str(s(a), &a[1..], k)), (STR, "format_map", |a, _| { let ks = to_vec(a[1])?; let mut vs = vec![]; for q in &ks { vs.push(getitem(a[1], *q)?) } format_str(s(a), &[], &Kw { names: &ks, vals: &vs }) }),
    (STR, "maketrans", |a, _| { let mut d = Dict::new(); if a.len() == 1 { for (k, v) in a[0].as_dict().map(|d| d.items()).unwrap_or_default() { d.set(match k.as_str() { Some(c) => V::int32(c.chars().next().map_or(0, |c| c as i32)), None => k }, v)? } } else { for (x, y) in sarg(a[0], "maketrans arg")?.chars().zip(sarg(a[1], "maketrans arg")?.chars()) { d.set(V::int32(x as i32), V::int32(y as i32))? } if let Some(z) = a.get(2) { for c in z.s().chars() { d.set(V::int32(c as i32), NONE)? } } } Ok(V::dict(d)) }),
    (STR, "translate", |a, _| { let mut o = String::new(); for c in s(a).chars() { let k = V::int32(c as i32); let v = match a[1].un().as_dict() { Some(d) => d.get(k)?, None => Some(getitem(a[1], k)?) }; match v { None => o.push(c), Some(NONE) => {} Some(v) => match v.as_str() { Some(t) => o.push_str(t), None => o.push(char::from_u32(index(v)? as u32).unwrap_or('?')) } } } Ok(V::string(o)) }),
];

// ---------------------------------------------------------------- format()

struct Spec { fill: char, align: char, sign: char, alt: bool, z: bool, width: usize, comma: char, prec: Option<usize>, ty: char }
fn parse_spec(sp: &str) -> R<Spec> {
    let c: Vec<char> = sp.chars().collect(); let mut i = 0;
    let mut o = Spec { fill: ' ', align: '\0', sign: '-', alt: false, z: false, width: 0, comma: '\0', prec: None, ty: '\0' };
    let al = |x: Option<&char>| matches!(x, Some('<' | '>' | '^' | '='));
    if al(c.get(1)) { o.fill = c[0]; o.align = c[1]; i = 2 } else if al(c.first()) { o.align = c[0]; i = 1 }
    if let Some(&x @ ('+' | '-' | ' ')) = c.get(i) { o.sign = x; i += 1 }
    if c.get(i) == Some(&'z') { o.z = true; i += 1 }
    if c.get(i) == Some(&'#') { o.alt = true; i += 1 }
    if c.get(i) == Some(&'0') { if o.align == '\0' { o.fill = '0'; o.align = '=' } i += 1 }
    while let Some(d) = c.get(i).and_then(|x| x.to_digit(10)) { o.width = o.width * 10 + d as usize; i += 1 }
    if let Some(&x @ (',' | '_')) = c.get(i) { o.comma = x; i += 1 }
    if c.get(i) == Some(&'.') { i += 1; let mut p = None; while let Some(d) = c.get(i).and_then(|x| x.to_digit(10)) { p = Some(p.unwrap_or(0) * 10 + d as usize); i += 1 } if p.is_none() { return err(VALUEERR, "Format specifier missing precision".into()) } o.prec = p }
    if let Some(&x) = c.get(i) { o.ty = x; i += 1 }
    if i < c.len() { return err(VALUEERR, format!("Invalid format specifier '{}'", sp)) }
    Ok(o)
}
fn group(d: &str, c: char, n: usize) -> String { let b: Vec<char> = d.chars().collect(); let mut o = String::new(); for (i, x) in b.iter().enumerate() { if i > 0 && (b.len() - i) % n == 0 { o.push(c) } o.push(*x) } o }
fn finish(sp: &Spec, sign: &str, pre: &str, body: &str, dal: char) -> String {
    let al = if sp.align == '\0' { dal } else { sp.align };
    let n = sign.len() + pre.len() + body.chars().count();
    if al == '=' && n < sp.width {
        if sp.fill == '0' && sp.comma != '\0' {
            let (ip, fp) = match body.find(|c: char| !c.is_ascii_digit() && c != sp.comma) { Some(i) => body.split_at(i), None => (body, "") };
            let mut dg: String = ip.chars().filter(|c| *c != sp.comma).collect();
            let want = sp.width - sign.len() - pre.len() - fp.len();
            loop { let g = group(&dg, sp.comma, 3); if g.len() >= want { return format!("{}{}{}{}", sign, pre, g, fp) } dg.insert(0, '0') }
        }
        return format!("{}{}{}{}", sign, pre, std::iter::repeat(sp.fill).take(sp.width - n).collect::<String>(), body);
    }
    pad(&format!("{}{}{}", sign, pre, body), sp.width, sp.fill, if al == '=' { '>' } else { al })
}
pub fn fixed(f: f64, p: usize) -> String { format!("{:.*}", p, f) }
fn expo(f: f64, p: usize, alt: bool) -> String { let t = format!("{:.*e}", p, f); let (m, e) = t.split_once('e').unwrap(); let e: i32 = e.parse().unwrap(); format!("{}{}e{}{:02}", m, if alt && p == 0 { "." } else { "" }, if e < 0 { '-' } else { '+' }, e.abs()) }
fn general(f: f64, p: usize, alt: bool) -> String {
    let p = p.max(1);
    if f == 0.0 { return if alt { format!("0.{}", "0".repeat(p - 1)) } else { "0".into() } }
    let x = format!("{:.*e}", p - 1, f); let e: i32 = x.split_once('e').unwrap().1.parse().unwrap();
    let strip = |s: String| if alt || !s.contains('.') { s } else { s.trim_end_matches('0').trim_end_matches('.').to_string() };
    if e < -4 || e >= p as i32 { let t = expo(f, p - 1, alt); let (m, r) = t.split_once('e').unwrap(); format!("{}e{}", strip(m.into()), r) } else { strip(format!("{:.*}", (p as i32 - 1 - e).max(0) as usize, f)) }
}
fn fmt_float(f: f64, sp: &Spec) -> R<String> {
    let neg = f.is_sign_negative() && !f.is_nan(); let a = f.abs();
    let mut body = if !f.is_finite() { let t = if f.is_nan() { "nan" } else { "inf" }; let t = if sp.ty.is_uppercase() { t.to_uppercase() } else { t.to_string() }; if sp.ty == '%' { t + "%" } else { t } } else { match sp.ty {
        'f' | 'F' => fixed(a, sp.prec.unwrap_or(6)), 'e' => expo(a, sp.prec.unwrap_or(6), sp.alt), 'E' => expo(a, sp.prec.unwrap_or(6), sp.alt).to_uppercase(),
        'g' | 'n' => general(a, sp.prec.unwrap_or(6), sp.alt), 'G' => general(a, sp.prec.unwrap_or(6), sp.alt).to_uppercase(), '%' => fixed(a * 100.0, sp.prec.unwrap_or(6)) + "%",
        '\0' => match sp.prec { None => frepr(a), Some(p) => { let g = general(a, p, false); if !g.contains(['.', 'e']) { if g.len() >= p.max(1) + 0 && a >= 10f64.powi(p as i32) { g } else { g + ".0" } } else { g } } },
        c => return err(VALUEERR, format!("Unknown format code '{}' for object of type 'float'", c)) } };
    let neg = neg && !(sp.z && body.chars().all(|c| matches!(c, '0' | '.' | '%')));
    if sp.comma != '\0' { let i = body.find(|c: char| !c.is_ascii_digit()).unwrap_or(body.len()); if i > 0 { body = group(&body[..i], sp.comma, 3) + &body[i..] } }
    Ok(finish(sp, if neg { "-" } else if sp.sign == '-' { "" } else if sp.sign == '+' { "+" } else { " " }, "", &body, '>'))
}
pub fn to_base(b: &BigInt, r: u32) -> String { b.abs().to_str_radix(r) }
fn fmt_int(v: V, sp: &Spec) -> R<String> {
    let b = v.as_big().unwrap();
    if matches!(sp.ty, 'e' | 'E' | 'f' | 'F' | 'g' | 'G' | '%') { return fmt_float(v.as_f64().unwrap(), sp) }
    if sp.prec.is_some() { return err(VALUEERR, "Precision not allowed in integer format specifier".into()) }
    let (body, pre, g) = match sp.ty {
        '\0' | 'd' | 'n' => (to_base(&b, 10), "", 3), 'x' => (to_base(&b, 16), "0x", 4), 'X' => (to_base(&b, 16).to_uppercase(), "0X", 4), 'o' => (to_base(&b, 8), "0o", 4), 'b' => (to_base(&b, 2), "0b", 4),
        'c' => return Ok(pad(&char::from_u32(index(v)? as u32).unwrap_or('?').to_string(), sp.width, sp.fill, if sp.align == '\0' { '<' } else { sp.align })),
        c => return err(VALUEERR, format!("Unknown format code '{}' for object of type 'int'", c)) };
    let body = if sp.comma != '\0' { group(&body, sp.comma, g) } else { body };
    Ok(finish(sp, if b.is_negative() { "-" } else if sp.sign == '-' { "" } else if sp.sign == '+' { "+" } else { " " }, if sp.alt { pre } else { "" }, &body, '>'))
}
pub fn format_builtin(v: V, spec: &str) -> R {
    if spec.is_empty() { return vstr(v) }
    if v.is_f() { return fmt_float(v.fl(), &parse_spec(spec)?).map(V::string) }
    if v.as_big().is_some() { let sp = parse_spec(spec)?; if v.is_bool() && sp.ty == '\0' && sp.comma == '\0' && false { return vstr(v) } return fmt_int(v, &sp).map(V::string) }
    if let Some(t) = v.as_str() {
        let sp = parse_spec(spec)?;
        if sp.ty != 's' && sp.ty != '\0' { return err(VALUEERR, format!("Unknown format code '{}' for object of type 'str'", sp.ty)) }
        if sp.align == '=' && sp.fill != '0' { return err(VALUEERR, "'=' alignment not allowed in string format specifier".into()) }
        let t: String = match sp.prec { Some(p) => t.chars().take(p).collect(), None => t.into() };
        return Ok(V::string(pad(&t, sp.width, sp.fill, if sp.align == '\0' || sp.align == '=' { '<' } else { sp.align })));
    }
    if let Some(K::Complex(a, b)) = v.k() { let mut sp = parse_spec(spec)?; let w = sp.width; sp.width = 0; let x = fmt_float(*a, &sp)?; sp.sign = '+'; let y = fmt_float(*b, &sp)?; return Ok(V::string(pad(&format!("{}{}j", x, y), w, sp.fill, if sp.align == '\0' { '>' } else { sp.align }))) }
    err(TYPEERR, format!("unsupported format string passed to {}.__format__", tname(v)))
}
pub fn format(v: V, spec: V) -> R {
    if v.as_inst().is_some() || v.as_class().is_some() {
        if let Some(r) = dunder(v, "__format__", &[spec]) { return r }
        if spec.s().is_empty() { return vstr(v) }
        if v.un() != v { return format_builtin(v.un(), spec.s()) }
    }
    format_builtin(v, spec.s())
}
pub fn convert(v: V, c: u32) -> R { match c { 1 => vstr(v), 2 => Ok(V::string(repr(v)?)), 3 => Ok(V::string(ascii(&repr(v)?))), _ => Ok(v) } }
pub fn ascii(t: &str) -> String { t.chars().map(|c| { let u = c as u32; if u < 128 { c.to_string() } else if u < 256 { format!("\\x{:02x}", u) } else if u < 65536 { format!("\\u{:04x}", u) } else { format!("\\U{:08x}", u) } }).collect() }

fn format_str(f: &str, a: &[V], k: &Kw) -> R { let mut auto = 0; format_rec(f, a, k, &mut auto, 0).map(V::string) }
fn format_rec(f: &str, a: &[V], k: &Kw, auto: &mut i64, depth: u32) -> R<String> {
    if depth > 2 { return err(VALUEERR, "Max string recursion exceeded".into()) }
    let c: Vec<char> = f.chars().collect(); let mut o = String::new(); let mut i = 0;
    while i < c.len() {
        match c[i] {
            '{' if c.get(i + 1) == Some(&'{') => { o.push('{'); i += 2 } '}' if c.get(i + 1) == Some(&'}') => { o.push('}'); i += 2 }
            '}' => return err(VALUEERR, "Single '}' encountered in format string".into()),
            '{' => {
                let mut d = 1; let mut j = i + 1; while j < c.len() { match c[j] { '{' => d += 1, '}' => { d -= 1; if d == 0 { break } } _ => {} } j += 1 }
                if d > 0 { return err(VALUEERR, if j == i + 1 { "Single '{' encountered in format string" } else { "expected '}' before end of string" }.into()) }
                let field: String = c[i + 1..j].iter().collect(); i = j + 1;
                let mut br = 0; let cut = field.char_indices().find(|(_, c)| { match c { '[' => br += 1, ']' => br -= 1, _ => {} } br == 0 && matches!(c, ':' | '!') }).map(|x| x.0).unwrap_or(field.len());
                let (name, rest) = field.split_at(cut);
                let (conv, spec) = if let Some(r) = rest.strip_prefix('!') { (r.chars().next().unwrap_or(' '), r.get(1..).unwrap_or("").strip_prefix(':').unwrap_or("")) } else { (' ', rest.strip_prefix(':').unwrap_or("")) };
                let e = name.find(['.', '[']).unwrap_or(name.len()); let (base, mut path) = name.split_at(e);
                let mut v = if base.is_empty() { if *auto < 0 { return err(VALUEERR, "cannot switch from manual field specification to automatic field numbering".into()) } *auto += 1; match a.get(*auto as usize - 1) { Some(v) => *v, None => return err(INDEXERR, format!("Replacement index {} out of range for positional args tuple", *auto - 1)) } }
                    else if let Ok(n) = base.parse::<usize>() { if *auto > 0 { return err(VALUEERR, "cannot switch from automatic field numbering to manual field specification".into()) } *auto = -1; match a.get(n) { Some(v) => *v, None => return err(INDEXERR, format!("Replacement index {} out of range for positional args tuple", n)) } }
                    else { match k.get(base) { Some(v) => v, None => return key_err(intern(base)) } };
                while !path.is_empty() {
                    if let Some(r) = path.strip_prefix('.') { let e = r.find(['.', '[']).unwrap_or(r.len()); v = getattrs(v, &r[..e])?; path = &r[e..] }
                    else { let r = &path[1..]; let e = match r.find(']') { Some(e) => e, None => return err(VALUEERR, "Missing ']' in format string".into()) }; v = getitem(v, match r[..e].parse::<i64>() { Ok(n) => V::int(n), _ => intern(&r[..e]) })?; path = &r[e + 1..] }
                }
                let v = convert(v, match conv { 's' => 1, 'r' => 2, 'a' => 3, ' ' => 0, x => return err(VALUEERR, format!("Unknown conversion specifier {}", x)) })?;
                let sp = if spec.contains('{') { format_rec(spec, a, k, auto, depth + 1)? } else { spec.into() };
                o.push_str(format(v, V::string(sp))?.un().s());
            }
            x => { o.push(x); i += 1 }
        }
    }
    Ok(o)
}
pub fn percent(f: &str, arg: V) -> R {
    let tup = matches!(arg.k(), Some(K::Tuple(_))); let args: Vec<V> = if tup { arg.seq().unwrap().to_vec() } else { vec![arg] };
    let c: Vec<char> = f.chars().collect(); let mut o = String::new(); let (mut i, mut n) = (0, 0); let mut mapped = false;
    let nx = |n: &mut usize| -> R { *n += 1; match args.get(*n - 1) { Some(v) => Ok(*v), None => err(TYPEERR, format!("not enough arguments for format string (got {})", args.len())) } };
    while i < c.len() {
        if c[i] != '%' { o.push(c[i]); i += 1; continue }
        let start = i; i += 1; let mut m = NULL; let mut key = String::new();
        if c.get(i) == Some(&'(') { let e = i + c[i..].iter().position(|x| *x == ')').unwrap_or(0); key = c[i + 1..e].iter().collect(); if arg.as_str().is_some() || tup || !(arg.un().as_dict().is_some() || arg.as_inst().is_some_and(|i| lookups(i.cls, "__getitem__").is_some())) { return err(TYPEERR, format!("format requires a mapping, not {}", tname(arg))) } m = getitem(arg, V::str(&key))?; i = e + 1; mapped = true }
        let place = |n: usize| if !key.is_empty() { format!("format argument '{}'", key) } else if tup { format!("format argument {}", n) } else { "format argument".to_string() };
        let mut sp = Spec { fill: ' ', align: '>', sign: '-', alt: false, z: false, width: 0, comma: '\0', prec: None, ty: '\0' };
        while let Some(x) = c.get(i) { match x { '-' => sp.align = '<', '+' => sp.sign = '+', ' ' => if sp.sign != '+' { sp.sign = ' ' }, '0' => if sp.align != '<' { sp.fill = '0'; sp.align = '=' }, '#' => sp.alt = true, _ => break } i += 1 }
        let star = |n: &mut usize| -> R<i64> { let v = nx(n)?; if v.as_big().is_none() { return err(TYPEERR, format!("{}: * requires int, not {}", place(*n), tname(v))) } index(v) };
        if c.get(i) == Some(&'*') { let w = star(&mut n)?; if w < 0 { sp.align = '<' } sp.width = w.unsigned_abs() as usize; i += 1 } else { while let Some(d) = c.get(i).and_then(|x| x.to_digit(10)) { sp.width = sp.width * 10 + d as usize; i += 1 } }
        if c.get(i) == Some(&'.') { i += 1; if c.get(i) == Some(&'*') { sp.prec = Some(star(&mut n)?.max(0) as usize); i += 1 } else { let mut p = 0; while let Some(d) = c.get(i).and_then(|x| x.to_digit(10)) { p = p * 10 + d as usize; i += 1 } sp.prec = Some(p) } }
        while matches!(c.get(i), Some('l' | 'h' | 'L')) { i += 1 }
        let t = match c.get(i) { Some(t) => *t, None => return err(VALUEERR, format!("stray % at position {}", start)) }; i += 1;
        if t == '%' { o.push('%'); continue }
        if !"srabdiuxXofFeEgGc".contains(t) { return err(VALUEERR, format!("unsupported format %{} at position {}", t, start)) }
        let v = if m.null() { nx(&mut n)? } else { m };
        let need = |w: &str| err(TYPEERR, format!("{}: %{} requires {}, not {}", place(n), t, w, tname(v)));
        match t {
            's' | 'r' | 'a' | 'b' => { let mut x = convert(v, match t { 's' | 'b' => 1, 'r' => 2, _ => 3 })?.s().to_string(); if let Some(p) = sp.prec { x = x.chars().take(p).collect() } o.push_str(&pad(&x, sp.width, ' ', if sp.align == '<' { '<' } else { '>' })) }
            'd' | 'i' | 'u' | 'x' | 'X' | 'o' => {
                let dec = matches!(t, 'd' | 'i' | 'u'); let v = if v.as_big().is_some() { v } else if v.un().is_f() && dec { construct(INT, &[v], &Kw::NONE)? } else if let Some(r) = dunder(v, "__index__", &[]) { r? } else if let Some(r) = if dec { dunder(v, "__int__", &[]) } else { None } { r? } else { return need(if dec { "a real number" } else { "an integer" }) };
                sp.ty = if dec { 'd' } else { t }; let p = sp.prec.take(); let mut x = fmt_int(v, &sp)?;
                if let Some(p) = p { let b = v.as_big().unwrap(); let d = to_base(&b, match t { 'x' | 'X' => 16, 'o' => 8, _ => 10 }); if d.len() < p { let w = std::mem::replace(&mut sp.width, 0); x = fmt_int(v, &sp)?; let at = x.find(|c: char| c.is_ascii_hexdigit()).unwrap_or(0) + if sp.alt && t != 'd' { 2 } else { 0 }; x.insert_str(at, &"0".repeat(p - d.len())); x = pad(&x, w, ' ', if sp.align == '<' { '<' } else { '>' }) } }
                o.push_str(&x)
            }
            'f' | 'F' | 'e' | 'E' | 'g' | 'G' => { sp.ty = t; let f = match v.as_f64() { Some(f) => f, None => match dunder(v, "__float__", &[]) { Some(r) => r?.as_f64().unwrap_or(f64::NAN), None => return need("a real number") } }; o.push_str(&fmt_float(f, &sp)?) }
            _ => { let bad = |w: String| err(TYPEERR, format!("{}: %c requires an integer or a unicode character, not {}", place(n), w)); let x = match v.un().as_str() { Some(s) if s.chars().count() == 1 => s.into(), Some(s) => return bad(format!("a string of length {}", s.chars().count())), None => { if v.as_big().is_none() { return bad(tname(v).into()) } match u32::try_from(index(v)?).ok().and_then(char::from_u32) { Some(c) => c.to_string(), None => return err(OVERFLOW, "%c arg not in range(0x110000)".into()) } } }; o.push_str(&pad(&x, sp.width, ' ', if sp.align == '<' { '<' } else { '>' })) }
        }
    }
    if !mapped && n < args.len() && (tup || arg.un().as_dict().is_none()) { return err(TYPEERR, format!("not all arguments converted during string formatting (required {}, got {})", n, args.len())) }
    Ok(V::string(o))
}
