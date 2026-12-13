"""Model, save and real rendering regression for the empire mode."""
import os,sys,copy,json
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import ant_civilization as C
# Surface construction and information are supported for every functional structure.
assert set(C.BUILDINGS)<=set(C.BUILDING_INFO)
assert "quarry" in C.building_catalog("surface") and "quarry" not in C.building_catalog("under")
assert all(k in C.building_catalog("surface") for k in ("lab","nursery","genetics","residence"))
surface=C.defaults();surface["tier"]=2;surface["milestones"]=[0,1,2]
for x,kind in ((6,"nursery"),(5,"lab"),(4,"genetics"),(3,"quarry"),(2,"residence")):
    surface["food"]=1000;surface["stone"]=1000
    before=C.rates(surface);cap=C.capacity(surface)
    assert C.build(surface,x,2,kind)
    if kind=="nursery":assert C.capacity(surface)==cap+8
    if kind=="residence":assert C.capacity(surface)==cap+6
    if kind=="quarry":assert abs(C.rates(surface)[1]-before[1]-1.1)<1e-8
    if kind=="lab":assert abs(C.rates(surface)[2]-before[2]-.75)<1e-8
assert C.normalize(json.loads(json.dumps(surface)))==surface
d=C.defaults()
assert not C.build(d,0,0,"farm") and not C.build(d,0,8,"farm")
assert C.build(d,6,2,"farm") and not C.build(d,6,1,"farm")
def dig(d,x,y):
    assert C.excavate(d,x,y)
    for _ in range(60):
        if d["excavation"] is None:break
        C.step(d,1.)
    assert d["excavation"] is None and d["tiles"][C.key(x,y)]=="tunnel"
assert not C.build(d,5,4,"watch")
assert C.excavate(d,5,4) and not C.excavate(d,7,5)
assert not C.build(d,5,4,"watch")
C.advance_excavation(d,.5)
assert C.normalize(json.loads(json.dumps(d)))==d
while d["excavation"]:C.advance_excavation(d,1.)
dig(d,4,4)
assert C.build(d,4,4,"watch")
assert not C.remove(d,5,4) and C.remove(d,4,4)
assert d["tiles"]["4,4"]=="tunnel"
assert C.dig_duration(5,4)<12
rock=next((x,y) for y in range(3,5) for x in range(C.W) if C.terrain(x,y)=="rock" and C.dig_site(d,x,y))
stone=d["stone"];assert C.excavate(d,*rock)
assert d["excavation"]["total"]==12
while d["excavation"]:C.advance_excavation(d,1.)
assert d["stone"]==min(C.limits(d)[1],stone+12)
assert not C.excavate(d,*rock)
assert C.normalize(json.loads(json.dumps(d)))==d
assert sum(d["roles"].values())==d["population"]
assert C.transfer(d,"guard",1)
for _ in range(100):C.step(d,.5)
assert d["population"]>10 and d["science"]>0
# Controlled fixtures test one encounter yields one nonduplicable genetic individual.
q=C.defaults();q["tier"]=2;q["milestones"]=[0,1,2];q["food"]=200;q["stone"]=150
dig(q,7,5)
assert C.build(q,7,5,"genetics")
q["raid"]={"kind":"bird","power":105,"hp":.01,"elapsed":1}
C.step(q,.5)
assert len(q["samples"])==1 and q["samples"][0]["source"]=="bird"
sid=q["samples"][0]["id"]
assert C.hatch(q,sid) and not C.hatch(q,sid)
a=q["hybrids"][0];assert a["traits"]==["wings","vision","agility"]
assert q["population"]==11 and sum(q["roles"].values())+len(q["hybrids"])==q["population"]
assert C.assign_hybrid(q,a["id"],"guard")
assert C.workers(q,"guard")>q["roles"]["guard"]+1
assert C.normalize(json.loads(json.dumps(q)))==q
# Humans never produce samples; the story resolves by recognition and dialogue.
q["tier"]=4;q["milestones"]=[0,1,2,3,4];q["food"]=240;q["stone"]=200;q["science"]=400
assert C.build(q,6,2,"embassy")
for i in range(3):
    q["raid"]={"kind":"human","power":260,"hp":.01,"elapsed":1}
    C.step(q,.5);assert len(q["samples"])==0 and C.contact(q)
