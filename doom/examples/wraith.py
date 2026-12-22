"""A new monster in one class: every Demon becomes a Wraith that fades in and out,
blinks behind you when it is hurt, and splits into two Lost Souls when it dies."""
from doom import *
import random

class Wraith(Actor, replaces="Demon", health=220, speed=14, pain_chance=64, see_sound="vilsit"):
    def run(self):                              # alive as long as the wraith is
        while True:
            yield random.randint(20, 70)
            self.shadow = not self.shadow

    def on_damage(self, amount, source, inflictor):
        if source is player and random.random() < 0.3:
            self.blink(source)
            return 0                            # it was never there
        return amount * 2 if self.shadow else amount

    def blink(self, prey):
        x, y, z = prey.pos
        for behind in 180, 120, 240, 90, 270:
            a = math.radians(prey.angle + behind)
            nx, ny = x + 96 * math.cos(a), y + 96 * math.sin(a)
            if self.fits(nx, ny):
                self.teleport(nx, ny)
                self.face(prey)
                return

    def on_death(self, killer):                 # a generator: it goes on after the event
        yield 10
        for side in -40, 40:
            soul = spawn("LostSoul", self.x + side, self.y, self.z + 16)
            soul.target = killer
            soul.thrust(90 if side > 0 else 270, 8, up=4)

import math
run()
