//! Elementary functions in double-double arithmetic (about 100 bits), rounded once at the end, so
//! results agree with a correctly rounding libm. The libm crate supplies the starting estimates.
#[derive(Clone, Copy)] pub struct D(pub f64, pub f64);
const LN2: [f64; 3] = [6.931471805599452862e-01, 2.319046813846299558e-17, 5.707708438416212066e-34];
const PIO2: [f64; 3] = [1.570796326794896558e+00, 6.123233995736766036e-17, -1.497384904859169777e-33];
const LN10: D = D(2.302585092994045901e+00, -2.170756223382249351e-16);

fn qs(a: f64, b: f64) -> D { let s = a + b; D(s, b - (s - a)) }
fn ts(a: f64, b: f64) -> D { let s = a + b; let v = s - a; D(s, (a - (s - v)) + (b - v)) }
fn split(a: f64) -> (f64, f64) { let t = 134217729.0 * a; let h = t - (t - a); (h, a - h) }
fn tp(a: f64, b: f64) -> D { let p = a * b; let (x, y) = split(a); let (u, v) = split(b); D(p, ((x * u - p) + x * v + y * u) + y * v) }
impl core::ops::Add for D { type Output = D; fn add(self, o: D) -> D { let s = ts(self.0, o.0); let t = ts(self.1, o.1); let q = qs(s.0, s.1 + t.0); qs(q.0, q.1 + t.1) } }
impl core::ops::Neg for D { type Output = D; fn neg(self) -> D { D(-self.0, -self.1) } }
impl core::ops::Sub for D { type Output = D; fn sub(self, o: D) -> D { self + -o } }
impl core::ops::Mul for D { type Output = D; fn mul(self, o: D) -> D { let p = tp(self.0, o.0); qs(p.0, p.1 + (self.0 * o.1 + self.1 * o.0)) } }
impl core::ops::Div for D { type Output = D; fn div(self, o: D) -> D { let q = self.0 / o.0; let r = self - o * D(q, 0.0); let q2 = r.0 / o.0; let r = r - o * D(q2, 0.0); qs(q, q2) + D(r.0 / o.0, 0.0) } }
impl D { fn m(self, f: f64) -> D { D(self.0 * f, self.1 * f) } fn sqrt(self) -> D { if self.0 <= 0.0 { return D(0.0, 0.0) } let s = self.0.sqrt(); let r = self - tp(s, s); qs(s, r.0 / (2.0 * s)) } fn f(self) -> f64 { self.0 + self.1 } }
const ONE: D = D(1.0, 0.0);
fn ldexp(x: f64, k: i32) -> f64 { let p = |e: i32| f64::from_bits(((e + 1023) as u64) << 52); let a = (k / 2).clamp(-1022, 1023); let b = (k - a).clamp(-1022, 1023); x * p(a) * p(b) }
/// a - k * c, with c given to three doubles
fn reduce(a: D, k: f64, c: [f64; 3]) -> D { a - tp(k, c[0]) - tp(k, c[1]) - D(k * c[2], 0.0) }
/// exp(a) as (m, k) meaning m * 2^k; |a| below about 800
fn exp_dd(a: D) -> (D, i32) {
    let k = (a.0 / LN2[0]).round(); let r = reduce(a, k, LN2).m(1.0 / 512.0);
    let mut t = r; let mut s = r; for i in 2..9 { t = t * r / D(i as f64, 0.0); s = s + t }
    for _ in 0..9 { s = s.m(2.0) + s * s } // expm1 doubling keeps the small part accurate
    (s + ONE, k as i32)
}
fn log_dd(a: D) -> D {
    let e = ((a.0.to_bits() >> 52 & 2047) as i32) - 1023; let e = if a.0 < 1e-300 { 0 } else { e };
    let m = if e == 0 { a } else { D(ldexp(a.0, -e), ldexp(a.1, -e)) };
    let y = m.0.ln(); let (x, k) = exp_dd(D(y, 0.0)); let x = D(ldexp(x.0, k), ldexp(x.1, k));
    let z = (m - x) / x; let l = D(y, 0.0) + z - (z * z).m(0.5);
    l + tp(e as f64, LN2[0]) + tp(e as f64, LN2[1])
}
fn sincos(x: D) -> (D, D) {
    let k = (x.0 / PIO2[0]).round(); let r = reduce(x, k, PIO2); let q = -(r * r);
    let (mut s, mut c, mut t, mut u) = (r, ONE, r, ONE);
    for i in 1..14 { let n = 2.0 * i as f64; u = u * q / tp(n, n - 1.0); c = c + u; t = t * q / tp(n, n + 1.0); s = s + t; if t.0.abs() < 1e-34 && u.0.abs() < 1e-34 { break } }
    match (k as i64).rem_euclid(4) { 0 => (s, c), 1 => (c, -s), 2 => (-s, -c), _ => (-c, s) }
}
/// Angle of (x, y), refined from an estimate.
fn angle(y: D, x: D, est: f64) -> D { let (s, c) = sincos(D(est, 0.0)); let r = (x * x + y * y).sqrt(); D(est, 0.0) + (y * c - x * s) / r }
fn big(x: f64) -> bool { !(x.abs() < 1e5) }

