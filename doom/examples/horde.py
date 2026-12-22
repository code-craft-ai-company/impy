"""Horde: waves of monsters that grow until you fall. Press H for a supply drop (200 points)."""
from doom import *
from dataclasses import dataclass
import math, random

@dataclass
class Wave:
    number: int
    @property
    def roster(self):
        match self.number:
            case 1: kinds = ["ZombieMan"]
            case 2 | 3: kinds = ["ZombieMan", "ShotgunGuy", "DoomImp"]
            case n if n % 5 == 0: return [Champion]
            case _: kinds = ["ShotgunGuy", "DoomImp", "Demon", "Cacodemon"]
        return random.choices(kinds, k=2 + self.number * 2)

class Champion(Actor, base="BaronOfHell", health=1500, speed=12, missile="CacodemonBall"):
    def run(self):
        while True:
            yield 105
            if player.alive and self.can_see(player):
                for spread in range(-30, 31, 15):
                    self.fire("BaronBall", angle=self.angle_to(player) + spread)
    def on_death(self, killer): drop("Soulsphere", self)

score = 0
def drop(kind, near): spawn(kind, near.x, near.y)

def place(kind):
    """Find a free spot around the player that they can see."""
    for _ in range(40):
        a = random.uniform(0, 2 * math.pi); r = random.uniform(200, 700)
        x, y = player.x + r * math.cos(a), player.y + r * math.sin(a)
        m = spawn(kind, x, y, angle=math.degrees(a) + 180)
        if m.fits(x, y) and m.can_see(player):
            spawn("TeleportFog", x, y); m.target = player; m.set_state("see")
            return m
        m.remove()

@on.level_load          # a loaded game starts over at wave 1
@on.level_start
def horde():
    global score
    score = 0
    for m in level.actors("is_monster"): m.remove()
    player.give("Shotgun"); player.give("GreenArmor"); n = 0
    while player.alive:
        n += 1; message(f"wave {n}"); sound("getpow"); yield 70
        horde = [m for kind in Wave(n).roster if (m := place(kind))]
        yield lambda: not any(m.alive for m in horde)
        message(f"wave {n} cleared - score {score}"); player.give("ShellBox"); player.heal(25); yield 105

@on.kill
def points(victim, killer):
    global score
    if killer is player:
        score += 100 if isinstance(victim, Champion) else 10
        if random.random() < 0.25: drop(random.choice(["Clip", "Shell", "Stimpack"]), victim)

@on.key("h")
def supply():
    global score
    if score < 200: message(f"a supply drop costs 200, you have {score}"); return
    score -= 200; drop("Medikit", player); drop("RocketLauncher", player)

run()
