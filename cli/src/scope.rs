//! Symbol tables: which frame, cell, class namespace or global a name refers to.
use ruff_python_ast::visitor::{self, Visitor};
use ruff_python_ast::*;
use ruff_text_size::{Ranged, TextRange};
use std::collections::{BTreeMap, HashMap, HashSet};

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Kind { Module, Func, Class, Comp, TypeParams, Thunk }
pub struct Scope {
    pub kind: Kind, pub parent: usize, pub private: Option<String>, pub qualname: String,
    pub binds: BTreeMap<String, ()>, pub order: Vec<String>, pub params: Vec<String>, pub uses: HashSet<String>,
    pub globals: HashMap<String, TextRange>, pub nonlocals: HashMap<String, TextRange>, pub dels: HashSet<String>, pub walrus: HashSet<String>,
    pub cells: HashSet<String>, pub free: Vec<(usize, String)>, pub is_gen: bool, pub is_async: bool, pub annotated: bool,
}
#[derive(Clone, Debug, PartialEq)]
pub enum Var { Fast(usize), Cell(usize), Global, Class, ClassDict(usize, Box<Var>) }

pub struct Scopes { pub s: Vec<Scope>, pub map: HashMap<(usize, u8), usize>, pub errors: Vec<(TextRange, String)>, pub star_import: bool, pub lazy: HashSet<String>, pub imports: Vec<Import>, pub needs: HashSet<&'static str> }
pub fn empty() -> Scopes { Scopes { s: vec![], map: HashMap::new(), errors: vec![], star_import: false, lazy: HashSet::new(), imports: vec![], needs: HashSet::new() } }
pub enum Import { Module(String), From(u32, String, Vec<String>) }

/// Scope keys: address of the AST node plus what the scope is for.
pub const BODY: u8 = 0; pub const ANNOT: u8 = 1; pub const TPARAMS: u8 = 2; pub const BOUND: u8 = 3; pub const DEFAULT: u8 = 4;
pub fn key<T>(n: &T, k: u8) -> (usize, u8) { (n as *const T as usize, k) }

pub fn mangle(private: &Option<String>, n: &str) -> String {
    match private { Some(c) if n.starts_with("__") && !n.ends_with("__") && !n.contains('.') => { let c = c.trim_start_matches('_'); if c.is_empty() { n.into() } else { format!("_{}{}", c, n) } } _ => n.into() }
}

struct B<'s> { t: &'s mut Scopes, cur: usize }
pub fn analyze(body: &'static [Stmt]) -> Scopes {
    let mut t = empty();
    t.s.push(Scope::new(Kind::Module, 0, None, "<module>".into()));
    t.map.insert((0, 0), 0);
    let mut b = B { t: &mut t, cur: 0 };
    b.stmts(body);
    b.annotations(body, 0);
    t.finish();
    t
}
impl Scope {
    fn new(kind: Kind, parent: usize, private: Option<String>, qualname: String) -> Scope { Scope { kind, parent, private, qualname, binds: BTreeMap::new(), order: vec![], params: vec![], uses: HashSet::new(), globals: HashMap::new(), nonlocals: HashMap::new(), dels: HashSet::new(), walrus: HashSet::new(), cells: HashSet::new(), free: vec![], is_gen: false, is_async: false, annotated: false } }
    fn bind(&mut self, n: &str) { if self.binds.insert(n.into(), ()).is_none() { self.order.push(n.into()) } }
}
impl Scopes {
    /// The scope whose compiled function hosts `s` (comprehensions and type-parameter scopes are inlined).
    pub fn host(&self, mut s: usize) -> usize { while matches!(self.s[s].kind, Kind::Comp | Kind::TypeParams) { s = self.s[s].parent } s }
    fn owner(&self, s: usize, n: &str) -> Var {
        let sc = &self.s[s];
        if sc.kind == Kind::Module || sc.globals.contains_key(n) { return Var::Global }
        if sc.kind == Kind::Class { if sc.binds.contains_key(n) && !sc.nonlocals.contains_key(n) { return Var::Class } }
        else if sc.binds.contains_key(n) && !sc.nonlocals.contains_key(n) { return Var::Fast(s) }
        let mut vis = matches!(sc.kind, Kind::Thunk | Kind::TypeParams) && !sc.nonlocals.contains_key(n);
        let mut p = sc.parent; let mut cur = s;
        while cur != 0 {
            let q = &self.s[p];
            match q.kind {
                Kind::Module => return Var::Global,
                Kind::Class => {
                    if vis && q.binds.contains_key(n) && !q.globals.contains_key(n) { return Var::ClassDict(p, Box::new(Var::Global)) }
                    if n == "__class__" { return Var::Fast(p) }
                    vis = false;
                }
                _ => {
                    if q.globals.contains_key(n) { return Var::Global }
                    if !q.nonlocals.contains_key(n) && q.binds.contains_key(n) { return Var::Fast(p) }
                    vis = vis && matches!(q.kind, Kind::Thunk | Kind::TypeParams);
                }
            }
            cur = p; p = q.parent;
        }
        Var::Global
    }
    pub fn lookup(&self, s: usize, n: &str) -> Var {
        match self.owner(s, n) { Var::Fast(o) if self.s[o].cells.contains(n) => Var::Cell(o), v => v }
    }
    fn capture(&mut self, s: usize, o: usize, n: &str) {
        let ho = self.host(o); let mut h = self.host(s);
        if h == ho { return }
        self.s[o].cells.insert(n.into());
        while h != ho { let e = (o, n.to_string()); if !self.s[h].free.contains(&e) { self.s[h].free.push(e) } h = self.host(self.s[h].parent) }
    }
    fn finish(&mut self) {
        for i in 0..self.s.len() {
            let mut names: Vec<String> = self.s[i].uses.iter().cloned().chain(self.s[i].order.iter().cloned()).collect(); names.sort(); names.dedup();
            for n in names { match self.owner(i, &n) { Var::Fast(o) => self.capture(i, o, &n), Var::ClassDict(c, _) => self.capture(i, c, "__classdict__"), _ => {} } }
            let nl: Vec<_> = self.s[i].nonlocals.iter().map(|(a, b)| (a.clone(), *b)).collect();
            for (n, r) in nl { if let Var::Fast(o) = self.owner(i, &n) { if self.s[o].kind == Kind::TypeParams { self.errors.push((r, format!("nonlocal binding not allowed for type parameter '{}'", n))) } } else { self.errors.push((r, format!("no binding for nonlocal '{}' found", n))) } }
        }
    }
    /// Every name that needs a module-level slot.
    pub fn module_names(&self) -> Vec<String> {
        let mut o = self.s[0].order.clone(); let mut seen: HashSet<String> = o.iter().cloned().collect();
        for i in 1..self.s.len() { let mut g: Vec<_> = self.s[i].globals.keys().filter(|n| self.s[i].binds.contains_key(*n)).cloned().collect(); g.sort(); for n in g { if seen.insert(n.clone()) { o.push(n) } } }
        o
    }
}
impl B<'_> {
    fn sc(&mut self) -> &mut Scope { let c = self.cur; &mut self.t.s[c] }
    fn m(&self, n: &str) -> String { mangle(&self.t.s[self.cur].private, n) }
    fn use_(&mut self, n: &str) { let n = self.m(n); self.sc().uses.insert(n); }
    fn bind(&mut self, n: &str) { let n = self.m(n); self.sc().bind(&n) }
    fn qual(&self, n: &str) -> String {
        let mut p = self.cur; while matches!(self.t.s[p].kind, Kind::Comp | Kind::TypeParams | Kind::Thunk) { p = self.t.s[p].parent }
        let q = &self.t.s[p]; if q.globals.contains_key(n) { return n.into() }
        match q.kind { Kind::Module => n.into(), Kind::Class => format!("{}.{}", q.qualname, n), _ => format!("{}.<locals>.{}", q.qualname, n) }
    }
    fn enter(&mut self, k: (usize, u8), kind: Kind, private: Option<String>, name: &str, f: impl FnOnce(&mut Self)) -> usize {
        let q = self.qual(name); let id = self.t.s.len(); let old = self.cur;
        self.t.s.push(Scope::new(kind, old, private, q)); self.t.map.insert(k, id);
        self.cur = id; f(self); self.cur = old; id
    }
    fn stmts(&mut self, b: &'static [Stmt]) { for s in b { self.visit_stmt(s) } }
    fn params(&mut self, p: &'static Parameters) {
        let mut l: Vec<&Parameter> = p.posonlyargs.iter().chain(p.args.iter()).chain(p.kwonlyargs.iter()).map(|x| &x.parameter).collect();
        l.extend(p.vararg.as_deref()); l.extend(p.kwarg.as_deref());
        for x in l { let n = self.m(&x.name); if self.sc().params.contains(&n) { self.t.errors.push((x.name.range(), format!("duplicate parameter '{}' in function definition", n))) } self.sc().params.push(n.clone()); self.sc().bind(&n) }
    }
    fn defaults(&mut self, p: &'static Parameters) { for x in p.posonlyargs.iter().chain(p.args.iter()).chain(p.kwonlyargs.iter()) { if let Some(d) = &x.default { self.visit_expr(d) } } }
    fn annotations(&mut self, body: &'static [Stmt], id: usize) {
        let l = collect_ann(body); if l.is_empty() { return }
        let k = if id == 0 { (0, ANNOT) } else { (body.as_ptr() as usize, ANNOT) };
        self.t.s[id].annotated = true; let pv = self.t.s[id].private.clone();
        self.t.s[id].bind("__annotate__"); self.t.s[id].bind("__annotations__");
        self.enter(k, Kind::Thunk, pv, "__annotate__", |b| { b.sc().params.push("format".into()); b.sc().bind(".format"); for a in l { b.visit_expr(&a.annotation) } });
    }
    fn tparams(&mut self, tp: Option<&'static TypeParams>, f: impl FnOnce(&mut Self)) {
        let Some(tp) = tp else { return f(self) }; self.t.needs.insert("_typing");
        let pv = self.t.s[self.cur].private.clone();
        self.enter(key(tp, TPARAMS), Kind::TypeParams, pv.clone(), "<type params>", |b| {
            for p in &tp.type_params {
                let (n, bound, d) = match p { TypeParam::TypeVar(t) => (&t.name, t.bound.as_deref(), t.default.as_deref()), TypeParam::TypeVarTuple(t) => (&t.name, None, t.default.as_deref()), TypeParam::ParamSpec(t) => (&t.name, None, t.default.as_deref()) };
                if b.sc().binds.contains_key(n.as_str()) { b.t.errors.push((n.range(), format!("duplicate type parameter '{}'", n))) }
                b.bind(n);
                for (e, k) in [(bound, BOUND), (d, DEFAULT)] { if let Some(e) = e { b.thunk(key(p, k), n, e) } }
            }
            f(b)
        });
    }
    fn thunk(&mut self, k: (usize, u8), n: &str, e: &'static Expr) { let pv = self.t.s[self.cur].private.clone(); self.enter(k, Kind::Thunk, pv, n, |b| { b.sc().params.push("format".into()); b.sc().bind(".format"); b.visit_expr(e) }); }
    fn comp(&mut self, k: (usize, u8), gens: &'static [Comprehension], elts: &[&'static Expr], genexp: bool) {
        self.visit_expr(&gens[0].iter);
        let pv = self.t.s[self.cur].private.clone();
        self.enter(k, if genexp { Kind::Func } else { Kind::Comp }, pv, "<genexpr>", |b| {
            if genexp { b.sc().is_gen = true; b.sc().params.push(".0".into()); b.sc().bind(".0"); b.sc().is_async = gens.iter().any(|g| g.is_async) || gens.iter().skip(1).any(|g| has_await(&g.iter)) || elts.iter().any(|e| has_await(e)) || gens.iter().any(|g| g.ifs.iter().any(has_await)) }
            for (i, g) in gens.iter().enumerate() { if i > 0 { b.visit_expr(&g.iter) } b.visit_expr(&g.target); for c in &g.ifs { b.visit_expr(c) } }
            for e in elts { b.visit_expr(e) }
        });
    }
    fn target_host(&self) -> usize { let mut s = self.cur; loop { let q = &self.t.s[s]; let g = q.kind == Kind::Comp || (q.kind == Kind::Func && q.params.first().is_some_and(|p| p == ".0")); if g { s = q.parent } else { return s } } }
}
fn has_await(e: &'static Expr) -> bool { struct A(bool); impl Visitor<'static> for A { fn visit_expr(&mut self, e: &'static Expr) { match e { Expr::Await(_) => self.0 = true, Expr::Lambda(_) => {} Expr::Generator(g) => self.visit_expr(&g.generators[0].iter), Expr::ListComp(ExprListComp { generators, .. }) | Expr::SetComp(ExprSetComp { generators, .. }) => { if generators.iter().any(|g| g.is_async) { self.0 = true } visitor::walk_expr(self, e) } Expr::DictComp(d) => { if d.generators.iter().any(|g| g.is_async) { self.0 = true } visitor::walk_expr(self, e) } _ => visitor::walk_expr(self, e) } } } let mut a = A(false); a.visit_expr(e); a.0 }
/// Simple-name annotated assignments of a class or module body, including nested blocks.
pub fn collect_ann(b: &'static [Stmt]) -> Vec<&'static StmtAnnAssign> {
    struct C(Vec<&'static StmtAnnAssign>);
    impl Visitor<'static> for C { fn visit_stmt(&mut self, s: &'static Stmt) { match s { Stmt::AnnAssign(a) => if a.simple { self.0.push(a) }, Stmt::FunctionDef(_) | Stmt::ClassDef(_) => {} _ => visitor::walk_stmt(self, s) } } fn visit_expr(&mut self, _: &'static Expr) {} }
    let mut c = C(vec![]); for s in b { c.visit_stmt(s) } c.0
}
impl Visitor<'static> for B<'_> {
    fn visit_stmt(&mut self, s: &'static Stmt) {
        match s {
            Stmt::FunctionDef(f) => {
                for d in &f.decorator_list { self.visit_expr(&d.expression) }
                self.defaults(&f.parameters);
                self.bind(&f.name);
                self.tparams(f.type_params.as_deref(), |b| {
                    let pv = b.t.s[b.cur].private.clone();
                    let ann = fn_annotations(f);
                    if !ann.is_empty() { b.enter(key(f, ANNOT), Kind::Thunk, pv.clone(), "__annotate__", |b| { b.sc().params.push("format".into()); b.sc().bind(".format"); for (_, e) in ann { b.visit_expr(e) } }); }
                    b.enter(key(f, BODY), Kind::Func, pv, &f.name, |b| { b.sc().is_async = f.is_async; b.params(&f.parameters); b.stmts(&f.body) });
                });
            }
            Stmt::ClassDef(c) => {
                for d in &c.decorator_list { self.visit_expr(&d.expression) }
                self.bind(&c.name);
                self.tparams(c.type_params.as_deref(), |b| {
                    if let Some(a) = &c.arguments { b.visit_arguments(a) }
                    if c.type_params.is_some() { b.bind(".type_params"); b.sc().uses.insert(".type_params".into()); }
                    b.enter(key(c, BODY), Kind::Class, Some(c.name.to_string()), &c.name, |b| { b.sc().params.push(".ns".into()); if c.type_params.is_some() { b.sc().uses.insert(".type_params".into()); } b.stmts(&c.body); let id = b.cur; b.annotations(&c.body, id) });
                });
            }
            Stmt::TypeAlias(t) => { self.t.needs.insert("_typing"); self.visit_expr(&t.name); let n = t.name.as_name_expr().map_or("", |n| n.id.as_str()); self.tparams(t.type_params.as_deref(), |b| b.thunk(key(t, BOUND), n, &t.value)) }
            Stmt::Global(g) => for n in &g.names { let m = self.m(n);
                if self.sc().params.contains(&m) { self.t.errors.push((n.range(), format!("name '{}' is parameter and global", m))) }
                else if self.cur != 0 && self.sc().binds.contains_key(&m) { self.t.errors.push((n.range(), format!("name '{}' is assigned to before global declaration", m))) } else if self.cur != 0 && self.sc().uses.contains(&m) { self.t.errors.push((n.range(), format!("name '{}' is used prior to global declaration", m))) }
                self.sc().globals.insert(m, n.range()); },
            Stmt::Nonlocal(g) => for n in &g.names { let m = self.m(n);
                if self.cur == 0 { self.t.errors.push((s.range(), "nonlocal declaration not allowed at module level".into())); continue }
                if self.sc().params.contains(&m) { self.t.errors.push((n.range(), format!("name '{}' is parameter and nonlocal", m))) }
                else if self.sc().globals.contains_key(&m) { self.t.errors.push((n.range(), format!("name '{}' is nonlocal and global", m))) }
                else if self.sc().binds.contains_key(&m) { self.t.errors.push((n.range(), format!("name '{}' is assigned to before nonlocal declaration", m))) } else if self.sc().uses.contains(&m) { self.t.errors.push((n.range(), format!("name '{}' is used prior to nonlocal declaration", m))) }
                self.sc().nonlocals.insert(m, n.range()); },
            Stmt::Import(i) => for a in &i.names { self.t.imports.push(Import::Module(a.name.to_string())); let n = a.asname.as_ref().map_or_else(|| a.name.split('.').next().unwrap(), |n| n.as_str()); self.bind(n); if i.is_lazy { self.t.lazy.insert(n.into()); } },
            Stmt::ImportFrom(i) => { let mut l = vec![]; for a in &i.names { l.push(a.name.to_string()); if &a.name == "*" { self.t.star_import = true; continue } let n = a.asname.as_ref().unwrap_or(&a.name); self.bind(n); if i.is_lazy { self.t.lazy.insert(n.to_string()); } } self.t.imports.push(Import::From(i.level, i.module.as_ref().map_or(String::new(), |m| m.to_string()), l)) }
            Stmt::AnnAssign(a) => {
                if a.simple { if let Expr::Name(n) = &*a.target { let m = self.m(&n.id); if self.cur != 0 && (self.sc().globals.contains_key(&m) || self.sc().nonlocals.contains_key(&m)) { let w = if self.sc().globals.contains_key(&m) { "global" } else { "nonlocal" }; self.t.errors.push((n.range(), format!("annotated name '{}' can't be {}", m, w))) } } }
                self.visit_expr(&a.target); if let Some(v) = &a.value { self.visit_expr(v) }
            }
            Stmt::AugAssign(a) => { if let Expr::Name(n) = &*a.target { self.use_(&n.id) } visitor::walk_stmt(self, s) }
            _ => visitor::walk_stmt(self, s),
        }
    }
    fn visit_except_handler(&mut self, h: &'static ExceptHandler) { let ExceptHandler::ExceptHandler(h2) = h; if let Some(n) = &h2.name { self.bind(n); let m = self.m(n); self.sc().dels.insert(m); } visitor::walk_except_handler(self, h) }
    fn visit_pattern(&mut self, p: &'static Pattern) {
        match p { Pattern::MatchAs(PatternMatchAs { name: Some(n), .. }) | Pattern::MatchStar(PatternMatchStar { name: Some(n), .. }) => self.bind(n), Pattern::MatchMapping(m) => for i in &m.items { if let MappingPatternItem::Rest(n) = i { self.bind(n) } }, _ => {} }
        visitor::walk_pattern(self, p)
    }
    fn visit_expr(&mut self, e: &'static Expr) {
        match e {
            Expr::Name(n) => match n.ctx {
                ExprContext::Store => self.bind(&n.id),
                ExprContext::Del => { self.bind(&n.id); let m = self.m(&n.id); self.sc().uses.insert(m.clone()); self.sc().dels.insert(m); }
                _ => { self.use_(&n.id); if n.id == "super" { self.sc().uses.insert("__class__".into()); } }
            },
            Expr::Named(n) => {
                if let Expr::Name(t) = &*n.target { let m = self.m(&t.id); let h = self.target_host();
                    if h != self.cur { if self.t.s[h].kind == Kind::Class { self.t.errors.push((e.range(), "assignment expression within a comprehension cannot be used in a class body".into())) }
                        self.t.s[h].bind(&m); self.t.s[h].walrus.insert(m.clone()); self.sc().uses.insert(m.clone()); if self.t.s[h].globals.contains_key(&m) { let r = n.range(); self.sc().globals.insert(m, r); } }
                    else { self.sc().bind(&m); self.sc().walrus.insert(m); } }
                self.visit_expr(&n.value);
            }
            Expr::Lambda(l) => { if let Some(p) = &l.parameters { self.defaults(p) } let pv = self.t.s[self.cur].private.clone(); self.enter(key(l, BODY), Kind::Func, pv, "<lambda>", |b| { if let Some(p) = &l.parameters { b.params(p) } b.visit_expr(&l.body) }); }
            Expr::ListComp(c) => self.comp(key(c, BODY), &c.generators, &[&c.elt], false),
            Expr::SetComp(c) => self.comp(key(c, BODY), &c.generators, &[&c.elt], false),
            Expr::DictComp(c) => { let mut l: Vec<&'static Expr> = vec![]; if let Some(k) = &c.key { l.push(k) } l.push(&c.value); self.comp(key(c, BODY), &c.generators, &l, false) }
            Expr::Generator(c) => self.comp(key(c, BODY), &c.generators, &[&c.elt], true),
            Expr::TString(_) => { self.t.needs.insert("string.templatelib"); visitor::walk_expr(self, e) }
            Expr::Yield(_) | Expr::YieldFrom(_) => { let mut h = self.cur; while self.t.s[h].kind == Kind::TypeParams { h = self.t.s[h].parent } self.t.s[h].is_gen = true; visitor::walk_expr(self, e) }
            _ => visitor::walk_expr(self, e),
        }
    }
}
/// (name, annotation) pairs of a function, `return` last.
pub fn fn_annotations(f: &'static StmtFunctionDef) -> Vec<(String, &'static Expr)> {
    let p = &f.parameters; let mut o: Vec<(String, &'static Expr)> = vec![];
    let mut add = |x: &'static Parameter| if let Some(a) = &x.annotation { o.push((x.name.to_string(), a)) };
    for x in p.posonlyargs.iter().chain(p.args.iter()) { add(&x.parameter) } if let Some(x) = &p.vararg { add(x) } for x in &p.kwonlyargs { add(&x.parameter) } if let Some(x) = &p.kwarg { add(x) }
    if let Some(r) = &f.returns { o.push(("return".into(), r)) } o
}
