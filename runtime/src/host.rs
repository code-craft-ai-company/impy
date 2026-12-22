//! Host access. These imports are satisfied by shims the linker synthesises on
//! top of Loup's `loup_capability` / `loup_value` ABI (see cli/src/link.rs).
#[link(wasm_import_module = "impy_host")]
extern "C" {
    fn h_print(p: *const u8, n: usize);
    fn h_eprint(p: *const u8, n: usize);
    fn h_read(p: *const u8, n: usize) -> i32;
    fn h_error() -> i32;
    fn h_copy(dst: *mut u8);
    fn h_write(p: *const u8, n: usize, d: *const u8, m: usize) -> i32;
    fn h_packed(p: *const u8, n: usize) -> i32;
    fn h_unpack(dst: *mut u8, words: i32);
    fn h_remove(p: *const u8, n: usize) -> i32;
    fn h_exists(p: *const u8, n: usize) -> i32;
    fn h_env(p: *const u8, n: usize) -> i32;
    fn h_clock(which: i64) -> i64;
    fn h_sleep(ns: i64) -> i64;
    fn h_exit(code: i64);
}
static mut BUF: String = String::new();
static mut LINES: Option<(String, usize)> = None;

#[allow(static_mut_refs)] fn buf() -> &'static mut String { unsafe { &mut BUF } }
pub fn out(s: &str) { let b = buf(); b.push_str(s); if b.len() > 8192 { flush() } }
pub fn flush() { let b = buf(); if !b.is_empty() { unsafe { h_print(b.as_ptr(), b.len()) } b.clear() } }
pub fn eprint(s: &str) { flush(); unsafe { h_eprint(s.as_ptr(), s.len()) } }
fn take(n: i32) -> Vec<u8> { let mut v = vec![0u8; n as usize]; unsafe { h_copy(v.as_mut_ptr()) } v }
fn error() -> String { String::from_utf8_lossy(&take(unsafe { h_error() })).into_owned() }
pub fn read(p: &str) -> Result<Vec<u8>, String> { flush(); let n = unsafe { h_read(p.as_ptr(), p.len()) }; if n < 0 { Err(error()) } else { Ok(take(n)) } }
/// Read a file holding `length word word ...`, each word seven bytes little-endian in decimal.
pub fn read_packed(p: &str) -> Result<Vec<u8>, String> {
    let n = unsafe { h_packed(p.as_ptr(), p.len()) }; if n < 0 { return Err(error()) }
    let words = (n as usize).div_ceil(7); let mut v = vec![0u8; words * 7 + 8];
    unsafe { h_unpack(v.as_mut_ptr(), words as i32) } v.truncate(n as usize); Ok(v)
}
pub fn write(p: &str, d: &str) -> Result<(), String> { if unsafe { h_write(p.as_ptr(), p.len(), d.as_ptr(), d.len()) } < 0 { Err(error()) } else { Ok(()) } }
pub fn remove(p: &str) -> Result<(), String> { if unsafe { h_remove(p.as_ptr(), p.len()) } < 0 { Err(error()) } else { Ok(()) } }
pub fn exists(p: &str) -> bool { unsafe { h_exists(p.as_ptr(), p.len()) != 0 } }
pub fn env(p: &str) -> Option<String> { let n = unsafe { h_env(p.as_ptr(), p.len()) }; if n < 0 { None } else { String::from_utf8(take(n)).ok() } }
pub fn clock(w: i64) -> i64 { unsafe { h_clock(w) } }
pub fn sleep(ns: i64) { unsafe { h_sleep(ns); } }
pub fn exit(c: i64) -> ! { flush(); unsafe { h_exit(c) } core::arch::wasm32::unreachable() }
/// stdin is only readable as a whole through Loup, so read it once and slice it.
#[allow(static_mut_refs)]
pub fn read_line() -> Option<String> {
    let l = unsafe { &mut LINES };
    if l.is_none() { *l = Some((read("/dev/fd/3").or_else(|_| read("/dev/stdin")).map(|b| String::from_utf8_lossy(&b).into_owned()).unwrap_or_default(), 0)) }
    let (s, i) = l.as_mut().unwrap();
    if *i >= s.len() { return None }
    let r = &s[*i..]; let e = r.find('\n').unwrap_or(r.len()); let mut o = r[..e].trim_end_matches('\r').to_string(); if e < r.len() { o.push('\n') } *i += e + 1; Some(o)
}
