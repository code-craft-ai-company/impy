# Impy

Python 3.15's syntax, compiled to WebAssembly instead of bytecode, running on the
[Loup](https://github.com/code-craft-ai-company/loup-releases) runtime, with a `doom` module for scripting a real Doom engine.

```python
from doom import *
import random

class Wraith(Actor, replaces="Demon", health=220, speed=14):
    def run(self):                      # a generator is a script: `yield n` sleeps n tics
        while True:
            yield random.randint(20, 70)
            self.shadow = not self.shadow

    def on_damage(self, amount, source, inflictor):
        return amount * 2 if self.shadow else amount

run()
```

## How it works

`impy script.py` parses the program and every module it imports, compiles each function to a Wasm function, links them with
the Impy runtime (objects, garbage collector, builtins; written in Loup) into one module, and pipes it to `loup-launcher`,
whose Cranelift compiler turns it into machine code. There is no interpreter loop. Finished modules are kept for the next run
([start-up](#speed)).

It compiles whole programs when they are loaded. It does not watch running code and recompile hot functions: Loup gives a
guest no way to add code to itself, which is also why `eval`, `exec` and `compile` do not exist.

## Build and run

Needs x86-64 Linux, the Loup toolchain 1.36.1 or later on `PATH`, `clang` and `wasm-ld`. `wasm-opt` is used if it is on `PATH`.
The compiler and the runtime are Loup programs (`loup/`). They replaced a first version in Rust ([how](docs/rust-phase-out.md)).

```bash
./build.sh
export IMPY_LOUP=/path/to/loup-launcher     # or have loup-launcher on PATH or in ~/.loup/bin
build/impy script.py args...
build/impy build script.py -o script.wasm
build/impy check script.py         # syntax only
```

## Doom

```bash
doom/build.sh                               # or: doom/build.sh sdl (untested), doom/build.sh headless
export IMPY=$PWD/build/impy
doom/build/doom-xlib -iwad freedoom1.wad -impy doom/examples/horde.py
```

`doom/build.sh` fetches [doomgeneric](https://github.com/ozkl/doomgeneric) at a fixed commit, applies `doomgeneric.patch` and
adds the bridge: `impy_doom.lpfree`, and `impy_engine.c` for what touches Doom's own C structures. It needs `loup-llvm` (part of the Loup
toolchain), `clang`, `objcopy` and a C compiler. The script runs in its own sandboxed process and takes part in every game tic. If it crashes
or hangs, the game carries on without it.

**Actors.** `class Name(Actor, ...)` with `replaces=` (things of this type become yours), `base=` (what to copy; defaults to
`replaces`), `ednum=` (map editor number), `missile=`, `flags={"shadow": True}`, `health speed missile_speed radius height mass
damage pain_chance reaction_time` and `see_ attack_ pain_ death_ active_sound`. Types use ZDoom's names (`"DoomImp"`) or your classes.

| Override | Called |
|---|---|
| `on_spawn()`, `on_tick()`, `on_remove()` | at birth, each tic, when it leaves the map |
| `on_damage(amount, source, inflictor)` | before damage lands; return the amount to use, or `None` |
| `on_death(killer)` | on dying |
| `on_touch(toucher)` | for pickups; return true if you handled it |
| `run()` | a generator that lives until the actor dies |

Actors have `x y z pos angle vx vy vz health alive exists target radius height sector name`, flags such as `shadow` and
`no_gravity`, and `hurt heal kill remove teleport step fits thrust face angle_to distance_to can_see near aim shoot fire blast
play alert set_state sprite`. `player` adds `armor ammo max_ammo weapon weapons keys powers kills items secrets god attacking
using give() message()`.

**Events.** `@on.level_start`, `level_load` (a saved game), `level_end`, `tick(every=35)`, `kill`, `player_death`, `damage`,
`use_line(tag=7)`, `cross_line`, `shoot_line`, `key("h")`. Line events fire only for lines that have a special. Any handler may be
a generator: `yield 35` waits a second, `yield lambda: cond` waits until it holds.

**Level.** `level.name time sectors(tag) sector_at(x, y) actors(kind, alive=) door(tag, how) exit()`; sectors have
`floor ceiling light special move_floor(to, speed) move_ceiling(...)`. Also `spawn(kind, x, y)`, `message`, `sound`, `start(generator)`.

A handler that raises is reported and, after three failures, switched off; one that loops forever is stopped.
Python variables are not stored in saved games: after a load, scripted actors come back with their class and health and start afresh.

## Compiled Loup modules

`import fast` can also load `fast.loup`, a Loup module compiled to machine code, and use its functions, classes, structs and enums:
[how, and what can pass](docs/native-modules.md). It needs a Loup toolchain newer than any release so far; without one, `fast.py` beside it
is used.

## What is not Python

- No `eval`, `exec`, `compile`, or importing files that were not known when the program was compiled (`-m` adds one).
- The library has these modules, most of them CPython's own Python source ([which, and what is changed](cpython/README.md)):
  `abc annotationlib argparse array asyncio atexit base64 binascii bisect calendar cmath cmd codecs collections colorsys configparser
  contextlib contextvars copy copyreg csv dataclasses datetime decimal difflib email enum errno filecmp fileinput fnmatch fractions
  functools gc getopt gettext glob graphlib hashlib heapq hmac html http.cookies importlib inspect io ipaddress itertools json keyword
  linecache locale logging math mimetypes netrc ntpath numbers operator optparse os pathlib pickle platform posixpath pprint queue
  quopri random re reprlib sched secrets shlex shutil signal stat statistics string struct sys tempfile textwrap threading time token
  tomllib traceback types typing unittest urllib.parse uuid warnings weakref`. Parts of `asyncio`, `importlib`, `inspect`, `io`, `os`, `shutil`,
  `sys` and `tempfile` are missing, and `threading` cannot start a thread.
- Not there: sockets and what needs them (`http.client`, `socketserver`, `ssl`, `urllib.request`), processes, compression (`zlib`, `gzip`,
  `zipfile`), `sqlite3`, `ctypes`, `unicodedata`, `xml`, `zoneinfo`, `ast`, `dis`, `tokenize`, and encodings other than UTF, ASCII and Latin-1.
- Objects go when the collector runs, not at once: `__del__`, weak references and unclosed files behave accordingly. There are no frames
  (`sys._getframe`), and `x.f(g())` looks up `f` after calling `g`.
- **`secrets`, `os.urandom` and `random.SystemRandom` are not secure**: their bytes come from the clock. Do not make keys, tokens or passwords with them.
- An `int` of more than 4300 digits converts to and from text, where CPython refuses.
- Files are UTF-8 text only (`"rb"` works on UTF-8 content); there is no directory listing. Standard input is read whole before the first line is returned.
- `range` stops at 64 bits, `globals()` and a module's `__dict__` are copies, and the text of some error messages differs.

## Speed

Milliseconds on one 4-core cloud machine, best of seven runs:

| | Impy | CPython 3.15.3 |
|---|---|---|
| `fib(27)` | 13 | 16 |
| 1M-step integer loop past 2³¹ | 36 | 45 |
| Mandelbrot 100×100 | 18 | 13 |
| 200k objects made by `__add__` | 24 | 20 |
| sieve to 500k | 46 | 26 |
| 500k dict updates | 38 | 27 |
| 200k string operations | 29 | 15 |

So Impy is **about as fast as CPython** at present, on average over `tests/speed`. Function calls, reading and setting attributes,
raising and catching exceptions, `match`, garbage collection and the integer loop are faster than CPython's, and making objects is about
even. Method calls take 1.2 times as long, generators 1.7 times and `with` blocks 1.6 times (2.3 times if an exception ends them).
Turning floats into text takes as long, `json` 1.1 times, and creating and comparing dataclasses 2 times. `json` with
`sort_keys`, `default`, hooks or subclasses of the plain types runs in Python instead, about 17 times slower for 3,000 values.

Start-up, in milliseconds:

| | first run | after an edit | later runs | CPython |
|---|---|---|---|---|
| a script of two lines | 138 | 138 | 11 | 11 |
| one that imports seven library modules | 866 | 641 | 33 | 67 |
| the same two with Loup 1.36.1 | 460, 2048 | 411, 1862 | 407, 1810 | |
| and with Loup's `main` of January 2027 | 156, 896 | 84, 306 | 12, 33 | |

Impy keeps finished modules in `~/.cache/impy` (or `$XDG_CACHE_HOME/impy`), at most 128 MB. It runs one again only if it is the same Impy,
command and directory, every source file the program was made from has the same contents, and no new file goes before one of them.
Other arguments make no difference. `IMPY_CACHE` moves that directory, or turns it `off`. A program that imports compiled Loup modules, or
a module that is not UTF-8, is compiled every time.

After an edit, only the program's own modules are compiled again. The code of the library modules it uses is kept too, and is good as long as
the program imports the same things and no new name in it calls for a library function that was left out before.

Loup newer than 1.36.1 compiles the module on all cores and keeps the machine code in `~/.cache/loup/wasm`, so a program that has not
changed skips that step, and with Loup newer than 1.36.3 so do the functions that have not; `LOUP_WASM_CACHE` moves that directory, or turns it `off`. A first run is mostly Loup compiling the module, so
Impy leaves out the builtins and library functions whose names are nowhere in the program. A program that may use names not in its text
(`getattr` with a computed name, `vars`, `dir`, `__dict__`, …) keeps them all and starts later. `IMPY_WHOLE=1` keeps them always.

In Doom, 100 actors running `on_tick` cost about 2.5 ms of a 28.6 ms tic.

## Tests

GitHub runs all of these on every push to `main` and every pull request (`.github/workflows/test.yml`).

```bash
python3.15 -I tests/differential.py $IMPY           # same output, exit code and error as CPython
python3.15 tests/syntax_errors.py $IMPY CPYTHON/Lib/test    # accept or reject like CPython
python3.15 tests/syntax_corpus.py $IMPY LIB_DIR
python3.15 tests/cpython.py $IMPY CPYTHON/Lib/test           # CPython's tests of the library and the builtins
python3.15 -I tests/cache.py $IMPY                  # a kept program runs only while nothing it was made from has changed
python3.15 tests/left_out.py $IMPY                  # nothing that a program needs is left out
python3.15 tests/doom/run.py $IMPY doom/build/doom-headless freedoom1.wad
python3 tests/doom/storm.py doom/build/doom-headless freedoom1.wad      # random messages must not crash the game
python3 tests/native/run.py $IMPY                   # calls into compiled Loup modules
python3 tests/speed/compare.py 5 $IMPY OTHER_IMPY   # start-up and running time, not run by GitHub
```

## Licences

`doom/` is linked into Doom and is GPL-2.0-or-later. The rest has no licence yet: that is the owner's choice.
