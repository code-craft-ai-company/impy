#!/bin/sh
# Build a Doom that runs Impy scripts:  doom/build.sh [xlib|sdl|headless]
# Fetches doomgeneric (GPL-2) at a pinned commit, applies doomgeneric.patch and adds the bridge.
# Needs a C compiler, clang 18 or later, objcopy, and loup-llvm of Loup 1.36.1 or later ($LOUP_LLVM, else beside the `loup` on PATH).
# DOOMGENERIC=/path/to/checkout uses a local copy instead of the network.
set -eu
here=$(cd "$(dirname "$0")" && pwd); front=${1:-xlib}; src=$here/build/src
commit=e257a09527062bfb986b6e5e0780839b6cbd5b71
if ! cmp -s "$here/doomgeneric.patch" "$src/.patched"; then
    rm -rf "$src"; mkdir -p "$here/build"
    git clone -q "${DOOMGENERIC:-https://github.com/ozkl/doomgeneric}" "$src"
    git -C "$src" checkout -q "$commit"; git -C "$src" apply "$here/doomgeneric.patch"; cp "$here/doomgeneric.patch" "$src/.patched"
fi
d=$src/doomgeneric; out=$here/build/doom-$front; obj=$here/build/obj-$front
rm -f "$d/impy_doom.c" "$obj/impy_doom.o" # from before the bridge was in Loup
cp "$here"/impy_engine.c "$here"/impy_doom.h "$here"/dg_headless.c "$d"/
libs=-lm; def=; more=dg_headless
case $front in
    headless) ;;
    xlib) more=doomgeneric_xlib; libs="$libs -lX11" ;;
    sdl) more="doomgeneric_sdl i_sdlmusic i_sdlsound"; def="-DFEATURE_SOUND $(sdl2-config --cflags)"; libs="$libs $(sdl2-config --libs) -lSDL2_mixer" ;;
    *) echo "usage: $0 [xlib|sdl|headless]" >&2; exit 2 ;;
esac
core=$(sed -n 's/^SRC_DOOM = //p' "$d/Makefile" | tr ' ' '\n' | sed 's/\.o$//' | grep -v doomgeneric_xlib)
mkdir -p "$obj"
for f in $core impy_engine $more; do echo "$f"; done | xargs -P "$(getconf _NPROCESSORS_ONLN)" -I{} sh -c '
    [ "$1/{}.o" -nt "$2/{}.c" ] || ${CC:-cc} -O2 -Wall -Wno-unused -std=gnu11 -fcommon -DNORMALUNIX -DLINUX -DSNDSERV -D_DEFAULT_SOURCE $3 -c "$2/{}.c" -o "$1/{}.o"' _ "$obj" "$d" "$def"
llvm=${LOUP_LLVM:-$(command -v loup-llvm || true)}
[ -n "$llvm" ] || llvm=$(dirname "$(command -v loup)")/loup-llvm
# The warning about module initialisers does not apply: every initialiser in the bridge is a plain number.
"$llvm" "$here/impy_doom.lpfree" "$obj/impy_doom.ll" "$(uname -m)" library
clang -O2 -fPIC -Wno-override-module -c "$obj/impy_doom.ll" -o "$obj/impy_doom.o"
# Loup makes every function global; `send` and `kill` of ours must not stand in for the C library's.
objcopy --wildcard --keep-global-symbol='Impy_*' "$obj/impy_doom.o"
${CC:-cc} "$obj"/*.o -o "$out" $libs
echo "built $out"