assert q["ending"] and q["milestones"][-1]==5 and not C.contact(q)
assert C.normalize(json.loads(json.dumps(q)))==q
# Autonomous natural progression audit. No free resources or forced raid outcomes.
bot=C.defaults()
for sec in range(12000):
    if sec%5==0:
        if bot["tier"]>=1:bot["auto"]=True
        def add(kind):
            for y in range(2,C.H):
                for x in range(C.W):
                    if C.build(bot,x,y,kind):return True
            layer=C.BUILDINGS[kind][3]
            if layer!="surface" and not bot["excavation"] and bot["tier"]>=C.BUILDINGS[kind][2]:
                f,s,*_=C.BUILDINGS[kind]
                if bot["food"]>=f+5 and bot["stone"]>=s:
                    for y in range(3,C.H):
                        for x in range(C.W):
                            if C.excavate(bot,x,y):return True
            return False
        for kind,target in (("store",2),("farm",3),("workshop",2),("nursery",3),("watch",10),("lab",3),("genetics",1),("school",2),("embassy",1)):
            if C.count(bot,kind)<target:add(kind)
        if bot["tier"]>=2 and bot["samples"]:C.hatch(bot,bot["samples"][0]["id"])
        if bot["integrity"]<80:C.repair(bot)
        C.research(bot)
        C.contact(bot)
    C.step(bot,1)
    if bot["ending"]:break
print("CIVILIZATION_AUDIT "+json.dumps(dict(seconds=sec+1,tier=bot["tier"],population=bot["population"],wins=bot["wins"],raids=bot["raids"],hybrids=len(bot["hybrids"]),human_contacts=bot["trust"],ending=bot["ending"],tiles=len(bot["tiles"])),separators=(",",":")),flush=True)
assert bot["ending"],bot
# Test in actual Pygame game with live callbacks and captures.
import pygame, main as B, empire_expansion as E, ant_battle as A, ant_civilization_ui as UI
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv["progress"]=40;g._go("base");assert E.enter(g)
p=E.profile(g)
for progress in range(15):
    p["progress"]=progress
    assert not C.unlocked(p) and not UI.open_mode(g,E)
    assert not any(phase.startswith("civil:") for _,phase in A.replay_sequence(p))
# An existing empire remains saved but inaccessible before completion.
p["civilization"]=copy.deepcopy(bot);p["progress"]=14
saved_locked=copy.deepcopy(g.sv);E.normalize(saved_locked)
assert saved_locked["empire"]["ants"]["civilization"]==p["civilization"]
assert not UI.open_mode(g,E)
p["civilization"]=None
p["progress"]=15
assert C.unlocked(p) and UI.open_mode(g,E)
assert g.state=="ant_civilization"
out=Path("/tmp/formicaria-complete");out.mkdir(exist_ok=True)
g.draw();pygame.image.save(B.screen,str(out/"civilization-start.png"))
assert C.excavate(p["civilization"],5,4)
C.advance_excavation(p["civilization"],1.)
g.draw();pygame.image.save(B.screen,str(out/"civilization-excavation.png"))
p["civilization"]=copy.deepcopy(bot)
for tab in ("build","people","genes","era"):
    g.civil_tab=tab;g.civil_page=0
    g.draw();pygame.image.save(B.screen,str(out/("civilization-"+tab+".png")))
    assert g.state=="ant_civilization"
# Capture actual surface catalog, new building art, and a selected room description.
original=p["civilization"];p["civilization"]=copy.deepcopy(surface)
g.civil_tab="build";g.civil_layer="surface";g.civil_page=3;g.civil_selected="quarry";g.civil_inspected=None
g.draw();pygame.image.save(B.screen,str(out/"civilization-surface.png"))
g.civil_selected="inspect";g.civil_inspected=(4,2)
g.draw();pygame.image.save(B.screen,str(out/"civilization-inspect.png"))
p["civilization"]=original
saved=copy.deepcopy(g.sv);E.normalize(saved)
assert saved["empire"]["ants"]["civilization"]==p["civilization"]
scenes=A.replay_sequence(p);assert (55,"civil:5") in scenes and all(lv<=55 for lv,_ in scenes)
clock=p["civilization"]["clock"];UI.close(g);UI.tick(g,1,E);assert p["civilization"]["clock"]==clock
pygame.quit()
print("Civilization progression, genetic uniqueness, rendering, and save tests passed.",flush=True)
