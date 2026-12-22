# Loup toolchain problems found while porting the compiler

Found with 1.36.1 on Linux x86-64. `LC` numbers are ours; `L` numbers are in [loup-issues.md](loup-issues.md).

## LC1: an interpolated string inside an interpolation does not parse

```loup
@mode(host.dual)
func main(): int {
  let n = 3;
  print(i"a {$ i"b {$ n $}" $} c\n");
  return 0;
}
```

- Symptom: `loup-build`, `loup run` and `loup-fmt` report `error[E0001]: invalid character '$'` at the inner `$}` and more errors after it.
  `loup-bootstrap run` prints `a b 3 c`, as `specs/1-bootstrap-1-parser/requirements.md` 24.6 asks. A plain string holding `$}` inside an
  interpolation fails in the same way: `i"x {$ "$}" $} y"`; `loup-bootstrap` prints `x $} y`.
- Fixed on Loup's `main` after 1.36.1 (loup#3290, aa9987236).
- Where: `source/runtime/compiler/parser/lexer.loup`, `lex_interp_string` of 1.36.1. Inside `{$` it stops at the first
  `$}`; it does not look at strings there, though its comment says nesting is tracked. `interp_reads_runtime_debug` has the same scan, and
  `parse_interp_string` in `parser.loup` splits the parts again.
- Likely fix: inside `{$ … $}`, on a quote, step over the whole string literal, calling the interpolated-string scan again after an `i` prefix.
- Workaround used here: build the inner string in a `let` first.

## LC2: a class named `Runtime` breaks the prelude's functions

```loup
@mode(host.dual)

class Runtime {
  pub let n: int;
  new(n: int) {
    this.n = n;
  }
}

func main(): int {
  println(Runtime(3).n);
  println(exists("/nonexistent"));
  return 0;
}
```

- Symptom: `loup-build` refuses the call of `exists` with `error[E0001]: type 'Runtime' has no method 'fs'`; the same for `args`, `env`,
  `readBytes`, `writeBytes` and the other functions that need the host. Nothing says that the class is the cause. `loup-bootstrap run` reports 14
  more such errors inside `system.prelude`. With any other class name the program prints `3` and `false`. It is also enough to import
  such a class from another module.
- Where: `source/runtime/compiler/typecheck/expr_checker.loup`, in the check of a variable reference: the type of `runtime` is
  `env.resolve_named_type("Runtime")`, so a user's class of that name is taken for the built-in one. Also on `origin/main` (2026-12-22). The
  unreleased 1.36.2 adds a warning for shadowed prelude types (`W_SHADOWS_PRELUDE`); this lookup by name is still there.
- Likely fix: take the built-in class by its id (`BUILTIN_ID_RUNTIME` in `typecheck/builtins.loup`) instead of by name.
- Workaround used here: the class is called `ObjectRuntime`.

## LC3: `bytesFromInts` of a stored list is a use-after-free in native builds

Both native compilers have it, `loup-build` and `loup-bootstrap build --delivery native`.

**Silent memory corruption.**

```loup
@mode(host.dual)

class Holder {
  pub let o: list[int];
  new() {
    this.o = [1, 2, 3];
  }
}

func make(): bytes {
  let h = Holder();
  return bytesFromInts(h.o);
}

func main(): int {
  let b = make();
  println(b[0] as int);
  let o = [1, 2, 3];
  let c = bytesFromInts(o);
  o.push(300);
  println(c.len());
  return 0;
}
```

- Symptom: built with `loup-build`, the first line is garbage (`209929`; it should be `1`) and Valgrind reports invalid reads. In the compiler the
  same thing ended in `double free or corruption`. The second line is `4` (it should be `3`, as `loup-bootstrap run` prints): the bytes and the
  list are one object, so a later `push` changes the bytes.
- Where: `source/runtime/compiler/ir/lower_mir.loup`, `native_bytes_identity_arg` (also on `origin/main`, 2026-12-22): a call of
  `bytesFromInts` lowers to its argument alone. That is right for a fresh list, which has no other owner. For a field, a variable or an
  element nothing copies the list or takes a count.
- Likely fix: only treat the call as the identity when the argument is a fresh value; otherwise lower it to a list copy, as
  `let c = o` does.
- Workaround used here: build the numbers in a local list that is not used after the call (`Frame.lower` in `ir.loup`).

## Not a bug

`list.map` and `list.filter` are refused in native builds (`E-CODEGEN-UNHANDLED-METHOD`). The native book says they are planned (chapter 4).

Two things that cost time without being wrong: a native function's stack frame holds the locals of all its branches (one of ours took 21 KB per
call, so 400 nested operators used up 8 MB until the function was split), and `let b = this.b` copies the whole list, as lists are values.

## LC4: slicing the result of `toBytes` stops the native build with an internal error

```loup
@mode(host.dual)
from system.text import (toBytes);
func main(): void {
  let b: bytes = toBytes("abc");
  println(b.slice(0, 2).decode());
}
```

`loup build` (native, 1.36.1): `internal compiler error [E_OWN_UNKNOWN_TYPE]: ownership decision 'drop' on register r7 of unknown type in 'main' …
(r7 is defined by call … __loup_runtime_list_slice_step)`. The type annotation on `b` makes no difference.

- Workaround used here: pass the bytes to a function with a `bytes` parameter and slice there (`split` in `loup/compiler/src/reach.loup`).
