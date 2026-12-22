import sys, traceback
def f(k):
    try:
        print('try',k)
        if k==1: return 'r'
        if k==2: raise ValueError('v')
        if k==3: raise KeyError('k')
        if k==4: raise ValueError
    except ValueError as e: print('ve',repr(e),e.args); return 'h'
    except (KeyError,IndexError) as e: print('ke',e); raise RuntimeError('from') from e
    else: print('else')
    finally: print('fin')
    return 'end'
for k in range(5):
    try: print(f(k))
    except RuntimeError as e: print(repr(e), repr(e.__cause__), e.__suppress_context__, repr(e.__context__))
def g():
    for i in range(5):
        try:
            if i==1: continue
            if i==3: break
            print(i)
        finally: print('f',i)
    else: print('no')
    while True:
        try: return 1
        finally: break
    return 2
print(g())
def ov():
    try: return 1
    finally: return 2
print(ov())
class My(Exception):
    def __init__(s,a,b): super().__init__(a,b); s.a=a
    def __str__(s): return f"my {s.a}"
try: raise My(1,2)
except Exception as e: print(e, repr(e), e.args, type(e).__mro__[1].__name__, isinstance(e,BaseException)); e.add_note("n1"); print(e.__notes__)
try:
    try: 1/0
    except ZeroDivisionError: raise TypeError('t')
except TypeError as e: print(repr(e.__context__), e.__cause__, e.__suppress_context__)
try:
    try: 1/0
    except ZeroDivisionError as z: raise TypeError('t') from None
except TypeError as e: print(repr(e.__context__), e.__cause__, e.__suppress_context__)
try: z
except NameError as e: print(e, e.name)
try: raise
except RuntimeError as e: print(e)
for bad in (5, "s", int):
    try: raise bad
    except TypeError as e: print(e)
try:
    try: raise ValueError(1)
    except 5: pass
except TypeError as e: print(e)
def re_():
    try: raise ValueError('a')
    except ValueError:
        try: raise KeyError('b')
        except KeyError: pass
        print(repr(sys.exception())); raise
try: re_()
except ValueError as e: print(repr(e), sys.exc_info()[0], e.__traceback__ is not None)
print(sys.exception())
try: assert 1==2, "msg"
except AssertionError as e: print(repr(e))
try: assert ()
except AssertionError as e: print(repr(e))
try: raise ExceptionGroup("eg",[ValueError(1),TypeError(2),ExceptionGroup("in",[ValueError(3),OSError(4)])])
except* ValueError as e: print('V',repr(e))
except* TypeError as e: print('T',repr(e), e.exceptions)
except* OSError as e: print('O', repr(e), e.message)
try:
    try: raise ExceptionGroup("eg",[ValueError(1),TypeError(2)])
    except* ValueError as e: print(e)
except ExceptionGroup as e: print('left',repr(e), e)
try: raise ValueError('naked')
except* ValueError as e: print(repr(e))
try:
    try: raise ExceptionGroup("eg",[ValueError(1),TypeError(2)])
    except* ValueError as e: raise KeyError('new')
except ExceptionGroup as e: print(repr(e))
eg = ExceptionGroup("x",[ValueError(1),TypeError(2)]); print(eg.split(ValueError), eg.subgroup(TypeError), eg.derive([OSError()]))
print(issubclass(FileNotFoundError,OSError), LookupError.__subclasses__()!=[], KeyError.__mro__, StopIteration(5).value, SystemExit(3).code, OSError(2,'nope').errno, str(OSError(2,'nope')), str(KeyError('a')), str(KeyError()), str(ValueError(1,2)))
class CM:
    def __init__(s,sw): s.sw=sw
    def __enter__(s): return s
    def __exit__(s,*a): print('x',a[0]); return s.sw
def w():
    with CM(True): raise ValueError
    with CM(False): return 'ret'
print(w())
for i in range(3):
    with CM(0):
        if i==1: continue
        if i==2: break
def deep(n):
    if n==0: raise ValueError('deep')
    deep(n-1)
try: deep(3)
except ValueError as e: print(len(traceback.extract_tb(e.__traceback__)), [x.name for x in traceback.extract_tb(e.__traceback__)], [x.lineno for x in traceback.extract_tb(e.__traceback__)])
try: del nope
except NameError as e: print(e)
e = 5
try: 1/0
except ZeroDivisionError as e: pass
try: e
except NameError as x: print(x)
def gen():
    try: yield 1
    except GeneratorExit: print('ge'); raise
    finally: print('gf')
q=gen(); next(q); q.close(); 
def pr():
    try: yield 1
    except ValueError as e: print('got',e); yield 2
q=pr(); next(q); print(q.throw(ValueError('inj')))
def st():
    raise StopIteration(1); yield
try: next(st())
except RuntimeError as e: print(e, repr(e.__cause__))
def final(n):
    raise LookupError(f"bye {n}")
final(3)
