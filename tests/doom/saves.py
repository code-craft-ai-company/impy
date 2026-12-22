"""Scripted monsters survive a saved game: same class, same health, script started afresh."""
from doom import *
born = 0
class Marked(Actor, replaces="DoomImp", health=444):
    def on_spawn(self): global born; born += 1
    def run(self):
        while True: yield 1; self.n = getattr(self, "n", 0) + 1
@on.level_start
def begin():
    print("start", level.time)
    m = Marked.spawn(player.x + 200, player.y); m.health = 321; m.reaction = 1; print(m.health)
@on.level_load
def loaded(): print("loaded", level.time > 40, player.alive)
@on.key("j")
def look(): l = [(m.health, m.n > 5, type(m).__name__) for m in level.actors(Marked) if m.health == 321]; print(l, born, level.time)
run()
