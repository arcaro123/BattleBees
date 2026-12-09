"""B2 regression: inventory, persistent unlocks, combat stats and real UI capture."""
import os,sys,math,copy
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame,main as B,relics as R
sv=B.default_save();assert len(R.CAT)==20 and R.effects(sv).get("attack",0)==0
sv["progress"]=24;sv["surv_best"]=1200;sv["stats"]["kills"]=2500
R.migrate(sv);assert not sv["relics"]
import random
rng=random.Random(137)
for _ in range(500):R.roll(sv,"boss",rng)
assert len(sv["relics"])==20 and len(set(sv["relics"]))==20 and sv["relic_dust"]>0
assert not R.record_boss(sv,"amber",rng)
assert "amber" in sv["relic_bosses"]
before=sv["relic_dust"];cost=R.upgrade_cost(sv,"wax")
assert R.upgrade(sv,"wax") and sv["relic_dust"]==before-cost and sv["relic_levels"]["wax"]==2
for _ in range(3):assert R.upgrade(sv,"wax")
assert not R.upgrade(sv,"wax")
assert not R.upgrade(sv,"invalid")
for k in ("amber","eternity","void"):assert R.toggle(sv,k)
assert not R.toggle(sv,"armor")
assert math.isclose(R.effects(sv)["hp"],.60)
assert R.effects(sv)["attack"]==1.
assert R.effects(sv)["cd"]==.40
B.IMG=B.HeadlessImg()
g=B.Game(headless=True);g.sv=copy.deepcopy(sv);g.start(-1,g.survival_stage())
assert math.isclose(g.cat_base.max,4600*1.05*1.50)
d=B.evolution.permanent(g.deck[0],g.sv["owned"][g.deck[0]["key"]],g.sv,B.MUTATIONS,B.EVO_MULT)
g.money=g.max_money;g.spawn_bee(0)
assert math.isclose(g.cats[-1].d["atk"],d["atk"]*2)
assert math.isclose(g.cds[0],d["cd"]*.60)
g.sv["relic_equip"]=["seed","crown","armor"];g.start(-1,g.survival_stage())
g.relic_deployments=10;g.money=0;g.spawn_bee(0)
assert g.cats and g.money==0 and g.relic_deployments==0
g.cat_base.hp=g.cat_base.max*.1;g.update(B.STEP)
assert g.relic_revived and g.cat_base.hp>=g.cat_base.max*.64
g.cat_base.hp=g.cat_base.max*.1;g.update(B.STEP)
assert g.cat_base.hp<g.cat_base.max*.2
sv["relic_equip"]=["unknown","amber","amber","armor","void","seed"]
R.migrate(sv);assert sv["relic_equip"]==["amber","armor","void"]
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv=sv;g.go("relics")
out=Path("/tmp/battlebees-relics");out.mkdir(exist_ok=True)
for page in range(3):
    g.relic_page=page;g.draw()
    pygame.image.save(B.screen,str(out/f"reliquies-{page+1}.png"))
pygame.quit()
print("20 relics, 3 slots, combat bonuses, one-time rescue, free deploy, migration, 3 real captures verified.")
