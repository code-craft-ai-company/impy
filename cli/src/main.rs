//! `impy`: compile Python-syntax Doom scripts to WebAssembly in memory and run them on Loup.
mod gen; mod ir; mod link; mod scope; mod syntax;
use gen::*;
use ruff_text_size::TextRange;
use scope::{Import, Scopes};
use std::collections::{HashMap, HashSet};
use std::io::Write;
use std::os::unix::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{exit, Command, Stdio};
include!(concat!(env!("OUT_DIR"), "/lib.rs"));

/// Names the native runtime puts in `builtins`; tests/builtins.py checks this list.
const BUILTINS: &str = include_str!("builtins.txt");

struct Src { name: String, file: String, src: &'static str, body: &'static [ruff_python_ast::Stmt], scopes: Scopes, pkg: bool }
fn lines(s: &str) -> Vec<u32> { std::iter::once(0).chain(s.bytes().enumerate().filter(|x| x.1 == b'\n').map(|x| x.0 as u32 + 1)).collect() }
fn report(file: &str, src: &str, r: TextRange, msg: &str) -> String {
    let at = u32::from(r.start()).min(src.len() as u32); let l = lines(src); let n = l.partition_point(|x| *x <= at); let st = l[n - 1] as usize; let text = src[st..].lines().next().unwrap_or("");
    let t = text.trim_start(); let col = (at as usize - st).saturating_sub(text.len() - t.len()); let w = usize::from(r.len()).clamp(1, t.len().saturating_sub(col).max(1));
    format!("  File \"{}\", line {}\n    {}\n    {}{}\nSyntaxError: {}\n", file, n, t, " ".repeat(t.get(..col).map_or(col, |x| x.chars().count())), "^".repeat(w), msg)
}
fn load(name: &str, file: &str, src: String, pkg: bool) -> Result<Src, String> {
    let src: &'static str = Box::leak(src.replace("\r\n", "\n").trim_start_matches('\u{feff}').to_string().into_boxed_str());
    let body = syntax::parse(src).map_err(|mut e| { e.sort_by_key(|e| e.range.start()); report(file, src, e[0].range, &e[0].msg) })?;
    let mut scopes = scope::analyze(body);
    scopes.errors.sort_by_key(|e| e.0.start()); if let Some((r, m)) = scopes.errors.first() { return Err(report(file, src, *r, m)) }
    Ok(Src { name: name.into(), file: file.into(), src, body, scopes, pkg })
}
fn find(name: &str, dirs: &[PathBuf]) -> Option<(String, String, bool)> {
    let rel = name.replace('.', "/");
    for d in dirs { for (p, pkg) in [(d.join(&rel).join("__init__.py"), true), (d.join(format!("{}.py", rel)), false)] { if let Ok(s) = std::fs::read(&p).map_err(|_| ()).and_then(|b| decode(b).map_err(|_| ())) { return Some((p.display().to_string(), s, pkg)) } }
        if d.join(&rel).is_dir() && std::fs::read_dir(d.join(&rel)).is_ok_and(|mut r| r.any(|e| e.is_ok_and(|e| e.path().extension().is_some_and(|x| x == "py")))) { return Some((d.join(&rel).display().to_string(), String::new(), true)) } }
    LIB.iter().find(|l| l.0 == name).map(|l| (format!("<impy>/{}.py", rel), l.1.to_string(), LIB.iter().any(|m| m.0.strip_prefix(name).is_some_and(|r| r.starts_with('.')))))
}
struct Options { path: Vec<PathBuf>, preload: Vec<String>, abs: bool }
fn compile(main: Src, argv: &[String], opt: &Options) -> Result<Vec<u8>, String> {
    let mut dirs = vec![Path::new(&main.file).parent().unwrap_or(Path::new("")).to_path_buf()]; dirs.extend(opt.path.iter().cloned());
    let bl = load("_builtins", "", LIB.iter().find(|l| l.0 == "_builtins").map_or("", |l| l.1).into(), false)?;
    let libnames: HashSet<String> = bl.scopes.module_names().into_iter().filter(|n| !n.starts_with('_')).collect();
    let builtins: HashSet<String> = BUILTINS.split_whitespace().map(|s| s.to_string()).collect();
    let mut srcs = vec![main]; let mut seen: HashSet<String> = HashSet::new(); let mut i = 0; let mut extra = opt.preload.clone();
    while i < srcs.len() {
        let mut want = std::mem::take(&mut extra); let s = &srcs[i]; let pkg = package(s);
        for im in &s.scopes.imports { match im { Import::Module(m) => want.push(m.clone()), Import::From(l, m, names) => if let Some(m) = resolve(&pkg, *l, m) { for n in names { want.push(format!("{}.{}", m, n)) } want.push(m) } } }
        want.extend(s.scopes.needs.iter().map(|s| s.to_string()));
        if s.scopes.s.iter().any(|x| x.uses.iter().any(|u| libnames.contains(u))) { want.push("_builtins".into()) }
        for w in want {
            if w.contains('*') { continue }
            let parts: Vec<&str> = w.split('.').collect();
            for k in 1..=parts.len() { let n = parts[..k].join("."); if n == "builtins" || n == "_rt" || !seen.insert(n.clone()) { continue } if let Some((f, s, pkg)) = find(&n, &dirs) { srcs.push(load(&n, &f, s, pkg)?) } }
        }
        i += 1;
    }
    let inf = link::info();
    let mut p = Prog { consts: vec![], cmap: HashMap::new(), nslots: 0, codes: vec![], sbase: inf.pages * 65536, rt: inf.exports, builtins, libnames, tbase: inf.table };
    let mut mods: Vec<&'static Module> = vec![];
    for (i, s) in srcs.into_iter().enumerate() {
        let names = s.scopes.module_names(); let base = p.nslots; p.nslots += names.len() as u32;
        let path = if opt.abs && !s.file.starts_with('<') { std::path::absolute(&s.file).map_or(s.file.clone(), |p| p.display().to_string()) } else { s.file.clone() };
        for n in [&s.name, &path] { p.str(n); } let t = names.iter().map(|n| Item::Slot(p.str(n))).collect(); p.cnst(Const::Tuple(t, false));
        let slot = p.cnst(Const::Module(i)); let package = package(&s);
        let future_ann = s.scopes.imports.iter().any(|i| matches!(i, Import::From(0, m, n) if m == "__future__" && n.iter().any(|x| x == "annotations")));
        mods.push(Box::leak(Box::new(Module { name: s.name, file: s.file, path, lines: lines(s.src), src: s.src, body: s.body, scopes: s.scopes, base, names, code: 0, slot, package, future_ann })));
    }
    let mut done: Vec<&'static Module> = vec![];
    for m in mods { let code = Gen::module(&mut p, m); let mut m2 = Module { name: m.name.clone(), file: m.file.clone(), path: m.path.clone(), src: m.src, body: m.body, scopes: scope::empty(), base: m.base, names: m.names.clone(), code, slot: m.slot, lines: vec![], package: String::new(), future_ann: false }; m2.code = code; done.push(Box::leak(Box::new(m2))) }
    let av = argv.iter().map(|a| Item::Slot(p.cnst(Const::Str(a.clone(), false)))).collect(); let av = p.cnst(Const::Tuple(av, false));
    let mn = p.str("__main__");
    let t = link::table(&p, &done);
    Ok(link::link(&p, &t, mn, av))
}
/// Source bytes to text, honouring a PEP 263 `coding:` comment on the first two lines.
fn decode(b: Vec<u8>) -> Result<String, String> {
    let mut enc = String::from("utf-8");
    for l in b.split(|c| *c == b'\n').take(2) {
        let l = String::from_utf8_lossy(l.strip_prefix(b"\xef\xbb\xbf").unwrap_or(l)).trim_start_matches([' ', '\t', '\x0c']).to_string();
        if let Some(c) = l.strip_prefix('#') {
            if let Some(i) = c.match_indices("coding").map(|x| x.0 + 6).find(|i| c[*i..].starts_with([':', '='])) { let n: String = c[i + 1..].trim_start_matches([' ', '\t']).chars().take_while(|c| c.is_ascii_alphanumeric() || "-_.".contains(*c)).collect(); if !n.is_empty() { enc = n.to_lowercase().replace('_', "-"); break } }
        } else if !l.trim().is_empty() { break }
    }
    match enc.as_str() {
        "latin-1" | "iso-8859-1" | "latin1" | "iso8859-1" | "l1" => Ok(b.iter().map(|c| *c as char).collect()),
        "ascii" | "us-ascii" if !b.is_ascii() => Err("'ascii' codec can't decode the source".into()),
        "utf-8" | "utf8" | "ascii" | "us-ascii" | "utf-8-sig" | "u8" => String::from_utf8(b).map_err(|e| format!("(unicode error) 'utf-8' codec can't decode byte at position {}", e.utf8_error().valid_up_to())),
        e if e.starts_with("utf-8-") => String::from_utf8(b).map_err(|_| "(unicode error) source is not UTF-8".into()),
        e => Err(format!("unknown encoding: {}", e)),
    }
}
fn package(s: &Src) -> String { if s.pkg { s.name.clone() } else { s.name.rsplit_once('.').map_or(String::new(), |x| x.0.into()) } }

