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
g.sv["progress"]=30;g._go("base")
before=copy.deepcopy({k:v for k,v in g.sv.items() if k!="empire"})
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
