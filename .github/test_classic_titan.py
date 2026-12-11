"""Original sprites must be pixel-identical and the Titan begins at 30 min."""
import os,sys
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame,main as B,evolution_render as R
from evolution import BRANCHES
for k in BRANCHES:
    if k in B.empire_bees.DATA:continue  # New species are validated by the native-art suite.
    original=R.originals(k)
    frames,master=R.render(vars(B),k,None,original[0].size)
    assert len(frames)==8
    for a,b in zip(original,frames):assert a.tobytes()==b.tobytes(),k
print("20 original species, all 160 animation frames identical")
B.IMG=B.HeadlessImg()
g=B.Game(headless=True);g.start(-1,g.survival_stage())
g.time=1199;g.update_level(B.STEP);assert not g.surv_prompt and g.surv_guardian is None
g.time=1200;g.update_level(B.STEP);assert g.surv_prompt and g.surv20_done and g.surv_guardian is None
g.surv_continue()
g.time=1799;g.update_level(B.STEP);assert g.surv_guardian is None
for i in range(12):
    u=B.Unit(g.deck[0],0);u.x=300+i*45;g.cats.append(u)
old_hp=[u.hp for u in g.cats]
old_x=[u.x for u in g.cats]
g.time=1800;g.update_level(B.STEP)
boss=g.surv_guardian;assert boss and g.surv30_started and boss.max>=32000 and boss.d["atk"]>=145
assert [u.x for u in g.cats]==old_x
assert all(u.entry_push == (u.x,B.CAT_BASE_X+50,.90) for u in g.cats)
# A large hit that would ordinarily trigger a health-threshold knockback.
u=g.cats[0];u.kb_done=0;u.hp=u.max
g.hurt(boss,u,u.max*.65)
assert u.kb_t==0 and u.x==old_x[0]
u.hp=u.max
assert old_hp==[u.hp for u in g.cats]
for u in g.cats:u.update(g,.90)
assert all(u.entry_push is None and abs(u.x-(B.CAT_BASE_X+50))<1e-6 for u in g.cats)
assert old_hp==[u.hp for u in g.cats]
boss.hp=boss.max*.30;g.update_survival_guardian(B.STEP)
assert g.surv_guardian_phase==3 and boss.d["atkcd"]==.87 and boss.d["speed"]==88
boss.hp=0;g.update(B.STEP);assert g.surv_next_guardian==2400
print("Minute 20 prompt/reward, minute 30 Titan, animated hive recall and no damage knockback and phase three passed.")
