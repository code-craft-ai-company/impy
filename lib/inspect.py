import _rt
def isfunction(o): return _rt.isfunc(o)
def isclass(o): return isinstance(o, type)
def iscoroutinefunction(f): return _rt.isfunc(f) and _rt.funcflags(f) == 8
def isgeneratorfunction(f): return _rt.isfunc(f) and _rt.funcflags(f) == 4
def isasyncgenfunction(f): return _rt.isfunc(f) and _rt.funcflags(f) == 12
def iscoroutine(o): return type(o).__name__ == "coroutine"
def isgenerator(o): return type(o).__name__ == "generator"
def isawaitable(o): return iscoroutine(o) or hasattr(type(o), "__await__")
def ismethod(o): return type(o).__name__ == "method"
def isabstract(c): return isinstance(c, type) and _rt.is_abstract(c)
def getdoc(o): return o.__doc__
