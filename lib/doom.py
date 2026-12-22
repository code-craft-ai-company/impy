"""Script Doom: actors, events and level control, running inside the game's own tic.

    from doom import *

    class Wraith(Actor, replaces="Demon", health=200):
        def run(self):                      # a generator: `yield n` sleeps n tics
            while True:
                yield 35
                self.shadow = not self.shadow

    run()                                   # hand control to the game
"""
import _rt, os, sys, math, traceback
from heapq import heappush, heappop
from types import GeneratorType as _Gen
__all__ = ["Actor", "Player", "Line", "Sector", "on", "level", "player", "players", "spawn", "start", "message", "sound", "run", "TICRATE", "distance"]
TICRATE = 35
_types = "Player ZombieMan ShotgunGuy Archvile ArchvileFire Revenant RevenantTracer RevenantTracerSmoke Fatso FatShot ChaingunGuy DoomImp Demon Spectre Cacodemon BaronOfHell BaronBall HellKnight LostSoul SpiderMastermind Arachnotron Cyberdemon PainElemental WolfensteinSS CommanderKeen BossBrain BossEye BossTarget SpawnShot SpawnFire ExplosiveBarrel DoomImpBall CacodemonBall Rocket PlasmaBall BFGBall ArachnotronPlasma BulletPuff Blood TeleportFog ItemFog TeleportDest BFGExtra GreenArmor BlueArmor HealthBonus ArmorBonus BlueCard RedCard YellowCard YellowSkull RedSkull BlueSkull Stimpack Medikit Soulsphere InvulnerabilitySphere Berserk BlurSphere RadSuit Allmap Infrared Megasphere Clip ClipBox RocketAmmo RocketBox Cell CellPack Shell ShellBox Backpack BFG9000 Chaingun Chainsaw RocketLauncher PlasmaRifle Shotgun SuperShotgun".split() + ["Misc%d" % i for i in range(29, 87)]
_number = {n.lower(): i for i, n in enumerate(_types)}
_number.update(imp=11, baron=15, cyber=21, caco=14, zombie=1, barrel=30, mancubus=8, knight=17, invulnerability=56, revenantmissile=6)
_scripted = {}      # type number -> class
_weapons = ("fist", "pistol", "shotgun", "chaingun", "rocketlauncher", "plasmarifle", "bfg9000", "chainsaw", "supershotgun")
_ammo = ("bullets", "shells", "cells", "rockets")
_powers = ("invulnerability", "strength", "invisibility", "radsuit", "allmap", "infrared")
_keys = ("blue_card", "yellow_card", "red_card", "blue_skull", "yellow_skull", "red_skull")
_states = {"spawn": 0, "see": 1, "melee": 2, "missile": 3, "pain": 4, "death": 5, "gib": 6, "raise": 7}
_doors = {"cycle": 0, "close_then_open": 1, "close": 2, "open": 3, "fast_cycle": 5, "fast_open": 6, "fast_close": 7}
_flags = dict(pickup=1, solid=2, shootable=4, ambush=32, no_gravity=0x200, can_drop_off=0x400, picks_up_items=0x800, no_clip=0x1000, floats=0x4000, is_missile=0x10000, dropped=0x20000, shadow=0x40000, no_blood=0x80000, corpse=0x100000, is_monster=0x400000, counts_as_item=0x800000)
_props = {"health": 1, "speed": 1, "missile_speed": 65536, "radius": 65536, "height": 65536, "mass": 1, "damage": 1, "pain_chance": 1, "reaction_time": 1}
_sounds = ("see_sound", "attack_sound", "pain_sound", "death_sound", "active_sound")

# ---------------------------------------------------------------- talking to the engine
_dir = None; _out = []; _turn = 1; _depth = 0; _now = 0; _first = 137; _seq = 0; _heap = []; _things = {}; _failures = {}
def _write():
    global _out
    s = "\n".join(_out); _out = []; _rt.write_text(_dir + "/e", s)
def _read(): return _rt.read_packed(_dir + "/s")
def _need():
    if _dir is None or not _turn: raise RuntimeError("the game is not running yet: do this in an event handler, such as @on.level_start")
