"""Messages as they are: there are no translation files to read."""
def gettext(message): return message
def ngettext(singular, plural, n): return singular if n == 1 else plural
def pgettext(context, message): return message
def npgettext(context, singular, plural, n): return singular if n == 1 else plural
def dgettext(domain, message): return message
def dngettext(domain, singular, plural, n): return singular if n == 1 else plural
def dpgettext(domain, context, message): return message
def dnpgettext(domain, context, singular, plural, n): return singular if n == 1 else plural
_current = "messages"
def textdomain(domain=None):
    global _current
    if domain is not None: _current = domain
    return _current
def bindtextdomain(domain, localedir=None): return localedir or ""
def find(domain, localedir=None, languages=None, all=False): return [] if all else None
class NullTranslations:
    def __init__(self, fp=None): self._info = {}; self._fallback = None
    def add_fallback(self, fallback): self._fallback = fallback
    def gettext(self, message): return self._fallback.gettext(message) if self._fallback else message
    def ngettext(self, singular, plural, n): return self._fallback.ngettext(singular, plural, n) if self._fallback else ngettext(singular, plural, n)
    def pgettext(self, context, message): return message
    def npgettext(self, context, singular, plural, n): return ngettext(singular, plural, n)
    def info(self): return self._info
    def charset(self): return None
    def install(self, names=None): import builtins; builtins._ = self.gettext
def translation(domain, localedir=None, languages=None, class_=None, fallback=False):
    if fallback: return NullTranslations()
    from errno import ENOENT
    raise FileNotFoundError(ENOENT, "No translation file found for domain", domain)
def install(domain, localedir=None, *, names=None): translation(domain, localedir, fallback=True).install(names)
Catalog = translation
