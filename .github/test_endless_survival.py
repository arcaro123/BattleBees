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

# Difficulty increases continuously in time and jumps after every guardian victory.
import math
from survival_bosses import blocked_advance,boss_power
for defeated in range(10):
    last=None
    for t in range(1800,7201,15):
        p=g.survival_curve(t,defeated)
        assert set(g.survival_pool(t,defeated))<=set(B.ENEMIES)
        assert set(g.survival_minis(t,defeated))<=set(B.ENEMIES)
        assert p[3]<=20 and p[2]>=.70
        if last:assert p[0]>=last[0] and p[1]>=last[1] and p[2]<=last[2]+1e-8
        if defeated:
            prev=g.survival_curve(t,defeated-1)
            assert p[0]>prev[0] and p[1]>prev[1]
        last=p
assert all(math.isclose(a,b) for a,b in zip(g.survival_curve(1800),(3.75,2.1,1.75,17.5)))
assert g.survival_curve(4200,4)[0]>30
for tier in range(1,15):
    assert all(a>b for a,b in zip(boss_power(tier),boss_power(tier-1)))
# Actual movement with a long step and high speed: no tunnelling through the front line.
g.start(0)
rhino=B.Unit(dict(B.ENEMIES["rhino"],id="rhino",speed=1000),1)
ally=B.Unit(dict(B.BEE_BY_KEY["honey"],speed=1000),0)
rhino.x=700;ally.x=500;g.enemies=[rhino];g.cats=[ally]
rhino.update(g,.3)
assert math.isclose(rhino.x,ally.x+ally.r+rhino.r)
rhino.x=700;ally.x=400
ally.update(g,.4)
assert math.isclose(ally.x,rhino.x-rhino.r-ally.r)
ally.hp=0;rhino.x=700
rhino.update(g,.3);assert rhino.x<600
# A max-level profile faces stronger bosses even if its army is absent at later arrivals.
g=B.Game(headless=True)
deck=["giant","killer","queen","nurse","guard","mason"]
g.sv["owned"]={k:B.MAX_LV for k in deck};g.sv["deck"]=deck
g.sv["evo"]={k:True for k in deck};g.sv["mut"]={k:"cui" for k in deck}
g.sv["hive"]={k:10 for k in B.HIVE_BY_ID}
g.start(-1,g.survival_stage())
for i in range(30):
    d=B.expansion.enhance(g.sv,B.evolution.permanent(B.BEE_BY_KEY[deck[i%6]],B.MAX_LV,g.sv,B.MUTATIONS,B.EVO_MULT))
    u=B.Unit(d,0);u.x=300+i*8;g.cats.append(u)
stats=[]
for tier in range(10):
    g.surv_guardians=tier;g.surv_guardian_minute=30+tier*10
    g.start_survival_guardian();b=g.surv_guardian;stats.append((b.max,b.d["base_atk"]))
    if tier:g.cats=[]
    if tier:assert all(a>b for a,b in zip(stats[-1],stats[-2]))
assert stats[4][0]>=stats[0][0]*3.7 and stats[4][1]>=stats[0][1]*2.4
print("Survival cumulative scaling and rhino front collision validated. Max-level profile guardian HP/attack:",stats)