def _tell(s, changes=False):
    global _turn
    if _dir is None: _need()
    _out.append(s)
    if changes: _turn += 1
def _ask(q):
    if _dir is None: _need()
    _out.append("? " + q); _write()
    while True:
        m = _read()
        if m.startswith("R"): return m[2:]
        _handle(m)
def _fx(v): return int(v * 65536 + (0.5 if v >= 0 else -0.5))
def _bam(d): return int(((d + 180) % 360 - 180) * 11930464.711111112)
def _typeno(t):
    if isinstance(t, str):
        n = _number.get(t.lower())
        if n is None: raise ValueError(f"unknown actor type {t!r}")
        return n
    if isinstance(t, type) and t.type is not None: return t.type
    raise TypeError(f"expected an actor class or type name, not {t!r}")

# ---------------------------------------------------------------- actors
def _see(line):
    """Turn a snapshot line into its (one and only) actor object."""
    s = line.split(); i = int(s[1]); a = _things.get(i)
    if a is None:
        t = int(s[2]); a = object.__new__(_scripted.get(t, Actor)); a.id = i; a.type = t; _things[i] = a
    a._s = s; a._t = _turn; return a
def _one(r): return _see(r) if r else None
def _many(r): return [_see(l) for l in r.splitlines()]
def _by_id(i):
    if not i: return None
    if (a := _things.get(i)) is not None: return a
    return _one(_ask(f"get {i}"))
def _coord(k, setter):
    def get(self): return int(self._snap()[k]) / 65536
    def put(self, v): self._snap()[k] = str(n := _fx(v)); setter(self, n)
    return property(get, put)
def _set(field): return lambda self, n: _tell(f"set {self.id} {field} {n}")

