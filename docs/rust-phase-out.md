# Phasing Rust out of Impy

Goal: every part of Impy that is not Python library code (`lib/`), test tooling or Doom's own C is written in Loup, and
the repository builds without a Rust toolchain. Rust stays only as the reference to test against until the last step.

## Why it can be done in parts

The compiler and the runtime meet at one interface: the `rt_*` functions and exported globals of the runtime module
(`runtime/src/lib.rs`), plus the `impy_host` imports that the linker provides (`cli/src/link.rs`). Both Loup halves keep that
interface exactly, so each can be tested with the other half still in Rust.

| | Rust runtime | Loup runtime |
|---|---|---|
| **Rust compiler** | today's `impy` | tests the runtime track |
| **Loup compiler** | tests the compiler track | the goal |

## Tracks (run in parallel)

**Compiler**: `loup/compiler`, `@mode(host.dual)`, built to a native program with `loup-build`.

| Step | Replaces | Done when |
|---|---|---|
| C1 lexer and parser | `ruff_python_parser`, `syntax.rs` | the corpus (1,135 files) and snippets (7,364) have 0 disagreements with CPython |
| C2 scopes, code generation | `scope.rs`, `ir.rs`, `gen.rs`, `wasm-encoder` | for every test case the emitted Wasm is byte-identical to the Rust compiler's |
| C3 linker, command line | `link.rs`, `main.rs`, `wasmparser` | same, for whole linked modules; `run`, `build` and `check` behave the same |

Status: C1, C2 and C3 are done on x86-64 Linux; `loup/compiler/build.sh RUNTIME.wasm` builds the program. Known differences from the Rust compiler,
each of them the behaviour of CPython 3.15: `t"{ (x) }"` keeps the spaces and brackets in `Interpolation.expression`; comments are left out
of `{x = }` texts; `case +0`, and `_=` as a keyword in a class pattern, are accepted; a byte order mark with a `coding:` other than `utf-8`
is refused. The wording of some syntax errors differs too. `impy` turns into `loup-launcher` instead of waiting for it, so it needs no code
against orphaned processes. Before J3, `cli/src/builtins.txt` has to move (`build.sh` and `tests/builtins.py` read it).

**Runtime**: `loup/runtime`, `@mode(freestanding)`, `loup-llvm … wasm32 library` → `clang` → `wasm-ld`.

| Step | Replaces | Done when |
|---|---|---|
| R1 values, allocator, collector, strings, dicts, calls, classes | `value.rs dict.rs pool.rs call.rs` and part of `ops.rs` | `fib`, the object benchmarks and the simplest cases run |
| R2 everything else | `ops.rs classes.rs builtins.rs more.rs strfmt.rs dd.rs host.rs`, `num-bigint` | all differential cases match CPython |
| R3 speed | | no README benchmark is more than 10% slower than the Rust runtime |

Status: R1, R2 and R3 are done. Best of seven runs, no benchmark is slower than with the Rust runtime.

**Joining them**

| Step | Done when |
|---|---|
| J1 `build.sh` builds the Loup compiler and runtime; the Rust pair is built only by `build-reference.sh` | all tests pass on the Loup pair, on stock Loup and in Doom |
| J2 the bridge's Impy side moves to Loup where the C engine allows | Doom tests pass |
| J3 delete `cli/`, `runtime/`, `Cargo.*`, `rust-toolchain.toml`, `build-reference.sh` | `git ls-files` has no `.rs` or Cargo file, and a clean build works on a machine without Rust |

Status: J1 is done. Built without Rust on `PATH`, the Loup pair passes 20 of 20 differential cases and the 5 Doom tests on both
launchers, and all syntax checks. J2 and J3 are next.

Rust gets no new features from now on; a bug found in it is fixed there only if the Loup version is not yet able to replace it.

## What is not Loup afterwards

`lib/` (Impy's own standard library, in Python syntax), the tests, and the C glue inside the C Doom engine. Building the runtime uses
`clang` and `wasm-ld`, because Loup's Wasm route goes through LLVM IR.
