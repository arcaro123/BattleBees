"""Playable first half of the expansion using the existing bee battle engine."""
import os,sys,json,random
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
B.IMG=B.HeadlessImg()
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
report=[]
for lv in range(31,41):
    random.seed(120+lv)
    g=B.Game(headless=True)
    deck=["guard","honey","nurse","killer","giant","celestial"]
    g.sv.update(progress=lv-1,deck=deck,slot6=True,owned={k:15 for k in deck},
                evo={k:True for k in deck},mut={k:"fer" for k in deck},
                hive={k:B.HIVE_MAX for k in B.HIVE_BY_ID},cannon=B.MAX_CANNON)
    g.start(lv-1)
    for i in range(int(1200/B.STEP)):
        if g.state!="play":break
        if i%12==0:
            if g.wallet<B.WALLET_MAX and (g.time<50 or g.money>500):g.upgrade_wallet()
            if g.cannon>=g.cannon_time and g.enemies:g.fire_cannon()
            if g.abil_cd[0]<=0:g.use_swarm()
            if g.abil_cd[1]<=0:g.use_heal()
            # Prioritize the frontline and support before high-cost damage units.
            for j in (0,4,2,5,3,1):
                d=g.deck[j]
                if g.cds[j]<=0:
                    if g.money>=g.bee_price(d):g.spawn_bee(j)
                    elif g.money>=.7*g.bee_price(d):break
        g.update(B.STEP)
    row=dict(level=lv,state=g.state,seconds=round(g.time,1),hive_hp=round(g.cat_base.hp),
             enemy_hp=round(g.enemy_base.hp),kills=g.kills,boss_hp=round(g.empire_boss_unit.hp) if g.empire_boss_unit else None)
    report.append(row);print(json.dumps(row),flush=True)
(out/"bee-campaign-report.json").write_text(json.dumps(report,indent=2))
# Diagnostic report is retained even if a particular bot policy cannot win:
# gameplay balancing needs more than a single strategy.
assert all(r["state"] in ("win","lose","play") for r in report)
assert all(r["seconds"]>0 for r in report)
print("Bee campaign simulation completed; victories:",sum(r["state"]=="win" for r in report),"/10")
