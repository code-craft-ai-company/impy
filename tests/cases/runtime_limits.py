# Deeply nested values, tables changed while they are searched, and checks of the arguments of builtin methods.


def nest(n, make):
    x = make(0)
    for _ in range(n):
        x = make(x)
    return x


def show(f):
    try:
        print(f())
    except Exception as e:
        print(type(e).__name__)


shapes = [lambda x: [x], lambda x: (x,), lambda x: {1: x}]
for make in shapes:
    show(lambda: nest(150, make) == nest(150, make))
    show(lambda: nest(200000, make) == nest(200000, make))
    show(lambda: repr(nest(200000, make))[:0])
show(lambda: nest(150, shapes[0]) < nest(150, shapes[0]))
show(lambda: nest(200000, shapes[1]) < nest(200000, shapes[1]))


class Loop:
    def __eq__(self, o): return o == self
    def __str__(self): return str(self)
    def __len__(self): return len(self)
    def __iter__(self): return iter(self)
    def __bool__(self): return bool(self)
    def __call__(self): return self()
    def __contains__(self, x): return x in self
    def __add__(self, x): return self + x
    def __getattr__(self, n): return getattr(self, n + 'x')


a = Loop()
for f in (lambda: a == Loop(), lambda: str(a), lambda: len(a), lambda: iter(a), lambda: bool(a), a, lambda: 1 in a, lambda: a + 1, lambda: a.x):
    show(f)


seen = set()


class Key:
    def __init__(self, n, table=None): self.n, self.table = n, table
    def __hash__(self): return 7
    def __eq__(self, o):
        t = self.table or o.table
        if t is not None and ('k', 0) not in seen:
            seen.add(('k', 0))
            for i in range(100): t["k", i] = [i]
            for i in range(100): t.pop(("k", i), None)
        return self.n == o.n


for size in (3, 40):
    seen.clear()
    table = {Key(i): i for i in range(size)}
    print(table.get(Key(size + 1, table)), table[Key(size - 1, table)], len(table))

for f in (lambda: list.append(5, 6), lambda: dict.get([], 1), lambda: str.split({}), lambda: tuple.index([1], 1), lambda: bool.__add__(True, 1),
          lambda: iter(1, 2), lambda: int('1', 99), lambda: int('1', ()), lambda: 'a' * int, lambda: [1] * (1 << 70)):
    try:
        print(f())
    except Exception as e:
        print(type(e).__name__)
