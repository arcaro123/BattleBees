"""Rellotge de combat fix a 60 Hz. No es perd temps web en segon pla."""
import math
STEP = 1.0 / 60.0
def active(g):
    return g.state == "play" and not (g.paused or g.trans or g.modal)

def advance_battle(g, elapsed, acc, catchup=False, auto_continue=False):
    """Simula el temps real a passos fixos. Reté tot el deute de temps web.

    Cada crida té feina limitada; el deute pendent passa a la següent.
    La pausa manual, els menús i el final de partida no generen progrés.
    """
    if not active(g):
        return 0., 0.
    elapsed = max(0., elapsed) if math.isfinite(elapsed) else 0.
    survival = g.stage.get("survival", False)
    if g.hitstop > 0 and not survival:
        consumed = min(g.hitstop, elapsed)
        g.hitstop = max(0., g.hitstop - elapsed)
        if not catchup:
            return acc, 0.
        elapsed -= consumed
    if survival:
        g.hitstop = 0.
    speed = max(1, min(4 if survival else 2, int(g.speed)))
    if catchup:
        acc = max(0., acc) + elapsed * speed
    else:
        acc = min(1., acc + min(.25, elapsed) * speed)
    advanced = 0.
    # Retain ALL accumulated time while restricting work per callback.
    steps = 180 if catchup and acc > 1. else 24
    for _ in range(steps):
        if acc + 1e-10 < STEP or not active(g):
            break
        g.update(STEP)
        acc = max(0., acc - STEP)
        advanced += STEP
        # Continue the optional minute-15 milestone only if reached while
        # unattended. Never accept a purchase, paid revive or manual pause.
        if (auto_continue and survival and g.state == "play"
                and getattr(g, "surv_prompt", False)
                and not g.paused and not g.trans
                and not getattr(g, "cont_prompt", False)):
            g.surv_continue()
    if not active(g):
        acc = 0.
    if survival:
        g.hitstop = 0.
    return acc, advanced
