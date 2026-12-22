def g(n):
    r = 0
    for i in range(n):
        x = yield i+r
        if x: r += x
    return r
it=g(5); print(next(it), it.send(10), next(it), list(it))
def d():
    r = yield from g(2); print('ret',r); yield from "xy"; yield from [9]; return 'done'
x=d()
while 1:
    try: print(next(x))
    except StopIteration as e: print(e.value); break
def inf():
    i=0
    while True: yield i; i+=1
import itertools as I
print(list(I.islice(inf(),5)), [a for a,_ in zip(inf(),range(3))], sum(i*i for i in range(10)), list((i,j) for i in range(2) for j in range(2)), max((len(w),w) for w in ["a","bbb","cc"]))
def tree(t):
    if t: yield from tree(t[0]); yield t[1]; yield from tree(t[2])
print(list(tree(((None,1,None),2,(None,3,None)))))
def tf():
    for i in range(3):
        try:
            try: yield i
            finally: print('in',i)
        except ValueError as e: print('caught',e); yield 'c'
q=tf(); print(next(q), q.throw(ValueError('z')), next(q), next(q)); q.close(); print(list(q))
def ctx():
    with open_('a') as a, open_('b') as b: yield a+b
class open_:
    def __init__(s,n): s.n=n
    def __enter__(s): print('+',s.n); return s.n
    def __exit__(s,*a): print('-',s.n)
print(list(ctx()))
q=g(1); print(type(q).__name__, q.gi_running, iter(q) is q, q.__name__)
for f in (lambda: g(1).send(5), lambda: next(iter(())), lambda: next(iter(()), 'dflt')):
    try: print(f())
    except (TypeError,StopIteration) as e: print(type(e).__name__,e)
def selfref():
    try: next(me)
    except ValueError as e: print(e)
    yield
me=selfref(); next(me)
def swallow():
    while 1:
        try: yield
        except GeneratorExit: yield 5
q=swallow(); next(q)
try: q.close()
except RuntimeError as e: print(e)
def yexpr(): 
    a = (yield 1, (yield 2)), [(yield 3)], {'k': (yield 4)}, f"{(yield 5)}"
    return a
q=yexpr(); l=[next(q)]
try:
    for i in 'abcde': l.append(q.send(i))
except StopIteration as e: print(l, e.value)
def pipeline(src,*fs):
    for f in fs: src=f(src)
    return src
print(list(pipeline(range(10), lambda s:(x*2 for x in s), lambda s:(x for x in s if x%3==0))))
def locs():
    a=1; b=[1,2]; 
    for c in b:
        d=c*a; yield d; a+=d
    yield a,b,c,d
print(list(locs())); print(sum(1 for _ in g(1000)))
def match_gen():
    while True:
        m = yield
        match m:
            case int(n): print('i',n)
            case [a,*r]: print('l',a,r)
            case _: print('?')
q=match_gen(); next(q)
for v in (1,[1,2],'a'): q.send(v)
print([list(gg) for gg in [(j for j in range(i)) for i in range(3)]], (lambda: [(yield)])().__class__.__name__)