class Actor:
    """A thing on the map. Subclass it to script one; see the README for the class arguments."""
    type = None; id = 0; _s = None; _t = 0
    def __init_subclass__(cls, base=None, replaces=None, ednum=0, missile=None, flags=None, **props):
        global _first
        super().__init_subclass__()
        up = next((c.type for c in cls.__mro__[1:] if getattr(c, "type", None) is not None), None)
        src = _typeno(base) if base is not None else up if up is not None else _typeno(replaces) if replaces is not None else None
        if src is None:
            if props or ednum: raise TypeError(f"{cls.__name__} needs base= or replaces= to say what it is made from")
            cls.type = None; return
        if _dir is not None: raise RuntimeError("define actor classes before run()")
        cls.type = n = _first; _first += 1; _scripted[n] = cls; _number.setdefault(cls.__name__.lower(), n)
        own = lambda m: getattr(cls, m) is not getattr(Actor, m)
        d = [f"def {n} {src} {-1 if replaces is None else _typeno(replaces)} {ednum} {own('on_tick') * 1 + own('on_damage') * 2 + own('on_touch') * 4}"]
        for k, v in props.items():
            if k in _props: d.append(f"prop {n} {k.replace('missile_', '')} {int(v * _props[k])}")
            elif k in _sounds: d.append(f"prop {n} {k} {v}")
            else: raise TypeError(f"{cls.__name__}: unknown class argument {k!r}")
        if missile is not None: d.append(f"prop {n} missile {_typeno(missile)}")
        for k, v in (flags or {}).items(): d.append(f"prop {n} {'set' if v else 'clear'}_flags {_flags[k]}")
        _defs.extend(d)
    def __new__(cls, *a, **k): raise TypeError(f"use {cls.__name__}.spawn(x, y) or spawn({cls.__name__}, x, y)")
    # events, for subclasses to override; any of them may be a generator function
    def on_spawn(self): pass
    def on_tick(self): pass
    def on_damage(self, amount, source, inflictor): return None
    def on_death(self, killer): pass
    def on_touch(self, toucher): return False
    def on_remove(self): pass
    run = None
    # state
    def _snap(self):
        if self._t != _turn:
            r = _ask(f"get {self.id}") if self.id else ""
            if not r: raise ReferenceError(f"this {self.name} is no longer on the map")
            _see(r)
        return self._s
    @property
    def exists(self):
        if not self.id: return False
        if self._t == _turn: return True
        r = _ask(f"get {self.id}")
        if r: _see(r)
        return bool(r)
    @property
    def name(self): return type(self).__name__ if self.type >= 137 else _types[self.type]
    x = _coord(3, lambda s, n: s._place()); y = _coord(4, lambda s, n: s._place()); z = _coord(5, _set(8))
    vx = _coord(7, _set(1)); vy = _coord(8, _set(2)); vz = _coord(9, _set(3)); radius = _coord(14, _set(9)); height = _coord(15, _set(10))
    def _place(self): s = self._s; _tell(f"pos {self.id} {s[3]} {s[4]} {s[5]}")
    @property
    def pos(self): s = self._snap(); return int(s[3]) / 65536, int(s[4]) / 65536, int(s[5]) / 65536
    @pos.setter
    def pos(self, p): s = self._snap(); s[3:3 + len(p)] = [str(_fx(v)) for v in p]; self._place()
    @property
    def angle(self): return int(self._snap()[6]) / 11930464.711111112 % 360
    @angle.setter
    def angle(self, d): n = _bam(d); self._snap()[6] = str(n); _tell(f"set {self.id} 0 {n}")
    @property
    def health(self): return int(self._snap()[10])
    @health.setter
    def health(self, n): n = int(n); self._snap()[10] = str(n); _tell(f"set {self.id} 4 {n}")
    @property
    def alive(self): return self.exists and int(self._s[10]) > 0
    @property
    def flags(self): return int(self._snap()[11])
    @flags.setter
    def flags(self, n): self._snap()[11] = str(n); _tell(f"set {self.id} 5 {n}")
    @property
    def target(self): return _by_id(int(self._snap()[12]))
    @target.setter
    def target(self, o): i = o.id if o else 0; self._snap()[12] = str(i); _tell(f"set {self.id} 6 {i}")
    @property
    def is_player(self): return isinstance(self, Player)
    @property
    def sector(self): s = self._snap(); return Sector(int(_ask(f"secat {s[3]} {s[4]}")))
    # geometry
    def distance_to(self, o): return distance(self, o)
    def angle_to(self, o): a = self.pos; b = o.pos if isinstance(o, Actor) else o; return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 360
    def face(self, o): self.angle = self.angle_to(o)
    def can_see(self, o): return _ask(f"sight {self.id} {o.id}") == "1"
    def near(self, radius, kind="shootable"): return _many(_ask(f"near {self.id} {_fx(radius)} {_flags[kind] if kind else 0}"))
    # deeds
    def thrust(self, angle, speed, up=0): r = math.radians(angle); self.vx += math.cos(r) * speed; self.vy += math.sin(r) * speed; self.vz += up
    def step(self, x, y): r = _ask(f"step {self.id} {_fx(x)} {_fx(y)}") == "1"; self._t = 0; return r
    def fits(self, x, y): return _ask(f"fits {self.id} {_fx(x)} {_fx(y)}") == "1"
    def teleport(self, x, y, z=None, angle=None, fog=True):
        if fog: ox, oy, oz = self.pos; spawn("TeleportFog", ox, oy, oz)
        if z is None: z = level.sector_at(x, y).floor
        self.pos = x, y, z; self.vx = self.vy = self.vz = 0
        if angle is not None: self.angle = angle
        if fog: spawn("TeleportFog", x, y, z); self.play("telept")
    def hurt(self, amount, source=None, inflictor=None): _tell(f"dmg {self.id} {inflictor.id if inflictor else 0} {source.id if source else 0} {int(amount)}", True)
    def kill(self, source=None): self.hurt(10000, source)
    def heal(self, amount, limit=100): h = self.health; self.health = max(h, min(limit, h + int(amount)))
    def remove(self): _tell(f"rm {self.id}", True)
    def set_state(self, name): _tell(f"state {self.id} {_states[name]}", True)
    def sprite(self, name, frame="A", tics=-1, bright=False): f = ord(frame) - 65 if isinstance(frame, str) else frame; _tell(f"spr {self.id} {name} {f + 32768 * bright} {tics}")
    def play(self, name): _tell(f"snd {self.id} {name}")
    def alert(self): _tell(f"noise {self.id}")
    def blast(self, damage, source=None): _tell(f"blast {self.id} {source.id if source else 0} {int(damage)}", True)
    def aim(self, angle=None, range=1024): return _one(_ask(f"aim {self.id} {_bam(self.angle if angle is None else angle)} {_fx(range)}"))
    def shoot(self, damage, angle=None, range=2048):
        global _turn
        r = _ask(f"shoot {self.id} {_bam(self.angle if angle is None else angle)} {_fx(range)} {int(damage)}"); _turn += 1; return _one(r)
    def fire(self, kind, target=None, angle=None, speed=20, slope=0.0):
        """Launch a projectile at `target`, or straight ahead."""
        global _turn
        if target is not None:
            r = _ask(f"missile {self.id} {target.id} {_typeno(kind)}"); _turn += 1
            if r == "-": raise LookupError(f"this game has no {kind}")
            return _one(r)
        a = self.angle if angle is None else angle; r = math.radians(a); x, y, z = self.pos
        m = spawn(kind, x, y, z + 32, a); m.target = self; m.vx = math.cos(r) * speed; m.vy = math.sin(r) * speed; m.vz = slope * speed; return m
    @classmethod
    def spawn(cls, x, y, z=None, angle=0): return spawn(cls, x, y, z, angle)
    def __repr__(self): return f"<{self.name} #{self.id}>"
