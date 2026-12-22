//! Parsing plus the errors CPython reports from its compiler rather than its grammar.
use ruff_python_ast::visitor::{self, Visitor};
use ruff_python_ast::*;
use ruff_python_parser::semantic_errors::{LazyImportContext, SemanticSyntaxChecker, SemanticSyntaxContext, SemanticSyntaxError};
use ruff_python_ast::token::TokenKind;
use ruff_text_size::{Ranged, TextRange};
use std::cell::RefCell;

const MAX_BLOCKS: usize = 21;
pub struct SyntaxError { pub range: TextRange, pub msg: String }
#[derive(Clone, Copy, PartialEq)]
enum S { Module, Class, Func(bool), Lambda, Comp(bool), Gen(bool), Annot }
struct C<'a> { src: &'a str, chk: SemanticSyntaxChecker, scopes: Vec<S>, globals: Vec<Vec<(String, TextRange)>>, params: Vec<Vec<String>>, loops: usize, star: Option<usize>, blocks: usize, fdepth: usize, in_try: bool, errs: RefCell<Vec<SyntaxError>>, future: bool }

pub fn parse(src: &'static str) -> Result<&'static [Stmt], Vec<SyntaxError>> {
    let src: &'static str = match barry(src).map_err(|e| vec![e])? { Some(s) => Box::leak(s.into_boxed_str()), None => src };
    let opts = ruff_python_parser::ParseOptions::from(ruff_python_parser::Mode::Module).with_target_version(PythonVersion::PY315);
    let p = ruff_python_parser::parse_unchecked(src, opts);
    let mut e: Vec<SyntaxError> = p.errors().iter().map(|e| SyntaxError { range: e.location, msg: e.error.to_string() }).collect();
    e.extend(p.unsupported_syntax_errors().iter().map(|e| SyntaxError { range: e.range, msg: e.to_string() }));
    if !e.is_empty() { return Err(e) }
    let m: &'static ModModule = Box::leak(Box::new(p.try_into_module().unwrap().into_syntax()));
    let mut c = C { src, chk: SemanticSyntaxChecker::new(), scopes: vec![S::Module], globals: vec![vec![]], params: vec![vec![]], loops: 0, star: None, blocks: 0, fdepth: 0, in_try: false, errs: RefCell::new(vec![]), future: false };
    c.visit_body(&m.body);
    let e = c.errs.into_inner(); if e.is_empty() { Ok(&m.body) } else { Err(e) }
}
impl C<'_> {
    fn push(&mut self, s: S, f: impl FnOnce(&mut Self)) { self.scopes.push(s); self.globals.push(vec![]); self.params.push(vec![]); let saved = (std::mem::take(&mut self.loops), if matches!(s, S::Comp(_) | S::Gen(_)) { self.star } else { self.star.take() }, std::mem::take(&mut self.blocks)); let t = std::mem::replace(&mut self.in_try, false); f(self); (self.loops, self.star, self.blocks) = saved; self.in_try = t; self.scopes.pop(); self.globals.pop(); self.params.pop(); }
    fn checked(&mut self, f: impl FnOnce(&mut SemanticSyntaxChecker, &Self)) { let mut k = std::mem::replace(&mut self.chk, SemanticSyntaxChecker::new()); f(&mut k, self); self.chk = k }
    fn err(&self, range: TextRange, msg: &str) { self.errs.borrow_mut().push(SyntaxError { range, msg: msg.into() }) }
    /// Runs `f` inside `n` more of CPython's statically nested blocks (it allows 21).
    fn block(&mut self, at: TextRange, n: usize, f: impl FnOnce(&mut Self)) { self.blocks += n; if self.blocks > MAX_BLOCKS && self.blocks - n <= MAX_BLOCKS { self.err(at, "too many statically nested blocks") } f(self); self.blocks -= n }
    fn starred(&self, e: &Expr) { if let Expr::Starred(_) = e { self.err(e.range(), "can't use starred expression here") } }
    fn interpolations(&mut self, l: &'static InterpolatedStringElements) {
        for x in l.iter() { if let InterpolatedStringElement::Interpolation(i) = x {
            self.starred(&i.expression); if self.fdepth == 3 { self.err(i.range(), "f-string: expressions nested too deeply") }
            let d = std::mem::take(&mut self.fdepth); self.visit_expr(&i.expression); self.fdepth = d + 1; if let Some(f) = &i.format_spec { self.interpolations(&f.elements) } self.fdepth = d;
        } }
    }
    fn no_yield(&self, r: TextRange) {
        if let Some(S::Comp(_) | S::Gen(_)) = self.scopes.last() { self.err(r, if matches!(self.scopes.last(), Some(S::Gen(_))) { "'yield' inside generator expression" } else { "'yield' inside comprehension" }) }
    }
    fn func(&self) -> Option<S> { self.scopes.iter().rev().find(|s| !matches!(s, S::Comp(_) | S::Gen(_))).copied() }
    fn param_names(&mut self, p: &Parameters) { for x in p.iter() { self.params.last_mut().unwrap().push(x.name().to_string()) } }
    fn sig(&mut self, p: &'static Parameters) { for d in p.posonlyargs.iter().chain(p.args.iter()).chain(p.kwonlyargs.iter()) { if let Some(d) = &d.default { self.visit_expr(d) } } }
    fn comp(&mut self, gens: &'static [Comprehension], elts: &[&'static Expr], g: bool) {
        self.visit_expr(&gens[0].iter); let a = gens.iter().any(|g| g.is_async);
        self.push(if g { S::Gen(a) } else { S::Comp(a) }, |c| { for (i, g) in gens.iter().enumerate() { if i > 0 { c.visit_expr(&g.iter) } c.visit_expr(&g.target); for x in &g.ifs { c.visit_expr(x) } } for e in elts { c.visit_expr(e) } });
    }
}
impl SemanticSyntaxContext for C<'_> {
    fn future_annotations_or_stub(&self) -> bool { self.future }
    fn lazy_import_context(&self) -> Option<LazyImportContext> { match self.func() { Some(S::Func(_) | S::Lambda) => Some(LazyImportContext::Function), Some(S::Class) => Some(LazyImportContext::Class), _ if self.in_try => Some(LazyImportContext::TryExceptBlocks), _ => None } }
    fn python_version(&self) -> PythonVersion { PythonVersion::PY315 }
    fn source(&self) -> &str { self.src }
    fn global(&self, _: &str) -> Option<TextRange> { None } // scope.rs reports these
    fn has_nonlocal_binding(&self, _: &str) -> bool { true } // likewise
    fn in_async_context(&self) -> bool { for s in self.scopes.iter().rev() { match s { S::Func(a) => return *a, S::Gen(_) => return true, S::Comp(_) => continue, _ => return false } } false }
    fn in_await_allowed_context(&self) -> bool { for s in self.scopes.iter().rev() { match s { S::Func(_) | S::Lambda | S::Gen(_) => return true, S::Comp(_) => continue, _ => return false } } false }
    fn in_yield_allowed_context(&self) -> bool { matches!(self.scopes.last(), Some(S::Func(_) | S::Lambda)) }
    fn in_sync_comprehension(&self) -> bool { false }
    fn in_class_body_comprehension(&self) -> bool { let mut c = false; for s in self.scopes.iter().rev() { match s { S::Comp(_) | S::Gen(_) => c = true, S::Class => return c, _ => return false } } false }
    fn in_module_scope(&self) -> bool { self.scopes.len() == 1 }
    fn in_function_scope(&self) -> bool { matches!(self.func(), Some(S::Func(_) | S::Lambda)) }
    fn in_generator_context(&self) -> bool { matches!(self.scopes.last(), Some(S::Gen(_))) }
    fn in_notebook(&self) -> bool { false }
    fn report_semantic_error(&self, e: SemanticSyntaxError) { self.err(e.range, &e.to_string()) }
    fn in_loop_context(&self) -> bool { self.loops > 0 }
    fn is_bound_parameter(&self, n: &str) -> bool { self.params.last().unwrap().iter().any(|p| p == n) }
}
impl Visitor<'static> for C<'_> {
    fn visit_stmt(&mut self, s: &'static Stmt) {
        if let Stmt::ImportFrom(i) = s { if i.module.as_deref() == Some("__future__") { if i.names.iter().any(|a| &a.name == "annotations") { self.future = true } } }
        self.checked(|k, c| k.visit_stmt(s, c));
        match s {
            Stmt::FunctionDef(f) => {
                for d in &f.decorator_list { self.visit_expr(&d.expression) } self.sig(&f.parameters);
                if let Some(t) = &f.type_params { self.push(S::Annot, |c| c.visit_type_params(t)) }
                self.push(S::Annot, |c| for (_, a) in crate::scope::fn_annotations(f) { c.visit_expr(a) });
                self.push(S::Func(f.is_async), |c| { c.param_names(&f.parameters); c.visit_body(&f.body) });
            }
            Stmt::ClassDef(k) => { for d in &k.decorator_list { self.visit_expr(&d.expression) } if let Some(t) = &k.type_params { self.push(S::Annot, |c| c.visit_type_params(t)) } if let Some(a) = &k.arguments { self.visit_arguments(a) } self.push(S::Class, |c| c.visit_body(&k.body)) }
            Stmt::For(f) => { self.visit_expr(&f.iter); self.visit_expr(&f.target); self.loops += 1; self.block(f.range(), 1, |c| c.visit_body(&f.body)); self.loops -= 1; self.visit_body(&f.orelse) }
            Stmt::While(w) => { self.visit_expr(&w.test); self.loops += 1; self.block(w.range(), 1, |c| c.visit_body(&w.body)); self.loops -= 1; self.visit_body(&w.orelse) }
            Stmt::With(w) => { for i in &w.items { self.visit_with_item(i) } self.block(w.range(), w.items.len(), |c| c.visit_body(&w.body)) }
            Stmt::Try(t) => {
                let old = std::mem::replace(&mut self.in_try, true); let fin = !t.finalbody.is_empty() as usize;
                self.block(t.range(), fin, |c| {
                    if t.handlers.is_empty() { return c.visit_body(&t.body) }
                    c.block(t.range(), 1, |c| c.visit_body(&t.body));
                    c.block(t.range(), 2, |c| for (i, ExceptHandler::ExceptHandler(h)) in t.handlers.iter().enumerate() {
                        if h.type_.is_none() && i + 1 < t.handlers.len() { c.err(h.range(), "default 'except:' must be last") }
                        if let Some(e) = &h.type_ { c.visit_expr(e) }
                        let l = c.loops; let s = c.star; if t.is_star { c.star = Some(l) } c.visit_body(&h.body); c.star = s;
                    });
                    c.visit_body(&t.orelse);
                });
                self.block(t.range(), fin, |c| c.visit_body(&t.finalbody)); self.in_try = old
            }
            Stmt::Break(_) | Stmt::Continue(_) if self.star == Some(self.loops) => self.err(s.range(), "'break', 'continue' and 'return' cannot appear in an except* block"),
            Stmt::Return(_) if self.star.is_some() => self.err(s.range(), "'break', 'continue' and 'return' cannot appear in an except* block"),
            Stmt::Expr(x) => { self.starred(&x.value); self.visit_expr(&x.value) }
            Stmt::AnnAssign(a) => { self.visit_expr(&a.target); self.push(S::Annot, |c| c.visit_expr(&a.annotation)); if let Some(v) = &a.value { self.visit_expr(v) } }

            _ => visitor::walk_stmt(self, s),
        }
    }
    fn visit_expr(&mut self, e: &'static Expr) {
        self.checked(|k, c| k.visit_expr(e, c));
        match e {
            Expr::Lambda(l) => { if let Some(p) = &l.parameters { self.sig(p) } self.push(S::Lambda, |c| { if let Some(p) = &l.parameters { c.param_names(p) } c.visit_expr(&l.body) }) }
            Expr::ListComp(c) => self.comp(&c.generators, &[&c.elt], false),
            Expr::SetComp(c) => self.comp(&c.generators, &[&c.elt], false),
            Expr::Generator(c) => self.comp(&c.generators, &[&c.elt], true),
            Expr::DictComp(c) => { let mut l: Vec<&'static Expr> = vec![]; if let Some(k) = &c.key { l.push(k) } l.push(&c.value); self.comp(&c.generators, &l, false) }
            Expr::Yield(_) | Expr::YieldFrom(_) => { self.no_yield(e.range()); visitor::walk_expr(self, e) }
            Expr::FString(f) => for p in f.value.iter() { if let FStringPartRef::FString(f) = p { self.interpolations(&f.elements) } },
            Expr::TString(t) => for t in t.value.iter() { self.interpolations(&t.elements) },
            _ => visitor::walk_expr(self, e),
        }
    }
    fn visit_type_param(&mut self, p: &'static TypeParam) { if p.name().as_str() == "__classdict__" { self.err(p.range(), "reserved name '__classdict__' cannot be used for type parameter") } visitor::walk_type_param(self, p) }
    fn visit_pattern(&mut self, p: &'static Pattern) {
        match p {
            Pattern::MatchOr(o) => for q in &o.patterns[..o.patterns.len() - 1] { if let Some(n) = catch_all(q) { self.err(q.range(), &match n { Some(n) => format!("name capture '{}' makes remaining patterns unreachable", n), None => "wildcard makes remaining patterns unreachable".into() }); break } },
            Pattern::MatchValue(v) if matches!(*v.value, Expr::FString(_) | Expr::TString(_)) => self.err(v.range(), "patterns may only match literals and attribute lookups"),
            _ => {}
        }
        visitor::walk_pattern(self, p)
    }
}
/// `Some(name)` when the pattern matches everything.
fn catch_all(p: &Pattern) -> Option<Option<String>> {
    match p {
        Pattern::MatchAs(a) => match &a.pattern { None => Some(a.name.as_ref().map(|n| n.to_string())), Some(p) => catch_all(p) },
        Pattern::MatchOr(o) => o.patterns.last().and_then(catch_all), _ => None,
    }
}
/// `from __future__ import barry_as_FLUFL` (PEP 401) swaps `!=` for `<>`.
fn barry(src: &str) -> Result<Option<String>, SyntaxError> {
    if !src.contains("barry_as_FLUFL") { return Ok(None) }
    let p = ruff_python_parser::parse_unchecked(src, ruff_python_parser::ParseOptions::from(ruff_python_parser::Mode::Module).with_target_version(PythonVersion::PY315));
    let t: Vec<_> = p.tokens().iter().map(|t| (t.kind(), t.range())).collect(); let txt = |r: TextRange| &src[r]; let mut o = src.to_string();
    let Some(at) = t.windows(3).position(|w| txt(w[0].1) == "__future__" && w[1].0 == TokenKind::Import && txt(w[2].1) == "barry_as_FLUFL") else { return Ok(None) };
    for i in at..t.len() {
        if t[i].0 == TokenKind::NotEqual { return Err(SyntaxError { range: t[i].1, msg: "with Barry as BDFL, use '<>' instead of '!='".into() }) }
        if t[i].0 == TokenKind::Less && t.get(i + 1).is_some_and(|n| n.0 == TokenKind::Greater && n.1.start() == t[i].1.end()) { o.replace_range(t[i].1.start().to_usize()..t[i + 1].1.end().to_usize(), "!=") }
    }
    Ok(Some(o))
}
