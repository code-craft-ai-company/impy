from _absent import module
__getattr__ = module('sysconfig')
def get_config_var(name): return None
def get_config_vars(*names): return [None] * len(names) if names else {}
def get_platform(): return "impy"