fn launcher() -> PathBuf {
    if let Some(p) = std::env::var_os("IMPY_LOUP") { return p.into() }
    let mut c: Vec<PathBuf> = std::env::var_os("PATH").map(|p| std::env::split_paths(&p).collect()).unwrap_or_default(); if let Some(h) = std::env::var_os("HOME") { c.push(Path::new(&h).join(".loup/bin")) }
    c.into_iter().map(|d| d.join("loup-launcher")).find(|p| p.is_file()).unwrap_or_else(|| { eprintln!("impy: loup-launcher not found. Install Loup, put it on PATH, or set IMPY_LOUP=/path/to/loup-launcher"); exit(127) })
}
fn run(wasm: Vec<u8>) -> ! {
    let mut c = Command::new(launcher()); c.args(["--run-bare", "/dev/stdin"]).stdin(Stdio::piped());
    // the module arrives on stdin, so the script's own stdin moves to fd 3
    let own = unsafe { libc::fcntl(0, libc::F_DUPFD, 10) }; unsafe { c.pre_exec(move || {
        #[cfg(target_os = "linux")] libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGKILL); // no orphan if impy itself is killed
        if own >= 0 { libc::dup2(own, 3); } Ok(()) }); }
    let mut ch = c.spawn().unwrap_or_else(|e| { eprintln!("impy: cannot start loup-launcher: {}", e); exit(127) });
    let _ = ch.stdin.take().unwrap().write_all(&wasm);
    let st = ch.wait().unwrap(); use std::os::unix::process::ExitStatusExt; exit(st.code().unwrap_or(128 + st.signal().unwrap_or(0)))
}
const USAGE: &str = "usage: impy [run] <script.py|-c CODE|-> [args...]\n       impy build <script.py> -o <module.wasm>\n       impy check <script.py>...\noptions: -p <dir>  add a module search directory\n         -m <mod>  also compile a module that is only imported dynamically\n";
fn main() {
    // deep expression nesting needs room
    let t = std::thread::Builder::new().stack_size(512 << 20).spawn(real_main).unwrap(); if t.join().is_err() { exit(70) }
}
fn real_main() {
    let mut a: Vec<String> = std::env::args().skip(1).collect(); let mut opt = Options { path: vec![], preload: vec![], abs: false };
    let cmd = match a.first().map(|s| s.as_str()) { Some(c @ ("run" | "build" | "check")) => { let c = c.to_string(); a.remove(0); c } Some("--version" | "-V") => { println!("Impy {} (Python 3.15 syntax)", env!("CARGO_PKG_VERSION")); return } None | Some("-h" | "--help") => { print!("{}", USAGE); return } _ => "run".into() };
    while a.len() > 1 && (a[0] == "-p" || a[0] == "-m") { let v = a.remove(1); if a.remove(0) == "-p" { opt.path.push(v.into()) } else { opt.preload.push(v) } }
    let fail = |m: String| -> ! { eprint!("{}", m); exit(1) };
    let read = |f: &str| { let b = std::fs::read(f).unwrap_or_else(|e| { eprintln!("impy: can't open file '{}': {}", f, e); exit(2) }); decode(b).unwrap_or_else(|m| { eprintln!("  File \"{}\"\nSyntaxError: {}", f, m); exit(1) }) };
    if a.is_empty() { fail(USAGE.into()) }
    match cmd.as_str() {
        "check" => { let mut bad = false; if a[0] == "--verdicts" { for f in &a[1..] { let r = std::fs::read(f).map_err(|e| e.to_string()).and_then(decode).and_then(|s| load("__main__", f, s, false).map(|_| ())); println!("{}", r.map_or_else(|m| m.lines().last().unwrap_or("error").to_string(), |_| "ok".into())) } return } for f in &a { if let Err(m) = load("__main__", f, read(f), false) { eprint!("{}", m); bad = true } } exit(bad as i32) }
        "build" => { let i = a.iter().position(|x| x == "-o").unwrap_or_else(|| fail(USAGE.into())); if i + 1 >= a.len() { fail(USAGE.into()) } let o = a.remove(i + 1); a.remove(i); if a.is_empty() { fail(USAGE.into()) } let w = load("__main__", &a[0], read(&a[0]), false).and_then(|s| compile(s, &a, &opt)).unwrap_or_else(|m| fail(m)); std::fs::write(&o, w).unwrap_or_else(|e| { eprintln!("impy: {}: {}", o, e); exit(2) }) }
        _ => {
            let (file, src) = match a[0].as_str() { "-c" => { if a.len() < 2 { fail(USAGE.into()) } a.remove(0); let s = std::mem::replace(&mut a[0], "-c".into()); ("<string>".to_string(), s) } "-" => { let mut s = String::new(); let _ = std::io::Read::read_to_string(&mut std::io::stdin(), &mut s); ("<stdin>".into(), s) } f => (f.to_string(), read(f)) };
            opt.abs = true; run(load("__main__", &file, src, false).and_then(|s| compile(s, &a, &opt)).unwrap_or_else(|m| fail(m)))
        }
    }
}
