//! Python AST to IR.
use crate::ir::*;
use crate::scope::*;
use ruff_python_ast::*;
use ruff_text_size::{Ranged, TextRange};
use std::collections::{HashMap, HashSet};
use wasm_encoder::{BlockType, Instruction as I, MemArg, ValType};

pub const NONE: u64 = 2; pub const FALSE: u64 = 6; pub const TRUE: u64 = 7; pub const ELLIPSIS: u64 = 14; pub const TAG: u64 = 0xFFFE << 48;
#[derive(Clone, PartialEq, Eq, Hash)]
pub enum Const { Str(String, bool), Bytes(Vec<u8>), Big(String), Complex(u64, u64), Tuple(Vec<Item>, bool), Builtin(String), Module(usize) }
#[derive(Clone, Copy, PartialEq, Eq, Hash)]
pub enum Item { Imm(u64), Slot(u32) }
pub struct CodeInfo { pub name: u32, pub qual: u32, pub file: u32, pub doc: Option<u32>, pub params: Vec<u32>, pub nslots: u32, pub npos: u32, pub nposonly: u32, pub nkw: u32, pub flags: u32, pub line: u32, pub func: Option<wasm_encoder::Function> }
pub struct Module { pub name: String, pub file: String, pub path: String, pub src: &'static str, pub body: &'static [Stmt], pub scopes: Scopes, pub base: u32, pub names: Vec<String>, pub code: u32, pub slot: u32, pub lines: Vec<u32>, pub package: String, pub future_ann: bool }

