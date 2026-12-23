import sys
def system(): return "Impy"
def node(): return ""
def release(): return ""
def version(): return ""
def machine(): return "wasm32"
def processor(): return ""
def platform(aliased=False, terse=False): return "Impy-wasm32"
def architecture(*a, **k): return "64bit", ""
def python_version(): return "%d.%d.%d" % sys.version_info[:3]
def python_version_tuple(): return tuple(map(str, sys.version_info[:3]))
def python_implementation(): return "Impy"
def python_compiler(): return "Loup"
def python_build(): return "", ""
def python_branch(): return ""
python_revision = python_branch
def libc_ver(*a, **k): return "", ""
def mac_ver(*a, **k): return "", ("", "", ""), ""
def win32_ver(*a, **k): return "", "", "", ""
from collections import namedtuple
uname_result = namedtuple("uname_result", "system node release version machine")
def uname(): return uname_result(system(), node(), release(), version(), machine())
def win32_edition(): return None
def win32_is_iot(): return False
