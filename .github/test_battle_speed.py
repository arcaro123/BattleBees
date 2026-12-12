"""Test the real battle speed path at 60, 30, 20 and 10 rendered FPS."""
import os,sys,math
from pathlib import Path
from types import SimpleNamespace
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
B.IMG=B.HeadlessImg()
for fps in (60,30,20,10):
    for speed in (1,2,3,4,5):
        g=B.Game(headless=True)
        g.start(-1,g.survival_stage())
        assert g.click_battle_speed(g.btn_surv_speeds[speed-1].center)
        assert g.speed==g.survival_speed==speed
        acc=0.
        for _ in range(fps*3):
            # Even repeated impact freezes must not stop survival time.
            g.hitstop=.08
            acc,_=B.advance_battle(g,1/fps,acc)
        assert abs(g.time-3*speed)<.035,(fps,speed,g.time)
        assert g.hitstop==0.
        g.paused=True
        before=g.time
        acc,advanced=B.advance_battle(g,.2,acc)
        assert g.time==before and advanced==0 and acc==0
        print(f"{fps:2} FPS x{speed}: 3 real seconds -> {g.time:.2f} game seconds")
# Verify no out-of-range speed or overlapping clickable rectangles.
g=B.Game(headless=True)
g.start(-1,g.survival_stage())
assert all(not r.colliderect(g.btn_pause) for r in g.btn_surv_speeds)
g.set_battle_speed(99);assert g.speed==5
g.toggle_speed();assert g.speed==1
g.start(0);g.set_battle_speed(4);assert g.speed==2
print("Speed controls and fixed-step simulation passed.")

# Recover a throttled browser callback in bounded chunks without dropping
# simulated time, and ensure the modal still prevents advancement.
g=B.Game(headless=True);g.start(-1,g.survival_stage());g.set_battle_speed(5)
acc,advanced=B.advance_battle(g,3.,0.,catchup=True)
assert advanced<=3.01 and acc>0
while acc>=B.STEP-1e-8:
    acc,_=B.advance_battle(g,0.,acc,catchup=True)
assert abs(g.time-15.)<.04,g.time
g.paused=True
before=g.time
acc,adv=B.advance_battle(g,30.,acc,catchup=True)
assert acc==adv==0 and g.time==before
print("Background-tab catch-up preserves fixed-step speed and pause.")
