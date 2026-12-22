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
- Where: `source/runtime/compiler/parser/lexer.loup`, `lex_interp_string` (also on `origin/main`, 2026-12-22). Inside `{$` it stops at the first
  `$}`; it does not look at strings there, though its comment says nesting is tracked. `interp_reads_runtime_debug` has the same scan, and
  `parse_interp_string` in `parser.loup` splits the parts again.
- Likely fix: inside `{$ … $}`, on a quote, step over the whole string literal, calling the interpolated-string scan again after an `i` prefix.
- Workaround used here: build the inner string in a `let` first.
