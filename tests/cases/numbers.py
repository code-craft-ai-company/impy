import math
xs = [0, 1, -1, 7, -7, 255, 2**31-1, -2**31, 2**31, 2**63, -2**63-1, 10**30, 123456789012345678901234567890]
for a in xs:
    for b in xs:
        r = [a+b, a-b, a*b, a&b, a|b, a^b, a<b, a==b, a>=b]
        if b: r += [a//b, a%b, divmod(a,b), a/b]
        print(a, b, r)
    print(~a, -a, +a, abs(a), a.bit_length(), hash(a), bin(a), hex(a), oct(a), str(a), float(a), a << 5, a >> 3, bool(a))
print(2**0.5, 2**-1, (-8)**(1/3), pow(3, 1000, 7), pow(3, -1, 7), 0**0, (-2)**3, 7**77)
fs = [0.0, -0.0, 1.5, -2.5, 1e16, 1e-5, 1e22, 1e100, 0.1, 1/3, 123456789.123, float('inf'), float('-inf'), float('nan'), 5e-324, 1.7976931348623157e308]
for f in fs:
    print(repr(f), str(f), f"{f:.3f}", f"{f:e}", f"{f:g}", f"{f:10.2f}|", f"{f:<12}|", f"{f:+.1%}", f"{f:,.2f}", bool(f), -f, abs(f))
    try: print(int(f), round(f), round(f, 1), math.floor(f), math.ceil(f), hash(f), f.is_integer(), f.as_integer_ratio())
    except (ValueError, OverflowError) as e: print(type(e).__name__, e)
for a in (7.5, -7.5, 1e10):
    for b in (2, -2.5, 0.3): print(a//b, a%b, divmod(a,b), a**b if a>0 else 0)
print(round(2.5), round(3.5), round(-2.5), round(2.675, 2), round(1234, -2), round(1250, -2), round(1350, -2))
print(int("0x1f", 16), int("1_000"), int("  42 "), int("-0b101", 0), int("zz", 36), float(" 1e3 "), float("1_0.5"), int(3.99), int(-3.99))
for s in ("", "abc", "1.5", "0x10", "1__0"):
    try: print(int(s))
    except ValueError as e: print(e)
    try: print(float(s))
    except ValueError as e: print(e)
for f in (lambda: 1/0, lambda: 1//0, lambda: 1%0, lambda: 1.0/0, lambda: 0**-1, lambda: 1<<-1, lambda: 2.0**10000, lambda: 1+"a", lambda: "a"+1, lambda: [1]+(2,), lambda: -"a", lambda: 1<"a", lambda: math.sqrt(-1), lambda: int([]), lambda: math.log(0)):
    try: print(f())
    except Exception as e: print(type(e).__name__, e)
z = 3+4j
print(z, abs(z), z*z, z/(1-2j), z**2, z.real, z.imag, z.conjugate(), 1j, -1j, complex(1,2), z==3+4j, hash(1+0j), (1+2j)-1)
print(1_000_000, 0b1010, 0o17, 0xff, 1e3, .5, 5., 10**20, True+True, True*3.0, 5 == 5.0, 2**53 == 2.0**53, 2**53+1 == 2.0**53)
print(f"{255:x} {255:#X} {255:08b} {-255:+d} {1234567:,} {1234567:_} {42:>10}|{42:<10}|{42:^10}|{42:*^10}|{42:=+10}|{3:c}|{65:c}")
print((5).to_bytes(4,'big'), int.from_bytes(b'\x01\x00','little'), (-5).to_bytes(2,'big',signed=True), (10).bit_count(), (3).__add__(4), (1.5).hex(), float.fromhex('0x1.8p+1'))
print(sum([0.1]*10), sum([1,2,3]), sum([[1],[2]], []), min(3,1,2), max([1,5,2]), max("abc", key=ord), min([], default=9))
print(math.gcd(12,18), math.lcm(4,6), math.factorial(20), math.isqrt(10**20), math.comb(10,3), math.perm(5,2), math.hypot(3,4), math.pi, math.sin(1), math.atan2(1,2), math.fsum([.1]*10), math.prod([1,2,3]), math.isclose(.1+.2,.3), math.copysign(1,-0.0), math.trunc(-2.7), math.modf(2.25), math.frexp(8.5), math.degrees(1), math.radians(180), math.inf, math.exp(1), math.log(8,2), math.log2(8), math.log10(1000))
