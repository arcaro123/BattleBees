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
    if i==39:
        assert g.state=="play" and not g.empire_royal_started and g.enemy_base.hp==1
        assert g.empire_hatch_remaining>0
        g.draw()
        for _ in range(int(3.0/B.STEP)+5):
            if g.empire_royal_started:break
            g.update(B.STEP)
        assert g.state=="play" and g.empire_royal_started
        true_boss=g.empire_boss_unit
        assert true_boss is not b and true_boss.d["id"]=="royal_butterfly" and true_boss.hp>0
        assert true_boss.max>B.ENEMIES["royal_butterfly"]["hp"]*B.STAGES[29]["mult"]
        g.update(B.STEP);assert g.empire_boss_unit is true_boss
        true_boss.hp=0;g.enemy_base.hp=0;g.update(B.STEP)
    assert g.state=="win"
g.after_result();assert g.state=="bee_epilogue" and E.profile(g)["food"]==600
import campaign_bridge as C
before=copy.deepcopy({k:v for k,v in g.sv.items() if k!="empire"})
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
assert not C.can_reveal(g,E) and not C.switch(g,E,"ants")
for lang in ("ca","en"):
    B.loc.set_language(lang);g.sv["opts"]["language"]=lang
    for page in range(len(C.ENDING)):
        g.bridge_page=page;g.draw()
    g.bridge_page=0
B.loc.set_language(before["opts"]["language"]);g.sv["opts"]["language"]=before["opts"]["language"]
for _ in C.ENDING:
    g.draw();assert g.click((540,492))
assert g.state=="bee_credits" and not C.can_reveal(g,E)
assert len(C.CREDITS)>=25
g.draw();assert g.click((540,493))
assert g.state=="title" and g.sv["empire"]["faction"]=="bees"
assert C.can_reveal(g,E) and not C.switch(g,E,"ants")
# The royal bee on the base itself is the only direct Great Hive entry.
g._go("base");g.draw()
assert g.click((760,350)) and g.state=="great_hive"
g._go("living_hive");assert g.state=="great_hive"
g._go("title");g.draw();assert g.click((174,356)) and g.state=="battleants_prologue"
for _ in C.PROLOGUE:
    g.draw();assert g.click((540,492))
assert g.state=="ant_title" and E.profile(g)["food"]==600
assert g.sv["empire"]["ants_revealed"] and not C.can_reveal(g,E)
g.draw();assert g.click((540,295)) and g.state=="ant_base"
g._go("ant_options");g.draw();assert g.click((810,204)) and g.state=="title"
assert {k:v for k,v in g.sv.items() if k!="empire"}==before
g._go("options");g.draw();assert g.click((870,362)) and g.state=="ant_title"
g._go("ant_base")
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
