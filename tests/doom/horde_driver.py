random.seed(4) # places and waves are random; a barred view now and then would hide the volley
@on.level_start
def drive():
    global score
    player.god = True; print(Wave(5).roster[0].__name__, len(Wave(3).roster), Wave(7).roster[0] in ("ShotgunGuy", "DoomImp", "Demon", "Cacodemon"))
    yield 80; c = place(Champion); print(c.health, c.name); balls = 0
    for i in range(130): yield 1; balls = max(balls, len(level.actors("BaronBall")))
    print("volley", balls >= 4); c.kill(player); yield 2; print("prize", len(level.actors("Soulsphere")), score)
    while score < 300:
        for m in level.actors("is_monster", alive=True): m.kill(player)
        yield 5
    s = score; supply(); print(s - score, "launcher", len(level.actors("RocketLauncher")))
