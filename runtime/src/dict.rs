//! Insertion-ordered hash table, used for dict, set and every namespace.
use crate::ops::{eq, hash};
use crate::value::*;

#[derive(Clone, Copy)]
pub struct Ent { pub h: u32, pub k: V, pub v: V }
#[derive(Clone, Default)]
pub struct Dict { pub e: Vec<Ent>, ix: Vec<u32>, pub len: usize }
const EMPTY: u32 = u32::MAX;

impl Dict {
    pub const fn new() -> Dict { Dict { e: Vec::new(), ix: Vec::new(), len: 0 } }
    #[inline] fn same(a: V, h: u32, e: &Ent) -> R<bool> {
        if e.k == a { return Ok(true) }
        if e.h != h || e.k.null() { return Ok(false) }
        if let (Some(x), Some(y)) = (a.as_str(), e.k.as_str()) { return Ok(x == y) }
        eq(e.k, a)
    }
    pub fn find(&self, k: V, h: u32) -> R<Option<usize>> {
        if self.ix.is_empty() {
            for i in 0..self.e.len() { if Self::same(k, h, &self.e[i])? { return Ok(Some(i)) } }
            return Ok(None);
        }
        let m = self.ix.len() - 1;
        let mut p = h.wrapping_mul(0x9E37_79B9) as usize >> 7 & m;
        loop {
            let i = self.ix[p];
            if i == EMPTY { return Ok(None) }
            if (i as usize) < self.e.len() && Self::same(k, h, &self.e[i as usize])? { return Ok(Some(i as usize)) }
            p = (p + 1) & m;
        }
    }
    fn rebuild(&mut self) {
        if self.e.len() > self.len { self.e.retain(|e| !e.k.null()) }
        if self.e.len() < 8 { self.ix.clear(); return }
        let n = ((self.e.len() + 1) * 3).next_power_of_two();
        self.ix.clear();
        self.ix.resize(n, EMPTY);
        for i in 0..self.e.len() { self.link(i) }
    }
    fn link(&mut self, i: usize) {
        let m = self.ix.len() - 1;
        let mut p = self.e[i].h.wrapping_mul(0x9E37_79B9) as usize >> 7 & m;
        while self.ix[p] != EMPTY { p = (p + 1) & m }
        self.ix[p] = i as u32;
    }
    pub fn get(&self, k: V) -> R<Option<V>> { if self.len == 0 && k.as_str().is_some() { return Ok(None) } Ok(self.find(k, hash(k)? as u32)?.map(|i| self.e[i].v)) }
    pub fn set(&mut self, k: V, v: V) -> R<()> {
        let h = hash(k)? as u32;
        if let Some(i) = self.find(k, h)? { self.e[i].v = v; return Ok(()) }
        if self.ix.is_empty() { if self.e.len() >= 8 { self.rebuild() } } else if (self.e.len() + 1) * 3 > self.ix.len() * 2 { self.rebuild() }
        self.e.push(Ent { h, k, v });
        self.len += 1;
        if !self.ix.is_empty() { self.link(self.e.len() - 1) }
        Ok(())
    }
    pub fn del(&mut self, k: V) -> R<Option<V>> {
        match self.find(k, hash(k)? as u32)? { None => Ok(None), Some(i) => Ok(Some(self.del_at(i))) }
    }
    pub fn del_at(&mut self, i: usize) -> V {
        let v = self.e[i].v;
        self.len -= 1;
        if self.ix.is_empty() { self.e.remove(i); return v }
        self.e[i] = Ent { h: 0, k: NULL, v: NULL };
        if self.e.len() > 32 && self.len * 4 < self.e.len() { self.rebuild() }
        v
    }
    /// Lookup by Rust string (never raises: string keys only compare to strings).
    pub fn gets(&self, k: &str) -> Option<V> {
        let h = crate::ops::hash_str(k);
        if self.ix.is_empty() { return self.e.iter().find(|e| e.h == h && e.k.as_str() == Some(k)).map(|e| e.v) }
        let m = self.ix.len() - 1;
        let mut p = h.wrapping_mul(0x9E37_79B9) as usize >> 7 & m;
        loop {
            let i = self.ix[p];
            if i == EMPTY { return None }
            let e = &self.e[i as usize];
            if e.h == h && e.k.as_str() == Some(k) { return Some(e.v) }
            p = (p + 1) & m;
        }
    }
    pub fn sets(&mut self, k: &str, v: V) { let _ = self.set(crate::intern(k), v); }
    pub fn clear(&mut self) { *self = Dict::new() }
    pub fn keys(&self) -> Vec<V> { self.e.iter().filter(|e| !e.k.null()).map(|e| e.k).collect() }
    pub fn vals(&self) -> Vec<V> { self.e.iter().filter(|e| !e.k.null()).map(|e| e.v).collect() }
    pub fn items(&self) -> Vec<(V, V)> { self.e.iter().filter(|e| !e.k.null()).map(|e| (e.k, e.v)).collect() }
}
