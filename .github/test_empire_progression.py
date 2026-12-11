"""Natural-progression test and endgame regression; no currency injection or maxed starting army."""
import os,sys,copy,json,time
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, empire_expansion as E, ant_battle as A, great_hive as H
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv["progress"]=40;g._go("base");assert E.enter(g)
p=E.profile(g);bee=copy.deepcopy({k:v for k,v in g.sv.items() if k!="empire"})
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
assert not A.begin_challenge(g,43,E)
def invest():
    # Real purchase/upgrade actions, paid from mission and replay rewards.
    for q in E.QUESTS:E.claim(g,q)
    for k in ("acid","medic","royal"):
        if k not in p["owned"] and E.recruit(g,k):
            if k=="royal" and len(p["deck"])>=5:E.equip(g,"worker")
            E.equip(g,k)
    for k in ("force","armor","speed"):
        while E.research(g,k):pass
    for k in ("fortress","storage","nursery"):
        if p["rooms"][k]<3 and p["food"]>=300:E.room(g,k)
    for _ in range(20):
        candidates=sorted((k for k in p["deck"] if p["owned"][k]<15),key=lambda k:(p["owned"][k],k))
        if not candidates or not E.upgrade(g,candidates[0]):break
def play(lv,challenge=False):
    assert (A.begin_challenge(g,lv,E) if challenge else A.start(g,lv,E))
    b=g.ant_battle
    t=time.perf_counter()
    for i in range(36000):
        if i%15==0:
            order=sorted(range(len(b.deck)),key=lambda j:("guard","royal","acid","scout","medic","worker","fire","shield").index(b.deck[j]))
            for j in order:b.deploy(j)
            b.command();b.heal()
            if b.wallet<4 and b.food>230:b.expand_wallet()
        b.step(A.STEP)
        if b.outcome is not None:break
    print(json.dumps(dict(level=lv,challenge=challenge,win=b.outcome,seconds=round(b.time,1),
        remaining=round(b.hp),enemy=round(b.enemy_hp),kills=b.kills,
        army=dict(p["owned"]),host_seconds=round(time.perf_counter()-t,3))),flush=True)
    if b.outcome is not None:A.finish(g,E)
    return b.outcome is True
results=[]
for lv in range(41,51):
    attempts=0
    while attempts<5:
        invest();attempts+=1
        if play(lv):break
        # A previous completed mission provides a legitimate way to train.
        if lv>41:
            for _ in range(2):play(lv-1);invest()
    assert p["progress"]>=lv-40,(lv,attempts,p)
    results.append(dict(level=lv,attempts=attempts,army=dict(p["owned"]),food=p["food"],crystals=p["crystals"]))
assert p["progress"]==10
g._go("ant_campaign");g.draw();pygame.image.save(B.screen,str(out/"campaign-completed.png"))
g._go("ant_challenges");g.draw();pygame.image.save(B.screen,str(out/"imperial-challenges.png"))
# Reward invariants use isolated result fixtures; never counted as progression wins.
assert A.begin_challenge(g,43,E);b=g.ant_battle
assert b.challenge and b.enemy_maxhp>A.MISSIONS[43]["enemy_hp"]
before=p["crystals"];b.outcome=True;A.finish(g,E)
assert p["crystals"]==before+b.spec["crystals"] and p["challenges"]==["43"]
A.finish(g,E);assert p["crystals"]==before+b.spec["crystals"]
assert A.begin_challenge(g,43,E);b=g.ant_battle;b.outcome=True;A.finish(g,E)
assert p["crystals"]==before+b.spec["crystals"]
assert p["progress"]==10 and {k:v for k,v in g.sv.items() if k!="empire"}==bee
saved=json.loads(json.dumps(g.sv));E.normalize(saved);assert saved["empire"]==g.sv["empire"]
(out/"progression-report.json").write_text(json.dumps(results,indent=2))
pygame.quit()
print("Natural progression and challenge reward invariants passed.")
