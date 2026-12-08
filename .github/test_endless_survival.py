"""Endless survival transitions, repeated guardians, cashout and legacy rewards."""
import os,sys,random
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
B.IMG=B.HeadlessImg()
random.seed(117)
g=B.Game(headless=True)
g.start(-1,g.survival_stage())
for t in range(1200, 7201, 15):
    assert set(g.survival_pool(t))<=set(B.ENEMIES)
    assert set(g.survival_minis(t))<=set(B.ENEMIES)
    assert g.survival_curve(t)[3]<=20
g.time=1200;g.update_level(B.STEP);assert g.surv_prompt and not g.surv_guardian
g.surv_continue();assert not g.surv_prompt
g.time=1800;g.update_level(B.STEP)
assert g.surv20_done and g.surv30_started and g.surv_guardian and "eternal" in g.sv["skins"]
first=g.surv_guardian
g.surv_guardian.hp=0;g.update(B.STEP)
assert g.state=="play" and g.surv_guardian is None and g.surv_guardians==1
assert g.surv_next_guardian==2400
# Confirm normal enemy spawning resumes after the rest.
g.surv_t=0;g.update_level(B.STEP);assert g.enemies
g.time=2400;g.update_level(B.STEP);assert g.surv_guardian is not None
assert g.surv_guardian.max>first.max
g.surv_guardian.hp=0;g.update(B.STEP)
assert g.state=="play" and g.surv_guardians==2 and g.surv_next_guardian==3000
# Cash out once, with both boss bonuses and the original time reward.
g.abandon();assert g.state=="win" and g.result["surv_guardians"]==2
assert g.result["mel"]>=7500+int(g.time*3)
assert g.result["pollen"]>=75 and g.sv["surv_guardians_best"]==2
# Restart resets the run, not the record.
g.start(-1,g.survival_stage());assert g.surv_guardians==0 and g.surv_next_guardian==1800
assert g.sv["surv_guardians_best"]==2
print("Endless mode: two guardians, wave restart, rewards, reset and valid pools passed.")
