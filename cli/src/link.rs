//! Combine the prebuilt object runtime with freshly generated functions, on top of Loup's host ABI.
use crate::gen::*;
use std::collections::HashMap;
use wasm_encoder::reencode::{Reencode, RoundtripReencoder};
use wasm_encoder::*;
use wasm_encoder::Instruction as I;
use wasmparser::{ExternalKind, Parser, Payload, TypeRef};

pub static RUNTIME: &[u8] = include_bytes!(env!("IMPY_RUNTIME"));
const EXT: ValType = ValType::Ref(RefType::EXTERNREF);
const I32: ValType = ValType::I32; const I64: ValType = ValType::I64;
/// Loup host functions used by the shims.
const HOST: &[(&str, &str, &[ValType], &[ValType])] = &[
    ("loup_value", "string_from_data", &[I32, I32], &[EXT]), ("loup_value", "method_dispatch", &[EXT, EXT, EXT], &[EXT]), ("loup_value", "option_none", &[], &[EXT]),
    ("loup_value", "tuple_new_1", &[EXT], &[EXT]), ("loup_value", "box_int", &[I64], &[EXT]), ("loup_value", "unbox_int", &[EXT], &[I64]), ("loup_value", "render_str", &[EXT], &[EXT]),
    ("loup_value", "enum_discriminant", &[EXT], &[I32]), ("loup_value", "enum_destructure", &[EXT, I32], &[EXT]),
    ("loup_capability", "io.print", &[EXT], &[]), ("loup_capability", "io.eprintln", &[EXT], &[]), ("loup_capability", "fs.read_text", &[EXT], &[EXT]), ("loup_capability", "fs.write_text", &[EXT, EXT], &[EXT]),
    ("loup_capability", "fs.exists", &[EXT], &[I32]), ("loup_value", "list_get", &[EXT, I64], &[EXT]), ("loup_value", "int_parse", &[EXT], &[EXT]), ("loup_capability", "fs.delete", &[EXT], &[EXT]), ("loup_capability", "proc.env", &[EXT], &[EXT]), ("loup_capability", "time.clock_ns", &[I64], &[I64]), ("loup_capability", "time.sleep_ns", &[I64], &[I64]), ("loup_capability", "proc.exit", &[EXT], &[]),
];
fn host(n: &str) -> u32 { HOST.iter().position(|h| h.1 == n).unwrap() as u32 }
struct Shift(u32);
impl Reencode for Shift { type Error = std::convert::Infallible; fn function_index(&mut self, f: u32) -> Result<u32, reencode::Error<Self::Error>> { Ok(f + self.0) } }

