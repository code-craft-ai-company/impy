l = [3,1,2]; l.append(5); l.extend("ab"); l.insert(1, None); print(l, len(l), l[1:3], l[-1], l[::2], l[::-1])
l = list(range(10)); l[2:5] = [99]; print(l); l[::2] = [0]*len(l[::2]); print(l); del l[1:3]; print(l); del l[0]; print(l, l.pop(), l.pop(0), l)
l = [5,2,8,1]; l.sort(); print(l); l.sort(reverse=True); print(l); l.sort(key=lambda x: -x % 3); print(l, l.index(8), l.count(2)); l.remove(8); l.reverse(); print(l, l.copy() == l, l*2, [1]+[2]); l.clear(); print(l)
print(sorted(["b","A","c"], key=str.lower), sorted([(1,'b'),(1,'a'),(0,'z')]), sorted({3:1,1:2}), [1,2]<[1,3], [1]==[1.0], (1,2)<(1,2,3), [[]]*3)
a = b = [1]; a += [2]; print(b, a is b); a = a + [3]; print(b, a is b); x = [1]; x.append(x); print(x)
d = {"a":1, "b":2}; d["c"]=3; d["a"]=9; print(d, len(d), "a" in d, d.get("z"), d.get("z",0), list(d), list(d.values()), list(d.items()), d.pop("a"), d, d.pop("q", None))
d.update({"x":1}, y=2); d.setdefault("l", []).append(1); print(d, d.popitem(), d | {"b":0}, {**d, "n":1}, dict([(1,2)]), dict(a=1), dict.fromkeys("ab", 0), {1:2}=={1.0:2}, {1:'a', True:'b', 1.0:'c'})
del d["b"]; print(d, sorted(d.keys() & {"c","x"}), d.keys() | {"q"} == {"c","x","y","q"}, d.items() == {"c":3,"x":1,"y":2}.items(), list(reversed(d)))
d |= {"z": 1}; print(d, d == dict(reversed(list(d.items()))))
s = {1,2,3}; s.add(2); s.add(4); s.discard(9); s.remove(1); print(sorted(s), s & {2,9}, sorted(s | {7}), s - {2,3}, sorted(s ^ {2,10}), s <= {2,3,4,5}, s < s, s >= {2}, s.isdisjoint({8}), frozenset([1])==({1}), set(), frozenset(), {1}, frozenset({1}), len(s))
s |= {100}; s -= {2}; s &= {3,100}; print(sorted(s)); s.update([1],[5]); print(sorted(s), hash(frozenset([1,2]))==hash(frozenset([2,1])), {frozenset([1]): 2})
t = (1,2,3); print(t, (1,), (), t+(4,), t*2, t[1:], t.index(2), t.count(3), hash((1,2))==hash((1,2)), tuple("ab"), 2 in t)
a, *b, c = range(6); print(a,b,c); (x, y), z = (1,2),3; print(x,y,z); *a, = "ab"; print(a); a, b = b, a; [p, [q, *r]] = 1, "xyz"; print(p,q,r)
print([*range(3), *"ab"], (*[1],2), {*[1,1]}, {**{'a':1}, 'b':2}, [i for i in range(10) if i%2 if i>3], [(i,j) for i in range(3) for j in range(i)], {i:i*i for i in range(4)}, sorted({i%3 for i in range(9)}))
print([[j for j in range(i)] for i in range(4)], [*[*x] for x in ["ab","c"]], {**d for d in [{'a':1},{'b':2}]}, {*x for x in [[1],[1]]}, list(*x for x in [[(1,2)]]))
print(range(5), range(1,10,3), list(range(10,0,-3)), range(10)[3], range(10)[2:8:2], 5 in range(0,10,5), len(range(0,10,3)), range(3)==range(0,3), list(reversed(range(4))), range(5).index(3))
print(slice(1,2), slice(None,5).indices(3), list(enumerate("ab",1)), list(zip([1,2],"ab")), list(zip([1],[2,3])), list(map(lambda a,b:a+b,[1,2],[3,4])), list(filter(None,[0,1,'',2])), any([0,1]), all([]), list(reversed([1,2])), list(iter(lambda c=[0]: c.append(1) or len(c), 4)))
for f in (lambda: [][0], lambda: {}["k"], lambda: {}[(1,2)], lambda: [1].remove(5), lambda: [].pop(), lambda: {[]:1}, lambda: {[1]}, lambda: hash({}), lambda: (1,)[3], lambda: [1,2].index(9), lambda: set().pop(), lambda: {1}.remove(2), lambda: next(iter([])), lambda: [1][1.0], lambda: list(zip([1],[1,2],strict=True)), lambda: dict([1]), lambda: dict([(1,2,3)]), lambda: list(5), lambda: len(5), lambda: [3,"a"].sort(), lambda: max([]), lambda: range(1,2,0), lambda: (1,2).foo, lambda: 5(), lambda: None[0], lambda: {}.popitem()):
    try: print(f())
    except Exception as e: print(type(e).__name__, "|", e)
def unp(v):
    try: a, b = v; print(a, b)
    except Exception as e: print(type(e).__name__, e)
for v in ([1], [1,2,3], 5, {1:2,3:4}, "ab", iter([1,2,3])): unp(v)
try: a, *b, c = [1]
except ValueError as e: print(e)
def m():
    t = ([1],)
    try: t[0] += [2]
    except TypeError as e: print(e)
    print(t)
m()
d = {i: 0 for i in range(5)}
try:
    for k in d: d[k+10] = 1
except RuntimeError as e: print(e)
big = {i: str(i) for i in range(5000)}
for i in range(0,5000,3): del big[i]
print(len(big), sum(big), list(big)[:5]); l = [1,2,3,4]; 
for x in l:
    if x == 2: l.remove(x)
print(l, frozendict(a=1) if 'frozendict' in dir(__builtins__) else None)
