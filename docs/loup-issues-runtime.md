# Problems found in the Loup toolchain while porting the runtime

Found with 1.36.1 on Linux x86-64, clang 18. `LR` numbers are ours; `L` numbers are in [loup-issues.md](loup-issues.md). Every reproduction below was run.
Paths are under `source/runtime/compiler/`; line numbers are those of the checkout used (531fa35c2). LR4, LR5 and LR7 give wrong results with no error.

To build one: `loup-llvm x.lpfree x.ll wasm32 library`, then `clang --target=wasm32-unknown-unknown -O1 -Wno-override-module -c x.ll -o x.o` and
`wasm-ld --no-entry --export=f x.o -o x.wasm`.

## LR7: a module-level `buffer[int32, n]` reads negative elements without their sign (wrong result)

Found while porting the Doom bridge. Reported as loup#3625.

```
@mode(freestanding)

var g: buffer[int32, 4];

@cexport
@overflowWrapping
pub func global_elem(i: int): int {
    g[i] = -1;
    return g[i] as int;
}

@cexport
@overflowWrapping
pub func local_elem(i: int): int {
    var l: buffer[int32, 4];
    l[i] = -1;
    return l[i] as int;
}
```

- Symptom: `global_elem(1)` is 4294967295, `local_elem(1)` is -1. `g[i] >= 0` is true. `int16` and `int8` do the same (65534 for -2, 253 for -3).
- Scope: `loup-llvm … x86_64 library`, and hosted native programs from both `loup-build` and `loup-bootstrap build`. `loup run` is right.
- Where: `buffer_elem_scalar_name` (`ir/lower_mir.loup`, 43396 on `main` at 6405bdc0f, read only) looks the name up among locals and parameters and then returns
  `None`, so `signed_buffer_read` adds no sign extension. The changelog entry "Signed narrow buffer elements" fixed locals, parameters and struct fields.
- Likely fix: look the name up in `module_global_decl_types` too, before that `return None`. Stage0's function of the same name needs the same.
- Workaround used here: `buffer[int, n]`, or reading with `bufGetU32` and extending the sign.

## LR4: a struct copied into the variable that is returned shares its storage (wrong result)

```
@mode(freestanding)

struct P {
    var a: int;
    var b: int;
}

@overflowWrapping
func mk(x: int): P {
    return P(a = x, b = x);
}

@overflowWrapping
func add(p: P, q: P): P {
    return P(a = p.a + q.a, b = p.b + q.b);
}

@overflowWrapping
func three(x: int): P {
    let r = mk(x);
    var s = r;
    s = add(s, r);
    s = add(s, r);
    return s;
}

@cexport
@overflowWrapping
pub func f(x: int): int {
    let t = three(x);
    return t.a;
}
```

- Symptom: `f(1)` is 4; it should be 3. Same on `wasm32` and `x86_64`. `loup run` of the hosted equivalent gives 3.
- Where: `loup_llvm/codegen_llvm.loup`, `compute_ret_flow_regs` (3024). It goes backwards from `return s` through every `StoreLocal` of `s`, and through the
  copy `s = r`, so `r` counts as "flowing to the return" as well. All those calls then build their result in the one block `%__sret`: the first `add` overwrites `r`.
  The function is unchanged on `origin/main` (2026-12-22).
- Likely fix: do not follow a `StructCopy` (or `Copy`) to its source when the source is still live after the copy; or give a function with more than one such
  producer its own slots and copy into `%__sret` at the `return` (the function just above, which counts producers, already recognises that case elsewhere).
- Workaround used here: start the variable from a fresh value (`dadd(r, d1(0.0))`, `num.lpfree`), not from a copy.

## LR5: an imported module's `const` or `var` is 0 unless it is a plain integer literal (wrong result)

```
# k5.lpfree
@mode(freestanding)

pub const A: float = 2.5;

pub var X: uint64 = 3 + 4;

pub const N: uint64 = 7;
```

```
# main.lpfree
@mode(freestanding)

from k5 import (A, X, N);

@cexport
pub func f(): float {
    return A;
}

@cexport
pub func n(): uint64 {
    return X + N;
}
```

- Symptom: `f()` is 0.0 instead of 2.5 and `n()` is 7 instead of 14. The IR has `@global_A = internal global i64 0`. With the same `const A` in the main file it is right.
  The only message is `W-BOOT-INIT` (nothing calls `_main_`), which a library cannot act on: in `library` mode no `_main_` is written. Without `library`, `_main_` does store the values, if
  something calls it.
- Where: `compute_global_inits` (`codegen_llvm.loup` 10486) reads only the function `<main>`, not a dependency's `__loup_dep_init_N`. For those there is
  `collect_global_int_inits_multi` (`ir/lower_mir.loup` 79249), whose comment says that a constant of a dependency "must keep its value"; it takes integer literals only. Also on `origin/main`.
- Likely fix: have that function take floats too (their bits, as `const_int_value` does) and fold constant expressions; or have `compute_global_inits` read the dependency initialisers.
  Where a value stays unknown in `library` mode, an error would be better than 0.
