//! Allocator: free lists of small blocks in front of the standard one. The script runtime makes and
//! drops millions of objects of a few sizes; a list pop and push is all most of them need.
use std::alloc::{GlobalAlloc, Layout, System};
const MAX: usize = 256; // bytes; larger blocks go to the standard allocator
const CHUNK: usize = 1 << 16;
pub struct Pool;
static mut FREE: [*mut u8; MAX / 16 + 1] = [core::ptr::null_mut(); MAX / 16 + 1];
static mut BUMP: (usize, usize) = (0, 0);
#[inline(always)] fn small(l: &Layout) -> bool { l.size() <= MAX && l.align() <= 8 }
#[inline(always)] fn class(size: usize) -> usize { (size + 15) >> 4 }
#[cold] #[inline(never)] unsafe fn refill(c: usize) -> *mut u8 {
    let n = c << 4;
    if BUMP.0 + n > BUMP.1 { // what is left of the old chunk (under 256 bytes) is given up
        let p = System.alloc(Layout::from_size_align_unchecked(CHUNK, 8));
        if p.is_null() { return p }
        BUMP = (p as usize, p as usize + CHUNK);
    }
    let p = BUMP.0; BUMP.0 += n; p as *mut u8
}
// SAFETY: Wasm here is single threaded, and a block always returns to the list of the class it came from.
unsafe impl GlobalAlloc for Pool {
    #[inline(always)] unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        if !small(&l) { return System.alloc(l) }
        let c = class(l.size()); let p = FREE[c];
        if p.is_null() { return refill(c) }
        FREE[c] = *(p as *mut *mut u8); p
    }
    #[inline(always)] unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        if !small(&l) { return System.dealloc(p, l) }
        let c = class(l.size()); *(p as *mut *mut u8) = FREE[c]; FREE[c] = p;
    }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
        let to = Layout::from_size_align_unchecked(n, l.align());
        match (small(&l), small(&to)) {
            (false, false) => return System.realloc(p, l, n),
            (true, true) if class(l.size()) == class(n) => return p,
            _ => {}
        }
        let q = self.alloc(to);
        if !q.is_null() { core::ptr::copy_nonoverlapping(p, q, l.size().min(n)); self.dealloc(p, l) }
        q
    }
}
