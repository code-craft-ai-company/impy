//! Linear IR with labels, lowered to structured Wasm.
//! Plain functions use nested block/loop; generators dispatch on a state number.
use wasm_encoder::{BlockType, Function, Instruction as I, ValType};

pub type Label = u32;
#[derive(Clone)]
pub enum Op {
    W(I<'static>), L(Label), J(Label), JI(Label),
    /// i64 on the stack, 0 = exception pending: add a traceback entry and go to the handler.
    Chk(u32, Label), ChkD(u32, Label), Chk32(u32, Label),
    /// The Wasm operand stack is empty here, so a block may open.
    Safe,
    /// Push the dispatch index of a label.
    State(Label),
}
// Wasm locals: parameters fp, func, state/pc, then scratch.
pub const FP: u32 = 0; pub const FUNC: u32 = 1; pub const PC: u32 = 2; pub const T: u32 = 3; pub const A: u32 = 4; pub const B: u32 = 5; pub const X: u32 = 6; pub const N: u32 = 7; pub const M: u32 = 8;
pub fn locals() -> Vec<(u32, ValType)> { vec![(4, ValType::I64), (2, ValType::I32)] }

fn simple(f: &mut Function, op: &Op, tb: u32, code: u32, br: &dyn Fn(Label) -> Vec<I<'static>>, extra: u32) -> bool {
    let bump = |v: Vec<I<'static>>, by: u32| -> Vec<I<'static>> { v.into_iter().map(|i| match i { I::Br(d) => I::Br(d + by), i => i }).collect() };
    let _ = extra;
    let fail = |f: &mut Function, line: u32, l: Label| { if line != 0 { f.instruction(&I::I32Const(line as i32)); f.instruction(&I::I32Const(code as i32)); f.instruction(&I::Call(tb)); } for i in bump(br(l), 1) { f.instruction(&i); } f.instruction(&I::End); };
    match op {
        Op::W(i) => { f.instruction(i); }
        Op::Chk(n, l) => { f.instruction(&I::LocalTee(T)).instruction(&I::I64Eqz).instruction(&I::If(BlockType::Empty)); fail(f, *n, *l); f.instruction(&I::LocalGet(T)); }
        Op::ChkD(n, l) => { f.instruction(&I::I64Eqz).instruction(&I::If(BlockType::Empty)); fail(f, *n, *l); }
        Op::Chk32(n, l) => { f.instruction(&I::LocalTee(N)).instruction(&I::I32Const(-1)).instruction(&I::I32Eq).instruction(&I::If(BlockType::Empty)); fail(f, *n, *l); f.instruction(&I::LocalGet(N)); }
        Op::J(l) => for i in br(*l) { f.instruction(&i); },
        Op::JI(l) => { let v = br(*l); if let [I::Br(d)] = v[..] { f.instruction(&I::BrIf(d)); } else { f.instruction(&I::If(BlockType::Empty)); for i in bump(v, 1) { f.instruction(&i); } f.instruction(&I::End); } }
        Op::Safe => {}
        Op::L(_) | Op::State(_) => return false,
    }
    true
}
fn targets(op: &Op) -> Option<Label> { match op { Op::J(l) | Op::JI(l) | Op::Chk(_, l) | Op::ChkD(_, l) | Op::Chk32(_, l) | Op::State(l) => Some(*l), _ => None } }

pub fn lower(ops: &[Op], nlabels: u32, gen: bool, tb: u32, code: u32) -> Function {
    let mut f = Function::new(locals());
    let mut pos = vec![usize::MAX; nlabels as usize];
    for (i, o) in ops.iter().enumerate() { if let Op::L(l) = o { pos[*l as usize] = i } }
    if gen { dispatch(&mut f, ops, &pos, tb, code) } else { structured(&mut f, ops, &pos, tb, code) }
    f.instruction(&I::Unreachable).instruction(&I::End);
    f
}
fn dispatch(f: &mut Function, ops: &[Op], pos: &[usize], tb: u32, code: u32) {
    let mut used = vec![false; pos.len()]; for o in ops { if let Some(l) = targets(o) { used[l as usize] = true } }
    let mut order: Vec<Label> = (0..pos.len() as u32).filter(|l| used[*l as usize]).collect(); order.sort_by_key(|l| pos[*l as usize]);
    let mut ix = vec![0u32; pos.len()]; for (i, l) in order.iter().enumerate() { ix[*l as usize] = i as u32 + 1 }
    let n = order.len() as u32;
    f.instruction(&I::Loop(BlockType::Empty));
    for _ in 0..=n { f.instruction(&I::Block(BlockType::Empty)); }
    f.instruction(&I::LocalGet(PC)).instruction(&I::BrTable((0..n).collect::<Vec<_>>().into(), n)).instruction(&I::End);
    let mut seg = 0;
    for o in ops {
        let br = |l: Label| vec![I::I32Const(ix[l as usize] as i32), I::LocalSet(PC), I::Br(n - seg)];
        if simple(f, o, tb, code, &br, 0) { continue }
        match o { Op::State(l) => { f.instruction(&I::I32Const(ix[*l as usize] as i32)); } Op::L(l) if used[*l as usize] => { f.instruction(&I::End); seg += 1; } _ => {} }
    }
    f.instruction(&I::Unreachable).instruction(&I::End);
}
fn structured(f: &mut Function, ops: &[Op], pos: &[usize], tb: u32, code: u32) {
    // interval per label: forward labels are blocks ending at the label, backward labels loops starting there
    let mut safe = vec![0usize; ops.len() + 1]; let mut s = 0; for (i, o) in ops.iter().enumerate() { if matches!(o, Op::Safe | Op::L(_)) { s = i } safe[i] = s }
    let mut fwd = vec![usize::MAX; pos.len()]; let mut back = vec![0usize; pos.len()];
    for (i, o) in ops.iter().enumerate() { if let Some(l) = targets(o) { let l = l as usize; assert!(pos[l] != usize::MAX, "unplaced label"); if pos[l] > i { fwd[l] = fwd[l].min(safe[i]) } else { back[l] = back[l].max(i + 1) } } }
    struct Iv { s: usize, e: usize, l: Label, lp: bool }
    let mut iv: Vec<Iv> = vec![];
    for l in 0..pos.len() { if back[l] > 0 { iv.push(Iv { s: pos[l], e: back[l], l: l as u32, lp: true }) } }
    let mut blocks: Vec<usize> = (0..pos.len()).filter(|l| fwd[*l] != usize::MAX).collect(); blocks.sort_by_key(|l| pos[*l]);
    for l in blocks {
        let (mut st, e) = (fwd[l], pos[l]);
        loop { let mut ch = false; for v in &iv { if v.s < st && st < v.e && v.e < e { st = v.s; ch = true } } if !ch { break } }
        iv.push(Iv { s: st, e, l: l as u32, lp: false });
    }
    // a loop must also enclose whole blocks that end after its last back jump but start inside: those were moved out above;
    // blocks that begin before a loop and end inside it would be irreducible and never arise from structured source.
    iv.sort_by(|a, b| a.s.cmp(&b.s).then(b.e.cmp(&a.e)).then(a.lp.cmp(&b.lp)));
    let mut k = 0; let mut open: Vec<(usize, Label, bool)> = vec![];
    for (i, o) in ops.iter().enumerate() {
        while let Some(&(e, _, _)) = open.last() { if e == i { f.instruction(&I::End); open.pop(); } else { break } }
        debug_assert!(open.iter().all(|x| x.0 > i), "crossing intervals");
        while k < iv.len() && iv[k].s == i { let v = &iv[k]; if v.lp { f.instruction(&I::Loop(BlockType::Empty)); } else { f.instruction(&I::Block(BlockType::Empty)); } open.push((v.e, v.l, v.lp)); k += 1 }
        let br = |l: Label| { let bwd = pos[l as usize] <= i; vec![I::Br(open.iter().rev().position(|x| x.1 == l && x.2 == bwd).unwrap_or_else(|| panic!("label {} not open at op {}", l, i)) as u32)] };
        simple(f, o, tb, code, &br, 0);
    }
    for _ in open { f.instruction(&I::End); }
}