/// State shared by all modules of one program.
pub struct Prog { pub consts: Vec<(u32, Const)>, pub cmap: HashMap<Const, u32>, pub nslots: u32, pub codes: Vec<CodeInfo>, pub sbase: u32, pub rt: HashMap<String, u32>, pub builtins: HashSet<String>, pub libnames: HashSet<String>, pub tbase: u32 }
impl Prog {
    pub fn cnst(&mut self, c: Const) -> u32 { if let Some(i) = self.cmap.get(&c) { return *i } let i = self.nslots; self.nslots += 1; self.cmap.insert(c.clone(), i); self.consts.push((i, c)); i }
    pub fn str(&mut self, s: &str) -> u32 { self.cnst(Const::Str(s.into(), true)) }
}
#[derive(Clone, Copy)]
enum Opd { Imm(u64), Static(u32), Slot(u32) }
#[derive(Clone)]
enum Unw { Loop(Label, Label), Finally(&'static [Stmt]), With(u32, bool), Handler(u32), Unbind(String), Plain }
struct F { ops: Vec<Op>, nl: u32, scope: usize, host: usize, tsp: u32, max: u32, slots: HashMap<(usize, String), u32>, handler: Label, unw: Vec<Unw>, hs: Vec<Label>, line: u32, gen: bool, agen: bool, code: u32, bound: HashSet<String>, compiled: HashMap<usize, u32> }
pub struct Gen<'p> { pub p: &'p mut Prog, pub m: &'p Module, f: F }
type E = &'static Expr;

fn ma(off: u32) -> MemArg { MemArg { offset: off as u64, align: 3, memory_index: 0 } }
fn binop_code(o: Operator) -> u32 { match o { Operator::Add => 0, Operator::Sub => 1, Operator::Mult => 2, Operator::MatMult => 3, Operator::Div => 4, Operator::Mod => 5, Operator::Pow => 6, Operator::LShift => 7, Operator::RShift => 8, Operator::BitOr => 9, Operator::BitXor => 10, Operator::BitAnd => 11, Operator::FloorDiv => 12 } }
fn cmp_code(o: CmpOp) -> u32 { match o { CmpOp::Eq => 0, CmpOp::NotEq => 1, CmpOp::Lt => 2, CmpOp::LtE => 3, CmpOp::Gt => 4, CmpOp::GtE => 5, CmpOp::Is => 6, CmpOp::IsNot => 7, CmpOp::In => 8, CmpOp::NotIn => 9 } }
pub fn cleandoc(s: &str) -> String {
    let l: Vec<String> = s.split('\n').map(|x| x.replace('\t', "        ")).collect();
    let ind = l[1..].iter().filter(|x| !x.trim().is_empty()).map(|x| x.len() - x.trim_start_matches(' ').len()).min().unwrap_or(0);
    let mut o = vec![l[0].trim_start_matches(' ').to_string()]; for x in &l[1..] { o.push(x.get(ind..).unwrap_or("").to_string()) } o.join("\n")
}
fn doc(b: &'static [Stmt]) -> Option<String> { match b.first() { Some(Stmt::Expr(e)) => e.value.as_string_literal_expr().map(|s| cleandoc(s.value.to_str())), _ => None } }
fn no_star(a: &Arguments) -> bool { !a.args.iter().any(|x| x.is_starred_expr()) && a.keywords.iter().all(|k| k.arg.is_some()) }

impl<'p> Gen<'p> {
    pub fn module(p: &'p mut Prog, m: &'p Module) -> u32 {
        let mut g = Gen { p, m, f: F::new(0, 0) };
        let d = doc(m.body);
        g.unit(0, "<module>", "<module>", 0, (0, 0, 0), vec![], d, |g| {
            if let Some(d) = doc(m.body) { if g.m.names.iter().any(|n| n == "__doc__") { g.cstr(&d, false); g.store("__doc__") } }
            if g.m.scopes.s[0].annotated { g.annotate(m.body, (0, ANNOT)); g.store("__annotate__") }
            g.stmts(m.body)
        })
    }
    // ------------------------------------------------------------ emission
    fn w(&mut self, i: I<'static>) { self.f.ops.push(Op::W(i)) }
    fn safe(&mut self) { self.f.ops.push(Op::Safe) }
    fn label(&mut self) -> Label { self.f.nl += 1; self.f.nl - 1 }
    fn place(&mut self, l: Label) { self.f.ops.push(Op::L(l)) }
    fn jump(&mut self, l: Label) { self.f.ops.push(Op::J(l)) }
    fn ji(&mut self, l: Label) { self.f.ops.push(Op::JI(l)) }
    fn jz(&mut self, l: Label) { self.w(I::I32Eqz); self.ji(l) }
    fn chk(&mut self) { let o = Op::Chk(self.f.line, self.f.handler); self.f.ops.push(o) }
    fn chkd(&mut self) { let o = Op::ChkD(self.f.line, self.f.handler); self.f.ops.push(o) }
    fn chk32(&mut self) { let o = Op::Chk32(self.f.line, self.f.handler); self.f.ops.push(o) }
    fn fail(&mut self) { let l = self.f.line; let c = self.f.code; self.i32(l); self.i32(c); self.rt("rt_tb"); let h = self.f.handler; self.jump(h) }
    fn rt(&mut self, n: &str) { let i = *self.p.rt.get(n).unwrap_or_else(|| panic!("no runtime function {}", n)); self.w(I::Call(i)) }
    fn i32(&mut self, v: u32) { self.w(I::I32Const(v as i32)) }
    fn imm(&mut self, v: u64) { self.w(I::I64Const(v as i64)) }
    fn addr(&self, slot: u32) -> u32 { self.p.sbase + slot * 8 }
    fn stat(&mut self, slot: u32) { self.i32(0); let a = self.addr(slot); self.w(I::I64Load(ma(a))) }
    fn cstr(&mut self, s: &str, intern: bool) { let i = self.p.cnst(Const::Str(s.into(), intern)); self.stat(i) }
    fn name(&mut self, s: &str) { self.cstr(s, true) }
    fn builtin(&mut self, n: &str) { let i = self.p.cnst(Const::Builtin(n.into())); self.stat(i) }
    fn modv(&mut self) { let s = self.m.slot; self.stat(s) }
    fn get(&mut self, s: u32) { self.w(I::LocalGet(FP)); self.w(I::I64Load(ma(s * 8))) }
    /// Pop the i64 on the Wasm stack into a frame slot.
    fn put(&mut self, s: u32) { self.w(I::LocalSet(X)); self.w(I::LocalGet(FP)); self.w(I::LocalGet(X)); self.w(I::I64Store(ma(s * 8))) }
    fn putimm(&mut self, s: u32, v: u64) { self.w(I::LocalGet(FP)); self.imm(v); self.w(I::I64Store(ma(s * 8))) }
    fn ptr(&mut self, s: u32) { self.w(I::LocalGet(FP)); self.i32(s * 8); self.w(I::I32Add) }
    fn temps(&mut self, n: u32) -> u32 { let t = self.f.tsp; self.f.tsp += n; self.f.max = self.f.max.max(self.f.tsp); t }
    fn slot(&mut self, sc: usize, n: &str) -> u32 { if let Some(s) = self.f.slots.get(&(sc, n.to_string())) { return *s } panic!("no slot for {} (scope {}, in {})", n, sc, self.m.scopes.s[self.f.host].qualname) }
    fn at(&mut self, r: TextRange) { let o = u32::from(r.start()); let l = self.m.lines.partition_point(|x| *x <= o) as u32; self.f.line = l }
    fn mg(&self, n: &str) -> String { mangle(&self.m.scopes.s[self.f.scope].private, n) }
    fn var(&self, n: &str) -> Var { self.m.scopes.lookup(self.f.scope, n) }
    fn lib(&mut self, m: &str, n: &str) { self.name(m); self.rt("rt_import"); self.chk(); self.name(n); self.rt("rt_import_from"); self.chk() }

    /// Compile one Wasm function. `np` is (positional, positional-only, keyword-only).
    fn unit(&mut self, scope: usize, name: &str, qual: &str, flags: u32, np: (u32, u32, u32), params: Vec<String>, doc: Option<String>, body: impl FnOnce(&mut Self)) -> u32 {
        let id = self.p.codes.len() as u32;
        let (n, q, fl) = (self.p.str(name), self.p.str(qual), { let f = self.m.file.clone(); self.p.str(&f) });
        let d = doc.map(|d| self.p.cnst(Const::Str(d, false)));
        let names = params.iter().take((np.0 + np.2) as usize).map(|x| self.p.str(x)).collect();
        self.p.codes.push(CodeInfo { name: n, qual: q, file: fl, doc: d, params: names, nslots: 0, npos: np.0, nposonly: np.1, nkw: np.2, flags, line: self.f.line, func: None });
        let mut f = F::new(scope, id); f.line = self.f.line; f.gen = flags & 12 != 0; f.agen = flags & 12 == 12;
        let old = std::mem::replace(&mut self.f, f);
        // frame layout: parameters, then every other local of this function and its inlined scopes, then captured cells
        let mut n = 0;
        let sc = &self.m.scopes;
        for p in &params { self.f.slots.insert((scope, p.clone()), n); n += 1 }
        for i in 0..sc.s.len() { if sc.host(i) == scope && sc.s[i].kind != Kind::Module {
            let cls = sc.s[i].kind == Kind::Class;
            for b in &sc.s[i].order { if cls || sc.s[i].globals.contains_key(b) || sc.s[i].nonlocals.contains_key(b) { continue } self.f.slots.entry((i, b.clone())).or_insert_with(|| { n += 1; n - 1 }); }
            if cls { let mut c: Vec<_> = sc.s[i].cells.iter().collect(); c.sort(); for b in c { self.f.slots.entry((i, b.clone())).or_insert_with(|| { n += 1; n - 1 }); } }
        } }
        let free = sc.s[scope].free.clone(); let fbase = n;
        for (o, b) in &free { self.f.slots.insert((*o, b.clone()), n); n += 1 }
        self.f.tsp = n; self.f.max = n;
        self.f.handler = self.label(); let end = self.f.handler;
        self.safe();
        if !free.is_empty() { self.w(I::LocalGet(FUNC)); self.ptr(fbase); self.rt("rt_closure") }
        if scope != 0 || !params.is_empty() { self.cells(scope) }
        self.poll();
        let sc = &self.m.scopes; for p in &params { if !sc.s[scope].dels.contains(p) { self.f.bound.insert(p.clone()); } }
        body(self);
        self.safe(); self.imm(NONE); self.w(I::Return);
        self.place(end); self.imm(0); self.w(I::Return);
        let f = std::mem::replace(&mut self.f, old);
        let tb = self.p.rt["rt_tb"];
        let wf = lower(&f.ops, f.nl, f.gen, tb, id);
        let c = &mut self.p.codes[id as usize]; c.nslots = f.max; c.func = Some(wf);
        id
    }
    /// Box captured variables of a scope that begins executing.
    fn cells(&mut self, s: usize) {
        let mut c: Vec<String> = self.m.scopes.s[s].cells.iter().cloned().collect(); c.sort();
        for n in c { let i = self.slot(s, &n); if n == "__classdict__" { self.get(0) } else { self.get(i) } self.rt("rt_cell"); self.put(i) }
    }
    fn poll(&mut self) { self.rt("rt_poll"); self.w(I::I32Eqz); let ok = self.label(); self.ji(ok); self.fail(); self.place(ok) }

    // ------------------------------------------------------------ names
    fn load(&mut self, n: &str) {
        let v = self.var(n); self.load_var(n, v)
    }
    fn load_var(&mut self, n: &str, v: Var) {
        match v {
            Var::Fast(s) => { let i = self.slot(s, n); self.get(i); if !(s == self.f.host && self.f.bound.contains(n)) { self.unbound(n, 1) } }
            Var::Cell(s) => { let i = self.slot(s, n); self.get(i); self.rt("rt_cell_get"); let k = if self.m.scopes.host(s) == self.f.host { 1 } else { 2 }; self.unbound(n, k) }
            Var::Class => { self.get(0); self.name(n); self.rt("rt_ns_get"); self.or_else(n, Var::Global) }
            Var::ClassDict(c, fb) => { if self.m.scopes.host(c) == self.f.host { self.get(0) } else { let i = self.slot(c, "__classdict__"); self.get(i); self.rt("rt_cell_get") } self.name(n); self.rt("rt_ns_get"); self.or_else(n, *fb) }
            Var::Global => self.global(n),
        }
    }
    fn or_else(&mut self, n: &str, v: Var) {
        // value-or-0 on the stack; the caller has nothing else pending except spilled temps
        let t = self.temps(1); self.put(t); self.get(t); self.w(I::I64Eqz); self.w(I::I32Eqz); let l = self.label(); self.ji(l); self.load_var(n, v); self.put(t); self.place(l); self.get(t); self.f.tsp -= 1;
    }
    fn unbound(&mut self, n: &str, kind: u32) {
        let i = self.p.str(n); let a = self.addr(i); let f = self.p.rt["rt_unbound"];
        self.w(I::LocalTee(T)); self.w(I::I64Eqz); self.w(I::If(BlockType::Empty)); self.i32(0); self.w(I::I64Load(ma(a))); self.i32(kind); self.w(I::Call(f)); self.w(I::End); self.w(I::LocalGet(T)); self.chk();
    }
    fn gslot(&self, n: &str) -> Option<u32> { self.m.names.iter().position(|x| x == n).map(|i| self.m.base + i as u32) }
    fn global(&mut self, n: &str) {
        let Some(s) = self.gslot(n) else {
            if !self.m.scopes.star_import {
                if self.p.builtins.contains(n) { return self.builtin(n) }
                if self.p.libnames.contains(n) { return self.lib("_builtins", n) }
            }
            // unknown name: ask the runtime each time (module dict, builtins, NameError)
            let t = self.temps(1); self.putimm(t, 0); self.ptr(t); self.modv(); self.name(n); self.rt("rt_global"); self.chk(); self.f.tsp -= 1; return
        };
        let a = self.addr(s);
        let lazy = self.m.scopes.lazy.contains(n);
        if lazy { self.i32(a); self.modv(); self.name(n); self.rt("rt_global"); return self.chk() }
        let nm = self.p.str(n); let na = self.addr(nm); let ms = self.addr(self.m.slot); let f = self.p.rt["rt_global"];
        self.stat(s); self.w(I::LocalTee(T)); self.w(I::I64Eqz); self.w(I::If(BlockType::Result(ValType::I64)));
        self.i32(a); self.i32(0); self.w(I::I64Load(ma(ms))); self.i32(0); self.w(I::I64Load(ma(na))); self.w(I::Call(f)); self.w(I::Else); self.w(I::LocalGet(T)); self.w(I::End); self.chk();
    }
    /// Store the value on the Wasm stack.
    fn store(&mut self, n: &str) {
        match self.var(n) {
            Var::Fast(s) => { let i = self.slot(s, n); self.put(i); if s == self.f.host && !self.m.scopes.s[s].dels.contains(n) { self.f.bound.insert(n.into()); } }
            Var::Cell(s) => { let i = self.slot(s, n); self.w(I::LocalSet(X)); self.get(i); self.w(I::LocalGet(X)); self.rt("rt_cell_set") }
            Var::Class => { self.w(I::LocalSet(X)); self.get(0); self.name(n); self.w(I::LocalGet(X)); self.rt("rt_dict_set"); self.chkd() }
            _ => { let s = self.gslot(n).unwrap_or_else(|| panic!("global {} has no slot", n)); let a = self.addr(s); self.w(I::LocalSet(X)); self.i32(0); self.w(I::LocalGet(X)); self.w(I::I64Store(ma(a))) }
        }
    }
    fn del(&mut self, n: &str) {
        match self.var(n) {
            Var::Fast(s) => { let i = self.slot(s, n); self.get(i); self.unbound(n, 1); self.w(I::Drop); self.putimm(i, 0) }
            Var::Cell(s) => { let i = self.slot(s, n); self.get(i); self.rt("rt_cell_get"); self.unbound(n, 1); self.w(I::Drop); self.get(i); self.imm(0); self.rt("rt_cell_set") }
            Var::Class => { self.get(0); self.name(n); self.rt("rt_ns_del"); self.chkd() }
            _ => { let Some(s) = self.gslot(n) else { self.global(n); self.w(I::Drop); return }; self.stat(s); self.unbound(n, 0); self.w(I::Drop); let a = self.addr(s); self.i32(0); self.imm(0); self.w(I::I64Store(ma(a))) }
        }
    }
    /// Unbind silently (`except ... as e` epilogue).
    fn clear(&mut self, n: &str) {
        match self.var(n) {
            Var::Fast(s) => { let i = self.slot(s, n); self.putimm(i, 0) }
            Var::Cell(s) => { let i = self.slot(s, n); self.get(i); self.imm(0); self.rt("rt_cell_set") }
            Var::Class => { self.get(0); self.name(n); self.imm(NONE); self.rt("rt_dict_set"); self.w(I::Drop); self.get(0); self.name(n); self.rt("rt_ns_del"); self.w(I::Drop) }
            _ => { let s = self.gslot(n).unwrap(); let a = self.addr(s); self.i32(0); self.imm(0); self.w(I::I64Store(ma(a))) }
        }
    }

    // ------------------------------------------------------------ operands
    fn constant(&mut self, e: E) -> Option<Opd> {
        Some(match e {
            Expr::NoneLiteral(_) => Opd::Imm(NONE), Expr::BooleanLiteral(b) => Opd::Imm(if b.value { TRUE } else { FALSE }), Expr::EllipsisLiteral(_) => Opd::Imm(ELLIPSIS),
            Expr::NumberLiteral(n) => self.number(&n.value, false),
            Expr::UnaryOp(u) if u.op == UnaryOp::USub => match &*u.operand { Expr::NumberLiteral(n) if !matches!(n.value, Number::Complex { .. }) => self.number(&n.value, true), _ => return None },
            Expr::StringLiteral(s) => { let t = s.value.to_str(); let int = t.len() < 40; Opd::Static(self.p.cnst(Const::Str(t.into(), int))) }
            Expr::BytesLiteral(b) => { let v: Vec<u8> = b.value.bytes().collect(); Opd::Static(self.p.cnst(Const::Bytes(v))) }
            Expr::Tuple(t) => { let mut l = vec![]; for x in &t.elts { l.push(match self.constant(x)? { Opd::Imm(v) => Item::Imm(v), Opd::Static(s) => Item::Slot(s), _ => return None }) } Opd::Static(self.p.cnst(Const::Tuple(l, false))) }
            Expr::Name(n) if n.id == "__debug__" => Opd::Imm(TRUE),
            _ => return None,
        })
    }
    fn number(&mut self, n: &Number, neg: bool) -> Opd {
        match n {
            Number::Int(i) => match i.as_i64() { Some(v) if !(neg && v == 0) => { let v = if neg { -v } else { v }; if v as i32 as i64 == v { return Opd::Imm(TAG | (v as i32 as u32 as u64)) } Opd::Static(self.p.cnst(Const::Big(v.to_string()))) }
                Some(_) => Opd::Imm(TAG),
                None => { let s = i.to_string().replace('_', "").to_lowercase(); let r = match s.get(..2) { Some("0x") => 16, Some("0o") => 8, Some("0b") => 2, _ => 10 }; let b = num_bigint::BigInt::parse_bytes(if r == 10 { s.as_bytes() } else { &s.as_bytes()[2..] }, r).unwrap(); let b = if neg { -b } else { b }; Opd::Static(self.p.cnst(Const::Big(b.to_string()))) } },
            Number::Float(f) => { let f = if neg { -f } else { *f }; Opd::Imm(f.to_bits() + (2 << 48)) }
            Number::Complex { real, imag } => Opd::Static(self.p.cnst(Const::Complex(real.to_bits(), imag.to_bits()))),
        }
    }
    /// Evaluate so the value survives later evaluation; plain bound locals are read in place.
    fn opd(&mut self, e: E) -> Opd {
        if let Some(c) = self.constant(e) { return c }
        if let Expr::Name(n) = e { let m = self.mg(&n.id); if let Var::Fast(s) = self.var(&m) { if s == self.f.host && self.f.bound.contains(&m) && !self.m.scopes.s[s].walrus.contains(&m) { return Opd::Slot(self.slot(s, &m)) } } }
        self.expr(e); let t = self.temps(1); self.put(t); self.safe(); Opd::Slot(t)
    }
    fn push(&mut self, o: Opd) { match o { Opd::Imm(v) => self.imm(v), Opd::Static(s) => self.stat(s), Opd::Slot(s) => self.get(s) } }
    /// Load two operands, leaving them in Wasm locals A and B.
    fn pair(&mut self, a: E, b: E) { let m = self.f.tsp; let x = self.opd(a); let y = self.constant(b); match y { Some(y) => { self.push(x); self.w(I::LocalSet(A)); self.push(y); self.w(I::LocalSet(B)) } None => { self.expr(b); self.w(I::LocalSet(B)); self.push(x); self.w(I::LocalSet(A)) } } self.f.tsp = m }
    fn args(&mut self, l: &[E]) -> u32 { let b = self.temps(l.len() as u32); for (i, e) in l.iter().enumerate() { self.expr(e); self.put(b + i as u32); self.safe() } b }

    // ------------------------------------------------------------ expressions
    /// Precondition: Wasm operand stack empty. Leaves one i64.
    fn expr(&mut self, e: E) {
        if let Some(c) = self.constant(e) { return self.push(c) }
        let m = self.f.tsp;
        let line = self.f.line;
        match e {
            Expr::Name(n) => { let n = self.mg(&n.id); self.load(&n) }
            Expr::BinOp(b) => { self.pair(&b.left, &b.right); self.f.line = line; self.at(b.range()); self.binop(binop_code(b.op)) }
            Expr::UnaryOp(u) => if u.op == UnaryOp::Not { self.cond_value(e) } else { self.expr(&u.operand); self.w(I::LocalSet(A)); self.i32(match u.op { UnaryOp::USub => 0, UnaryOp::UAdd => 1, _ => 2 }); self.w(I::LocalGet(A)); self.rt("rt_unary"); self.chk() },
            Expr::BoolOp(b) => {
                let t = self.temps(1); let end = self.label();
                for (i, x) in b.values.iter().enumerate() {
                    let bd = self.f.bound.clone(); self.expr(x); self.put(t); self.safe();
                    if i + 1 < b.values.len() { self.get(t); self.truth(); if b.op == BoolOp::And { self.w(I::I32Eqz) } self.ji(end); }
                    if i > 0 { self.f.bound = bd }
                }
                self.place(end); self.get(t);
            }
            Expr::Named(n) => { self.expr(&n.value); let t = self.temps(1); self.put(t); self.get(t); let nm = self.mg(&n.target.as_name_expr().unwrap().id); self.store(&nm); self.safe(); self.get(t) }
            Expr::If(i) => {
                let (els, end) = (self.label(), self.label()); let t = self.temps(1);
                self.jump_if(&i.test, false, els); let b0 = self.f.bound.clone(); self.expr(&i.body); self.put(t); self.jump(end); let b1 = std::mem::replace(&mut self.f.bound, b0);
                self.place(els); self.expr(&i.orelse); self.put(t); self.place(end); self.meet(b1); self.get(t);
            }
            Expr::Compare(c) => {
                if c.ops.len() == 1 && !matches!(c.ops[0], CmpOp::Is | CmpOp::IsNot | CmpOp::In | CmpOp::NotIn) { self.pair(&c.operands[0], &c.operands[1]); self.at(c.range()); return self.fast_cmp(cmp_code(c.ops[0]), false) }
                if c.ops.len() == 1 { return self.cond_value(e) }
                let t = self.temps(1); let end = self.label(); let mut a = self.opd(&c.operands[0]);
                for (i, op) in c.ops.iter().enumerate() {
                    let b = self.opd(&c.operands[i + 1]); self.push(a); self.w(I::LocalSet(A)); self.push(b); self.w(I::LocalSet(B)); self.fast_cmp(cmp_code(*op), false); self.put(t); self.safe();
                    if i + 1 < c.ops.len() { self.get(t); self.truth(); self.jz(end) } a = b;
                }
                self.place(end); self.get(t);
            }
            Expr::Call(c) => self.call(c),
            Expr::Attribute(a) => { self.expr(&a.value); self.at(a.attr.range()); let n = self.mg(&a.attr); self.name(&n); self.rt("rt_getattr"); self.chk() }
            Expr::Subscript(s) => { self.pair(&s.value, &s.slice); self.at(s.range()); self.w(I::LocalGet(A)); self.w(I::LocalGet(B)); self.rt("rt_getitem"); self.chk() }
            Expr::Slice(s) => { let mut o = vec![]; for x in [&s.lower, &s.upper, &s.step] { o.push(match x { Some(x) => self.opd(x), None => Opd::Imm(NONE) }) } for x in o { self.push(x) } self.rt("rt_slice") }
            Expr::Tuple(t) => self.seq(&t.elts, "rt_tuple"),
            Expr::List(t) => self.seq(&t.elts, "rt_list"),
            Expr::Set(t) => self.seq(&t.elts, "rt_set"),
            Expr::Dict(d) => {
                if d.items.iter().all(|i| i.key.is_some()) { let n = d.items.len() as u32; let b = self.temps(n * 2); for (i, x) in d.items.iter().enumerate() { let i = i as u32; self.expr(x.key.as_ref().unwrap()); self.put(b + 2 * i); self.safe(); self.expr(&x.value); self.put(b + 2 * i + 1); self.safe() } self.ptr(b); self.i32(n); self.rt("rt_dict"); self.chk() }
                else { let t = self.temps(1); self.i32(0); self.i32(0); self.rt("rt_dict"); self.put(t); self.safe();
                    for x in &d.items { let m = self.f.tsp; match &x.key { Some(k) => { let a = self.opd(k); let b = self.opd(&x.value); self.get(t); self.push(a); self.push(b); self.rt("rt_dict_set"); self.chkd() } None => { let v = self.opd(&x.value); self.get(t); self.push(v); self.i32(0); self.rt("rt_dict_update"); self.chkd() } } self.safe(); self.f.tsp = m }
                    self.get(t) }
            }
            Expr::Lambda(l) => { let id = self.scope_of(key(l, BODY)); self.function(id, l.parameters.as_deref(), "<lambda>", None, None, |g| { g.expr(&l.body); g.ret_value() }) }
            Expr::ListComp(c) => self.comp(key(c, BODY), &c.generators, "rt_list", Some(&c.elt), None),
            Expr::SetComp(c) => self.comp(key(c, BODY), &c.generators, "rt_set", Some(&c.elt), None),
            Expr::DictComp(c) => self.comp(key(c, BODY), &c.generators, "rt_dict", c.key.as_deref(), Some(&c.value)),
            Expr::Generator(c) => self.genexp(c),
            Expr::Await(a) => { self.expr(&a.value); self.await_() }
            Expr::Yield(y) => { match &y.value { Some(v) => self.expr(v), None => self.imm(NONE) } self.yield_() }
            Expr::YieldFrom(y) => { self.expr(&y.value); self.w(I::LocalSet(A)); self.w(I::LocalGet(A)); self.rt("rt_iter"); self.chk(); self.yield_from() }
            Expr::FString(f) => {
                let mut parts = vec![]; for p in f.value.iter() { match p { FStringPartRef::Literal(l) => parts.push(Part::Lit(l.value.to_string())), FStringPartRef::FString(s) => for x in &s.elements { parts.push(Part::El(x)) } } }
                self.fstring(parts)
            }
            Expr::TString(t) => {
                let mut l = vec![]; for s in t.value.iter() { for x in &s.elements { l.push(x) } }
                let b = self.temps(l.len() as u32 * 2);
                let mut n = 0;
                for x in l { match x {
                    InterpolatedStringElement::Literal(s) => { self.cstr(&s.value, false); self.put(b + n); self.safe(); n += 1 }
                    InterpolatedStringElement::Interpolation(i) => {
                        let ex = self.expr_text(i);
                        if let Some(d) = &i.debug_text { let s = format!("{}{}{}", d.leading(), d.expression(), d.trailing()); self.cstr(&s, false); self.put(b + n); self.safe(); n += 1 }
                        let m = self.f.tsp; let a = self.temps(4); self.expr(&i.expression); self.put(a); self.safe(); self.cstr(&ex, false); self.put(a + 1);
                        let conv = match i.conversion { ConversionFlag::Str => Some("s"), ConversionFlag::Repr => Some("r"), ConversionFlag::Ascii => Some("a"), ConversionFlag::None => if i.debug_text.is_some() && i.format_spec.is_none() { Some("r") } else { None } };
                        match conv { Some(c) => self.name(c), None => self.imm(NONE) } self.put(a + 2); self.safe();
                        match &i.format_spec { Some(s) => self.fstring(s.elements.iter().map(Part::El).collect()), None => self.name("") } self.put(a + 3); self.safe();
                        self.lib("string.templatelib", "Interpolation"); self.ptr(a); self.i32(4); self.imm(0); self.rt("rt_call"); self.chk(); self.put(b + n); self.safe(); n += 1; self.f.tsp = m;
                    }
                } }
                self.lib("string.templatelib", "Template"); self.ptr(b); self.i32(n); self.imm(0); self.rt("rt_call"); self.chk();
            }
            Expr::Starred(s) => { self.expr(&s.value) }
            Expr::IpyEscapeCommand(_) => unreachable!(),
            _ => unreachable!("constant expression"),
        }
        self.f.tsp = m; self.f.line = line;
    }
    fn expr_text(&self, i: &InterpolatedElement) -> String { match &i.debug_text { Some(d) => d.expression().to_string(), None => { // the text between the braces up to the conversion or format spec
        let e = i.expression.range(); let start = usize::from(i.range().start()) + 1; let mut end = usize::from(e.end()); let s = self.m.src.as_bytes(); let lim = usize::from(i.range().end()) - 1;
        while end < lim && !(s[end] == b'}' || s[end] == b':' || (s[end] == b'!' && s.get(end + 1) != Some(&b'='))) { end += 1 } self.m.src[start..end].trim().to_string() } } }
    fn meet(&mut self, o: HashSet<String>) { self.f.bound = self.f.bound.intersection(&o).cloned().collect() }
    fn scope_of(&self, k: (usize, u8)) -> usize { *self.m.scopes.map.get(&k).expect("scope") }
    fn seq(&mut self, l: &'static [Expr], f: &str) {
        if !l.iter().any(|x| x.is_starred_expr()) { let v: Vec<E> = l.iter().collect(); let b = self.args(&v); self.ptr(b); self.i32(l.len() as u32); self.rt(f); if f == "rt_set" { self.chk() } return }
        let set = f == "rt_set"; let t = self.temps(1); self.i32(0); self.i32(0); self.rt(if set { f } else { "rt_list" }); self.put(t); self.safe();
        for x in l { if let Expr::Starred(s) = x { self.expr(&s.value); self.w(I::LocalSet(A)); self.get(t); self.w(I::LocalGet(A)); self.rt(if set { "rt_set_update" } else { "rt_extend" }); self.chkd() } else { self.expr(x); self.w(I::LocalSet(A)); self.get(t); self.w(I::LocalGet(A)); self.add(set) } self.safe() }
        self.get(t); if f == "rt_tuple" { self.rt("rt_to_tuple") }
    }
    fn add(&mut self, set: bool) { if set { self.rt("rt_set_add"); self.chkd() } else { self.rt("rt_append") } }
    fn binop(&mut self, op: u32) {
        let slow = |g: &mut Self| { g.i32(op); g.w(I::LocalGet(A)); g.w(I::LocalGet(B)); g.rt("rt_binop") };
        let arith = match op & 15 { 0 => I::I64Add, 1 => I::I64Sub, 2 => I::I64Mul, 9 => I::I64Or, 10 => I::I64Xor, 11 => I::I64And, _ => { slow(self); return self.chk() } };
        self.both_int(); self.w(I::If(BlockType::Result(ValType::I64)));
        self.sx(A); self.sx(B); self.w(arith); self.w(I::LocalTee(X)); self.w(I::I64Extend32S); self.w(I::LocalGet(X)); self.w(I::I64Eq); self.w(I::If(BlockType::Result(ValType::I64)));
        self.w(I::LocalGet(X)); self.imm(0xFFFF_FFFF); self.w(I::I64And); self.imm(TAG); self.w(I::I64Or); self.w(I::Else); slow(self); self.w(I::End);
        self.w(I::Else); slow(self); self.w(I::End); self.chk();
    }
    fn both_int(&mut self) { self.w(I::LocalGet(A)); self.w(I::LocalGet(B)); self.w(I::I64And); self.imm(TAG); self.w(I::I64GeU) }
    fn sx(&mut self, l: u32) { self.w(I::LocalGet(l)); self.w(I::I64Extend32S) }
    /// Compare A and B; leaves an i32 when `flag`, else a value.
    fn fast_cmp(&mut self, op: u32, flag: bool) {
        if op == 6 || op == 7 { self.w(I::LocalGet(A)); self.w(I::LocalGet(B)); self.w(if op == 6 { I::I64Eq } else { I::I64Ne }); if !flag { self.boolv() } return }
        let ty = BlockType::Result(if flag { ValType::I32 } else { ValType::I64 });
        let slow = |g: &mut Self| { g.i32(op); g.w(I::LocalGet(A)); g.w(I::LocalGet(B)); g.rt(if flag { "rt_cmpb" } else { "rt_cmp" }) };
        if op < 6 {
            self.both_int(); self.w(I::If(ty)); self.w(I::LocalGet(A)); self.w(I::I32WrapI64); self.w(I::LocalGet(B)); self.w(I::I32WrapI64);
            self.w([I::I32Eq, I::I32Ne, I::I32LtS, I::I32LeS, I::I32GtS, I::I32GeS][op as usize].clone()); if !flag { self.boolv() } self.w(I::Else); slow(self); self.w(I::End);
        } else { slow(self) }
        if flag { self.chk32() } else { self.chk() }
    }
    fn boolv(&mut self) { self.w(I::I64ExtendI32U); self.imm(FALSE); self.w(I::I64Add) }
    /// i64 value to i32 truth.
    fn truth(&mut self) {
        let f = self.p.rt["rt_truth"];
        self.w(I::LocalTee(X)); self.imm(1); self.w(I::I64Or); self.imm(TRUE); self.w(I::I64Eq); self.w(I::If(BlockType::Result(ValType::I32))); self.w(I::LocalGet(X)); self.imm(TRUE); self.w(I::I64Eq); self.w(I::Else); self.w(I::LocalGet(X)); self.w(I::Call(f)); self.w(I::End); self.chk32();
    }
    fn cond_value(&mut self, e: E) { let t = self.temps(1); let (y, end) = (self.label(), self.label()); let b = self.f.bound.clone(); self.jump_if(e, true, y); self.putimm(t, FALSE); self.jump(end); self.place(y); self.putimm(t, TRUE); self.place(end); self.f.bound = b; self.get(t) }
    fn jump_if(&mut self, e: E, want: bool, l: Label) {
        let m = self.f.tsp; let line = self.f.line;
        match e {
            Expr::UnaryOp(u) if u.op == UnaryOp::Not => self.jump_if(&u.operand, !want, l),
            Expr::BoolOp(b) => {
                let short = b.op == BoolOp::Or; let n = b.values.len(); // value that decides early
                if short == want { let bd = self.f.bound.clone(); for x in &b.values { self.jump_if(x, want, l) } if want { self.f.bound = bd } }
                else { let out = self.label(); let mut bd = None; for x in &b.values[..n - 1] { self.jump_if(x, short, out); if bd.is_none() { bd = Some(self.f.bound.clone()) } } self.jump_if(&b.values[n - 1], want, l); self.place(out); self.f.bound = bd.unwrap() }
            }
            Expr::Compare(c) if c.ops.len() == 1 => { self.pair(&c.operands[0], &c.operands[1]); self.at(c.range()); self.fast_cmp(cmp_code(c.ops[0]), true); if want { self.ji(l) } else { self.jz(l) } }
            Expr::BooleanLiteral(b) => if b.value == want { self.jump(l) },
            _ => { self.expr(e); self.truth(); if want { self.ji(l) } else { self.jz(l) } }
        }
        self.safe(); self.f.tsp = m; self.f.line = line;
    }

    // ------------------------------------------------------------ calls
    fn special(&mut self, c: &'static ExprCall) -> bool {
        let Expr::Name(n) = &*c.func else { return false };
        if !matches!(self.var(&n.id), Var::Global) || self.gslot(&n.id).is_some() || !c.arguments.args.is_empty() || !c.arguments.keywords.is_empty() { return false }
        match n.id.as_str() {
            "globals" => { self.modv(); self.rt("rt_globals") }
            "locals" | "vars" | "dir" => {
                if self.f.host == 0 { self.modv(); self.rt("rt_globals") }
                else if self.m.scopes.s[self.f.host].kind == Kind::Class { self.get(0) }
                else {
                    let t = self.temps(1); self.i32(0); self.i32(0); self.rt("rt_dict"); self.put(t); self.safe();
                    let mut l: Vec<((usize, String), u32)> = self.f.slots.iter().map(|(a, b)| (a.clone(), *b)).filter(|((_, n), _)| !n.starts_with('.') && n != "__classdict__" && n != "__class__").collect(); l.sort_by_key(|x| x.1);
                    for ((s, n), i) in l { self.get(t); self.name(&n); self.get(i); if self.m.scopes.s[s].cells.contains(&n) { self.rt("rt_cell_get") } self.rt("rt_locals"); self.safe() }
                    self.get(t);
                }
                if n.id == "dir" { let t = self.temps(1); self.put(t); self.safe(); self.builtin("sorted"); self.ptr(t); self.i32(1); self.imm(0); self.rt("rt_call"); self.chk() }
            }
            "super" => {
                match self.var("__class__") { Var::Cell(o) => { let i = self.slot(o, "__class__"); self.get(i); self.rt("rt_cell_get") } Var::Fast(o) => { let i = self.slot(o, "__class__"); self.get(i) } _ => self.imm(0) }
                let h = self.f.host; let first = self.m.scopes.s[h].params.first().cloned();
                match first { Some(p) if p != ".0" => { let i = self.slot(h, &p); self.get(i); if self.m.scopes.s[h].cells.contains(&p) { self.rt("rt_cell_get") } } _ => self.imm(0) }
                self.rt("rt_super"); self.chk();
            }
            _ => return false,
        }
        true
    }
    fn call(&mut self, c: &'static ExprCall) {
        if self.special(c) { return }
        let a = &c.arguments; self.at(c.func.range());
        if !no_star(a) { let f = self.opd(&c.func); return self.call_ex(f, a, None, c.range()) }
        let nk = a.keywords.len(); let n = (a.args.len() + nk) as u32;
        let kw = |g: &mut Self| if nk == 0 { g.imm(0) } else { let t = a.keywords.iter().map(|k| Item::Slot(g.p.str(k.arg.as_ref().unwrap()))).collect(); let s = g.p.cnst(Const::Tuple(t, false)); g.stat(s) };
        let mut all: Vec<E> = a.args.iter().collect(); all.extend(a.keywords.iter().map(|k| &k.value));
        if let Expr::Attribute(at) = &*c.func {
            let b = self.temps(n + 1); self.expr(&at.value); self.put(b); self.safe();
            for (i, e) in all.iter().enumerate() { self.expr(e); self.put(b + 1 + i as u32); self.safe() }
            self.at(at.attr.range()); let nm = self.mg(&at.attr); self.name(&nm); self.ptr(b); self.i32(n + 1); kw(self); self.rt("rt_callm");
        } else {
            let f = self.opd(&c.func); let b = self.args(&all); self.at(c.range()); self.push(f); self.ptr(b); self.i32(n); kw(self); self.rt("rt_call");
        }
        self.chk();
    }
    /// Collect arguments with `*`/`**` into a list and dict; returns their slots.
    fn collect_args(&mut self, a: &'static Arguments, extra: Option<Opd>) -> (u32, Option<u32>) {
        let l = self.temps(2); self.i32(0); self.i32(0); self.rt("rt_list"); self.put(l); self.safe();
        for x in &a.args { if let Expr::Starred(s) = x { self.expr(&s.value); self.w(I::LocalSet(A)); self.get(l); self.w(I::LocalGet(A)); self.rt("rt_extend"); self.chkd() } else { self.expr(x); self.w(I::LocalSet(A)); self.get(l); self.w(I::LocalGet(A)); self.rt("rt_append") } self.safe() }
        if let Some(e) = extra { self.get(l); self.push(e); self.rt("rt_append"); self.safe() }
        if a.keywords.is_empty() { return (l, None) }
        self.i32(0); self.i32(0); self.rt("rt_dict"); self.put(l + 1); self.safe();
        let mut starred = false;
        for k in &a.keywords {
            match &k.arg {
                Some(n) if !starred => { self.expr(&k.value); self.w(I::LocalSet(A)); self.get(l + 1); self.name(n); self.w(I::LocalGet(A)); self.rt("rt_dict_set"); self.chkd() }
                Some(n) => { let t = self.temps(2); self.name(n); self.put(t); self.expr(&k.value); self.put(t + 1); self.safe(); self.get(l + 1); self.ptr(t); self.i32(1); self.rt("rt_dict"); self.i32(1); self.rt("rt_dict_update"); self.chkd() }
                None => { starred = true; self.expr(&k.value); self.w(I::LocalSet(A)); self.get(l + 1); self.w(I::LocalGet(A)); self.i32(1); self.rt("rt_dict_update"); self.chkd() }
            }
            self.safe();
        }
        (l, Some(l + 1))
    }
    fn call_ex(&mut self, f: Opd, a: &'static Arguments, extra: Option<Opd>, r: TextRange) { let (l, k) = self.collect_args(a, extra); self.at(r); self.push(f); self.get(l); match k { Some(k) => self.get(k), None => self.imm(0) } self.rt("rt_call_ex"); self.chk() }

    // ------------------------------------------------------------ strings
    fn fstring(&mut self, parts: Vec<Part>) {
        let mut l: Vec<(Option<&'static InterpolatedElement>, String)> = vec![];
        for p in parts { let s = match p { Part::Lit(s) => s, Part::El(InterpolatedStringElement::Literal(s)) => s.value.to_string(), Part::El(InterpolatedStringElement::Interpolation(i)) => { if let Some(d) = &i.debug_text { let t = format!("{}{}{}", d.leading(), d.expression(), d.trailing()); if let Some((None, x)) = l.last_mut() { x.push_str(&t) } else { l.push((None, t)) } } l.push((Some(i), String::new())); continue } };
            if let Some((None, x)) = l.last_mut() { x.push_str(&s) } else { l.push((None, s)) } }
        if l.is_empty() { return self.name("") }
        let b = self.temps(l.len() as u32);
        let n = l.len() as u32;
        for (i, (e, s)) in l.into_iter().enumerate() {
            match e { None => self.cstr(&s, false), Some(x) => {
                let m = self.f.tsp; let v = self.opd(&x.expression);
                let sp = match &x.format_spec { Some(s) => { self.fstring(s.elements.iter().map(Part::El).collect()); let t = self.temps(1); self.put(t); self.safe(); Opd::Slot(t) } None => Opd::Imm(0) };
                self.push(v); self.push(sp); self.i32(match x.conversion { ConversionFlag::Str => 1, ConversionFlag::Repr => 2, ConversionFlag::Ascii => 3, ConversionFlag::None => if x.debug_text.is_some() && x.format_spec.is_none() { 2 } else { 0 } }); self.rt("rt_format"); self.chk(); self.f.tsp = m;
            } }
            self.put(b + i as u32); self.safe();
        }
        self.ptr(b); self.i32(n); self.rt("rt_concat");
    }

    // ------------------------------------------------------------ generators
    fn yield_(&mut self) {
        if self.f.agen { self.rt("rt_agval") }
        self.suspend(); self.rt("rt_sent"); self.chk();
    }
    fn suspend(&mut self) { let l = self.label(); self.w(I::LocalSet(X)); self.f.ops.push(Op::State(l)); self.rt("rt_yield"); self.w(I::LocalGet(X)); self.w(I::Return); self.place(l) }
    fn await_(&mut self) { self.rt("rt_await"); self.chk(); self.yield_from() }
    fn yield_from(&mut self) {
        let t = self.temps(2); self.put(t); self.rt("rt_send_none"); let (l, d) = (self.label(), self.label()); self.place(l);
        self.get(t); self.rt("rt_yf_step"); self.chk(); self.put(t + 1); self.rt("rt_yf_done"); self.ji(d); self.get(t + 1); self.suspend(); self.jump(l); self.place(d); self.get(t + 1); self.f.tsp -= 2;
    }

    // ------------------------------------------------------------ comprehensions
    fn iter_of(&mut self, g: &'static Comprehension) { self.expr(&g.iter); self.at(g.iter.range()); if g.is_async { let t = self.temps(1); self.put(t); self.dunder_call(t, "__aiter__"); self.f.tsp -= 1 } else { self.rt("rt_iter"); self.chk() } }
    fn dunder_call(&mut self, obj: u32, n: &str) { self.get(obj); self.name(n); self.rt("rt_dunder"); self.chk(); self.i32(0); self.i32(0); self.imm(0); self.rt("rt_call"); self.chk() }
    fn comp(&mut self, k: (usize, u8), gens: &'static [Comprehension], new: &str, elt: Option<E>, val: Option<E>) {
        let t = self.temps(2); self.iter_of(&gens[0]); self.put(t + 1); self.safe();
        self.i32(0); self.i32(0); self.rt(new); self.put(t); self.safe();
        let id = self.scope_of(k); let old = std::mem::replace(&mut self.f.scope, id); let bd = self.f.bound.clone();
        self.cells(id);
        self.comp_loop(gens, 0, t + 1, &mut |g| {
            let m = g.f.tsp;
            let dict = new == "rt_dict"; let star = elt.and_then(|e| e.as_starred_expr());
            if dict { match elt { Some(e) => { let a = g.opd(e); let b = g.opd(val.unwrap()); g.get(t); g.push(a); g.push(b); g.rt("rt_dict_set"); g.chkd() } None => { let v = g.opd(val.unwrap()); g.get(t); g.push(v); g.i32(0); g.rt("rt_dict_update"); g.chkd() } } }
            else if let Some(s) = star { let v = g.opd(&s.value); g.get(t); g.push(v); g.rt(if new == "rt_set" { "rt_set_update" } else { "rt_extend" }); g.chkd() }
            else { g.expr(elt.unwrap()); g.w(I::LocalSet(A)); g.get(t); g.w(I::LocalGet(A)); g.add(new == "rt_set") }
            g.safe(); g.f.tsp = m;
        });
        self.f.scope = old; self.f.bound = bd; self.get(t);
    }
    fn comp_loop(&mut self, gens: &'static [Comprehension], i: usize, it: u32, body: &mut dyn FnMut(&mut Self)) {
        let g = &gens[i]; let (top, out) = (self.label(), self.label()); let m = self.f.tsp;
        self.place(top); self.poll();
        if g.is_async { self.anext(it, out) } else { self.next(it, out) }
        self.assign(&g.target); self.safe();
        for c in &g.ifs { self.jump_if(c, false, top) }
        if i + 1 < gens.len() { let t = self.temps(1); self.iter_of(&gens[i + 1]); self.put(t); self.safe(); self.comp_loop(gens, i + 1, t, body) } else { body(self) }
        self.jump(top); self.place(out); if !g.is_async { self.exhausted() } self.f.tsp = m;
    }
    fn next(&mut self, it: u32, out: Label) { self.get(it); self.rt("rt_next"); self.w(I::LocalSet(A)); self.w(I::LocalGet(A)); self.w(I::I64Eqz); self.ji(out); self.w(I::LocalGet(A)) }
    fn exhausted(&mut self) { let ok = self.label(); self.rt("rt_pending"); self.jz(ok); self.fail(); self.place(ok) }
    /// Await `it.__anext__()`; jumps to `out` on StopAsyncIteration.
    fn anext(&mut self, it: u32, out: Label) {
        let (h, ok) = (self.label(), self.label()); let old = std::mem::replace(&mut self.f.handler, h); let t = self.temps(1);
        self.dunder_call(it, "__anext__"); self.await_(); self.put(t); self.f.handler = old; self.jump(ok);
        self.place(h); self.rt("rt_stop_async"); self.ji(out); self.jump(old); self.place(ok); self.get(t); self.f.tsp -= 1;
    }
    fn genexp(&mut self, c: &'static ExprGenerator) {
        let id = self.scope_of(key(c, BODY)); let gens = &c.generators[..];
        let t = self.temps(2); self.iter_of(&gens[0]); self.put(t + 1); self.safe();
        let q = self.m.scopes.s[id].qualname.clone(); let a = self.m.scopes.s[id].is_async; self.at(c.range());
        let code = self.unit(id, "<genexpr>", &q, if a { 12 } else { 4 }, (1, 1, 0), vec![".0".into()], None, |g| {
            let it = g.slot(id, ".0");
            g.comp_loop(gens, 0, it, &mut |g| {
                if let Expr::Starred(s) = &*c.elt { let m = g.f.tsp; let i = g.temps(1); g.expr(&s.value); g.rt("rt_iter"); g.chk(); g.put(i); let (top, out) = (g.label(), g.label()); g.place(top); g.next(i, out); g.yield_(); g.w(I::Drop); g.jump(top); g.place(out); g.exhausted(); g.f.tsp = m }
                else { g.expr(&c.elt); g.yield_(); g.w(I::Drop) }
                g.safe();
            });
        });
        self.closure(id, code, Opd::Imm(0), Opd::Imm(0), Opd::Imm(0)); self.put(t); self.safe(); self.get(t); self.ptr(t + 1); self.i32(1); self.imm(0); self.rt("rt_call"); self.chk();
    }

    // ------------------------------------------------------------ functions and classes
    /// Make a function object from compiled code; leaves it on the Wasm stack.
    fn closure(&mut self, id: usize, code: u32, def: Opd, kwd: Opd, ann: Opd) {
        let free = self.m.scopes.s[id].free.clone();
        let clo = if free.is_empty() { Opd::Imm(0) } else { let b = self.temps(free.len() as u32); for (i, (o, n)) in free.iter().enumerate() { let s = self.slot(*o, n); self.get(s); self.put(b + i as u32) } self.ptr(b); self.i32(free.len() as u32); self.rt("rt_tuple"); self.put(b); self.safe(); Opd::Slot(b) };
        self.i32(code); self.push(def); self.push(kwd); self.push(clo); self.modv(); self.push(ann); self.rt("rt_func");
    }
    fn function(&mut self, id: usize, ps: Option<&'static Parameters>, name: &str, dc: Option<String>, ann: Option<Opd>, body: impl FnOnce(&mut Self)) {
        let empty: &'static Parameters = Box::leak(Box::default()); let ps = ps.unwrap_or(empty); let m = self.f.tsp;
        let pos: Vec<&'static ParameterWithDefault> = ps.posonlyargs.iter().chain(ps.args.iter()).collect();
        let defs: Vec<E> = pos.iter().filter_map(|p| p.default.as_deref()).collect();
        let dslot = self.temps(2);
        let def = if defs.is_empty() { Opd::Imm(0) } else { let b = self.args(&defs); self.ptr(b); self.i32(defs.len() as u32); self.rt("rt_tuple"); self.put(dslot); self.safe(); Opd::Slot(dslot) };
        let kws: Vec<(String, E)> = ps.kwonlyargs.iter().filter_map(|p| p.default.as_deref().map(|d| (self.mg(&p.parameter.name), d))).collect();
        let kwd = if kws.is_empty() { Opd::Imm(0) } else { let b = self.temps(kws.len() as u32 * 2); for (i, (n, d)) in kws.iter().enumerate() { let i = i as u32; self.expr(d); self.put(b + 2 * i + 1); self.name(n); self.put(b + 2 * i); self.safe() } self.ptr(b); self.i32(kws.len() as u32); self.rt("rt_dict"); self.chk(); self.put(dslot + 1); self.safe(); Opd::Slot(dslot + 1) };
        let code = if let Some(c) = self.f.compiled.get(&id) { *c } else {
            let sc = &self.m.scopes.s[id]; let q = sc.qualname.clone();
            let flags = ps.vararg.is_some() as u32 | (ps.kwarg.is_some() as u32) << 1 | if sc.is_gen { 4 } else { 0 } | if sc.is_async { 8 } else { 0 };
            let mut names: Vec<String> = pos.iter().map(|p| self.mg(&p.parameter.name)).collect(); names.extend(ps.kwonlyargs.iter().map(|p| self.mg(&p.parameter.name)));
            if let Some(v) = &ps.vararg { names.push(self.mg(&v.name)) } if let Some(v) = &ps.kwarg { names.push(self.mg(&v.name)) }
            let c = self.unit(id, name, &q, flags, (pos.len() as u32, ps.posonlyargs.len() as u32, ps.kwonlyargs.len() as u32), names, dc, body);
            self.f.compiled.insert(id, c); c
        };
        self.closure(id, code, def, kwd, ann.unwrap_or(Opd::Imm(0))); self.f.tsp = m;
    }
    fn ret_value(&mut self) { self.w(I::Return); self.safe() }
    /// A one-argument (`format`) function evaluating annotations or a lazy type expression.
    fn thunk(&mut self, k: (usize, u8), name: &str, body: impl FnOnce(&mut Self)) { let id = self.scope_of(k); let q = self.m.scopes.s[id].qualname.clone(); let code = self.unit(id, name, &q, 0, (1, 1, 0), vec![".format".into()], None, body); let m = self.f.tsp; self.closure(id, code, Opd::Imm(0), Opd::Imm(0), Opd::Imm(0)); self.f.tsp = m }
    fn ann_dict(&mut self, l: Vec<(String, E)>) { let b = self.temps(l.len() as u32 * 2); let n = l.len() as u32; for (i, (nm, e)) in l.into_iter().enumerate() { let i = i as u32; self.at(e.range()); let s = self.m.src[e.range()].to_string();
            if self.m.future_ann { self.cstr(&s, false) } else {
                // VALUE evaluates, STRING yields the source text, FORWARDREF turns a NameError into a ForwardRef
                let (txt, bad, end) = (self.label(), self.label(), self.label()); let v = b + 2 * i + 1;
                self.get(0); self.rt("rt_ann_format"); self.i32(4); self.w(I::I32Eq); self.ji(txt);
                let old = std::mem::replace(&mut self.f.handler, bad); self.star_ann(e); self.put(v); self.f.handler = old; self.jump(end);
                self.place(bad); self.get(0); self.cstr(&s, false); self.rt("rt_ann_fwd"); self.chk(); self.put(v); self.jump(end);
                self.place(txt); self.cstr(&s, false); self.put(v); self.place(end); self.get(v)
            } self.put(b + 2 * i + 1); self.name(&nm); self.put(b + 2 * i); self.safe() } self.ptr(b); self.i32(n); self.rt("rt_dict"); self.chk(); self.ret_value() }
    fn star_ann(&mut self, e: E) { if let Expr::Starred(s) = e { self.expr(&s.value); let t = self.temps(5); self.put(t); self.safe(); self.get(t); self.i32(1); self.w(I::I32Const(-1)); self.ptr(t + 1); self.rt("rt_unpack"); self.chkd(); self.get(t + 1); self.f.tsp -= 5 } else { self.expr(e) } }
    fn annotate(&mut self, body: &'static [Stmt], k: (usize, u8)) { let l: Vec<(String, E)> = collect_ann(body).into_iter().map(|a| (self.mg(&a.target.as_name_expr().unwrap().id), &*a.annotation as E)).collect(); self.thunk(k, "__annotate__", |g| g.ann_dict(l)) }

    /// Run `f` inside an inlined type-parameter scope; `f` receives the slot of the parameter tuple.
    fn tparams(&mut self, tp: Option<&'static TypeParams>, f: impl FnOnce(&mut Self, Option<u32>)) {
        let Some(tp) = tp else { return f(self, None) };
        let id = self.scope_of(key(tp, TPARAMS)); let old = std::mem::replace(&mut self.f.scope, id); let n = tp.type_params.len() as u32;
        self.cells(id); let b = self.temps(n + 1);
        for (i, p) in tp.type_params.iter().enumerate() {
            let (nm, kind, bound, dflt) = match p { TypeParam::TypeVar(t) => (&t.name, "TypeVar", t.bound.as_deref(), t.default.as_deref()), TypeParam::TypeVarTuple(t) => (&t.name, "TypeVarTuple", None, t.default.as_deref()), TypeParam::ParamSpec(t) => (&t.name, "ParamSpec", None, t.default.as_deref()) };
            let a = self.temps(4); self.name(nm); self.put(a);
            match bound { Some(e) => self.thunk(key(p, BOUND), nm, |g| { g.expr(e); g.ret_value() }), None => self.imm(NONE) } self.put(a + 1); self.imm(if bound.is_some_and(|b| b.is_tuple_expr()) { TRUE } else { FALSE }); self.put(a + 2);
            match dflt { Some(e) => self.thunk(key(p, DEFAULT), nm, |g| { g.star_ann(e); g.ret_value() }), None => self.imm(NONE) } self.put(a + 3); self.safe();
            self.lib("_typing", &format!("_mk_{}", kind)); self.ptr(a); self.i32(4); self.imm(0); self.rt("rt_call"); self.chk(); self.put(b + i as u32); self.get(b + i as u32); self.f.tsp = a; let nm = self.mg(nm); self.store(&nm); self.safe();
        }
        self.ptr(b); self.i32(n); self.rt("rt_tuple"); self.put(b + n); self.safe();
        f(self, Some(b + n)); self.f.scope = old;
    }
    fn decorate(&mut self, ds: &[Opd], ranges: &[TextRange], v: u32) { for (d, r) in ds.iter().zip(ranges).rev() { self.at(*r); self.push(*d); self.ptr(v); self.i32(1); self.imm(0); self.rt("rt_call"); self.chk(); self.put(v); self.safe() } }
    fn def(&mut self, f: &'static StmtFunctionDef) {
        let mut ds = vec![]; let mut rs = vec![]; for d in &f.decorator_list { self.at(d.expression.range()); ds.push(self.opd(&d.expression)); rs.push(d.expression.range()) }
        self.at(f.name.range()); let v = self.temps(1);
        self.tparams(f.type_params.as_deref(), |g, tp| {
            let ann = fn_annotations(f);
            let a = if ann.is_empty() { None } else { let l = ann.into_iter().map(|(n, e)| (g.mg(&n), e)).collect(); g.thunk(key(f, ANNOT), "__annotate__", |g| g.ann_dict(l)); let t = g.temps(1); g.put(t); g.safe(); Some(Opd::Slot(t)) };
            let id = g.scope_of(key(f, BODY)); g.at(f.name.range());
            g.function(id, Some(&f.parameters), &f.name, doc(&f.body), a, |g| g.stmts(&f.body)); g.put(v); g.safe();
            if let Some(t) = tp { g.get(v); g.name("__type_params__"); g.get(t); g.rt("rt_setattr"); g.chkd(); g.safe() }
        });
        self.decorate(&ds, &rs, v); self.get(v); let n = self.mg(&f.name); self.store(&n);
    }
    fn class(&mut self, c: &'static StmtClassDef) {
        let mut ds = vec![]; let mut rs = vec![]; for d in &c.decorator_list { self.at(d.expression.range()); ds.push(self.opd(&d.expression)); rs.push(d.expression.range()) }
        self.at(c.name.range()); let v = self.temps(1);
        self.tparams(c.type_params.as_deref(), |g, tp| {
            if let Some(t) = tp { g.get(t); g.store(".type_params"); g.safe() }
            let gen = tp.map(|t| { let x = g.temps(2); g.lib("_typing", "_generic"); g.put(x); g.get(t); g.put(x + 1); g.get(x); g.ptr(x + 1); g.i32(1); g.imm(0); g.rt("rt_call"); g.chk(); g.put(x); g.safe(); Opd::Slot(x) });
            let empty: &'static Arguments = Box::leak(Box::new(Arguments { range: Default::default(), node_index: Default::default(), args: Default::default(), keywords: Default::default() }));
            let (bases, kw) = g.collect_args(c.arguments.as_deref().unwrap_or(empty), gen); g.get(bases); g.rt("rt_to_tuple"); g.put(bases); g.safe();
            let ns = g.temps(1); g.i32(0); g.i32(0); g.rt("rt_dict"); g.put(ns); g.safe();
            let id = g.scope_of(key(c, BODY)); let sc = &g.m.scopes.s[id]; let q = sc.qualname.clone(); let annotated = sc.annotated;
            let cached = g.f.compiled.get(&id).copied();
            let code = cached.unwrap_or_else(|| g.unit(id, &c.name, &q, 16, (1, 1, 0), vec![".ns".into()], None, |g| {
                let set = |g: &mut Self, n: &str| { g.w(I::LocalSet(A)); g.get(0); g.name(n); g.w(I::LocalGet(A)); g.rt("rt_dict_set"); g.chkd(); g.safe() };
                let mn = g.m.name.clone(); g.name(&mn); set(g, "__module__"); g.name(&q); set(g, "__qualname__");
                if let Some(d) = doc(&c.body) { g.cstr(&d, false); set(g, "__doc__") }
                if c.type_params.is_some() { g.load(".type_params"); set(g, "__type_params__") }
                if annotated { g.annotate(&c.body, (c.body.as_ptr() as usize, ANNOT)); set(g, "__annotate__") }
                if g.m.scopes.s[id].cells.contains("__class__") { let s = g.slot(id, "__class__"); g.get(s); set(g, "__classcell__") }
                g.stmts(&c.body);
            }));
            g.f.compiled.insert(id, code);
            g.closure(id, code, Opd::Imm(0), Opd::Imm(0), Opd::Imm(0)); g.put(v); g.safe(); g.get(v); g.ptr(ns); g.i32(1); g.imm(0); g.rt("rt_call"); g.chkd(); g.safe();
            g.name(&c.name); g.get(bases); match kw { Some(k) => g.get(k), None => g.imm(0) } g.get(ns); g.rt("rt_build_class"); g.chk(); g.put(v); g.safe();
        });
        self.decorate(&ds, &rs, v); self.get(v); let n = self.mg(&c.name); self.store(&n);
    }

    // ------------------------------------------------------------ assignment
    /// Assign the value on the Wasm stack.
    fn assign(&mut self, t: E) {
        let m = self.f.tsp;
        match t {
            Expr::Name(n) => { let n = self.mg(&n.id); self.store(&n) }
            Expr::Attribute(a) => { let v = self.temps(1); self.put(v); self.safe(); self.expr(&a.value); let n = self.mg(&a.attr); self.name(&n); self.get(v); self.rt("rt_setattr"); self.chkd() }
            Expr::Subscript(s) => { let v = self.temps(1); self.put(v); self.safe(); self.pair(&s.value, &s.slice); self.w(I::LocalGet(A)); self.w(I::LocalGet(B)); self.get(v); self.rt("rt_setitem"); self.chkd() }
            Expr::Tuple(ExprTuple { elts, .. }) | Expr::List(ExprList { elts, .. }) => {
                let n = elts.len() as u32; let star = elts.iter().position(|x| x.is_starred_expr()).map_or(-1, |i| i as i32);
                let v = self.temps(n + 1); self.put(v); self.safe(); self.get(v); self.i32(n); self.w(I::I32Const(star)); self.ptr(v + 1); self.rt("rt_unpack"); self.chkd(); self.safe();
                for (i, x) in elts.iter().enumerate() { self.get(v + 1 + i as u32); self.assign(x); self.safe() }
            }
            Expr::Starred(s) => self.assign(&s.value),
            _ => unreachable!("bad target"),
        }
        self.f.tsp = m;
    }
    fn delete(&mut self, t: E) {
        match t {
            Expr::Name(n) => { let n = self.mg(&n.id); self.del(&n) }
            Expr::Attribute(a) => { self.expr(&a.value); let n = self.mg(&a.attr); self.name(&n); self.imm(0); self.rt("rt_setattr"); self.chkd() }
            Expr::Subscript(s) => { self.pair(&s.value, &s.slice); self.w(I::LocalGet(A)); self.w(I::LocalGet(B)); self.imm(0); self.rt("rt_setitem"); self.chkd() }
            Expr::Tuple(ExprTuple { elts, .. }) | Expr::List(ExprList { elts, .. }) => for x in elts { self.delete(x); self.safe() },
            _ => unreachable!("bad del target"),
        }
    }

    // ------------------------------------------------------------ statements
    fn stmts(&mut self, b: &'static [Stmt]) { for s in b { let m = self.f.tsp; self.at(s.range()); self.safe(); self.stmt(s); self.safe(); self.f.tsp = m } }
    /// Leave every context down to depth `to`, running finally/with/except epilogues.
    fn unwind(&mut self, to: usize) {
        let saved = self.f.unw.clone(); let hs = self.f.hs.clone(); let h = self.f.handler; let bd = self.f.bound.clone();
        while self.f.unw.len() > to {
            let u = self.f.unw.pop().unwrap(); self.f.handler = hs[self.f.unw.len()];
            match u { Unw::Loop(..) | Unw::Plain => {} Unw::Finally(b) => self.stmts(b), Unw::With(x, a) => self.exit_ok(x, a), Unw::Handler(s) => { self.get(s); self.rt("rt_uncatch") } Unw::Unbind(n) => self.clear(&n) }
            self.safe();
        }
        self.f.unw = saved; self.f.hs = hs; self.f.handler = h; self.f.bound = bd;
    }
    fn push_unw(&mut self, u: Unw, handler: Label) { let d = self.f.unw.len(); self.f.hs.truncate(d); self.f.hs.push(self.f.handler); self.f.unw.push(u); self.f.handler = handler }
    fn pop_unw(&mut self) { self.f.unw.pop(); let d = self.f.unw.len(); self.f.handler = self.f.hs[d]; self.f.hs.truncate(d) }

    fn stmt(&mut self, s: &'static Stmt) {
        match s {
            Stmt::Expr(e) => if self.constant(&e.value).is_none() { self.expr(&e.value); self.w(I::Drop) },
            Stmt::Assign(a) => {
                if let ([Expr::Tuple(t)], Expr::Tuple(v)) = (&a.targets[..], &*a.value) { if t.elts.len() == v.elts.len() && !t.elts.iter().chain(v.elts.iter()).any(|x| x.is_starred_expr()) { let l: Vec<E> = v.elts.iter().collect(); let b = self.args(&l); for (i, x) in t.elts.iter().enumerate() { self.get(b + i as u32); self.assign(x); self.safe() } return } }
                if a.targets.len() == 1 { self.expr(&a.value); self.assign(&a.targets[0]) } else { let v = self.opd(&a.value); for t in &a.targets { self.push(v); self.assign(t); self.safe() } }
            }
            Stmt::AugAssign(a) => {
                let op = binop_code(a.op) | 16;
                match &*a.target {
                    Expr::Name(_) => { let t: E = &a.target; self.pair(t, &a.value); self.binop(op); self.assign(t) }
                    Expr::Attribute(t) => { let o = self.opd(&t.value); let n = self.mg(&t.attr); self.push(o); self.name(&n); self.rt("rt_getattr"); self.chk(); let l = self.temps(1); self.put(l); self.safe(); self.expr(&a.value); self.w(I::LocalSet(B)); self.get(l); self.w(I::LocalSet(A)); self.binop(op); self.put(l); self.safe(); self.push(o); self.name(&n); self.get(l); self.rt("rt_setattr"); self.chkd() }
                    Expr::Subscript(t) => { let o = self.opd(&t.value); let i = self.opd(&t.slice); self.push(o); self.push(i); self.rt("rt_getitem"); self.chk(); let l = self.temps(1); self.put(l); self.safe(); self.expr(&a.value); self.w(I::LocalSet(B)); self.get(l); self.w(I::LocalSet(A)); self.binop(op); self.put(l); self.safe(); self.push(o); self.push(i); self.get(l); self.rt("rt_setitem"); self.chkd() }
                    _ => unreachable!(),
                }
            }
            Stmt::AnnAssign(a) => if let Some(v) = &a.value { self.expr(v); self.assign(&a.target) } else { match &*a.target { Expr::Attribute(t) => { self.expr(&t.value); self.w(I::Drop) } Expr::Subscript(t) => { self.expr(&t.value); self.w(I::Drop); self.safe(); self.expr(&t.slice); self.w(I::Drop) } _ => {} } },
            Stmt::Return(r) => {
                match &r.value { Some(v) => self.expr(v), None => self.imm(NONE) }
                if self.f.unw.iter().any(|u| !matches!(u, Unw::Loop(..) | Unw::Plain)) { let t = self.temps(1); self.put(t); self.safe(); self.unwind(0); self.get(t) }
                self.ret_value();
            }
            Stmt::Delete(d) => for t in &d.targets { self.delete(t); self.safe() },
            Stmt::Pass(_) | Stmt::Global(_) | Stmt::Nonlocal(_) => {}
            Stmt::Break(_) | Stmt::Continue(_) => { let i = self.f.unw.iter().rposition(|u| matches!(u, Unw::Loop(..))).unwrap(); let Unw::Loop(b, c) = self.f.unw[i] else { unreachable!() }; self.unwind(i + 1); self.jump(if s.is_break_stmt() { b } else { c }) }
            Stmt::If(i) => {
                let end = self.label(); let mut next = self.label(); let mut acc: Option<HashSet<String>> = None;
                let mut arm = |g: &mut Self, test: Option<E>, body: &'static [Stmt], next: Label| { if let Some(t) = test { g.at(t.range()); g.jump_if(t, false, next) } let b0 = g.f.bound.clone(); g.stmts(body); let b1 = std::mem::replace(&mut g.f.bound, b0); if !terminates(body) { g.jump(end); acc = Some(match acc.take() { None => b1, Some(a) => a.intersection(&b1).cloned().collect() }) } };
                arm(self, Some(&i.test), &i.body, next); self.place(next); let mut has_else = false;
                for c in &i.elif_else_clauses { match &c.test { Some(t) => { next = self.label(); arm(self, Some(t), &c.body, next); self.place(next) } None => { has_else = true; arm(self, None, &c.body, next) } } }
                self.place(end); if let Some(a) = acc { if has_else { self.f.bound = a } else { self.meet(a) } }
            }
            Stmt::While(w) => {
                let (top, els, brk) = (self.label(), self.label(), self.label()); self.place(top); self.poll(); self.jump_if(&w.test, false, els); let bd = self.f.bound.clone();
                self.push_unw(Unw::Loop(brk, top), self.f.handler); self.stmts(&w.body); self.pop_unw(); self.jump(top); self.place(els); self.f.bound = bd.clone(); self.stmts(&w.orelse); self.place(brk); self.f.bound = bd;
            }
            Stmt::For(f) => {
                let it = self.temps(1); self.expr(&f.iter); if f.is_async { self.put(it); self.dunder_call(it, "__aiter__") } else { self.rt("rt_iter"); self.chk() } self.put(it); self.safe();
                let (top, els, brk) = (self.label(), self.label(), self.label()); let bd = self.f.bound.clone(); self.place(top); self.poll(); self.at(s.range());
                if f.is_async { self.anext(it, els) } else { self.next(it, els) }
                self.assign(&f.target); self.safe(); self.push_unw(Unw::Loop(brk, top), self.f.handler); self.stmts(&f.body); self.pop_unw(); self.jump(top);
                self.place(els); self.at(s.range()); if !f.is_async { self.exhausted() } self.f.bound = bd.clone(); self.stmts(&f.orelse); self.place(brk); self.f.bound = bd;
            }
            Stmt::Assert(a) => { let ok = self.label(); self.jump_if(&a.test, true, ok); let t = self.temps(1); if let Some(m) = &a.msg { self.expr(m); self.put(t); self.safe() } self.builtin("AssertionError"); self.ptr(t); self.i32(a.msg.is_some() as u32); self.imm(0); self.rt("rt_call"); self.chk(); self.imm(0); self.rt("rt_raise"); self.fail(); self.place(ok) }
            Stmt::Raise(r) => match &r.exc {
                None => { self.imm(0); self.rt("rt_reraise"); let h = self.f.handler; self.jump(h) }
                Some(e) => { let x = self.opd(e); let c = match &r.cause { Some(c) => self.opd(c), None => Opd::Imm(0) }; self.push(x); self.push(c); self.rt("rt_raise"); self.at(s.range()); self.fail() }
            },
            Stmt::Try(t) => self.try_(t),
            Stmt::With(w) => self.with(&w.items, &w.body, w.is_async),
            Stmt::FunctionDef(f) => self.def(f),
            Stmt::ClassDef(c) => self.class(c),
            Stmt::Import(i) => for a in &i.names {
                let top = a.name.split('.').next().unwrap();
                if i.is_lazy { self.name(&a.name); self.imm(if a.asname.is_some() { 0 } else { NONE }); self.rt("rt_lazy") }
                else { self.name(&a.name); self.rt("rt_import"); self.chk(); if a.asname.is_none() && top != a.name.as_str() { self.w(I::Drop); self.name(top); self.rt("rt_import"); self.chk() } }
                let n = self.mg(a.asname.as_ref().map_or(top, |n| n.as_str())); self.store(&n); self.safe();
            },
            Stmt::ImportFrom(i) => {
                let m = resolve(&self.m.package, i.level, i.module.as_deref().unwrap_or("")); if m.as_deref() == Some("__future__") && !i.is_lazy { return }
                let Some(m) = m else { self.builtin("ImportError"); let t = self.temps(1); self.cstr("attempted relative import with no known parent package", false); self.put(t); self.ptr(t); self.i32(1); self.imm(0); self.rt("rt_call"); self.imm(0); self.rt("rt_raise"); self.fail(); return };
                let t = self.temps(1); if !i.is_lazy { self.name(&m); self.rt("rt_import"); self.chk(); self.put(t); self.safe() }
                for a in &i.names {
                    if &a.name == "*" { self.get(t); self.modv(); self.rt("rt_import_star"); self.chkd(); continue }
                    if i.is_lazy { self.name(&m); self.name(&a.name); self.rt("rt_lazy") } else { self.get(t); self.name(&a.name); self.rt("rt_import_from"); self.chk() }
                    let n = self.mg(a.asname.as_ref().unwrap_or(&a.name)); self.store(&n); self.safe();
                }
            }
            Stmt::TypeAlias(t) => {
                let n = t.name.as_name_expr().unwrap().id.to_string(); let v = self.temps(1);
                self.tparams(t.type_params.as_deref(), |g, tp| { let a = g.temps(4); g.name(&n); g.put(a); g.thunk(key(t, BOUND), &n, |g| { g.expr(&t.value); g.ret_value() }); g.put(a + 1); match tp { Some(t) => g.get(t), None => { g.i32(0); g.i32(0); g.rt("rt_tuple") } } g.put(a + 2); let mn = g.m.name.clone(); g.name(&mn); g.put(a + 3); g.safe(); g.lib("_typing", "_mk_alias"); g.ptr(a); g.i32(4); g.imm(0); g.rt("rt_call"); g.chk(); g.put(v); g.safe() });
                self.get(v); let n = self.mg(&n); self.store(&n);
            }
            Stmt::Match(m) => self.match_(m),
            Stmt::IpyEscapeCommand(_) => unreachable!(),
        }
    }
    // ------------------------------------------------------------ exceptions
    fn try_(&mut self, t: &'static StmtTry) {
        if !t.finalbody.is_empty() {
            let (h, end) = (self.label(), self.label()); let sv = self.temps(2); let bd = self.f.bound.clone();
            self.push_unw(Unw::Finally(&t.finalbody), h);
            if t.handlers.is_empty() { self.stmts(&t.body); self.stmts(&t.orelse) } else { self.try_except(t) }
            self.pop_unw(); self.safe(); self.stmts(&t.finalbody); let after = std::mem::replace(&mut self.f.bound, bd.clone()); self.jump(end);
            self.place(h); self.ptr(sv); self.rt("rt_catch"); self.put(sv + 1); let h2 = self.label();
            self.push_unw(Unw::Handler(sv), h2); self.stmts(&t.finalbody); self.pop_unw(); self.safe(); self.get(sv); self.rt("rt_uncatch"); self.get(sv + 1); self.rt("rt_reraise"); let o = self.f.handler; self.jump(o);
            self.place(h2); self.get(sv); self.rt("rt_uncatch"); self.jump(o); self.place(end); self.f.bound = after;
        } else { self.try_except(t) }
    }
    fn try_except(&mut self, t: &'static StmtTry) {
        let (h, end) = (self.label(), self.label()); let sv = self.temps(2); let ex = sv + 1; let bd = self.f.bound.clone(); let outer = self.f.handler;
        self.push_unw(Unw::Plain, h); self.stmts(&t.body); self.pop_unw(); self.safe(); self.stmts(&t.orelse); self.jump(end);
        let mut acc = std::mem::replace(&mut self.f.bound, bd.clone());
        self.place(h); self.ptr(sv); self.rt("rt_catch"); self.put(ex); self.safe();
        if t.is_star { self.star_handlers(t, sv, ex, end); self.f.bound = bd; return }
        let bad = self.label(); // exception raised inside a handler: restore handled state, propagate
        for hd in &t.handlers {
            let ExceptHandler::ExceptHandler(hd) = hd; let next = self.label(); self.f.bound = bd.clone(); self.at(hd.range());
            self.push_unw(Unw::Handler(sv), bad);
            if let Some(ty) = &hd.type_ { self.expr(ty); self.w(I::LocalSet(A)); self.get(ex); self.w(I::LocalGet(A)); self.rt("rt_exc_match"); self.chk32(); self.jz(next); self.safe() }
            if let Some(n) = &hd.name {
                let n = self.mg(n); let hn = self.label(); self.get(ex); self.store(&n); self.safe(); self.push_unw(Unw::Unbind(n.clone()), hn); self.stmts(&hd.body); self.pop_unw(); self.safe(); self.clear(&n);
                self.pop_unw(); self.get(sv); self.rt("rt_uncatch"); self.jump(end); self.place(hn); self.clear(&n); self.jump(bad);
            } else { self.stmts(&hd.body); self.pop_unw(); self.safe(); self.get(sv); self.rt("rt_uncatch"); self.jump(end) }
            if !terminates(&hd.body) { acc = acc.intersection(&self.f.bound).cloned().collect() }
            self.place(next);
        }
        self.get(sv); self.rt("rt_uncatch"); self.get(ex); self.rt("rt_reraise"); self.jump(outer);
        self.place(bad); self.get(sv); self.rt("rt_uncatch"); self.jump(outer);
        self.place(end); self.f.bound = acc;
    }
    fn star_handlers(&mut self, t: &'static StmtTry, sv: u32, ex: u32, end: Label) {
        let outer = self.f.handler; let bad = self.label(); let x = self.temps(6); let (rest, raised, dst, sv2) = (x, x + 1, x + 2, x + 4);
        self.get(ex); self.put(rest); self.i32(0); self.i32(0); self.rt("rt_list"); self.put(raised); self.safe();
        for hd in &t.handlers {
            let ExceptHandler::ExceptHandler(hd) = hd; let next = self.label(); self.at(hd.range());
            self.push_unw(Unw::Handler(sv), bad); self.expr(hd.type_.as_ref().unwrap()); self.w(I::LocalSet(A)); self.get(rest); self.w(I::LocalGet(A)); self.ptr(dst); self.rt("rt_eg_match"); self.chk32(); self.jz(next); self.safe();
            self.get(dst + 1); self.put(rest); self.get(dst); self.rt("rt_reraise"); self.ptr(sv2); self.rt("rt_catch"); self.w(I::Drop); self.safe();
            let (hn, done) = (self.label(), self.label());
            self.push_unw(Unw::Handler(sv2), hn); let nm = hd.name.as_ref().map(|n| self.mg(n));
            if let Some(n) = &nm { self.get(dst); self.store(n); self.safe(); let h = self.f.handler; self.push_unw(Unw::Unbind(n.clone()), h) }
            self.stmts(&hd.body); if nm.is_some() { self.pop_unw() } self.pop_unw(); self.safe(); self.jump(done);
            self.place(hn); self.ptr(sv2 + 1); self.rt("rt_catch"); self.w(I::LocalSet(A)); self.get(raised); self.w(I::LocalGet(A)); self.rt("rt_append"); self.get(sv2 + 1); self.rt("rt_uncatch"); self.place(done);
            if let Some(n) = &nm { self.clear(n) } self.get(sv2); self.rt("rt_uncatch"); self.pop_unw(); self.place(next);
        }
        self.get(sv); self.rt("rt_uncatch"); self.get(rest); self.get(raised); self.rt("rt_eg_finish"); self.jz(end); self.jump(outer);
        self.place(bad); self.get(sv); self.rt("rt_uncatch"); self.jump(outer); self.place(end);
    }
    fn exit_ok(&mut self, x: u32, a: bool) { let b = self.temps(3); for i in 0..3 { self.putimm(b + i, NONE) } self.get(x); self.ptr(b); self.i32(3); self.imm(0); self.rt("rt_call"); self.chk(); if a { self.await_() } self.w(I::Drop); self.f.tsp -= 3 }
    fn with(&mut self, items: &'static [WithItem], body: &'static [Stmt], a: bool) {
        let Some((it, rest)) = items.split_first() else { return self.stmts(body) };
        let line = self.f.line; let m = self.temps(6); let (exit, val, sv, args) = (m, m + 1, m + 2, m + 3); self.at(it.range());
        self.expr(&it.context_expr); self.put(val); self.safe(); self.get(val); self.name(if a { "__aexit__" } else { "__exit__" }); self.rt("rt_dunder"); self.chk(); self.put(exit); self.safe();
        self.dunder_call(val, if a { "__aenter__" } else { "__enter__" }); if a { self.await_() } self.put(val); self.safe();
        let (h, end) = (self.label(), self.label()); let bd = self.f.bound.clone();
        self.push_unw(Unw::With(exit, a), h); if let Some(t) = &it.optional_vars { self.get(val); self.assign(t); self.safe() }
        self.with(rest, body, a); self.pop_unw(); self.safe(); self.f.line = line; self.exit_ok(exit, a); self.safe(); self.jump(end);
        // the exception path: call exit(type, exc, tb)
        self.place(h); self.f.line = line; self.ptr(sv); self.rt("rt_catch"); self.put(args + 1); let h2 = self.label(); let swallow = self.label();
        self.push_unw(Unw::Handler(sv), h2); self.get(args + 1); self.name("__class__"); self.rt("rt_getattr"); self.chk(); self.put(args); self.get(args + 1); self.name("__traceback__"); self.rt("rt_getattr"); self.chk(); self.put(args + 2); self.get(args + 1); self.put(val); self.safe();
        self.get(exit); self.ptr(args); self.i32(3); self.imm(0); self.rt("rt_call"); self.chk(); if a { self.await_() } self.truth(); self.ji(swallow); self.pop_unw(); self.safe();
        let o = self.f.handler; self.get(sv); self.rt("rt_uncatch"); self.get(val); self.rt("rt_reraise"); self.jump(o); self.place(h2); self.get(sv); self.rt("rt_uncatch"); self.jump(o);
        self.place(swallow); self.get(sv); self.rt("rt_uncatch"); self.place(end); self.f.bound = bd;
    }

    // ------------------------------------------------------------ match
    fn match_(&mut self, m: &'static StmtMatch) {
        let v = self.temps(1); self.expr(&m.subject); self.put(v); self.safe(); let end = self.label(); let bd = self.f.bound.clone();
        for c in &m.cases {
            let mk = self.f.tsp; let next = self.label(); let mut caps = vec![]; self.at(c.pattern.range()); self.pattern(&c.pattern, v, next, &mut caps);
            for (n, s) in caps { self.get(s); self.store(&n); self.safe() }
            if let Some(g) = &c.guard { self.jump_if(g, false, next) }
            self.stmts(&c.body); self.jump(end); self.place(next); self.f.tsp = mk; self.f.bound = bd.clone();
        }
        self.place(end);
    }
    fn pattern(&mut self, p: &'static Pattern, v: u32, fail: Label, caps: &mut Vec<(String, u32)>) {
        match p {
            Pattern::MatchValue(x) => { self.expr(&x.value); self.w(I::LocalSet(B)); self.get(v); self.w(I::LocalSet(A)); self.fast_cmp(0, true); self.jz(fail) }
            Pattern::MatchSingleton(x) => { self.get(v); self.imm(match x.value { Singleton::None => NONE, Singleton::True => TRUE, Singleton::False => FALSE }); self.w(I::I64Ne); self.ji(fail) }
            Pattern::MatchAs(x) => { if let Some(q) = &x.pattern { self.pattern(q, v, fail, caps) } if let Some(n) = &x.name { let t = self.temps(1); self.get(v); self.put(t); caps.push((self.mg(n), t)) } }
            Pattern::MatchStar(_) => unreachable!(),
            Pattern::MatchOr(o) => {
                let names = binds(&o.patterns[0]); let b = self.temps(names.len() as u32); let ok = self.label(); let n = o.patterns.len();
                for (i, q) in o.patterns.iter().enumerate() {
                    let nx = if i + 1 < n { self.label() } else { fail }; let mut c = vec![]; self.pattern(q, v, nx, &mut c); self.safe();
                    for (j, x) in names.iter().enumerate() { let x = self.mg(x); let s = c.iter().find(|y| y.0 == x).unwrap().1; self.get(s); self.put(b + j as u32) }
                    self.jump(ok); if i + 1 < n { self.place(nx) }
                }
                self.place(ok); for (j, x) in names.iter().enumerate() { caps.push((self.mg(x), b + j as u32)) }
            }
            Pattern::MatchSequence(s) => {
                let star = s.patterns.iter().position(|x| x.is_match_star()); let n = s.patterns.len() as u32;
                self.get(v); self.rt("rt_match_seq"); self.w(I::LocalTee(M)); self.i32(0); self.w(I::I32LtS); self.ji(fail); self.w(I::LocalGet(M)); self.i32(if star.is_some() { n - 1 } else { n }); self.w(if star.is_some() { I::I32LtS } else { I::I32Ne }); self.ji(fail); self.safe();
                if n == 0 { return }
                let b = self.temps(n); self.get(v); self.i32(n); self.w(I::I32Const(star.map_or(-1, |x| x as i32))); self.ptr(b); self.rt("rt_unpack"); self.chkd(); self.safe();
                for (i, q) in s.patterns.iter().enumerate() { if let Pattern::MatchStar(x) = q { if let Some(nm) = &x.name { caps.push((self.mg(nm), b + i as u32)) } } else { self.pattern(q, b + i as u32, fail, caps) } self.safe() }
            }
            Pattern::MatchMapping(m) => {
                self.get(v); self.rt("rt_match_map"); self.jz(fail); self.safe(); let prs: Vec<_> = m.key_pattern_pairs().collect(); let n = prs.len() as u32; let ks = self.temps(n); let vs = self.temps(n);
                for (i, (k, _)) in prs.iter().enumerate() { self.expr(k); self.put(ks + i as u32); self.safe(); self.get(v); self.get(ks + i as u32); self.rt("rt_match_key"); self.w(I::LocalSet(A)); self.w(I::LocalGet(A)); self.w(I::I64Eqz); self.ji(fail); self.w(I::LocalGet(A)); self.put(vs + i as u32); self.safe() }
                for (i, (_, q)) in prs.iter().enumerate() { self.pattern(q, vs + i as u32, fail, caps); self.safe() }
                for i in &m.items { if let MappingPatternItem::Rest(r) = i { let t = self.temps(1); self.get(v); self.ptr(ks); self.i32(n); self.rt("rt_match_rest"); self.chk(); self.put(t); caps.push((self.mg(r), t)) } }
            }
            Pattern::MatchClass(c) => {
                let cl = self.opd(&c.cls); let pos: Vec<&'static Pattern> = c.arguments.items.iter().filter_map(|x| if let PatternOrKeyword::Pattern(p) = x { Some(p) } else { None }).collect(); let kw: Vec<&'static PatternKeyword> = c.arguments.items.iter().filter_map(|x| if let PatternOrKeyword::Keyword(p) = x { Some(p) } else { None }).collect();
                let names = kw.iter().map(|k| Item::Slot({ let n = self.mg(&k.attr); self.p.str(&n) })).collect(); let ns = self.p.cnst(Const::Tuple(names, false)); let b = self.temps((pos.len() + kw.len()) as u32);
                self.get(v); self.push(cl); self.i32(pos.len() as u32); self.stat(ns); self.ptr(b); self.rt("rt_match_class"); self.chk32(); self.jz(fail); self.safe();
                for (i, q) in pos.into_iter().chain(kw.into_iter().map(|k| &k.pattern)).enumerate() { self.pattern(q, b + i as u32, fail, caps); self.safe() }
            }
        }
    }
}
enum Part { Lit(String), El(&'static InterpolatedStringElement) }
fn binds(p: &Pattern) -> Vec<String> {
    let mut o = vec![]; fn go(p: &Pattern, o: &mut Vec<String>) { match p { Pattern::MatchAs(x) => { if let Some(q) = &x.pattern { go(q, o) } if let Some(n) = &x.name { o.push(n.to_string()) } } Pattern::MatchStar(x) => if let Some(n) = &x.name { o.push(n.to_string()) }, Pattern::MatchSequence(s) => for q in &s.patterns { go(q, o) }, Pattern::MatchMapping(m) => for i in &m.items { match i { MappingPatternItem::KeyPatternPair { pattern, .. } => go(pattern, o), MappingPatternItem::Rest(n) => o.push(n.to_string()) } }, Pattern::MatchClass(c) => for i in &c.arguments.items { go(i.pattern(), o) }, Pattern::MatchOr(x) => go(&x.patterns[0], o), _ => {} } } go(p, &mut o); o
}
fn terminates(b: &[Stmt]) -> bool { matches!(b.last(), Some(Stmt::Return(_) | Stmt::Raise(_) | Stmt::Break(_) | Stmt::Continue(_))) }
pub fn resolve(package: &str, level: u32, m: &str) -> Option<String> {
    if level == 0 { return Some(m.into()) } if package.is_empty() { return None }
    let mut p: Vec<&str> = package.split('.').collect(); for _ in 1..level { p.pop()?; } if p.is_empty() { return None } if !m.is_empty() { p.push(m) } Some(p.join("."))
}
impl F { fn new(scope: usize, code: u32) -> F { F { ops: vec![], nl: 0, scope, host: scope, tsp: 0, max: 0, slots: HashMap::new(), handler: 0, unw: vec![], hs: vec![], line: 1, gen: false, agen: false, code, bound: HashSet::new(), compiled: HashMap::new() } } }