def _flag(bit):
    def put(self, on): f = self.flags; self.flags = f | bit if on else f & ~bit
    return property(lambda self: self.flags & bit != 0, put)
for _k, _v in _flags.items():
    if _k != "pickup": setattr(Actor, _k, _flag(_v))
_defs = []

class _Table:
    """A dict-like view of one group of player fields."""
    def __init__(self, p, names, at, field, step=1): self._p = p; self._n = names; self._at = at; self._f = field; self._step = step
    def _ix(self, k):
        if k not in self._n: raise KeyError(k)
        return self._n.index(k)
    def __getitem__(self, k): return int(self._p._stat(self._at + self._ix(k) * self._step))
    def __setitem__(self, k, v): i = self._ix(k); self._p._put(self._at + i * self._step, self._f + i, int(v))
    def __iter__(self): return iter(self._n)
    def __len__(self): return len(self._n)
    def items(self): return [(k, self[k]) for k in self._n]
    def __repr__(self): return repr(dict(self.items()))
class Player(Actor):
    """`player` is the one at the keyboard."""
    def _stats(self):
        if self._pt != _turn: _player(_ask(f"player {self.number}"))
        return self._p
    def _stat(self, k): return self._stats()[k]
    def _put(self, k, field, n): self._stats()[k] = str(n); _tell(f"pset {self.number} {field} {n}")
    def _snap(self):
        if self._t != _turn: self._pt = 0; self._stats()
        return self._s
    @property
    def exists(self): return True
    @property
    def health(self): return int(self._stat(3))
    @health.setter
    def health(self, n): self._put(3, 0, int(n)); self._snap()[10] = str(int(n))
    @property
    def alive(self): return self.health > 0
    armor = property(lambda s: int(s._stat(4)), lambda s, n: s._put(4, 1, int(n))); armor_type = property(lambda s: int(s._stat(5)), lambda s, n: s._put(5, 2, int(n)))
    kills = property(lambda s: int(s._stat(23))); items = property(lambda s: int(s._stat(24))); secrets = property(lambda s: int(s._stat(25)))
    attacking = property(lambda s: int(s._stat(26)) & 1 != 0); using = property(lambda s: int(s._stat(26)) & 2 != 0)
    @property
    def ammo(self): return _Table(self, _ammo, 9, 10, 2)
    @property
    def max_ammo(self): return _Table(self, _ammo, 10, 20, 2)
    @property
    def powers(self): return _Table(self, _powers, 17, 30)
    @property
    def weapon(self): return _weapons[int(self._stat(6))]
    @weapon.setter
    def weapon(self, w): _tell(f"pset {self.number} 3 {_weapons.index(w)}")
    @property
    def weapons(self): n = int(self._stat(7)); return [w for i, w in enumerate(_weapons) if n >> i & 1]
    @property
    def keys(self): n = int(self._stat(8)); return [w for i, w in enumerate(_keys) if n >> i & 1]
    @property
    def god(self): return int(self._stat(27)) & 2 != 0
    @god.setter
    def god(self, on): self._put(27, 5, int(self._stat(27)) & ~2 | 2 * bool(on))
    def give(self, what, count=1):
        """Hand over an item as if it had been picked up; False if the player had no use for it."""
        global _turn
        n = _typeno(what); r = any([_ask(f"give {self.number} {n}") == "1" for _ in range(count)]); _turn += 1; return r
    def message(self, text): message(text)
    def __repr__(self): return f"<Player {self.number}>"