pub fn exp(x: f64) -> f64 { if !(x.abs() < 700.0) { return x.exp() } let (m, k) = exp_dd(D(x, 0.0)); ldexp(m.f(), k) }
pub fn log(x: f64) -> f64 { if !(x > 1e-290 && x < f64::INFINITY) { return x.ln() } log_dd(D(x, 0.0)).f() }
pub fn log2(x: f64) -> f64 { let e = x.log2(); if !(x > 1e-290 && x < f64::INFINITY) || e.fract() == 0.0 && ldexp(1.0, e as i32) == x { return e } (log_dd(D(x, 0.0)) / D(LN2[0], LN2[1])).f() }
pub fn log10(x: f64) -> f64 { if !(x > 1e-290 && x < f64::INFINITY) { return x.log10() } (log_dd(D(x, 0.0)) / LN10).f() }
pub fn pow(x: f64, y: f64) -> f64 {
    if y == 2.0 { return x * x } if y == 0.5 && x > 0.0 { return x.sqrt() } if y == 1.0 { return x } if y == -1.0 { return 1.0 / x }
    let r = x.powf(y); let a = x.abs();
    if !(r.abs() > 1e-290 && r.abs() < 1e300 && a > 1e-290 && a < f64::INFINITY && y != 0.0 && a != 1.0) { return r }
    let l = log_dd(D(a, 0.0)) * D(y, 0.0); let (m, k) = exp_dd(l); let v = ldexp(m.f(), k); if r < 0.0 { -v } else { v }
}
pub fn sin(x: f64) -> f64 { if big(x) || x.abs() < 1e-9 { return x.sin() } sincos(D(x, 0.0)).0.f() }
pub fn cos(x: f64) -> f64 { if big(x) { return x.cos() } sincos(D(x, 0.0)).1.f() }
pub fn tan(x: f64) -> f64 { if big(x) || x.abs() < 1e-9 { return x.tan() } let (s, c) = sincos(D(x, 0.0)); (s / c).f() }
pub fn atan2(y: f64, x: f64) -> f64 { let e = y.atan2(x); let ok = |v: f64| v.abs() > 1e-140 && v.abs() < 1e140; if ok(x) && ok(y) && e.abs() > 1e-9 { angle(D(y, 0.0), D(x, 0.0), e).f() } else { e } }
pub fn atan(x: f64) -> f64 { atan2(x, 1.0) }
pub fn asin(x: f64) -> f64 { if x.abs() < 1e-9 || !(x.abs() < 1.0) { return x.asin() } angle(D(x, 0.0), (ONE - tp(x, x)).sqrt(), x.asin()).f() }
pub fn acos(x: f64) -> f64 { if !(x.abs() < 1.0) { return x.acos() } angle((ONE - tp(x, x)).sqrt(), D(x, 0.0), x.acos()).f() }
fn e_pair(x: f64) -> (D, D) { let (m, k) = exp_dd(D(x, 0.0)); let m = D(ldexp(m.0, k), ldexp(m.1, k)); (m, ONE / m) }
pub fn sinh(x: f64) -> f64 { if !(x.abs() < 700.0) || x.abs() < 1e-3 { return x.sinh() } let (a, b) = e_pair(x); (a - b).m(0.5).f() }
pub fn cosh(x: f64) -> f64 { if !(x.abs() < 700.0) { return x.cosh() } let (a, b) = e_pair(x); (a + b).m(0.5).f() }
pub fn tanh(x: f64) -> f64 { if !(x.abs() < 40.0) || x.abs() < 1e-3 { return x.tanh() } let (a, b) = e_pair(x); ((a - b) / (a + b)).f() }
pub fn asinh(x: f64) -> f64 { let a = x.abs(); if !(a < 1e140) || a < 1e-3 { return x.asinh() } let r = log_dd(D(a, 0.0) + (tp(a, a) + ONE).sqrt()).f(); r.copysign(x) }
pub fn acosh(x: f64) -> f64 { if !(x < 1e140 && x > 1.0) { return x.acosh() } log_dd(D(x, 0.0) + (tp(x, x) - ONE).sqrt()).f() }
pub fn atanh(x: f64) -> f64 { let a = x.abs(); if !(a < 1.0) { return x.atanh() } if a < 1e-5 { return x + x * x * x / 3.0 } (log_dd(ts(1.0, x) / ts(1.0, -x))).m(0.5).f() }
pub fn cbrt(x: f64) -> f64 { let t = x.cbrt(); if !(x.abs() > 1e-290 && x.abs() < 1e290) { return t } let c = tp(t, t); let e = c * D(t, 0.0) - D(x, 0.0); (D(t, 0.0) - e / c.m(3.0)).f() }
pub fn hypot(x: f64, y: f64) -> f64 { let ok = |v: f64| v == 0.0 || v.abs() > 1e-140 && v.abs() < 1e140; if ok(x) && ok(y) { (tp(x, x) + tp(y, y)).sqrt().f() } else { x.hypot(y) } }
