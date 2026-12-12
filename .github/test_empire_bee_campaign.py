"""Playable first half of the expansion using the existing bee battle engine."""
import os,sys,json,random
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
B.IMG=B.HeadlessImg()
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
report=[]
classic=["guard","honey","nurse","killer","giant","celestial"]
cases=[(lv,"classic",120+lv,classic,(0,4,2,5,3,1)) for lv in range(31,41)]
# Different legal decks and tactical priorities, using the same real game engine.
cases.extend([
    (40,"defensive",240,["resin","honey","nurse","alchemist","bastion","celestial"],(0,4,2,3,5,1)),
    (40,"ranged",340,["guard","honey","nurse","emerald","alchemist","celestial"],(0,2,5,3,4,1)),
])
for lv,strategy,seed,deck,priority in cases:
    random.seed(seed)
    g=B.Game(headless=True)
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
            for j in priority:
                d=g.deck[j]
                if g.cds[j]<=0:
                    if g.money>=g.bee_price(d):g.spawn_bee(j)
                    elif g.money>=.7*g.bee_price(d):break
        g.update(B.STEP)
    row=dict(level=lv,strategy=strategy,seed=seed,state=g.state,seconds=round(g.time,1),hive_hp=round(g.cat_base.hp),
             enemy_hp=round(g.enemy_base.hp),kills=g.kills,boss_hp=round(g.empire_boss_unit.hp) if g.empire_boss_unit else None)
    report.append(row);print(json.dumps(row),flush=True)
(out/"bee-campaign-report.json").write_text(json.dumps(report,indent=2))
# Diagnostic report is retained even if a particular bot policy cannot win:
# gameplay balancing needs more than a single strategy.
assert all(r["state"] in ("win","lose","play") for r in report)
assert all(r["seconds"]>0 for r in report)
print("Bee campaign simulation completed; victories:",sum(r["state"]=="win" for r in report),"/",len(report))
final=[r for r in report if r["level"]==40]
assert any(r["state"]=="win" for r in final),("No tested max-level strategy won level 40",final)
