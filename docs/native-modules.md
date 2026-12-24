# Compiled Loup modules in Impy

`import fast` can load `fast.loup` or `fast.lphc`, a Loup module compiled to machine code, and use it like any Python module.
It is the way Loup's own scripts call compiled modules, so a module written for them works from Impy too.

```
@mode(host.dual)
# fast.loup
pub func mandel(cx: float, cy: float, limit: int = 1000): int {
    var x = 0.0;
    var y = 0.0;
    for (i in 0..limit) {
        let t = x * x - y * y + cx;
        y = 2.0 * x * y + cy;
        x = t;
        if (x * x + y * y > 4.0) { return i; }
    }
    return limit;
}
```

```python
import fast
print(fast.mandel(-0.5, 0.5))
```

**This needs a Loup toolchain newer than 1.36.1**: one with the `loup native-module` command, and a `loup-launcher` that offers the
`loup_native` host functions. Both are on Loup's `prefer-compiled-prototype` branch and in no release yet. With an older
toolchain Impy behaves as if there were no compiler. It works on Linux; macOS is untested, and Windows is not supported.

## Which module is imported

In each directory of the search path, a package comes first, then `NAME.loup` or `NAME.lphc` if it declares
`@mode(host.native)` or `@mode(host.dual)`, then `NAME.py`. So a module can be there twice: compiled where there is a compiler, and
in Python where there is none.

- There is no compiler (`loup`, `loup-llvm` and `clang`): `NAME.py` is used, and nothing is said.
- The module does not compile: `NAME.py` is used, with a message that says why.
- There is no `NAME.py`: the import raises `ImportError` with the reason.

`loup` is looked for beside `loup-launcher`, then on `PATH`. The first import compiles the module, which takes some seconds; the library is
kept in `~/.cache/loup/native` (see `LOUP_NATIVE_CACHE`) and made again when the module or something it imports changes.

`impy build` compiles the module too, but the program it writes holds only the path of that library, not the library.

## What a module offers

| Loup | Python |
| --- | --- |
| `pub func` | a function, with the same parameter names |
| `pub let` with a written or evident type | its value when the module was imported |
| `pub class E : Exception` (or another exception) | an exception class |

A parameter with a default can be left out, but not while giving a later one: only Loup knows the default.
A name that is a keyword of Python gets a `_` at its end: `pass_`.
Module state lives as long as the program, as in Python.

| Loup type | Python type |
| --- | --- |
| `int`, `int8` ... `uint32` | `int`; `OverflowError` if it does not fit |
| `bool` | `bool` |
| `float`, `float32` | `float`; an `int` is accepted |
| `string` | `str` |
| `bytes` | `bytes` or `bytearray`; gives `bytes` |
| `list[T]` | `list` or `tuple`; gives a `list` |
| `dict[K, V]` | `dict` |
| `Option[T]` | `None` or the value |
| `tuple[A, B]` | `tuple` |

Lists and dicts are copied. A function that asks to change its argument (`edits`) cannot be called. Other types do not cross yet, above all
objects of a class and functions. A function that uses one is still there, and raises `TypeError` with the reason when it is called.

An exception that Loup throws arrives as the class of the same name: one of the module's own `pub` classes, or `ValueError`, `TypeError`,
`KeyError`, `IndexError`, `RuntimeError`, `AssertionError`, `TimeoutError`. `IoError` is `OSError`, `NumericOverflowError` is
`OverflowError`, `IntegerDivisionError` is `ZeroDivisionError` and `StackOverflowError` is `RecursionError`. Any other becomes a
`RuntimeError` whose text starts with the name. Only the message comes along, not other fields.

The module can print, and its output stays in order with Python's. Standard input is Impy's, so a module cannot read it.

Native code is not in the sandbox a Wasm program runs in. `loup-launcher --grant` refuses it unless both `fs` and `proc` are granted.

## How it works

`loup native-module fast.loup` compiles the module with a small C wrapper for each function and prints the library's path and a list of what
it offers. `native.loup` in the compiler turns that list into a Python module. Its functions call `_rt.native_call`
(`native.lpfree` in the runtime), which checks the arguments, writes them into a block of bytes and hands that to the launcher. The launcher
copies it to the library, calls the wrapper, and copies the result back. The two sides never see each other's memory, so nothing has to be
freed by hand and Impy's garbage collector knows nothing of it.

A call takes about 0.35 µs, six times as long as a call of a Python function, so it pays to give a module the whole loop, not each
step. A 200×200 Mandelbrot takes 39 ms when `fast` computes each row, and 1290 ms in Python.

`tests/native/run.py` tests all this.
