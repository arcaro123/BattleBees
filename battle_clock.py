"""Rellotge de combat fix a 60 Hz; compartit per totes les velocitats."""
STEP = 1.0 / 60.0

def advance_battle(g, elapsed, acc, catchup=False):
    """Fixed 60Hz physics, multiplied simulation time, bounded catch-up."""
    if g.state != "play" or g.paused or g.trans or g.modal:
        return 0., 0.
    survival = g.stage.get("survival", False)
    if g.hitstop > 0 and not survival:
        g.hitstop = max(0., g.hitstop - elapsed)
        return acc, 0.
    # Survival uses visual impact effects without freezing the battle clock.
    if survival:
        g.hitstop = 0.
    speed = max(1, min(4 if survival else 2, int(g.speed)))
    # A hidden browser tab may be throttled or suspended. Retain up to 60
    # seconds of real elapsed time; replay fixed steps in bounded batches.
    acc = min(240. if catchup else 1., acc + max(0., min(60. if catchup else .25, elapsed)) * speed)
    advanced = 0.
    # 24 steps covers x4 at 10 fps; keep surplus for the following frame
    # rather than throwing it away. Extreme tab stalls remain capped.
    for _ in range(180 if catchup and acc>1. else 24):
        if acc + 1e-10 < STEP or g.state != "play" or g.paused or g.modal or g.trans:
            break
        g.update(STEP)
        acc = max(0., acc - STEP)
        advanced += STEP
    if g.state != "play" or g.paused or g.modal or g.trans:
        acc = 0.
    if survival:
        g.hitstop = 0.
    return acc, advanced
