from _absent import module
__getattr__ = module('subprocess')
class SubprocessError(Exception): pass
class CalledProcessError(SubprocessError): pass
class TimeoutExpired(SubprocessError): pass
PIPE = -1; STDOUT = -2; DEVNULL = -3
