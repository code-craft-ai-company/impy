// Embed the prebuilt object runtime and the Python-source standard library.
use std::{env, fs, path::*};
fn walk(d: &Path, root: &Path, o: &mut Vec<(String, PathBuf)>) { for e in fs::read_dir(d).unwrap() { let p = e.unwrap().path(); if p.is_dir() { walk(&p, root, o) } else if p.extension().is_some_and(|x| x == "py") { o.push((p.strip_prefix(root).unwrap().with_extension("").to_str().unwrap().replace('/', "."), p)) } } }
fn main() {
    let root = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap()).join("..").canonicalize().unwrap();
    println!("cargo:rerun-if-env-changed=IMPY_RT"); let rt = env::var("IMPY_RT").map(PathBuf::from).unwrap_or(root.join("runtime/target/wasm32-unknown-unknown/release/impy_rt.wasm"));
    assert!(rt.exists(), "build the runtime first: (cd runtime && cargo build --release)");
    println!("cargo:rustc-env=IMPY_RUNTIME={}", rt.display()); println!("cargo:rerun-if-changed={}", rt.display()); println!("cargo:rerun-if-changed={}", root.join("lib").display());
    let mut l = vec![]; walk(&root.join("lib"), &root.join("lib"), &mut l); l.sort();
    for (_, p) in &l { println!("cargo:rerun-if-changed={}", p.display()) }
    let s: String = l.iter().map(|(n, p)| format!("({:?}, include_str!({:?})),\n", n.strip_suffix(".__init__").unwrap_or(n), p)).collect();
    fs::write(Path::new(&env::var("OUT_DIR").unwrap()).join("lib.rs"), format!("pub static LIB: &[(&str, &str)] = &[{}];", s)).unwrap();
}
