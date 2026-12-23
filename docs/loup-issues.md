# Problems found in the Loup toolchain

Found with 1.36.1 on Linux x86-64. `L` numbers are ours. Those found while porting the compiler (`LC1` to `LC4`) are in
[loup-issues-compiler.md](loup-issues-compiler.md); **LC3 corrupts memory silently**. Those found while porting the runtime (`LR1` to `LR7`) are in
[loup-issues-runtime.md](loup-issues-runtime.md); **LR4, LR5 and LR7 give wrong results silently**.

Reported: LC3 is loup#3597, L1 is loup#3598, LC2 is loup#3599, LR1 to LR6 are loup#3617, #3618, #3619,
#3614, #3615 and #3616, LR7 is loup#3625. LR4 and LR5 affect freestanding builds on `x86_64` too, not hosted native ones. LC4 is loup#3691. Faster start-up in the launcher (all cores, cached code) is asked for in loup#3692. LC1 was already reported as loup#3290 and is fixed on Loup's `main`.

## L1: a freestanding `wasm32` module gets an ELF-only trap table

`loup-llvm --merged x.lpfree x.ll wasm32` (or without `--merged`) writes `module asm ".pushsection loup_traps,0,…"`. The Wasm assembler has no such
directive, so clang stops with `<inline asm>:1:1: error: unknown directive`, even for a program with no trap in it. If the program can trap (any
checked `+`), `loup-llvm` itself stops: `E-BUILD-NATIVE … its target has no trap instruction for the trap-site table`.

- Reproduce: a file with `@mode(freestanding)` and `@cexport pub func f(a: int, b: int): int { return a + b; }` (body on its own line).
- Where: `codegen_llvm.loup`, `trap_table_reset(…)` turns the table on without looking at the target; `trap_table_bounds()` writes the text. Also on `origin/main` (2026-12-22).
- Likely fix: leave the table off for `wasm32`; stops then become `@llvm.trap()`, as they already do in library mode.
- Workaround used here: pass `library`, which turns the table off. Traps then work (`unreachable`).

## Missing features (documented as planned, not bugs)

- No bit cast between `float` and `uint64` (`reinterpret`): we go through a one-element `buffer[float, 1]`.
- No constant data tables: a `buffer` cannot have a literal initialiser.
