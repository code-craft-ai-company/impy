# How Rust was phased out of Impy

Impy's compiler, runtime and command line were first written in Rust. They are now Loup programs, and the repository builds without a
Rust toolchain. The last commit with the Rust version is `2d42f47`.

The two halves meet at one interface: the `rt_*` functions and exported globals of the runtime module, plus the `impy_host` imports that
the linker provides (`loup/compiler/src/link.loup`). Both ports kept it exactly, so each was tested against the other half in Rust first.

| Step | Checked by |
|---|---|
| C1 lexer and parser | 2,059 files and 7,364 snippets: no disagreement with CPython about what is valid |
| C2 code generation, C3 linker and command line | whole linked modules byte-identical to the Rust compiler's |
| R1, R2 runtime | the differential cases match CPython |
| R3 speed | no benchmark slower than with the Rust runtime |
| J1 `build.sh` builds the Loup pair | all of the above again, and in Doom |
| J2 the Doom bridge | the same 600 KB to 1.8 MB of conversation, byte for byte, as the C bridge for the same random messages |
| J3 Rust deleted | a clean clone builds and passes with no Rust on `PATH` |

Where the Loup compiler differs from the Rust one it follows CPython 3.15: `t"{ (x) }"` keeps the spaces and brackets in
`Interpolation.expression`; comments are left out of `{x = }` texts; `case +0`, and `_=` as a keyword in a class pattern, are accepted;
a byte order mark with a `coding:` other than `utf-8` is refused.

## What is not Loup

- `lib/`, Impy's standard library, in Python syntax, and the tests.
- `doom/impy_engine.c` (about 240 lines): it reads and writes Doom's C structures and calls its functions, so it needs Doom's headers.
  `doom/doomgeneric.patch` and `doom/dg_headless.c` are changes and a test front end for a C program.
- Building uses `clang` and `wasm-ld`, because Loup's Wasm route goes through LLVM IR.
