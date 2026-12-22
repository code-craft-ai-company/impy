"""What must not take the game down: errors, endless loops, stale actors, map changes."""
from doom import *
import doom; doom.BUDGET = 300_000
stale = []; seen = []
class Old(Actor, base="DoomImp"): pass
@on.level_start
def begin():
    print("start", level.name, [s.exists for s in stale], len(doom._heap)); start(forever(level.name))
    if level.map == 1:
        stale.append(Old.spawn(player.x + 100, player.y)); yield 20; level.exit()
    else:
        yield 5; stale[0].kill() if stale[0].exists else print("old actor is gone")
        player.kill(); yield 2; print(player.alive)
def forever(n):
    while True: seen.append(n); yield 1
@on.player_death
def died(who, killer): print("died", who, killer)
@on.level_end
def end(secret): print("end", len(seen) > 10)
@on.tick(every=5)
def spin():
    while True: pass
@on.tick(every=7)
def swallow():
    while True:
        try: raise ValueError
        except ValueError: pass
        try:
            while True: pass
        except Exception: pass
@on.tick(every=30)
def late():
    if level.map == 2: print("still ticking", seen[-1]); on._h["tick"].clear()
run()
