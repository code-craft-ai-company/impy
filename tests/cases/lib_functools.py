import functools, itertools as I, operator as op, bisect, heapq, copy, math, random
from collections import *
from collections import abc
print(functools.reduce(op.add, [1,2,3]), functools.reduce(op.mul, [1,2,3], 10), functools.partial(pow, 2)(5), functools.partial(int, base=2)("101"))
@functools.lru_cache(maxsize=2)
def sq(x): print("calc", x); return x*x
sq(1); sq(2); sq(1); sq(3); sq(2); print(sq.cache_info()); sq.cache_clear(); print(sq.cache_info())
@functools.cache
def fib(n): return n if n < 2 else fib(n-1)+fib(n-2)
print(fib(60), fib.__name__)
@functools.wraps(fib)
def w(): pass
print(w.__name__, w.__wrapped__ is fib)
@functools.total_ordering
class T:
    def __init__(s,v): s.v=v
    def __eq__(s,o): return s.v==o.v
    def __lt__(s,o): return s.v<o.v
print(T(1)<=T(2), T(3)>T(2), T(3)>=T(4), sorted([3,1,2], key=functools.cmp_to_key(lambda a,b:b-a)))
class CP:
    @functools.cached_property
    def x(s): print("once"); return 5
c=CP(); print(c.x, c.x)
@functools.singledispatch
def sd(a): return "obj"
@sd.register
def _(a: int): return "int"
@sd.register(list)
def _(a): return "list"
print(sd(1), sd([]), sd("x"), sd(True))
print(list(I.chain([1],[2,3])), list(I.chain.from_iterable(["ab","c"])), list(I.islice(range(10),2,8,3)), list(I.takewhile(lambda x:x<3,range(9))), list(I.dropwhile(lambda x:x<3,range(6))), list(I.product("ab",[1,2])), list(I.product([0,1],repeat=2)), list(I.permutations([1,2,3],2)), list(I.combinations("abcd",2)), list(I.combinations_with_replacement("ab",2)), list(I.accumulate([1,2,3])), list(I.accumulate([1,2,3],op.mul,initial=2)), list(I.starmap(pow,[(2,3),(3,2)])), list(I.zip_longest([1],[2,3],fillvalue=0)), list(I.repeat(5,3)), list(I.islice(I.count(1,2),3)), list(I.islice(I.cycle("ab"),5)), [(k,list(g)) for k,g in I.groupby("aabbbc")], [(k,list(g)) for k,g in I.groupby([1,3,2,4,5],lambda x:x%2)], list(I.compress("abc",[1,0,1])), list(I.filterfalse(lambda x:x%2,range(5))), list(I.pairwise([1,2,3])), list(I.batched("abcde",2)))
a,b=I.tee([1,2,3]); print(next(a), list(b), list(a))
c=Counter("abracadabra"); print(c, c.most_common(2), c["z"], c+Counter("aa"), c-Counter("aab"), sum(c.values()), sorted(c.elements())[:6]); c.update("zz"); c.subtract("a"); print(c["a"], c["z"], c.total())
d=defaultdict(list); d["a"].append(1); d["b"]; print(d, dict(d), d.default_factory); dd=defaultdict(int); dd["x"]+=1; print(dd, "q" in dd, dd.get("q"))
q=deque([1,2,3],maxlen=3); q.append(4); q.appendleft(0); print(q, q[0], q[-1], len(q)); q.rotate(1); print(q, q.pop(), q.popleft(), list(q)); q.extend([7,8,9]); print(q, 8 in q, q.maxlen); q.clear(); print(q, bool(q))
try: q.pop()
except IndexError as e: print(e)
P=namedtuple("P","x y",defaults=[5]); p=P(1); print(p, p.x, p[1], p._replace(x=9), p._asdict(), P._fields, p==(1,5), P._make([3,4]), *p); x,y=p; print(x,y, isinstance(p,tuple))
try: p.x=1
except AttributeError as e: print("AttributeError")
o=OrderedDict(a=1,b=2); o.move_to_end("a"); print(o, list(o), o.popitem(last=False)); cm=ChainMap({"a":1},{"a":2,"b":3}); print(cm["a"], cm["b"], sorted(cm), len(cm))
l=[1,3,5]; print(bisect.bisect(l,3), bisect.bisect_left(l,3), bisect.bisect_right([1,2,2],2)); bisect.insort(l,4); print(l)
h=[5,2,8,1]; heapq.heapify(h); print(heapq.heappop(h), h[0]); heapq.heappush(h,0); print(heapq.heappop(h), heapq.nlargest(2,[1,5,3]), heapq.nsmallest(2,[4,2,9]), heapq.heappushpop(h,1), heapq.heapreplace(h,7), sorted(h), list(heapq.merge([1,4],[2,3])))
print(op.itemgetter(1)([5,6]), op.itemgetter(0,2)("abc"), op.attrgetter("real")(5), op.methodcaller("upper")("a"), op.contains([1],1), op.neg(3), op.truediv(1,2))
a=[1,[2,{"k":[3]}]]; b=copy.copy(a); c=copy.deepcopy(a); a[1][1]["k"].append(4); print(b, c)
class N: 
    def __init__(s): s.me=s; s.l=[1]
n=copy.deepcopy(N()); print(n.me is n, n.l)
random.seed(42); print([random.random() for _ in range(3)], random.randint(1,100), random.choice("abc"), random.sample(range(100),5), random.uniform(1,2), random.randrange(0,100,5)); l=list(range(10)); random.shuffle(l); print(l, random.choices([1,2,3],weights=[1,1,8],k=5), random.gauss(0,1), random.getrandbits(40), random.Random(7).random())
random.seed("hello"); print(random.random()); random.seed(2**70); print(random.random())
print(isinstance([],abc.Sequence), isinstance({},abc.Mapping), isinstance(iter([]),abc.Iterator), isinstance(5,abc.Hashable), isinstance([],abc.Hashable), isinstance(len,abc.Callable), issubclass(dict,abc.MutableMapping), isinstance((i for i in []),abc.Generator), isinstance("",abc.Iterable))
class MS(abc.Sequence):
    def __len__(s): return 3
    def __getitem__(s,i):
        if i>=3: raise IndexError
        return i*10
print(list(MS()), 20 in MS(), MS().index(10), list(reversed(MS())), MS().count(0))
class MM(abc.MutableMapping):
    def __init__(s): s.d={}
    def __getitem__(s,k): return s.d[k]
    def __setitem__(s,k,v): s.d[k]=v
    def __delitem__(s,k): del s.d[k]
    def __iter__(s): return iter(s.d)
    def __len__(s): return len(s.d)
m=MM(); m["a"]=1; m.update(b=2); print(dict(m), m.pop("a"), m.get("zz"), list(m.items()), m.setdefault("c",3), len(m), "c" in m, m=={"b":2,"c":3})
