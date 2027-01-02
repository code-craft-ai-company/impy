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
add builtins.txt "$here/data/builtins.txt"
# Which names reach which builtin of the runtime: "name function", and "! name" for those the runtime itself looks up.
natives=$(mktemp); trap 'rm -f "$natives"' EXIT
awk '
  /^    def_(all|own)\(/ {
    split($0, q, "\""); n = split(q[2], e, ";")
    for (i = 1; i < n; i++) { split(e[i], w, " "); want[++count] = w[4]; name[count] = w[1] }
    next
  }
  /^pub func / { inside = /^pub func call_native\(/ }
  inside && /^        [0-9]+ => \{$/ { arm = $1; next }
  arm != "" && /return n_/ { sub(/^ *return /, ""); sub(/\(.*/, ""); func_of[arm] = $0; arm = "" }
  /^ *S_[a-zA-Z0-9_]+ = intern_lit\("[^"\\]+"\)/ { split($0, q, "\""); split(q[1], w, " "); spelled[w[1]] = q[2]; if (q[2] ~ /^__/) print "! " q[2]; next }
  # other names count only where they are looked up, not where they are compared
  /(getattr|getattr_opt|call_method|user_dunder|mod_get|d_name)\(.*S_/ { l = $0; while (match(l, /S_[a-zA-Z0-9_]+/)) { looked[substr(l, RSTART, RLENGTH)] = 1; l = substr(l, RSTART + RLENGTH) } }
  END {
    for (s in looked) if (spelled[s] != "" && spelled[s] !~ /^__/) print "! " spelled[s]
    for (i = 1; i <= count; i++) { f = func_of[want[i]]; if (f !~ /^n_/) { print "no builtin number " want[i] > "/dev/stderr"; exit 1 } print name[i], f } }
' "$here"/../runtime/*.lpfree | LC_ALL=C sort -u >"$natives"
add natives.txt "$natives"
add unicode.txt "$here/data/unicode.txt"
add names.txt "$here/data/names.txt"
# The library: our own modules, and those taken from CPython (cpython/README.md)
for d in lib cpython; do
  while read -r f; do add "lib/$f" "$root/$d/$f"; done < <(cd "$root/$d" && find . -name '*.py' | sed 's,^\./,,' | LC_ALL=C sort)
done
printf '%s' "$index" >>"$out.new"
digest=$( (sha256sum "$out.new" 2>/dev/null || shasum -a 256 "$out.new") | cut -c1-64)
printf '%s%16d%s' "$digest" "${#index}" IMPYRES1 >>"$out.new"
mv "$out.new" "$out"; echo "Built $out"
