# Floats as text and back, over many sizes and formats.
import random, math
R = random.Random(7); h = 0
def mix(s):
    global h
    for c in s: h = (h * 1000003 ^ ord(c)) & 0xffffffffffff
def rnd(i):
    k = i % 8
    if k == 0: return R.random()
    if k == 1: return R.randrange(10**6) / 100
    if k == 2: return R.uniform(-1e6, 1e6)
    if k == 3: return math.ldexp(R.random() + .5, R.randrange(-1070, 1023))
    if k == 4: return R.randrange(1, 2**53) * float(f"1e{R.randrange(-40, 40)}")
    if k == 5: return math.ldexp(1.0, R.randrange(-1074, 1023))
    if k == 6: return R.randrange(1, 9999) / 8
    return math.nextafter(R.randrange(1, 10**5) / 1000, 9)
N = 6000
for i in range(N):
    x = rnd(i); s = repr(x); bad = float(s) != x
    p = R.randrange(0, 20)
    t = [s, "%.*f" % (p % 7, x), "%.*e" % (p, x), "%.*g" % (p, x), f"{x:.{p}f}" if abs(x) < 1e20 else "", f"{x:.{p}}" if p else "", str(round(x, p % 9)), f"{x:.1%}"]
    n = R.randrange(1, 10**R.randrange(1, 26)); q = f"{n}e{R.randrange(-345, 310)}"; t.append(repr(float(q)))
    u = str(R.randrange(10**18, 10**19)); t.append(repr(float(u[:3] + "." + u[3:]))); t.append(repr(float("0." + u)))
    if bad: print("round trip", s)
    for z in t: mix(z)
    if i % 20 == 0: print(i, *t)
print(h)
