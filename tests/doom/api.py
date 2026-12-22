"""Drives every part of the doom module against the real engine; run by tests/doom/run.py."""
from doom import *
import doom, math

class Tough(Actor, replaces="ZombieMan", health=333, pain_chance=0, speed=3, death_sound="barexp"):
    ticks = 0
    def on_spawn(self): self.log = ["spawn"]
    def on_tick(self): self.ticks += 1
    def on_damage(self, amount, source, inflictor): self.log.append(("dmg", amount, source is player)); return amount // 2
    def on_death(self, killer): self.log.append(("death", killer is player)); yield 3; self.log.append("death+3")
    def on_remove(self): self.log.append("removed")
class Coin(Actor, base="HealthBonus", ednum=4242):
    def on_touch(self, who): print("coin", who); self.remove(); return True
class Tougher(Tough, health=500): pass
class Ball(Actor, base="DoomImpBall", missile_speed=30, damage=1): pass
class Mixin(Actor): 
    def helper(self): return "mixed"
class Gunner(Mixin, base="DoomImp", missile=Ball, flags={"shadow": True}): 
    def run(self):
        for i in range(3): self.n = i; yield
        self.n = "done"

def close(a, b, eps=0.01): return abs(a - b) < eps
@on.level_start
def begin():
    print("level", level.name, level.skill, level.time, level.monsters > 0, level.items > 0, len(level.sectors()) > 10)
    print("player", player, player.health, player.armor, player.weapon, player.weapons, player.ammo, player.max_ammo["rockets"], player.keys, player.god)
    x, y, z = player.pos
    # spawn, read back, write, read back through the engine
    t = Tough.spawn(x + 200, y); print(t.name, t.health, t.alive, t.exists, t.is_monster, t.shootable, t.shadow)
    t.angle = 270; t.vx = 1.5; t.health = 100; t.shadow = True; t.target = player; doom._turn += 1
    print(close(t.angle, 270), t.vx, t.health, t.shadow, t.target is player, close(t.x, x + 200), t.radius, t.height)
    t.vx = 0; t.pos = (x + 100, y + 10); doom._turn += 1; print(close(t.x, x + 100), close(t.y, y + 10), close(t.distance_to(player), math.hypot(100, 10)), close(t.angle_to(player), math.degrees(math.atan2(-10, -100)) % 360))
    t.face(player); doom._turn += 1; print(close(t.angle, t.angle_to(player)), t.can_see(player), t in player.near(300), t.sector == level.sector_at(t.x, t.y))
    t.hurt(41, player); print(t.health, t.log[-1]); t.hurt(1000, player); print(t.health, t.alive); yield 1
    print(t.log); yield 5; print(t.log); t.remove(); print(t.exists); yield 2; print(t.log[-1])
    try: t.health
    except ReferenceError as e: print("ReferenceError", e)
    b = Tougher.spawn(x + 200, y); print(b.health, isinstance(b, Tough)); yield 4; print(b.ticks >= 3); b.remove()
    # player
    player.health = 50; player.heal(20); player.armor = 30; player.ammo["shells"] = 12; player.powers["radsuit"] = 100; doom._turn += 1
    print(player.health, player.armor, player.armor_type, player.ammo["shells"], player.powers["radsuit"])
    print(player.give("Shotgun"), player.weapons, player.ammo["shells"], player.give("Medikit"), player.health, player.give("BlueCard"), player.keys, player.give("Berserk"), player.health, player.give("Stimpack"))
    player.god = True; player.hurt(50); doom._turn += 1; print(player.god, player.health); player.god = False; player.armor = 0; player.hurt(10); print(player.health)
    # pickups, projectiles, hitscan
    Coin.spawn(player.x, player.y); player.vx = 1; yield 3; print("coins left", len(level.actors(Coin)))
    g = Gunner.spawn(x + 200, y); print(g.helper(), g.shadow); yield 5; print(g.n); m = g.fire(Ball, player); print(m.name, round(math.hypot(m.vx, m.vy)), m.target is g)
    s = player.fire("Rocket", angle=player.angle_to(g), speed=25); print(s.name, s.is_missile, round(math.hypot(s.vx, s.vy))); yield 20; print(s.exists, g.alive)
    g = Tougher.spawn(x + 120, y); player.face(g); a = player.aim(); print(a is g); h = g.health; print(player.shoot(20) is g, h - g.health); g.blast(60, player); print(g.health < h - 10)
    g.teleport(x, y + 40, angle=90); print(close(g.angle, 90), len(level.actors("TeleportFog")) >= 2); g.set_state("death"); g.sprite("TROO", "B", 5, bright=True); g.play("bfg"); g.alert(); g.thrust(0, 5); print(round(g.vx)); print(g.fits(x + 30000, y), type(g.step(g.x + 1, g.y))); g.kill()
    # level
    s = player.sector; f = s.floor; c = s.ceiling; l = s.light; s.light = 77; print(s.light, s.moving); s.light = l
    s.move_floor(f + 24, speed=8); yield 2; print(s.moving); yield 5; print(s.floor - f, s.moving); s.floor = f; s.move_ceiling(c + 16, 4); yield 6; print(s.ceiling - c)
    n = len(level.actors("is_monster", alive=True)); print(n > 3, all(a.is_monster for a in level.actors("is_monster")), len(level.actors("ZombieMan")), {type(a).__name__ for a in level.actors(Tough)} <= {"Tough"})
    flag = []; start(flagger(flag)); yield lambda: flag; print("flag", flag, level.time > 0)
    message("hello from Impy"); sound("itemup"); print(len(kills) >= 1)
    try: spawn("Nonsense", 0, 0)
    except ValueError as e: print(e)
    try: spawn("Megasphere", x, y)
    except LookupError as e: print(e)
    level.exit()
def flagger(l): yield 4; l.append(1)
kills = []
@on.kill
def killed(victim, killer): kills.append((victim, killer))
hits = 0
@on.damage
def hurt(victim, amount, source, inflictor): global hits; hits += 1
@on.tick(every=10)
def broken():
    raise RuntimeError("on purpose")
@on.level_end
def end(secret): print("end", secret, hits > 5)
@on.key("k")
def pressed(): print("key k at", level.time > 0)
run()
