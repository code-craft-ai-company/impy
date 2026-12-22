#!/usr/bin/env bash
# Builds the old Rust version, target/release/impy, to compare the Loup version with (docs/rust-phase-out.md). If wasm-opt (binaryen) is on PATH or in $WASM_OPT, the embedded
# runtime is optimised with it, which makes programs start faster; without it everything still works.
set -euo pipefail
cd "$(dirname "$0")"
(cd runtime && cargo build --release)
rt="$PWD/runtime/target/wasm32-unknown-unknown/release/impy_rt.wasm"
opt="${WASM_OPT:-$(command -v wasm-opt || true)}"
if [ -n "$opt" ]; then
  # not --all-features: it switches on import encodings the linker does not read
  "$opt" -Os --enable-bulk-memory --enable-bulk-memory-opt --enable-sign-ext --enable-mutable-globals \
    --enable-nontrapping-float-to-int --enable-reference-types --enable-call-indirect-overlong --enable-multivalue \
    "$rt" -o "${rt%.wasm}.opt.wasm"
  rt="${rt%.wasm}.opt.wasm"
fi
IMPY_RT="$rt" cargo build --release
echo "built $PWD/target/release/impy"
