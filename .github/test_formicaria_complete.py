"""End-to-end Formicaria feature regression with real Pygame captures."""
import os,sys,copy,json,random,hashlib
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, empire_expansion as E, ant_battle as A, ant_progression as P, empire_world as W
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv["progress"]=40;g._go("base");assert E.enter(g)
p=E.profile(g);bee=copy.deepcopy({k:v for k,v in g.sv.items() if k!="empire"})
out=Path("/tmp/formicaria-complete");out.mkdir(exist_ok=True)
assert not A.begin_survival(g,E)
assert P.open_eggs(p,"royal")==[] and not P.evolve(p,"worker")
assert P.gift(p,"2026-01-01") and not P.gift(p,"2026-01-01")
assert not P.gift(p,"2025-12-31") and P.gift(p,"2026-01-02")
p["food"]=20000;p["crystals"]=500 # test fixture, never gameplay reward
p["pity"]["soil"]=29
before=p["food"];r=P.open_eggs(p,"soil",1,random.Random(1))
assert len(r)==1 and P.RARITY[r[0][0]]=="legend" and r[0][1]=="new" and p["food"]==before-300 and p["pity"]["soil"]==0
p["owned"].update({k:15 for k in P.RARITY if P.RARITY[k]=="legend"});p["pity"]["royal"]=3
before=p["fragments"];r=P.open_eggs(p,"royal",1,random.Random(3));assert P.RARITY[r[0][0]]=="legend" and r[0][1]=="fragment"
assert p["fragments"]==before+1
assert P.evolve(p,"royal") and not P.evolve(p,"royal")
p["fragments"]=9
assert P.mutate(p,"royal","armor") and not P.mutate(p,"royal","armor")
assert P.multipliers(p,"royal")[0]>1.30
assert P.build(p,"fungus",1000) and P.build(p,"mine",1000)
P.accrue(p,1000+3600*10);assert P.collect(p,1000+3600*10)==(400,4)
assert P.collect(p,1000+3600*10)==(0,0)
assert P.build(p,"armory",1000+3600*10) and P.build(p,"training",1000+3600*10)
p["owned"].update({k:15 for k in E.ANTS});p["deck"]=["guard","scout","acid","medic","royal"]
p["progress"]=3
assert A.begin_survival(g,E);b=g.ant_battle
assert b.survival and b.objective=="survive" and b.enemy_hp==10**9
assert b.deploy(0)
old=b.enemy_scale;b.time=300;b.update_survival(.1)
assert b.boss and b.enemy_scale>old
b.boss.hp=0;b.update_survival(.1);assert b.survival_bosses==1
b.speed=4;g.draw();pygame.image.save(B.screen,str(out/"survival.png"))
b.outcome=False;before=p["crystals"];A.finish(g,E)
assert p["crystals"]==before+3 and p["survival"]["runs"]==1
A.finish(g,E);assert p["crystals"]==before+3
assert g.state=="ant_result";A.proceed(g,E);assert g.state=="ant_campaign"
# Exercise actual combat bonuses, not simply display values.
b=A.Battle(p,41,E.ANTS);assert b.maxhp>A.MISSIONS[41]["hp"]
b.food=9999;assert b.deploy(4);u=b.units[-1]
assert u.hp>E.ANTS["royal"][4]*2.4 and u.atk>E.ANTS["royal"][5]*2.4
# Each native variant loads eight frames and distinct appearances.
assert len(E.ANTS)==18 and set(E.ANTS)==set(P.RARITY)==set(A.SPECS)
for k in E.ANTS:
    hashes=[]
    for mode in ("base","evo","armor","force","agility"):
        frames=W.menu_ant(k,mode!="base",mode if mode not in ("base","evo") else None)
        assert len(frames)==8
        hashes.append(hashlib.sha256(pygame.image.tobytes(frames[0],"RGBA")).digest())
        assert len({hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest() for f in frames})>=4,(k,mode)
    assert len(set(hashes))==5,k
# Draw every screen in both languages and exercise real navigation callbacks.
g.ant_egg_results=P.open_eggs(p,"soil",10,random.Random(5))
for lang in ("ca","en"):
    B.loc.set_language(lang);g.sv["opts"]["language"]=lang
    for state in E.STATES:
        g._go(state);g.draw();pygame.image.save(B.screen,str(out/(lang+"-"+state+".png")))
    g._go("ant_base");g.draw();assert g.click((120,80)) and g.state=="ant_campaign"
    g.draw();assert g.click((8+40,516)) and g.state=="ant_base"
    g.draw();assert g.click((470,135)) and g.state=="ant_living"
    g._go("ant_lab")
    for mode in (0,1,2):
        g.ant_lab_tab=mode;g.draw();pygame.image.save(B.screen,str(out/(lang+f"-lab-{mode}.png")))
    g._go("ant_campaign");g.ant_campaign_page=1;g.draw();pygame.image.save(B.screen,str(out/(lang+"-campaign-2.png")))
    for state in ("ant_upgrade","ant_equip","ant_shop","ant_codex"):
        g._go(state)
        for page in (1,2):
            setattr(g,"page_"+state,page);g.draw();pygame.image.save(B.screen,str(out/(lang+"-"+state+f"-{page+1}.png")))
B.loc.set_language(bee["opts"]["language"]);g.sv["opts"]["language"]=bee["opts"]["language"]
assert {k:v for k,v in g.sv.items() if k!="empire"}==bee
saved=json.loads(json.dumps(g.sv));E.normalize(saved);assert saved["empire"]==g.sv["empire"]
E.leave(g);assert g.state=="base";assert E.enter(g)
assert E.profile(g)==p
pygame.quit()
print("Formicaria: 90 animated forms, egg odds and pity, fragments, evolution, mutation, capped production, survival rewards, bilingual UI and save isolation verified.")
