"""Run the actual survival combat at fixed simulation steps, no paid continues."""
import os,sys,random
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
B.IMG=B.HeadlessImg()
starter=["honey","leafcutter","bumble"]
advanced=["giant","killer","queen","light","arctic","nurse"]
# Ensure the curve is shared, continuous and much gentler than the old opening.
assert B.Game.survival_curve(0)==(.65,.58,7.,5.)
assert B.Game.survival_curve(1200)==(3.,1.75,2.1,14.)
for t in range(1200):
    a,b=B.Game.survival_curve(t),B.Game.survival_curve(t+1)
    assert b[0]>=a[0] and b[1]>=a[1] and b[2]<=a[2] and b[3]>=a[3]
    assert set(B.Game.survival_pool(t))<=set(B.ENEMIES)
def run(seed,level,deck,upgrades,progress):
    random.seed(seed)
    g=B.Game(headless=True)
    g.sv["owned"]={k:level for k in deck}
    g.sv["deck"]=deck[:]
    g.sv["progress"]=progress
    if upgrades:
        g.sv["hive"]={u["id"]:upgrades for u in B.HIVE_UPG}
        g.sv["cannon"]=min(B.MAX_CANNON,1+upgrades)
        g.sv["slot6"]=len(deck)>5
    if level==B.MAX_LV:
        g.sv["evo"]={k:True for k in deck}
    g.start(-1,g.survival_stage())
    # Match ordinary play: no headless-only shield or bonus items.
    g.shielded=False
    assert g.money==160 and g.stage["cat_hp"]==4600
    for i in range(int(1201/B.STEP)):
        # Simulate human-paced inputs at 5 Hz, not frame-perfect clicks.
        if i%12==0:
            if g.surv_prompt:g.surv_continue()
            if g.wallet<5 and (g.time<75 or g.money>300):g.upgrade_wallet()
            if g.cannon>=g.cannon_time and len(g.enemies)>=2:g.fire_cannon()
            if g.abil_cd[0]<=0:g.use_swarm()
            if g.abil_cd[1]<=0 and (g.cat_base.hp<g.cat_base.max*.95 or any(u.hp<u.max*.7 for u in g.cats)):
                g.use_heal()
            for j,d in enumerate(g.deck):
                if g.cds[j]<=0:
                    if g.money>=d["cost"]:g.spawn_bee(j)
                    elif g.money>=.75*d["cost"]:break
        g.update(B.STEP)
        if g.state!="play" or g.surv20_done:break
    print(f"seed={seed} lv={level} hive={upgrades} time={g.time:.1f}s hp={g.cat_base.hp:.0f} kills={g.kills} guardian={g.surv20_done}",flush=True)
    return g.time,g.surv20_done
for seed in (17,41):
    a,_=run(seed,1,starter,0,0)
    assert a>=180,("starter opening too difficult",a)
    b,passed=run(seed,B.MAX_LV,advanced,B.HIVE_MAX,len(B.STAGES))
    assert passed and b>=1200,("max-level deck cannot reach minute 20",b)
# Compare same starter roster with permanent upgrades to verify benefit.
a,_=run(81,1,starter,0,0)
b,_=run(81,8,starter,5,0)
assert b>=a-1,("progression regression",a,b)
print("Survival balance validation passed.",flush=True)
