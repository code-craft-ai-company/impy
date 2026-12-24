"""Objects of compiled Loup modules; run by run.py, which compares what this prints with objects.txt."""
import copy, gc
import counter, shapes
from impy import LoupError
from shapes import Animal, Colour, Dog, Fault, Id, ORIGIN, Shape, Vec, World

def fails(f, *a, **k):
    try: r = f(*a, **k)
    except Exception as e: print(f"  {type(e).__name__}: {e}")
    else: print("  no error:", r)

print("structs")
v = Vec(1.0); w = Vec(1, 2, "a")
print(v, w, w.x, w.tag, v.tag, Vec(y=3.0, x=2.0), Vec(1.0, tag="t"))
print(v == Vec(1.0), v != Vec(1.0), v == w, v == 1, v is v)
w.x += 4; w.tag = None; print(w, w.length2(), Vec.unit(), w.grown(), w.grown(by=2.0))
print(v + w, w - v, v * 2.0, -v, ORIGIN)
c = copy.copy(w); c.x = 100.0; print(w.x, c.x)
shapes.shift(w, 0.5); print(w)
print({Id(1): "one", Id(2, 1): "two"}[Id(2, 1)], hash(Id(3)) == hash(Id(3, 0)), Id(4).generation)
print(Vec.length2.__doc__, "|", Vec.__init__.__doc__, "|", shapes.shift.__doc__)
fails(Vec); fails(Vec, "x"); fails(Vec, 1.0, None, 3); fails(hash, v); fails(lambda: v + 1); fails(lambda: 2 * v)
fails(setattr, v, "z", 1); fails(setattr, Id(1), "index", 2); fails(copy.deepcopy, v); fails(shapes.shift, Id(1), 1.0)

print("enums")
print(shapes.next(Colour.Red), shapes.next(Colour.Blue).name, list(Colour), shapes.parts(v))
fails(shapes.next, 1)
s = Shape.Circle(2.0, Vec(1.0)); print(s, s.name, s.values, shapes.area(s), s == Shape.Circle(2.0, Vec(1.0)), s == Shape.Dot)
print(Shape.Pair(3, "x"), shapes.area(Shape.Pair(3, "x")), Shape.Dot, Shape.Dot.values, Shape.Dot == Shape.Dot)
fails(Shape); fails(Shape.Circle, 1.0)

print("classes")
a = Animal("cat"); d = Dog("rex"); spider = Animal("tegenaria", 8)
print(a.name, a.legs, spider.legs, a.speak(), d.speak(), d.legs, isinstance(d, Animal), a.both(d))
print(d.learn("sit"), d.learn("roll"), d.tricks)
d.tricks = ["none"]; print(d.tricks); shapes.rename(d, "max"); print(d.name)
fails(Animal); fails(getattr, a, "secret"); fails(a.both, v); fails(setattr, a, "legs", 3)
z = World(); print(z.add(a, v), z.add(d, w), [x.name for x in z.animals], z.where_)
found = z.find("max"); print(type(found).__name__, found == d, found is d, hash(found) == hash(d), found == a, {d: 1}[found])
found.name = "rex"; print(d.name, z.animals[1].speak())
print(z[0].name, "cat" in z, "dog" in z, z.itself() == z, z.itself().animals[1] == d)
print(z.colour, z.favourite, z.centre); z.colour = Colour.Green; z.favourite = d; z.centre.x = 5.0
print(z.colour, z.favourite.speak(), z.centre); p = z.centre; p.x = 5.0; z.centre = p; print(z.centre)

print("results")
print(z.text(4), z.check(Id(0)))
fails(z.text, -1); fails(z.check, Id(9)); fails(z.find, "nobody"); fails(z.wait)
try: z.find("nobody")
except LoupError as e: print(e.error.name, e.error.values, e.error == Fault.Missing("nobody"))
try: z.wait()
except shapes.NotReady as e: print("not ready:", e)

print("subclasses")
class Cat(Animal):
    def __init__(self, name): super().__init__(name.upper(), 3); self.lives = 9
    def speak(self): return "meow, or " + super().speak()
tom = Cat("tom"); print(tom.speak(), tom.lives, tom.legs, a.both(tom), z.add(tom, v), type(z.find("TOM")).__name__)
class Lazy(Animal):
    def __init__(self): pass
fails(Lazy().speak); fails(a.both, Lazy())

print("what does not cross")
fails(shapes.boxed); fails(shapes.named, 1); fails(shapes.Box, 1); fails(z.each, lambda a: print(" ", a.name))
print(sorted(shapes.__all__))

print("unique")
c = counter.Counter(5); print(c.up(), c.count, counter.read_twice(c)); counter.bump(c); print(c.count, counter.total(), counter.Counter().count)
fails(counter.swallow, c); fails(copy.copy, c)

print("memory")
import _rt
def place(o):
    """Where the library keeps a copy of `o`: places are used again once the collector has found their objects gone."""
    spec = next(v for v in vars(shapes).values() if type(v) is tuple and len(v) == 10 and v[3] == "__copy__" and v[1] == "o0;")
    return _rt.native_call(spec[:2] + ("(ii)",) + spec[3:], o)[1]
for i in range(400_000): v + w
print(place(v) < 300_000, v, w)