pub struct Info { pub pages: u32, pub table: u32, pub exports: HashMap<String, u32> }
pub fn info() -> Info {
    let mut i = Info { pages: 0, table: 0, exports: HashMap::new() }; let n = HOST.len() as u32;
    for p in Parser::new(0).parse_all(RUNTIME) { match p.unwrap() {
        Payload::MemorySection(m) => for m in m { i.pages = m.unwrap().initial as u32 },
        Payload::TableSection(t) => for t in t { i.table = t.unwrap().ty.initial as u32 },
        Payload::ExportSection(e) => for e in e { let e = e.unwrap(); if e.kind == ExternalKind::Func { i.exports.insert(e.name.into(), e.index + n); } },
        _ => {}
    } }
    i
}
pub fn link(p: &Prog, table: &[u8], main: u32, argv: u32) -> Vec<u8> {
    let nh = HOST.len() as u32; let mut re = Shift(nh);
    let (mut types, mut funcs, mut tables, mut globals, mut elems, mut code, mut data) = (TypeSection::new(), FunctionSection::new(), TableSection::new(), GlobalSection::new(), ElementSection::new(), CodeSection::new(), DataSection::new());
    let mut imports = ImportSection::new(); let mut shims: Vec<(String, u32)> = vec![]; let mut sigs: Vec<wasmparser::FuncType> = vec![]; let mut nfun = 0; let mut nglob = 0; let mut started = false;
    let ncode = p.codes.len() as u32; let _ = RoundtripReencoder;
    let stream = p.sbase + p.nslots * 8;
    let pages = (stream as u64 + table.len() as u64).div_ceil(65536);
    for pl in Parser::new(0).parse_all(RUNTIME) { match pl.unwrap() {
        Payload::TypeSection(t) => { for f in t.clone().into_iter_err_on_gc_types() { sigs.push(f.unwrap()) } re.parse_type_section(&mut types, t).unwrap() }
        Payload::ImportSection(s) => for i in s { let i = i.unwrap(); assert_eq!(i.module, "impy_host"); if let TypeRef::Func(t) = i.ty { shims.push((i.name.into(), t)); funcs.function(t); } },
        Payload::FunctionSection(s) => { nfun = s.count(); re.parse_function_section(&mut funcs, s).unwrap() }
        Payload::TableSection(t) => for t in t { let t = t.unwrap().ty; tables.table(TableType { element_type: RefType::FUNCREF, minimum: t.initial + ncode as u64, maximum: None, table64: false, shared: false }); },
        Payload::GlobalSection(g) => { nglob = g.count(); re.parse_global_section(&mut globals, g).unwrap() }
        Payload::ElementSection(e) => re.parse_element_section(&mut elems, e).unwrap(),
        Payload::DataSection(d) => re.parse_data_section(&mut data, d).unwrap(),
        Payload::CodeSectionStart { .. } => {}
        Payload::CodeSectionEntry(b) => {
            if !started { started = true; let g = (nglob, nglob + 1, nglob + 2); for (n, t) in &shims { code.function(&shim(n, sigs[*t as usize].params().len() as u32, g)); } }
            re.parse_function_body(&mut code, b).unwrap()
        }
        _ => {}
    } }
    let mut nt = types.len(); let mut ty = |types: &mut TypeSection, a: &[ValType], r: &[ValType]| { types.ty().function(a.iter().copied(), r.iter().copied()); nt += 1; nt - 1 };
    for (m, n, a, r) in HOST { let t = ty(&mut types, a, r); imports.import(m, n, EntityType::Function(t)); }
    imports.import("loup_env", "memory", MemoryType { minimum: pages, maximum: None, memory64: false, shared: false, page_size_log2: None });
    // exception + stash globals
    let ext = |g: &mut GlobalSection| { g.global(GlobalType { val_type: EXT, mutable: true, shared: false }, &ConstExpr::ref_null(HeapType::EXTERN)); };
    ext(&mut globals); globals.global(GlobalType { val_type: I32, mutable: true, shared: false }, &ConstExpr::i32_const(0)); ext(&mut globals);
    let user = nh + shims.len() as u32 + nfun;
    let tu = ty(&mut types, &[I32, I64, I32], &[I64]); let te = ty(&mut types, &[], &[EXT]); let ts = ty(&mut types, &[], &[]);
    for c in &p.codes { funcs.function(tu); code.function(c.func.as_ref().unwrap()); }
    elems.active(Some(0), &ConstExpr::i32_const(p.tbase as i32), Elements::Functions((user..user + ncode).collect::<Vec<_>>().into()));
    funcs.function(te); funcs.function(ts);
    let mut f = Function::new([]); let rt = |n: &str| I::Call(p.rt[n]); let st = |s: u32| MemArg { offset: (p.sbase + s * 8) as u64, align: 3, memory_index: 0 };
    for i in [I::I32Const(p.sbase as i32), I::I32Const(p.nslots as i32), rt("rt_init"), I::I32Const(stream as i32), rt("rt_load"), I::I32Const(0), I::I64Load(st(argv)), I::I32Const(0), I::I64Load(st(main)), rt("rt_main"), I::RefNull(HeapType::EXTERN), I::End] { f.instruction(&i); }
    code.function(&f); let mut f = Function::new([]); f.instruction(&I::End); code.function(&f);
    data.active(0, &ConstExpr::i32_const(stream as i32), table.iter().copied());
    let mut ex = ExportSection::new();
    ex.export("_start", ExportKind::Func, user + ncode + 1).export("__loup_entry_main", ExportKind::Func, user + ncode).export("__loup_exception", ExportKind::Global, nglob).export("__loup_exception_active", ExportKind::Global, nglob + 1);
    let mut names = NameSection::new(); let mut nm = NameMap::new(); for (i, c) in p.codes.iter().enumerate() { if let Some((_, Const::Str(s, _))) = p.consts.iter().find(|x| x.0 == c.qual) { nm.append(user + i as u32, s); } } names.functions(&nm);
    let mut m = wasm_encoder::Module::new();
    m.section(&types).section(&imports).section(&funcs).section(&tables).section(&globals).section(&ex).section(&elems).section(&code).section(&data).section(&names);
    m.finish()
}
/// Bodies for the runtime's `impy_host` imports. g = (exception, active, stash) globals.
fn shim(name: &str, np: u32, g: (u32, u32, u32)) -> Function {
    let mut f = Function::new([(2, I32), (1, EXT)]); let (l0, l1, le) = (np, np + 1, np + 2);
    let c = |n: &str| I::Call(host(n)); let lg = I::LocalGet; let str = |f: &mut Function, p: u32, n: u32| { f.instruction(&lg(p)).instruction(&lg(n)).instruction(&I::Call(host("string_from_data"))); };
    let lit = |f: &mut Function, s: &[u8]| { // build a short ASCII method name on the shadow stack-free scratch at address 16
        for (i, b) in s.iter().enumerate() { f.instruction(&I::I32Const(16 + i as i32)).instruction(&I::I32Const(*b as i32)).instruction(&I::I32Store8(MemArg { offset: 0, align: 0, memory_index: 0 })); }
        f.instruction(&I::I32Const(16)).instruction(&I::I32Const(s.len() as i32)).instruction(&I::Call(host("string_from_data"))); };
    let length = |f: &mut Function| { f.instruction(&I::GlobalGet(g.2)); lit(f, b"byteLength"); f.instruction(&c("option_none")).instruction(&c("method_dispatch")).instruction(&c("unbox_int")).instruction(&I::I32WrapI64); };
    // on a host exception: stash its text, clear the flag and return -1
    let guard = |f: &mut Function| { f.instruction(&I::GlobalGet(g.1)).instruction(&I::If(BlockType::Empty)).instruction(&I::I32Const(0)).instruction(&I::GlobalSet(g.1)).instruction(&I::GlobalGet(g.0)).instruction(&c("render_str")).instruction(&I::GlobalSet(g.2)).instruction(&I::I32Const(-1)).instruction(&I::Return).instruction(&I::End); };
    let clear = |f: &mut Function| { f.instruction(&I::I32Const(0)).instruction(&I::GlobalSet(g.1)); };
    match name {
        "h_print" => { str(&mut f, 0, 1); f.instruction(&c("io.print")); clear(&mut f) }
        "h_eprint" => { // eprintln adds a newline, so drop ours
            f.instruction(&lg(1)).instruction(&I::If(BlockType::Empty)).instruction(&lg(1)).instruction(&lg(0)).instruction(&lg(1)).instruction(&I::I32Add).instruction(&I::I32Const(1)).instruction(&I::I32Sub).instruction(&I::I32Load8U(MemArg { offset: 0, align: 0, memory_index: 0 })).instruction(&I::I32Const(10)).instruction(&I::I32Eq).instruction(&I::I32Sub).instruction(&I::LocalSet(1)).instruction(&I::End);
            str(&mut f, 0, 1); f.instruction(&c("io.eprintln")); clear(&mut f) }
        "h_read" => { str(&mut f, 0, 1); f.instruction(&c("fs.read_text")).instruction(&I::GlobalSet(g.2)); guard(&mut f); length(&mut f) }
        "h_error" => length(&mut f),
        "h_copy" => {
            length(&mut f); f.instruction(&I::LocalSet(l1)); lit(&mut f, b"byteAt"); f.instruction(&I::LocalSet(le));
            f.instruction(&I::Block(BlockType::Empty)).instruction(&I::Loop(BlockType::Empty)).instruction(&lg(l0)).instruction(&lg(l1)).instruction(&I::I32GeS).instruction(&I::BrIf(1));
            f.instruction(&lg(0)).instruction(&lg(l0)).instruction(&I::I32Add).instruction(&I::GlobalGet(g.2)).instruction(&lg(le)).instruction(&lg(l0)).instruction(&I::I64ExtendI32U).instruction(&c("box_int")).instruction(&c("tuple_new_1")).instruction(&c("method_dispatch")).instruction(&c("unbox_int")).instruction(&I::I32WrapI64).instruction(&I::I32Store8(MemArg { offset: 0, align: 0, memory_index: 0 }));
            f.instruction(&lg(l0)).instruction(&I::I32Const(1)).instruction(&I::I32Add).instruction(&I::LocalSet(l0)).instruction(&I::Br(0)).instruction(&I::End).instruction(&I::End);
        }
        "h_write" => { str(&mut f, 0, 1); str(&mut f, 2, 3); f.instruction(&c("fs.write_text")).instruction(&I::Drop); guard(&mut f); f.instruction(&I::I32Const(0)); }
        // Text packed 7 bytes to a decimal word: Loup can only hand strings over one byte per call, integers eight.
        "h_packed" => { str(&mut f, 0, 1); f.instruction(&c("fs.read_text")).instruction(&I::GlobalSet(g.2)); guard(&mut f);
            f.instruction(&I::GlobalGet(g.2)); lit(&mut f, b"split"); lit(&mut f, b" "); f.instruction(&c("tuple_new_1")).instruction(&c("method_dispatch")).instruction(&I::GlobalSet(g.2)); guard(&mut f);
            f.instruction(&I::GlobalGet(g.2)).instruction(&I::I64Const(0)).instruction(&c("list_get")).instruction(&c("int_parse")).instruction(&c("unbox_int")).instruction(&I::I32WrapI64); }
        "h_unpack" => {
            f.instruction(&I::Block(BlockType::Empty)).instruction(&I::Loop(BlockType::Empty)).instruction(&lg(l0)).instruction(&lg(1)).instruction(&I::I32GeS).instruction(&I::BrIf(1));
            f.instruction(&lg(0)).instruction(&I::GlobalGet(g.2)).instruction(&lg(l0)).instruction(&I::I32Const(1)).instruction(&I::I32Add).instruction(&I::LocalTee(l0)).instruction(&I::I64ExtendI32U).instruction(&c("list_get")).instruction(&c("int_parse")).instruction(&c("unbox_int")).instruction(&I::I64Store(MemArg { offset: 0, align: 0, memory_index: 0 }));
            f.instruction(&lg(0)).instruction(&I::I32Const(7)).instruction(&I::I32Add).instruction(&I::LocalSet(0)).instruction(&I::Br(0)).instruction(&I::End).instruction(&I::End);
        }
        "h_remove" => { str(&mut f, 0, 1); f.instruction(&c("fs.delete")).instruction(&I::Drop); guard(&mut f); f.instruction(&I::I32Const(0)); }
        "h_exists" => { str(&mut f, 0, 1); f.instruction(&c("fs.exists")); clear(&mut f) }
        "h_env" => { str(&mut f, 0, 1); f.instruction(&c("proc.env")).instruction(&I::LocalSet(le)); guard(&mut f); f.instruction(&lg(le)).instruction(&c("enum_discriminant")).instruction(&I::I32Const(SOME)).instruction(&I::I32Ne).instruction(&I::If(BlockType::Empty)).instruction(&I::I32Const(-1)).instruction(&I::Return).instruction(&I::End).instruction(&lg(le)).instruction(&I::I32Const(0)).instruction(&c("enum_destructure")).instruction(&I::GlobalSet(g.2)); length(&mut f) }
        "h_clock" => { f.instruction(&lg(0)).instruction(&c("time.clock_ns")); }
        "h_sleep" => { f.instruction(&lg(0)).instruction(&c("time.sleep_ns")); }
        "h_exit" => { f.instruction(&lg(0)).instruction(&c("box_int")).instruction(&c("proc.exit")); }
        n => panic!("no shim for {}", n),
    }
    f.instruction(&I::End); f
}
const SOME: i32 = 0;
/// Serialise constants, code objects and modules for `rt_load`.
pub fn table(p: &Prog, mods: &[&'static crate::gen::Module]) -> Vec<u8> {
    let base = p.sbase + p.nslots * 8;
    let mut w: Vec<u8> = vec![]; let mut blobs: Vec<(usize, Vec<u8>)> = vec![]; let u = |w: &mut Vec<u8>, v: u32| w.extend(v.to_le_bytes());
    u(&mut w, p.consts.len() as u32);
    for (ix, c) in &p.consts {
        u(&mut w, *ix);
        let mut blob = |w: &mut Vec<u8>, tag: u32, b: Vec<u8>| { u(w, tag); u(w, b.len() as u32); blobs.push((w.len(), b)); u(w, 0) };
        match c {
            Const::Str(s, i) => blob(&mut w, !*i as u32, s.as_bytes().to_vec()), Const::Bytes(b) => blob(&mut w, 2, b.clone()), Const::Big(s) => blob(&mut w, 3, s.as_bytes().to_vec()),
            Const::Complex(a, b) => blob(&mut w, 4, [a.to_le_bytes(), b.to_le_bytes()].concat()), Const::Builtin(s) => blob(&mut w, 8, s.as_bytes().to_vec()),
            Const::Tuple(l, set) => { u(&mut w, 5 + *set as u32); u(&mut w, l.len() as u32); for i in l { match i { Item::Imm(v) => { u(&mut w, *v as u32); u(&mut w, (*v >> 32) as u32) } Item::Slot(s) => { u(&mut w, *s); u(&mut w, u32::MAX) } } } }
            Const::Module(i) => { let m = mods[*i]; let g = |c: Const| p.cmap[&c]; u(&mut w, 7); u(&mut w, 0); u(&mut w, g(Const::Str(m.name.clone(), true))); u(&mut w, g(Const::Str(m.path.clone(), true))); u(&mut w, m.code); u(&mut w, m.base); u(&mut w, g(Const::Tuple(m.names.iter().map(|n| Item::Slot(g(Const::Str(n.clone(), true)))).collect(), false))) }
        }
    }
    u(&mut w, p.codes.len() as u32);
    for (i, c) in p.codes.iter().enumerate() { for v in [p.tbase + i as u32, c.nslots, c.npos, c.nposonly, c.nkw, c.flags, c.line, c.params.len() as u32, c.name, c.qual, c.file, c.doc.unwrap_or(u32::MAX)] { u(&mut w, v) } for v in &c.params { u(&mut w, *v) } }
    for (at, b) in blobs { let a = base + w.len() as u32; w[at..at + 4].copy_from_slice(&a.to_le_bytes()); w.extend(b) }
    w
}
