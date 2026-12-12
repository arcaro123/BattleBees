"""Regression tests for isolated faction state and development navigation."""
import os,sys,copy,json
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, empire_expansion as E
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True)
assert len(E.LEVELS)==20 and [x[0] for x in E.LEVELS]==list(range(31,51))
assert len(E.BEE_PLAN)==10 and len(set(x[0] for x in E.BEE_PLAN))==10
assert not E.enter(g)
g.sv["progress"]=30;assert not E.can_enter(g.sv)
assert len(B.STAGES)==40 and len(B.STAGE_REWARD)==40
for i in range(30,40):
    g.start(i)
    assert g.stage["empire_level"]==i+1
    assert all(k in B.ENEMIES for k in B.stage_enemy_ids(g.stage))
    for _ in range(10):g.update(B.STEP)
    g.draw()
for i in (34,39):
    g.start(i);g.time=45;g.update_level(B.STEP);b=g.empire_boss_unit
    assert b and b.hp>0
    if i==39:
        # The queen must not inherit the normal ant's rapid knockback attack.
        assert b.d["atkcd"]>=2.5 and b.d["style"]=="slam"
        assert b.max==B.ENEMIES["empire_queen"]["hp"]*g.stage["mult"]
        assert b.d["range"]<=50
    g.enemy_base.hp=0;g.update(B.STEP)
    assert g.state=="play" and g.enemy_base.hp==1
    b.hp=b.max*.25;E.tick_boss(g,.1,vars(B));assert b.empire_phase==3
    b.hp=0;g.enemy_base.hp=0;g.update(B.STEP)
    assert g.state=="win"
g.after_result();assert g.state=="empire_handoff" and E.profile(g)["food"]==600
before=copy.deepcopy({k:v for k,v in g.sv.items() if k!="empire"})
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
for lang in ("ca","en"):
    B.loc.set_language(lang);g.sv["opts"]["language"]=lang
    g.draw();pygame.image.save(B.screen,str(out/(lang+"-optional-handoff.png")))
B.loc.set_language("ca");g.sv["opts"]["language"]=before["opts"]["language"]
g.draw();assert g.click((370,396))
assert g.state=="base" and g.sv["empire"]["faction"]=="bees"
assert g.sv["empire"]["handoff_done"]
assert {k:v for k,v in g.sv.items() if k!="empire"}==before
# Both choices remain available and no choice resets progress.
g._go("empire_handoff");g.draw();assert g.click((710,396))
assert g.state=="ant_base" and E.profile(g)["food"]==600
E.leave(g);g._go("base")
assert {k:v for k,v in g.sv.items() if k!="empire"}==before
assert E.enter(g) and g.state=="ant_base"
assert E.recruit(g,"fire") and not E.recruit(g,"fire")
assert E.equip(g,"fire") and E.upgrade(g,"fire")
assert E.room(g,"storage")
p=E.profile(g)
assert p["food"]==150 and p["owned"]["fire"]==2 and p["rooms"]["storage"]==2
assert p["deck"]==["worker","guard","scout","fire"]
assert {k:v for k,v in g.sv.items() if k!="empire"}==before
g._go("base");assert g.state=="ant_base"
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
for lang in ("ca","en"):
    B.loc.set_language(lang);g.sv["opts"]["language"]=lang
    for state in E.STATES:
        g._go(state);g.draw();pygame.image.save(B.screen,str(out/(lang+"-"+state+".png")))
    E.back(g);assert g.state=="ant_base"
saved=json.loads(json.dumps(g.sv));E.normalize(saved)
assert saved["empire"]==g.sv["empire"]
E.leave(g);assert g.state=="base" and g.sv["empire"]["faction"]=="bees"
assert E.enter(g) and E.profile(g)["food"]==150
pygame.quit()
print("20 planned levels, 10 planned bees, independent resources, navigation, recruitment, upgrades and save round-trip verified.")