def _player(m):
    l = m.splitlines(); s = l[0].split(); p = players[int(s[1])]; i = int(s[2]); p._p = s; p._pt = _turn
    if p.id != i: _things.pop(p.id, None); p.id = i; _things[i] = p
    if len(l) > 1: p._s = l[1].split(); p._t = _turn
players = []
for _k in range(4): _v = object.__new__(Player); _v.number = _k; _v.type = 0; _v._p = None; _v._pt = 0; players.append(_v)
player = players[0]

# ---------------------------------------------------------------- the level
class Sector:
    def __init__(self, n): self.number = n
    def _get(self, k): return int(_ask(f"sec {self.number}").split()[k])
    floor = property(lambda s: s._get(0) / 65536, lambda s, v: _tell(f"sec {s.number} 0 {_fx(v)}", True)); ceiling = property(lambda s: s._get(1) / 65536, lambda s, v: _tell(f"sec {s.number} 1 {_fx(v)}", True))
    light = property(lambda s: s._get(2), lambda s, v: _tell(f"sec {s.number} 2 {max(0, min(255, int(v)))}")); special = property(lambda s: s._get(3), lambda s, v: _tell(f"sec {s.number} 3 {int(v)}"))
    tag = property(lambda s: s._get(4)); moving = property(lambda s: s._get(5) != 0)
    def move_floor(self, to, speed=1): _tell(f"plane {self.number} 0 {_fx(to)} {_fx(speed)}")
    def move_ceiling(self, to, speed=1): _tell(f"plane {self.number} 1 {_fx(to)} {_fx(speed)}")
    def __eq__(self, o): return isinstance(o, Sector) and o.number == self.number
    def __hash__(self): return self.number
    def __repr__(self): return f"<Sector {self.number}>"
class Line:
    def __init__(self, number, special, tag, side): self.number = number; self.special = special; self.tag = tag; self.side = side
    def __repr__(self): return f"<Line {self.number} special={self.special} tag={self.tag}>"
class _Level:
    episode = map = skill = 0
    def _get(self, k): return int(_ask("level").split()[k])
    time = property(lambda s: _now); monsters = property(lambda s: s._get(5)); items = property(lambda s: s._get(6)); secrets = property(lambda s: s._get(7))
    @property
    def name(self): return f"MAP{self.map:02}" if self._get(3) == 2 else f"E{self.episode}M{self.map}"
    def sectors(self, tag=None):
        if tag is None: return [Sector(i) for i in range(self._get(8))]
        return [Sector(int(i)) for i in _ask(f"tag {tag}").split()]
    def sector_at(self, x, y): return Sector(int(_ask(f"secat {_fx(x)} {_fx(y)}")))
    def actors(self, kind=None, alive=False):
        """All things of a type (or class, or flag such as "is_monster")."""
        if kind in _flags: return _many(_ask(f"find -1 {_flags[kind]} {alive * 1}"))
        return _many(_ask(f"find {-1 if kind is None else _typeno(kind)} 0 {alive * 1}"))
    def door(self, tag, how="open"): _tell(f"door {tag} {_doors[how]}")
    def exit(self, secret=False): _tell(f"exit {secret * 1}")
level = _Level()
def spawn(kind, x, y, z=None, angle=0):
    r = _ask(f"spawn {_typeno(kind)} {_fx(x)} {_fx(y)} {-2147483648 if z is None else _fx(z)} {_bam(angle)}")
    if r == "-": raise LookupError(f"this game has no {kind if isinstance(kind, str) else kind.__name__}")
    if not r: raise RuntimeError("nothing can spawn right now")
    return _birth(_see(r))
