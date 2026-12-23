# Writing and reading random values, damaged texts, and everything the quick path leaves to Python.
import json, random, enum
R = random.Random(5)
def s():
    return "".join(R.choice('ab"\\/\n\t\r\b\f\x00\x1f\x7fé\u2028中𝄞😀 z09') for _ in range(R.randrange(8)))
def v(d=0):
    k = R.randrange(13 if d < 4 else 9)
    if k == 0: return None
    if k == 1: return R.random() < .5
    if k == 2: return R.randrange(-9, 9)
    if k == 3: return R.randrange(-2**70, 2**70)
    if k == 4: return R.uniform(-1e9, 1e9)
    if k == 5: return R.choice([0.0, -0.0, 1e300, 1e-320, 1e16, 1e22, 123456789.0, 2**31, -2**31, 2**63, 10**18, 10**19])
    if k < 9: return s()
    if k < 11: return [v(d + 1) for _ in range(R.randrange(5))]
    if k == 11: return tuple(v(d + 1) for _ in range(R.randrange(3)))
    return {R.choice([s, s, s, lambda: R.randrange(9), lambda: None, lambda: True, lambda: 1.5])(): v(d + 1) for _ in range(R.randrange(5))}
def tr(f, *a, **k):
    try: return repr(f(*a, **k))
    except Exception as e: return type(e).__name__ + ": " + str(e)
for i in range(300):
    x = v(); t = json.dumps(x); print(t)
    k = dict(R.choice([{}, {"indent": 2}, {"indent": "\t"}, {"indent": 0}, {"separators": (",", ":")}, {"ensure_ascii": False}, {"ensure_ascii": False, "indent": 1}]))
    print(tr(json.dumps, x, **k)); print(tr(json.loads, t))
    if t:
        j = R.randrange(len(t)); c = R.choice(['', '"', '\\', '1', '.', 'e', '-', ',', ']', '}', ':', ' ', '\n', 'u', '0', '[', '{'])
        for z in (t[:j] + c + t[j + 1:], t[:j] + c + t[j:], t[:j]): print(ascii(z), tr(json.loads, z))
class S(str): pass
class I(int): pass
class D(dict): pass
class L(list): pass
class E(enum.IntEnum): A = 3
nan = float("nan"); inf = float("inf")
for x in [S("q"), I(4), D(a=1), L([1]), E.A, {S("k"): I(2)}, {E.A: 1}, nan, [inf], {nan: -inf}, {1, 2}, {(1,): 2}, b"x", object, [[[]], {}], (), {"a": {}}]:
    for k in {}, {"indent": 3}, {"allow_nan": False}, {"skipkeys": True}, {"default": str}: print(tr(json.dumps, x, **k))
c = []; c.append(c); print(tr(json.dumps, c)); d = {}; d["d"] = d; print(tr(json.dumps, d))
def deep(n):
    r = []
    for _ in range(n): r = [r]
    return r
print(len(json.dumps(deep(950))), json.loads("[" * 950 + "]" * 950) == deep(949))
print(tr(json.loads, "[1.5, 2]", parse_float=str), tr(json.loads, '{"a": 1}', object_hook=len), tr(json.loads, '{"a": 1}', object_pairs_hook=list), tr(json.loads, b'[1]'), tr(json.loads, bytearray(b'"\xc3\xa9"')), tr(json.loads, 5), tr(json.loads, "[1]", parse_int=float))
sh = [1]; print(json.dumps([sh, sh])); y = json.loads('[{"k": 1}, {"k": 2}]'); y[0]["z"] = 3; print(y); print(json.dumps("a" * 5000 + "é") == '"' + "a" * 5000 + '\\u00e9"')
x = json.loads("\"\\ud834\""); print(repr(x))
try: print(x)
except UnicodeEncodeError as e: print(e)
