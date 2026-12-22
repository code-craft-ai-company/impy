#!/usr/bin/env bash
# Builds build/impy: the runtime and the compiler, both written in Loup, in one program.
# Needs the Loup toolchain on PATH, clang and wasm-ld. wasm-opt (binaryen), on PATH or in $WASM_OPT, makes programs start faster.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
loup/runtime/build.sh "$PWD/build/rt.wasm"
loup/compiler/build.sh "$PWD/build/rt.wasm" "$PWD/build/impy"