def message(text): _tell("msg " + str(text).replace("\n", " "))
def sound(name, at=None): _tell(f"snd {at.id if at else 0} {name}")
def distance(a, b): a = a.pos if isinstance(a, Actor) else a; b = b.pos if isinstance(b, Actor) else b; return math.hypot(a[0] - b[0], a[1] - b[1])

# ---------------------------------------------------------------- events
class _On:
    """Decorators: @on.level_start, @on.tick(every=35), @on.kill, @on.damage, @on.use_line(tag=7), @on.key("f") ..."""
    def __init__(self): self._h = {}
    def _add(self, ev, f, **want):
        if f is None: return lambda f: self._add(ev, f, **want)
        self._h.setdefault(ev, []).append((f, {k: v for k, v in want.items() if v is not None})); return f
    def level_start(self, f=None): return self._add("level_start", f)
    def level_load(self, f=None): return self._add("level_load", f)     # a saved game was loaded
    def level_end(self, f=None): return self._add("level_end", f)
    def tick(self, f=None, *, every=1): return self._add("tick", f, every=every)
    def kill(self, f=None): return self._add("kill", f)
    def player_death(self, f=None): return self._add("player_death", f)
    def damage(self, f=None): return self._add("damage", f)
    def use_line(self, f=None, *, tag=None, special=None): return self._add("use", f, tag=tag, special=special)
    def cross_line(self, f=None, *, tag=None, special=None): return self._add("cross", f, tag=tag, special=special)
    def shoot_line(self, f=None, *, tag=None, special=None): return self._add("shoot", f, tag=tag, special=special)
    def key(self, k): return lambda f: self._add("key", f, key=_keycode(k))
on = _On()
def _keycode(k):
    k = k.lower(); named = dict(tab=9, enter=13, escape=27, space=32, backspace=127, up=173, down=175, left=172, right=174, shift=182, ctrl=157, alt=184, **{f"f{i}": 186 + i for i in range(1, 11)}, f11=215, f12=216)
    if k in named: return named[k]
    if len(k) != 1: raise ValueError(f"unknown key {k!r}")
    return ord(k)

BUDGET = 20_000_000     # loop turns and calls one event may take before it is stopped as runaway
def _call(f, *a):
    """Run a handler: a generator becomes a script, an exception is reported and the game goes on."""
    global _depth
    k = getattr(f, "__func__", f); n = _failures.get(k, 0)
    if n >= 3: return None
    if not _depth: _rt.set_budget(BUDGET)
    _depth += 1
    try:
        r = f(*a)
        if isinstance(r, _Gen): start(r, getattr(f, "__self__", None)); return None
        return r
    except (Exception, KeyboardInterrupt) as e: _report(e, k)
    finally: _depth -= 1
def _report(e, k):
    if isinstance(e, ReferenceError) and "no longer on the map" in str(e): return   # it died while its script slept
    n = _failures[k] = _failures.get(k, 0) + 1; traceback.print_exception(e)
    if n == 3: print(f"impy: {k.__qualname__} failed 3 times and is switched off", file=sys.stderr)
    _out.append("msg script error in " + k.__qualname__)
def start(script, owner=None, mortal=False):
    """Run a generator alongside the game; `yield n` sleeps n tics, `yield f` until f() is true."""
    global _seq
    if not isinstance(script, _Gen): raise TypeError(f"start() needs a generator, not {type(script).__name__}")
    _seq += 1; heappush(_heap, (_now, _seq, script, owner if isinstance(owner, Actor) else None, mortal, None)); return script
def _resume():
    global _seq, _depth
    while _heap and _heap[0][0] <= _now:
        _, _, g, own, mortal, until = heappop(_heap)
        if own is not None and (own.id == 0 or mortal and own._dead): g.close(); continue
        _rt.set_budget(BUDGET); _depth += 1
        try:
            if until is not None and not until(): w = until
            else: w = next(g)
        except StopIteration: continue
        except (Exception, KeyboardInterrupt) as e: _report(e, g); continue
        finally: _depth -= 1
        _seq += 1
        if callable(w): heappush(_heap, (_now + 1, _seq, g, own, mortal, w))
        else: heappush(_heap, (_now + max(1, 1 if w is None else int(w)), _seq, g, own, mortal, None))
