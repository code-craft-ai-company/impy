"""The part of CPython's test.support.os_helper that the tests here use."""
import collections.abc, contextlib, os, sys, unittest

TESTFN_ASCII = "@test_impy_tmp"; TESTFN = TESTFN_UNICODE = TESTFN_NONASCII = TESTFN_ASCII + "-\xe0\xf2"; FS_NONASCII = "\xe6"
TESTFN_UNENCODABLE = TESTFN_UNDECODABLE = None; SAVEDCWD = os.getcwd()

def can_symlink(): return False
def can_hardlink(): return False
def can_chmod(): return False
def can_xattr(): return False
def _skip(test): return unittest.skip("needs a system call that Impy does not have")(test)
skip_unless_symlink = skip_unless_hardlink = skip_unless_xattr = skip_unless_working_chmod = skip_if_dac_override = skip_unless_dac_override = _skip
def unlink(filename):
    try: os.unlink(filename)
    except (FileNotFoundError, NotADirectoryError): pass
def rmdir(dirname): raise unittest.SkipTest("directories")
rmtree = rmdir
def create_empty_file(filename):
    with open(filename, "w"): pass
@contextlib.contextmanager
def temp_dir(path=None, quiet=False): raise unittest.SkipTest("directories"); yield
temp_cwd = change_cwd = open_dir_fd = temp_dir
def fs_is_case_insensitive(directory): return False
def make_bad_fd(): raise unittest.SkipTest("file descriptors")
def fd_count(): return 3

class FakePath:
    """Simple implementation of the path protocol.
    """
    def __init__(self, path):
        self.path = path

    def __repr__(self):
        return f'<FakePath {self.path!r}>'

    def __fspath__(self):
        if (isinstance(self.path, BaseException) or
            isinstance(self.path, type) and
                issubclass(self.path, BaseException)):
            raise self.path
        else:
            return self.path

class EnvironmentVarGuard(collections.abc.MutableMapping):
    """Class to help protect the environment variable properly.

    Can be used as a context manager.
    """

    def __init__(self):
        self._environ = os.environ
        self._changed = {}

    def __getitem__(self, envvar):
        return self._environ[envvar]

    def __setitem__(self, envvar, value):
        # Remember the initial value on the first access
        if envvar not in self._changed:
            self._changed[envvar] = self._environ.get(envvar)
        self._environ[envvar] = value

    def __delitem__(self, envvar):
        # Remember the initial value on the first access
        if envvar not in self._changed:
            self._changed[envvar] = self._environ.get(envvar)
        if envvar in self._environ:
            del self._environ[envvar]

    def keys(self):
        return self._environ.keys()

    def __iter__(self):
        return iter(self._environ)

    def __len__(self):
        return len(self._environ)

    def set(self, envvar, value):
        self[envvar] = value

    def unset(self, envvar, /, *envvars):
        """Unset one or more environment variables."""
        for ev in (envvar, *envvars):
            del self[ev]

    def copy(self):
        # We do what os.environ.copy() does.
        return dict(self)

    def __enter__(self):
        return self

    def __exit__(self, *ignore_exc):
        for (k, v) in self._changed.items():
            if v is None:
                if k in self._environ:
                    del self._environ[k]
            else:
                self._environ[k] = v
        os.environ = self._environ
