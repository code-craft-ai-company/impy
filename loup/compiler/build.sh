#!/bin/bash
# Builds the Loup version of the Impy compiler.
# usage: build.sh RUNTIME.wasm [OUTPUT]     needs loup-build from the Loup toolchain on PATH, or LOUP_BUILD
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); root=$here/../..
runtime=${1:?usage: build.sh RUNTIME.wasm [OUTPUT]}; out=${2:-$here/build/impy}
(cd "$here" && "${LOUP_BUILD:-loup-build}" . </dev/null)
mkdir -p "$(dirname "$out")"
# Append the files the compiler carries; src/resource.loup reads them back.
index= ; at=0; cp "$here/impy" "$out.new"
add() { local n; n=$(wc -c <"$2"); cat "$2" >>"$out.new"; index+="$1 $at $((n))"$'\n'; at=$((at + n)); }
add rt.wasm "$runtime"
add builtins.txt "$root/cli/src/builtins.txt"
add unicode.txt "$here/data/unicode.txt"
add names.txt "$here/data/names.txt"
while read -r f; do add "lib/$f" "$root/lib/$f"; done < <(cd "$root/lib" && find . -name '*.py' | sed 's,^\./,,' | LC_ALL=C sort)
printf '%s%16d%s' "$index" "${#index}" IMPYRES1 >>"$out.new"
mv "$out.new" "$out"; echo "Built $out"
