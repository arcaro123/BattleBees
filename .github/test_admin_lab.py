"""Exercise grouped menus, living hive and isolated admin with real assets."""
import copy,os,sys,math
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, hive_ui as UI, admin_lab as A, hive_expansion as X, localization as L
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv["opts"]["language"]="en";L.set_language("en")
g.sv["frag"]=100;g.sv["mel"]=10000
original=g.sv;before=copy.deepcopy(original)
out=Path("/tmp/battlebees-admin");out.mkdir(exist_ok=True)
for lang in ("ca","en"):
    L.set_language(lang)
    g.sv["owned"]={key:B.MAX_LV for key in B.BEE_BY_KEY}
    g.sv["progress"]=23
    for state in ("base","stages","conquest","chronicles","equip","relics","upgrade","laboratory","living_hive"):
        g._go(state);g.draw()
        pygame.image.save(B.screen,str(out/(lang+"-"+state+".png")))
    g._go("base");g.draw();assert g.click((120,79));assert g.state=="stages"
    g.draw();assert g.click((710,24));assert g.state=="conquest"
    g.draw();assert g.click((710,24));assert g.state=="chronicles"
    g.draw();assert g.click((710,24));assert g.state=="stages"
    g.draw();assert g.click((368,24));assert g.state=="chronicles"
    g._go("base");g.draw();assert g.click((120,186));assert g.state=="equip"
    g.draw();assert g.click((710,24));assert g.state=="relics"
    g.draw();assert g.click((368,24));assert g.state=="equip"
    g._go("relics");g.draw();assert g.click((40,515));assert g.state=="equip"
    g._go("base");g.draw();assert g.click((120,290));assert g.state=="laboratory"
    g.draw();i=getattr(g,"lab_index",0);assert g.click((710,24));assert g.lab_index==(i+1)%len(g.sv["owned"])
    g._go("base");g.draw();assert g.click((770,365));assert g.state=="living_hive"
    g.draw();assert g.click((40,515));assert g.state=="base"
    g._go("legends");assert g.state=="base"
    g.sv["progress"]=24;g._go("base");g.draw()
    assert g.click((98+4*88+40,515));assert g.state=="legends"
    g.draw();pygame.image.save(B.screen,str(out/(lang+"-mythics.png")))
    g._go("upgrade");g.upage=0;g.draw()
    # Nine upgrade cards with separate action rows, then the next page.
    card_actions=[rect for rect,fn,en in g.hits if rect.y in (158,301,444) and rect.w==322]
    assert len(card_actions)==9,len(card_actions)
    assert g.click((229,515));assert g.upage==1
g.sv.clear();g.sv.update(copy.deepcopy(before))
# A non-headless save attempt must also be blocked during admin.
g._go("options");L.set_language("en");g.enter_admin()
assert A.active(g) and L.LANG=="ca" and g.sv is not original
writes=[];real_write=B.write_save;B.write_save=lambda sv:writes.append(copy.deepcopy(sv))
g.headless=False
g.save();assert not writes
g.headless=True
A.max_profile(g,B.__dict__);assert g.sv["mel"]==1000000 and g.sv["progress"]==len(B.STAGES)
assert original==before
for tab in ("abelles","enemics","caps","nivells","millores"):
    g.admin_tab=tab;g.draw();pygame.image.save(B.screen,str(out/("admin-"+tab+".png")))
g.admin_hp=2.;g.admin_atk=3.
A.launch(g,B.__dict__,"arena")
assert g.stage["admin_arena"] and g.state=="play"
g.money=g.max_money;g.spawn_bee(0);assert g.cats
d=B.evolution.permanent(g.deck[0],g.sv["owned"][g.deck[0]["key"]],g.sv,B.MUTATIONS,B.EVO_MULT)
assert g.cats[0].d["atk"]>=d["atk"]*3
g.paused=True;g.draw();pygame.image.save(B.screen,str(out/"admin-combat.png"))
A.live(g,B.__dict__,"recarrega");assert all(x==0 for x in g.cds)
g._go("admin");g.admin_enemy_hp=2.;g.admin_enemy_atk=2.
A.launch(g,B.__dict__,"enemic");assert len(g.enemies)==1
key=A.enemy(g,B.__dict__)
assert math.isclose(g.enemies[0].max,B.ENEMIES[key]["hp"]*g.stage["mult"]*2)
for i,key in enumerate(B.guardians.ORDER):
    g._go("admin");g.admin_boss=i
    A.launch(g,B.__dict__,"guardia")
    assert g.surv_guardian.guardian_key==key
    A.live(g,B.__dict__,"fase");assert g.surv_guardian.hp<=g.surv_guardian.max*.18
    g.update(B.STEP);assert g.state=="play"
    g.draw();pygame.image.save(B.screen,str(out/("admin-guardian-"+key+".png")))
g._go("admin");g.admin_stage=23;A.launch(g,B.__dict__,"nivell")
assert g.stage_i==23 and g.stage["boss"]
g.finish(False);assert g.state=="admin" and original==before
g.exit_admin();assert g.state=="options" and not A.active(g) and L.LANG=="en"
assert g.sv is original and original==before and not writes
g.headless=False;g.save();assert writes==[before]
B.write_save=real_write;pygame.quit()
print("Original menu, header tabs, nine-card workshop, level-24 mythics, bilingual living hive, all five guardian trials, sandbox controls, save isolation and restored language verified.")
