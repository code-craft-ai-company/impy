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
`@mode(host.native)`, `@mode(host.dual)` or `@mode(portable)`, then `NAME.py`. So a module can be there twice: compiled where there is a compiler, and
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
| `pub class`, `pub unique class`, `pub struct` | a class: see [Objects](#objects) |
| `pub enum` | an `enum.Enum`, or a class if a variant has a payload |
| `pub from other import (name)` | whatever `name` is |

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
| a class, struct or enum | an object of its Python class |
| `fn(A, B): R`, as a parameter or a field that is set | any callable: see [Functions of Python](#functions-of-python) |
| `Result[T, E]`, as what a function returns | the value, or `LoupError` is raised |

Lists and dicts are copied, so a function that asks to change one (`edits`) cannot be called. Loup's own functions, generic classes and
interfaces do not cross yet. What uses one is still there, and raises `TypeError` with the reason when it is called.

`from impy import LoupError` gives the exception for `Err(error)`; its `error` is the value.

An exception that Loup throws arrives as the class of the same name: one of the module's own `pub` classes, or `ValueError`, `TypeError`,
`KeyError`, `IndexError`, `RuntimeError`, `AssertionError`, `TimeoutError`. `IoError` is `OSError`, `NumericOverflowError` is
`OverflowError`, `IntegerDivisionError` is `ZeroDivisionError` and `StackOverflowError` is `RecursionError`. Any other becomes a
`RuntimeError` whose text starts with the name. Only the message comes along, not other fields.

The module can print, and its output stays in order with Python's. Standard input is Impy's, so a module cannot read it.

Native code is not in the sandbox a Wasm program runs in. `loup-launcher --grant` refuses it unless both `fs` and `proc` are granted.

## Objects

```
@mode(host.dual)
# town.loup
pub struct Spot { pub var x: float; pub var y: float = 0.0; }
pub enum Fault { Full, Unknown { name: string } }
pub class Town {
    pub var name: string;
    var spots: dict[string, Spot];
    pub func constructor(name: string) { this.name = name; this.spots = {}; }
    pub modifier func build(what: string, at: Spot): void { this.spots[what] = at; }
    pub func find(what: string): Result[Spot, Fault] {
        if (not this.spots.contains_key(what)) { return Err(Fault.Unknown(name = what)); }
        return Ok(this.spots[what]);
    }
}
```

```python
from impy import LoupError
from town import Spot, Town
t = Town("Ede")
t.build("mill", Spot(3, y=4))
print(t.name, t.find("mill"))          # Ede Spot(x=3.0, y=4.0)
try: t.find("inn")
except LoupError as e: print(e.error.name, e.error.values)      # Unknown ('inn',)
```

The object stays in the module, and Python holds a reference to it. Its public constructor, methods, static methods, fields and operators
work, and nothing private is there. A field declared `let` cannot be assigned. A Python class can inherit from it; that does not change
what Loup's own code calls.

- **A class** is shared, as in Loup: a change on one side is seen on the other. Each time an object crosses it gets another Python object, so
  compare with `==`, not `is`; `hash()` agrees with `==`. An object of a subclass arrives as that subclass.
- **A struct** is copied, as in Loup. `t.find("mill").x = 5` changes a copy; put it back to keep it. Only a parameter declared `edits` changes
  the caller's. `==` compares the fields, `copy.copy` works, and a struct whose fields are all `let` can be a key of a dict.
- **An enum** without payloads is an `enum.Enum`. With payloads it is a class: `Fault.Unknown("inn")` and `Fault.Full` are values, `name` is
  the variant and `values` a tuple of its payload.
- **A `unique` class** cannot be copied, so it crosses only by itself: as what a function returns or as an argument that is not `takes`.

Other modules' types that a function takes or returns can be used too. But each module that Python imports is a library of its own, with its
own copy of what it imports, so an object of one cannot be given to another. Where that matters, write one Loup module that exports
everything with `pub from`.

Memory that an object holds in the module is given back when Impy's collector finds the Python object gone. That is not at once, and the
collector counts Python objects, not what they hold: close what has a `close`. Nothing is given back when the program ends.

## Functions of Python

```
@mode(host.native)
# farm.loup
pub enum Fault { Full, Broken { what: string } }
pub unique class Farm {
    pub var sheep: int = 0;
    var rules: list[fn(edits Farm, int): Result[void, Fault]] = [];
    pub modifier func rule(f: fn(edits Farm, int): Result[void, Fault]): void { this.rules.push(f); }
    pub modifier func day(n: int): Result[int, Fault] {
        for (i in 0..this.rules.length()) {
            let f = this.rules[i];
            f(edits: this, n)?;
        }
        return Ok(this.sheep);
    }
}
```

```python
from impy import LoupError
from farm import Farm, Fault
def breed(farm, n):
    farm.sheep += n
    if farm.sheep > 5: raise LoupError(Fault.Full)
farm = Farm()
farm.rule(breed)
print(farm.day(2), farm.day(3))         # 2 5
try: farm.day(1)
except LoupError as e: print(e)         # Fault.Full
```

A function, a method, a class or anything else that can be called can be given where Loup asks for an `fn` type. Its arguments and its
result cross as in any other call. Loup can keep it, in a list or a field, and call it later; it is held until Loup lets go of it, which
Impy notices when it next gives the module a function.

- **An exception** ends the call that Loup is in, and comes out of the Python call that led there as the same object. Loup code between
  sees an exception that it can catch. Where Loup expects a `Result`, `raise LoupError(error)` is `Err(error)`, and returning is `Ok`.
- **An object of a `unique` class** is only lent. Afterwards the Python object is of no use, and using it raises `ValueError`. One that is
  lent to be read (`reads`, or no word) cannot be changed: `RuntimeError`. So does using an object that a call further out is changing.
- **A struct** that Loup passes with `edits` can be changed in place. Its fields are copied back when the function returns, so all
  that can change must be public.
- **Not yet:** functions that take or return functions of Loup, `edits` for anything but an object, and `async` functions.
  A function cannot be called from another thread of Loup's.

- **Memory:** the Loup compiler of today never frees a tuple, an `Option` or a `Result` that a function value returns to Loup code (100 to 250
  bytes each), nor a function in a struct that crosses, so such a function of Python is held until the program ends.

A call from Loup to a small Python function and back takes about 0.7 µs.

## How it works

`loup native-module fast.loup` compiles the module with a small C wrapper for each function and prints the library's path and a list of what
it offers. `native.loup` in the compiler turns that list into a Python module. Its functions call `_rt.native_call`
(`native.lpfree` in the runtime), which checks the arguments, writes them into a block of bytes and hands that to the launcher. The launcher
copies it to the library, calls the wrapper, and copies the result back. The two sides never see each other's memory. An object is sent as two
numbers, its type and its place in a table that the wrapper keeps; `impy.Object` (`lib/impy.py`) is what the Python classes inherit from.

A function of Python is a number for the library, its place in a table of the runtime. The wrapper makes a Loup function that holds the number.
When Loup calls it, the arguments go to the launcher in the same way, which calls `loup_native_call_back` of the Wasm program.

A call takes about 0.35 µs, six times as long as a call of a Python function, so it pays to give a module the whole loop, not each
step. A 200×200 Mandelbrot takes 39 ms when `fast` computes each row, and 1290 ms in Python.

`tests/native/run.py` tests all this.
