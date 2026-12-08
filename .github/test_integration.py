"""Cross-feature integration: actual engine, save rewards and evolution artwork."""
import os,sys,copy,math
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B,evolution as E,hive_evolution as H
B.IMG=B.HeadlessImg()
g=B.Game(headless=True);key="honey";bid=next(iter(E.BRANCHES[key]))
g.sv["owned"][key]=15;g.sv["evo"][key]=True;g.sv["branches"][key]=bid;g.sv["mut"][key]="cui";g.sv["deck"]=[key]
g.sv["hive"]={k:10 for k in B.HIVE_BY_ID};g.sv["cannon"]=B.MAX_CANNON
g.sv["hive_xp"]={"classic":6500}
assert H.tier(g.sv,B.HIVE_BY_ID,B.HIVE_MAX,B.MAX_CANNON)==4
g.start(-1,g.survival_stage())
g.abil_cd[0]=0
d=E.permanent(B.BEE_BY_KEY[key],15,g.sv,B.MUTATIONS,B.EVO_MULT)
g.use_swarm()
assert g.cats
for u in g.cats:
    assert u.d["branch"]==bid and u.d["mutation"]=="cui"
    assert math.isclose(u.d["hp"],d["hp"]*1.1)
    assert math.isclose(u.d["atk"],d["atk"]*1.1)
g.time=1200;g.surv15_done=True;g.update_level(B.STEP)
assert g.surv_guardian
g.surv_guardian.hp=0;g.update(B.STEP)
assert g.surv_guardians==1 and g.state=="play"
g.abandon()
before=copy.deepcopy(g.sv);g.finish(True);g.finish(False)
assert g.sv==before
g.start(0)
assert g.result is None and not g._battle_finished
g.finish(False);assert g._battle_finished
print("Cross-feature swarm, upgraded hive, survival, rewards and battle reset verified.")
