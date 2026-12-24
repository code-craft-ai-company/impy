import fast, sys
from fast import add, Refused

def fails(f, *a, **k):
    try: r = f(*a, **k)
    except Exception as e: print(type(e).__name__, "|", e)
    else: print("no error:", r)

print(add(2, 3), add(-2**63, 1), add(b=1, a=True), fast.LIMIT, fast.NAME, fast.RATE)
fails(add, 2**63, 0); fails(add, "1", 2); fails(add, 1.0, 2); fails(add, 1); fails(add, 2**63 - 1, 1)
print(fast.half(3), fast.half(-0.0), fast.half(float("inf")), fast.half(float("nan")), fast.half32(0.5) == 0.25, fast.half(2**70))
print(fast.small(-128, 255, -32768, 65535, -2**31, 2**32 - 1))
for i, bad in enumerate((-129, 256, 32768, -1, 2**31, 2**32)):
    a = [0] * 6; a[i] = bad; fails(fast.small, *a)
print(fast.flip(True), fast.flip(False)); fails(fast.flip, 1)
print(ascii(fast.twice("añ😀\0")), repr(fast.twice(""))); fails(fast.twice, "\ud800"); fails(fast.twice, b"x")
print(fast.tail(bytes(range(256))) == bytes(range(1, 256)), fast.tail(b"a"), fast.tail(bytearray(b"\xff\0b")), fast.shown(b"\0\x80\xff")); fails(fast.tail, "ab")
words = ["pear", "fig", "apple"]
print(fast.turned(words), words, fast.turned(()), fast.turned(tuple(words)))
fails(fast.turned, ["a", 1]); fails(fast.turned, [2**63]); fails(fast.first, [1, 2**63]); fails(fast.turned, "abc")
print(fast.grid(3), fast.grid(0), fast.count(["b", "a", "b"]), fast.total({"x": 1, "y": 2.5}))
print(fast.first([7]), fast.first([]), fast.or_zero(None), fast.or_zero(4), fast.swap((1, "x")))
fails(fast.swap, (1,)); fails(fast.swap, (1, "x", 2)); fails(fast.swap, ("x", 1))
print(fast.power(3), fast.power(3, 3), fast.power(3, 3, 1), fast.power(2, more=5, exponent=4)); fails(fast.power, 3, more=1)
print(fast.count_calls(), fast.count_calls())
print("before"); print("no newline", end=" "); sys.stdout.write("then "); print(fast.say("in Loup")); print("after")
for i in range(4): fails(fast.refuse, i)
print(issubclass(fast.Worse, Refused), issubclass(Refused, Exception), Refused.__module__)
print(fast.pass_(5)); fails(fast.any, 1); fails(fast.empty, [1]); fails(fast.Point, 1)
fails(getattr, fast, "WORDS"); fails(getattr, fast, "ORIGIN"); fails(getattr, fast, "nothing")
print(fast.__doc__.split("/")[-1], fast.power.__doc__, fast.count.__doc__, fast.__name__)
print(sorted(fast.__all__))
n = 0
for i in range(100000): n = add(n, i)
print(n)
big = list(range(200000)); s = "x" * 1000000
class I(int): pass
print(len(fast.twice(s)), add(I(4), I(5)), fast.first(big))
