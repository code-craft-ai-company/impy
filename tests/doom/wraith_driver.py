import doom
@on.level_start
def drive():
    random.seed(3); x, y, z = player.pos; w = Wraith.spawn(x + 200, y); w.target = player; seen = set(); blinks = 0
    for i in range(120): yield 1; seen.add(w.shadow)
    print("fades", seen == {True, False})
    while w.alive and blinks < 50:
        h = w.health; w.hurt(10, player); blinks += w.alive and w.health == h; yield 1
    print("blinked", blinks > 0, "dead", not w.alive); yield 40; print("souls", len(level.actors("LostSoul")))
