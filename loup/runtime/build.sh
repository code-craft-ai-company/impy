#!/usr/bin/env bash
# Builds Impy's runtime module from the Loup source here: *.lpfree -> build/rt.wasm.
#
# Needs loup-llvm of Loup 1.36.1 or later ($LOUP_LLVM, else beside the `loup` on PATH), and clang and wasm-ld of
# LLVM 18 or later. With wasm-opt (binaryen) in $WASM_OPT or on PATH the module is optimised further.
set -euo pipefail
cd "$(dirname "$0")"
llvm="${LOUP_LLVM:-$(command -v loup-llvm || true)}"
[ -n "$llvm" ] || { loup="$(command -v loup)" && llvm="$(dirname "$loup")/loup-llvm"; } || { echo "loup-llvm not found; set LOUP_LLVM" >&2; exit 1; }
out="${1:-build/rt.wasm}"
mkdir -p build "$(dirname "$out")"
t="build/rt"
# Loup 1.36.1 only notices an import cycle where the import that closes it is the first of its file. Otherwise it goes on and
# mixes up functions of the same name.
awk '/^from [a-z]+ import/ { f = FILENAME; sub(/\.lpfree$/, "", f); print f, $2 }' ./*.lpfree | sed 's|^\./||' | tsort >/dev/null \
  || { echo "the runtime's modules import each other in a circle" >&2; exit 1; }
# `library`: the module has no main function and exports its @cexport functions
"$llvm" main.lpfree "$t.ll" wasm32 library
# The linker (compiler/src/reach.loup) leaves out builtins a program cannot name, so each stays a function and is exported.
sed -i -E '/^define i64 @(n_[a-zA-Z0-9_]+|call_native)\(/s/ noredzone \{$/ noinline noredzone {/' "$t.ll"
awk -f size.awk hot.txt "$t.ll" >"$t.sized"; mv "$t.sized" "$t.ll"
flags=(--target=wasm32-unknown-unknown -mbulk-memory -msign-ext -mnontrapping-fptoint)
# Through assembler text, because Loup's inline assembler lines only make sense to the text assembler, whose own
# type checker does not know what they do. The loops stay as written: `memory.fill` and `memory.copy` leave compiled code, which
# costs more than the few words most of them clear or copy, and unrolling them only adds code.
clang "${flags[@]}" -O2 -fno-unroll-loops -mllvm -disable-loop-idiom-memset -mllvm -disable-loop-idiom-memcpy -Wno-override-module -S "$t.ll" -o "$t.s"
clang "${flags[@]}" -Wa,--no-type-check -c "$t.s" -o "$t.o"
# Loup marks @cexport functions as used but does not export them on wasm32, so name them (docs/loup-issues-runtime.md)
exports=$(grep -A3 '^@cexport' main.lpfree | sed -n 's/^pub func \([a-z0-9_]*\)(.*/--export=\1/p'
  sed -n -E 's/^define i64 @(n_[a-zA-Z0-9_]+|call_native)\(.* noinline .*/--export=\1/p' "$t.ll")
# --stack-first: running out of machine stack traps instead of overwriting data, and the linker relies on the low
# addresses being free
# shellcheck disable=SC2086
wasm-ld --no-entry --export-table --export-memory -z stack-size=4194304 --stack-first $exports "$t.o" -o "$t.wasm"
opt="${WASM_OPT:-$(command -v wasm-opt || true)}"
if [ -n "$opt" ]; then
  # --no-inline: what size.awk keeps apart from hot functions stays apart
  # not --all-features: it switches on import encodings the linker does not read
  "$opt" --no-inline='*_slow' --no-inline=make --no-inline=make_exception --no-inline=call_bound --no-inline=gen_item --no-inline=attr_property ${WASM_OPT_LEVEL:--Os} --enable-bulk-memory --enable-bulk-memory-opt --enable-sign-ext --enable-mutable-globals \
    --enable-nontrapping-float-to-int --enable-reference-types --enable-call-indirect-overlong --enable-multivalue \
    "$t.wasm" -o "$out"
elif [ "$t.wasm" != "$out" ]; then cp "$t.wasm" "$out"; fi
echo "built $out ($(stat -c %s "$out") bytes)"
