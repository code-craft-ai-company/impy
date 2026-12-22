"""Annotation formats (PEP 749). STRING returns the source text of each annotation."""
from enum import IntEnum
class Format(IntEnum): VALUE = 1; VALUE_WITH_FAKE_GLOBALS = 2; FORWARDREF = 3; STRING = 4
class ForwardRef:
    def __init__(self, arg, *, module=None, owner=None, is_argument=True, is_class=False): self.__forward_arg__ = arg; self.__forward_module__ = module
    def __eq__(self, o): return self.__forward_arg__ == o.__forward_arg__ if isinstance(o, ForwardRef) else NotImplemented
    def __hash__(self): return hash(self.__forward_arg__)
    def __repr__(self): return f"ForwardRef({self.__forward_arg__!r})"
def call_annotate_function(annotate, format, *, owner=None): return annotate(int(format))
def get_annotate_from_class_namespace(ns): return ns.get("__annotate__")
def get_annotations(obj, *, globals=None, locals=None, eval_str=False, format=Format.VALUE):
    if eval_str: raise NotImplementedError("eval_str needs eval(), which Impy does not have")
    f = getattr(obj, "__annotate__", None)
    if format == Format.VALUE or f is None:
        a = getattr(obj, "__annotations__", None)
        if a is None:
            if callable(obj): return {}
            raise TypeError(f"{obj!r} does not have annotations")
        return dict(a)
    return dict(f(int(format)))
