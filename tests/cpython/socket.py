from _absent import module
__getattr__ = module('socket')
def gethostname(): raise OSError("no module socket") # platform asks for it
