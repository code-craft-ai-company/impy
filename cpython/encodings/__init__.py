"""The names of the encodings, as in CPython's package of this name; the codecs themselves are in `_codecs`. (Impy's own file.)"""
import codecs, _codecs
from _codecs import _cache, _normalize_encoding
from . import aliases
_MAXCACHE = 500
_aliases = aliases.aliases
class CodecRegistryError(LookupError, SystemError): pass
def normalize_encoding(encoding):
    if isinstance(encoding, bytes): encoding = str(encoding, "ascii")
    if not encoding.isascii():
        import warnings
        warnings.warn("Support for non-ascii encoding names will be removed in 3.17", DeprecationWarning, stacklevel=2)
    return _normalize_encoding(encoding)
def search_function(encoding):
    try: return _codecs.lookup(encoding)
    except LookupError: return None