- Workaround used here: float constants are functions that return the literal; variables are set by `rt_init`.

## LR1: inline assembly operands cannot be used on `wasm32`

```
@mode(freestanding)

@cexport
@unsafe("wasm instructions")
pub func bits(a: uint64): uint64 {
    var r: uint64 = 0;
    asm {
        "local.get $1"
        "i64.popcnt"
        "local.set $0"
        out: r = "=r"
        in: "r" = a
    }
    return r;
}
```

- Symptom: clang stops with `<inline asm>:1:12: error: Unexpected token in operand: $`. The IR is `call i32 asm sideeffect "local.get $$1\0Ai64.popcnt\0Alocal.set $$0", "=r,r"(i32 %t4)`.
- Where: `codegen_llvm.loup` around 28670. (a) every `$` in a template becomes `$$` (loup#1691), because Loup templates name registers; Wasm has no register names, so a
  template cannot refer to its operands at all. (b) `asm_word` is `i32` whenever pointers are 32 bits wide, so a 64-bit operand would be cut to 32 bits. Also on `origin/main`.
- Likely fix: for `wasm32`, leave `$0`, `$1`, … as operand references, and use `i64` for 64-bit operands.
- Workaround used here: `@naked` functions without operands, which read their parameters with `local.get 0`, ….

## LR2: a `@naked` function cannot have a result

```
@mode(freestanding)

@naked
@unsafe("wasm instructions")
pub func pages(): int32 {
    asm {
        "memory.size 0"
        "return"
    }
}
```

- Symptom: `error[E0001]: function 'pages' may not return a value on all code paths`. A `@naked` body may hold only `asm`, so there is no way to write the `return`.
- Where: `typecheck/stmt_checker.loup` 2265–2292: the check leaves out generators and `@builtin` functions but not `@naked` ones. Also on `origin/main`.
- Likely fix: leave out `@naked` functions there too.
- Workaround used here: the function is `void` and stores its result through an address given to it.

## LR3: a C import and a `@cexport` of the same name give invalid IR

```
# k3.lpfree
@mode(freestanding)

@symbol("plus") extern native "c" func plus_c(a: uint64): uint64;

pub func twice(a: uint64): uint64 {
    return plus_c(plus_c(a));
}
```

```
# main.lpfree
@mode(freestanding)

from k3 import (twice);

@cexport
pub func plus(a: uint64): uint64 {
    return a;
}

@cexport
pub func f(a: uint64): uint64 {
    return twice(a);
}
```

- Symptom: `loup-llvm` succeeds; clang stops with `error: invalid redefinition of function 'plus'` (the file has both `declare i64 @"plus"(i64)` and `define i64 @plus(i64 %a0)`).
  This is the usual way to let a lower module call a higher one without an import cycle.
- Where: the declarations of externals (`codegen_llvm.loup` around 79499) are written without looking at the names that `cexport_wrapped` (10113) defines. Same on `wasm32` and `x86_64`.
- Likely fix: leave out the `declare` when the module defines the name with the same signature, and report an error in Loup terms when the signatures differ.
- Workaround used here: function variables that `rt_init` fills (`hooks.lpfree`).

## LR6: naming a `@cexport` function in inline assembly silently changes its signature

```
@mode(freestanding)

@cexport
pub func half(x: float): float {
    return x * 0.5;
}

@naked
@unsafe("assembler directives only")
pub func names(): void {
    asm {
        ".export_name half, half"
        "return"
    }
}
```

- Symptom: `half` becomes `define i64 @half(i64 %p0)`. Without the directive it is `define double @half(double %a0)`. A caller that follows the C signature gets the wrong types, with no
  message.
- Where: `externally_named_functions` (`codegen_llvm.loup` 9494) keeps the plain name for a function that inline assembly names, so `cexport_wrapped` (10113) writes no C wrapper for it.
- Likely fix: a `@cexport` function should always get its wrapper: assembly that names it means the C symbol.
- Workaround used here: no such directive; `build.sh` passes `--export=NAME` to `wasm-ld`.

## Missing features on `wasm32` (not bugs)

- `@cexport` does not make the symbol an export of the module; `wasm-ld --export=NAME` is needed for each one.
- There is no way to say which module an `extern native "c"` function is imported from. `.import_module` and `.import_name` in a `@naked` function do it (both are needed).
- `%` on floats calls `fmod`, which nothing defines (`wasm-ld: undefined symbol: fmod`). The runtime has its own.
- `loup-llvm` needs `library` to build for `wasm32` at all in most cases (L1), and `library` is also what leaves out `_main_` (LR5).

## Seen in clang 18, not in Loup

- `call_indirect` in inline assembly only works through a `.s` file, not with `clang -c x.ll`; the same route writes a wrong name for `.export_name` (`targ` for `half`).
- The assembler's type check rejects some valid `br` instructions; `build.sh` passes `-Wa,--no-type-check`.
