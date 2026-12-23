"""The C locale, the only one there is."""
LC_CTYPE = 0; LC_NUMERIC = 1; LC_TIME = 2; LC_COLLATE = 3; LC_MONETARY = 4; LC_MESSAGES = 5; LC_ALL = 6; CHAR_MAX = 127
class Error(Exception): pass
def setlocale(category, locale=None):
    if locale in (None, "", "C", "POSIX", "C.UTF-8", ("C", None), (None, None)): return "C"
    raise Error("unsupported locale setting")
def getlocale(category=LC_CTYPE): return (None, None) if category != LC_CTYPE else ("C", "UTF-8")
def getdefaultlocale(envvars=()): return ("C", "UTF-8")
def localeconv(): return {"int_curr_symbol": "", "currency_symbol": "", "mon_decimal_point": "", "mon_thousands_sep": "", "mon_grouping": [], "positive_sign": "", "negative_sign": "", "int_frac_digits": 127, "frac_digits": 127, "p_cs_precedes": 127, "p_sep_by_space": 127, "n_cs_precedes": 127, "n_sep_by_space": 127, "p_sign_posn": 127, "n_sign_posn": 127, "decimal_point": ".", "thousands_sep": "", "grouping": []}
def strcoll(a, b): return (a > b) - (a < b)
def strxfrm(s): return s
def getpreferredencoding(do_setlocale=True): return "utf-8"
def getencoding(): return "utf-8"
def normalize(s): return s
def str(v): return "%.12g" % v
def format_string(f, val, grouping=False, monetary=False): return f % val
def currency(val, symbol=True, grouping=False, international=False): raise ValueError("Currency formatting is not possible using the 'C' locale.")
def atof(s, func=float): return func(s)
def atoi(s): return int(s)
def delocalize(s): return s
def localize(s, grouping=False, monetary=False): return s
