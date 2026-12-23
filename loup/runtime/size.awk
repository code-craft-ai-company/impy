# Marks each function of the LLVM text for speed or for size: awk -f size.awk hot.txt rt.ll
# Those that raise errors or only run once stay out of line, or they would be copied into hot functions.
NR == FNR { hot[$1] = 1; next }
/^define / {
  n = $0; sub(/^[^@]*@/, "", n); sub(/\(.*/, "", n); gsub(/"/, "", n)
  if (n ~ /^(err|err1|err_str|say|no_attr|intern_lit|lit|def_all|def_type|rt_type|builtin_as|wrap_native|share_method)$/) a = " noinline cold minsize optsize"
  else if (n ~ /^(attr|attr_set)$/) a = " alwaysinline"
  else if (n in hot) a = ""
  else a = " minsize optsize"
  sub(/ noredzone \{$/, a " noredzone {")
}
{ print }