Actor._dead = Actor._born = False
def _birth(a):
    """Whatever comes first - its spawn event, or a script spawning or meeting it - starts an actor's life, once."""
    if a is None or a._born or a.type < 137: return a
    a._born = True; _call(a.on_spawn)
    if a.run is not None: start(a.run(), a, True)
    return a
def _fire(ev, *a, **have):
    r = None
    for f, want in on._h.get(ev, ()):
        if all(have.get(k) == v for k, v in want.items()):
            v = _call(f, *a)
            if v is not None: r = v
    return r

def _event(l):
    global _now
    w = l.split(); k = w[0]
    if k == "S":
        _birth(_by_id(int(w[1])))
    elif k == "R":
        a = _things.pop(int(w[1]), None)
        if a is not None and not isinstance(a, Player):
            if a.type >= 137: _call(a.on_remove)
            a.id = 0; a._t = 0
    elif k == "K":
        a = _by_id(int(w[1])); s = _by_id(int(w[2]))
        if a is None: return
        _birth(a); a._dead = True
        if a.type >= 137: _call(a.on_death, s)
        _fire("player_death" if isinstance(a, Player) else "kill", a, s)
    elif k == "L":
        level.episode, level.map, level.skill = map(int, w[1:4]); _fire("level_load" if w[4] == "1" else "level_start")
    elif k == "Y":
        c = int(w[1])
        for f, want in on._h.get("key", ()):
            if want["key"] == c: _call(f)
def _handle(m):
    """Answer one message from the engine."""
    global _turn, _now
    _turn += 1; k = m[0]; v = None; l = m.splitlines()
    if k == "T":
        if "\nL " in m: # a new map: nothing from the old one survives
            for a in _things.values(): a.id = 0; a._t = 0
            _things.clear(); _heap.clear()
        _now = int(l[0][2:]); _player("\n".join(l[1:3])); tick = []; ev = 3
        while ev < len(l) and l[ev][0] == "A": tick.append(_see(l[ev])); ev += 1
        for e in l[ev:]: _event(e)
        _resume()
        for a in tick:
            if a.id and a.type in _scripted: _call(a.on_tick)
        for f, want in on._h.get("tick", ()):
            if _now % want["every"] == 0: _call(f)
    elif k == "D":
        _, t, i, s, n = l[0].split(); a = _see(l[1]) if not isinstance(_things.get(int(t)), Player) else _things[int(t)]; s = _by_id(int(s)); i = _by_id(int(i)); v = n = int(n)
        if a.type >= 137:
            _birth(a); r = _call(a.on_damage, n, s, i)
            if r is not None: v = n = int(r)
        r = _fire("damage", a, n, s, i)
        if r is not None: v = int(r)
    elif k == "O":
        _, a, t = l[0].split(); a = _birth(_see(l[1])); v = 1 if _call(a.on_touch, _by_id(int(t))) else 0
    elif k == "N":
        _, how, n, sp, tag, who, side = l[0].split(); ln = Line(int(n), int(sp), int(tag), int(side))
        v = 1 if _fire(("use", "cross", "shoot")[int(how)], ln, _by_id(int(who)), tag=ln.tag, special=ln.special) else 0
    elif k == "E": _fire("level_end", m[2:3] == "1")
    _out.append("." if v is None else f". {v}"); _write()
def run():
    """Connect to the game that started this script and serve it until it ends."""
    global _dir
    d = os.environ.get("IMPY_DOOM")
    if d is None: sys.exit("this is a Doom script; start it from the game:  doom -iwad doom1.wad -impy " + sys.argv[0])
    _dir = d; h = _read().split(); _out.extend(_defs)
    if int(h[1]) != 137: sys.exit("this Doom has other actor types than the doom module knows")
    if _first > int(h[2]): sys.exit("too many actor classes")
    for e in ("damage", "use", "cross", "shoot"):
        if on._h.get(e): _out.append("sub " + e)
    for _, want in on._h.get("key", ()): _out.append(f"sub key {want['key']}")
    _out.append("."); _write()
    while True: _handle(_read())
