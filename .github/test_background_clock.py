"""Long background stalls, exact game time, and manual/modal pause."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from battle_clock import advance_battle,STEP
class Game:
    state="play";paused=False;trans=None;surv_prompt=False;cont_prompt=False
    hitstop=0.
    def __init__(self,speed=1):
        self.speed=speed;self.time=0.;self.stage={"survival":True}
        self.milestone=False;self.continues=0;self.end=None
    @property
    def modal(self):return self.surv_prompt or self.cont_prompt
    def update(self,dt):
        self.time+=dt
        if self.end is not None and self.time>=self.end:self.state="lose"
        if self.milestone and self.time>=1200 and self.continues==0:self.surv_prompt=True
    def surv_continue(self):self.surv_prompt=False;self.continues+=1
def replay(g,elapsed,auto=False):
    acc,adv=advance_battle(g,elapsed,0.,catchup=True,auto_continue=auto)
    assert adv<=3.01
    while acc+1e-10>=STEP and g.state=="play" and not g.modal and not g.paused:
        acc,adv=advance_battle(g,0.,acc,catchup=True,auto_continue=auto)
        assert adv>0
    return acc
for seconds in (61,300,1200,3600):
    for speed in (1,2,3,4):
        g=Game(speed);replay(g,seconds)
        assert abs(g.time-seconds*speed)<.04,(seconds,speed,g.time)
        print(f"{seconds}s hidden x{speed}: {g.time:.2f}s simulated")
g=Game(4);g.paused=True;assert replay(g,3600)==0 and g.time==0
g=Game(4);g.cont_prompt=True;assert replay(g,3600,True)==0 and g.time==0
g=Game(4);g.milestone=True;replay(g,450,True);assert g.continues==1 and abs(g.time-1800)<.04
g=Game(4);g.milestone=True;replay(g,450,False);assert g.surv_prompt and g.time<1201
g=Game(4);g.end=30;replay(g,1200,True);assert g.state=="lose" and g.time<30.1
g=Game(1);g.stage["survival"]=False;g.hitstop=.2;replay(g,5);assert abs(g.time-4.8)<.04
print("Background time, x1-x4, manual pause, milestone and defeat verified")
