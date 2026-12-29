# Marks each function of the LLVM text for speed or for size: awk -f size.awk hot.txt rt.ll
# Those that raise errors or only run once stay out of line, or they would be copied into hot functions.
NR == FNR { hot[$1] = 1; next }
# The one indirect call, to a compiled Python function: as LLVM's own instruction, not assembler text, it can be inlined.
/^define void @wasm_call\(/ {
  print "define void @wasm_call(i64 %p0, i64 %p1, i64 %p2, i64 %p3, i64 %p4) alwaysinline noredzone {"
  print "  %i = trunc i64 %p0 to i32\n  %f = inttoptr i32 %i to ptr\n  %a = trunc i64 %p1 to i32\n  %s = trunc i64 %p3 to i32"
  print "  %r = call i64 %f(i32 %a, i64 %p2, i32 %s)\n  %o = inttoptr i64 %p4 to ptr\n  store i64 %r, ptr %o\n  ret void\n}"
  skip = 1; next
}
skip { if (/^}/) skip = 0; next }
/^define / {
  n = $0; sub(/^[^@]*@/, "", n); sub(/\(.*/, "", n); gsub(/"/, "", n)
  if (n ~ /^(err|err1|err_str|no_attr|intern_lit|lit|def_all|def_type|rt_type|builtin_as|wrap_native|share_method)$/) a = " noinline cold minsize optsize"
  else if (n ~ /^(attr|attr_set)$/) a = " alwaysinline"
  # the rarer half of a hot function: apart from it, so that the common half has few registers to save
  else if (n ~ /^(poll_slow|callm_slow|call_slow|attr_slow|attr_set_slow|attr_property|gen_odd_slow|gen_end_slow|call_bound|gen_item|next_slow|make|make_exception|lookup_slow|info_slow)$/) a = (n in hot) ? " noinline" : " noinline minsize optsize"
  else if (n in hot) a = ""
  else a = " minsize optsize"
  sub(/ noredzone \{$/, a " noredzone {")
}
{ print }
