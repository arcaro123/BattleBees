"""Phase 5/6 regression: Great Hive economy and independent playable ant battle."""
import os,sys,copy,json
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, great_hive as H, empire_expansion as E, ant_battle as A
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True)
assert not H.unlocked(g.sv) and not H.upgrade(g,"honey",1000)
g.sv.update(progress=30,mel=2000000,pollen=1000)
assert not H.upgrade(g,"embassy",1000)
for k in H.ROOMS:
    if k!="embassy":assert H.upgrade(g,k,1000)
assert H.bonus(g.sv,"hp")==.04 and H.bonus(g.sv,"attack")==.03
H.accrue(g.sv,1000+8*3600)
assert H.claim(g,1000+8*3600)==(1000,1)
assert H.claim(g,1000+8*3600)==(0,0)
H.accrue(g.sv,1000+100*3600)
assert H.data(g.sv)["stored_mel"]==3000
assert H.data(g.sv)["stored_amber"]==3
g.sv["progress"]=40
assert H.upgrade(g,"embassy",1000+100*3600)
g.start(30)
assert g.battle_relics["base_hp"]>=.04 and g.battle_relics["income"]>=.025
g._go("base")
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
g._go("great_hive");g.draw();pygame.image.save(B.screen,str(out/"great-hive.png"))
assert len(H.art()["rooms"])==48 and len(H.art()["exteriors"])==5
assert H.exterior_tier(g.sv)==1
g.great_hive_view="exterior";g.draw();pygame.image.save(B.screen,str(out/"great-hive-exterior.png"))
g.great_hive_view="interior"
for lv in (0,5):
    before=dict(H.data(g.sv)["rooms"])
    H.data(g.sv)["rooms"].update({k:lv for k in H.ROOMS})
    for view in ("interior","exterior"):
        g.great_hive_view=view;g.draw()
        pygame.image.save(B.screen,str(out/f"great-hive-{view}-{lv}.png"))
    H.data(g.sv)["rooms"].update(before)
# D8: both languages, every selectable chamber and the actual click callbacks.
g.great_hive_view="interior"
for lang in ("ca","en"):
    B.loc.set_language(lang);g.sv["opts"]["language"]=lang
    for i,k in enumerate(H.ROOMS):
        g.draw()
        x=98+(i%4)*155;y=170+(i//4)*173
        matches=[(r,cb) for r,cb,enabled in g.hits if enabled and r.collidepoint(x,y+89)]
        assert len(matches)==1,(lang,k,matches)
        matches[0][1]()
        assert g.great_hive_selected==k
        labels=B.wrap_text(H.ROOMS[k][lang=="en"],B.FONT_S,136)
        assert len(labels)<=2,(lang,k,labels)
        assert all(B.FONT_S.size(line)[0]<=136 for line in labels)
        g.draw()
        pygame.image.save(B.screen,str(out/f"great-hive-{lang}-{k}.png"))
B.loc.set_language("ca");g.sv["opts"]["language"]="ca"
assert E.enter(g);g._go("ant_campaign");g.draw()
bee=copy.deepcopy({k:v for k,v in g.sv.items() if k!="empire"})
p=E.profile(g)
assert not A.start(g,42,E)
assert A.begin(g,41,E) and g.state=="ant_story"
g.tick_ui(.1);g.draw();pygame.image.save(B.screen,str(out/"ant-story-41.png"))
A.next_line(g,True)
assert g.state=="ant_battle"
b=g.ant_battle
assert b.deploy(0) and not b.deploy(0)
assert b.deploy(1) and b.deploy(2)
b.pause=True;t=b.time;b.advance(.1);assert b.time==t
b.pause=False;b.advance(.1);assert b.time>t
# Play using only legal deployments and powers, without editing HP or resources.
for i in range(24000):
    if i%15==0:
        b.deploy(1);b.deploy(0);b.deploy(2)
        b.command();b.heal()
        if b.wallet<3 and b.food>240:b.expand_wallet()
    b.step(A.STEP)
    if i==900:
        g.draw();pygame.image.save(B.screen,str(out/"ant-battle-41.png"))
    if b.outcome is not None:break
assert b.outcome is True,(b.time,b.hp,b.enemy_hp,b.kills)
A.finish(g,E)
assert g.state=="ant_result" and p["progress"]==1 and p["crystals"]==8 and p["food"]==960
A.finish(g,E);assert p["food"]==960
g.draw();pygame.image.save(B.screen,str(out/"ant-result-41.png"))
A.proceed(g,E);assert g.state=="ant_story"
A.next_line(g,True);assert g.state=="ant_campaign"
assert {k:v for k,v in g.sv.items() if k!="empire"}==bee
# Round-trip both faction profiles and construction state.
saved=json.loads(json.dumps(g.sv));E.normalize(saved);assert saved["empire"]==g.sv["empire"]
E.leave(g);assert g.state=="base" and H.level(g.sv,"embassy")==1
pygame.quit()
print("Great Hive production and upgrades; complete playable Formicaria battle; faction isolation and save round-trip verified.")
