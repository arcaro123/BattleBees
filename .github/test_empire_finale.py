"""Phase 7/8: full imperial campaign, boss mechanics, scenes and adaptive themes."""
import os,sys,copy,json,hashlib,array
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, empire_expansion as E, ant_battle as A, empire_finale as F
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv["progress"]=40;g._go("base");assert E.enter(g)
p=E.profile(g)
assert set(A.MISSIONS)==set(range(41,56))
assert not A.start(g,42,E)
# Test a developed colony through all levels, using legal deployment, commands and upgrades.
p["owned"].update({k:15 for k in E.ANTS});p["deck"]=["guard","scout","acid","medic","royal"]
p["research"]={k:3 for k in E.TECH};p["rooms"]={k:5 for k in E.ROOMS}
bee=copy.deepcopy({k:v for k,v in g.sv.items() if k!="empire"})
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
hashes=set()
for lv in range(41,51):
    bg=F.scenery(lv);assert bg.get_size()==(1080,540)
    hashes.add(hashlib.sha256(pygame.image.tobytes(bg,"RGB")).digest())
    assert A.begin(g,lv,E) and g.state=="ant_story"
    g.ant_story["t"]=100;g.draw()
    pygame.image.save(B.screen,str(out/f"story-{lv}.png"))
    A.next_line(g,True);assert g.state=="ant_battle"
    b=g.ant_battle
    for i in range(45000):
        if i%15==0:
            for j in (0,4,2,1,3):b.deploy(j)
            b.command();b.heal()
            if b.wallet<4 and b.food>220:b.expand_wallet()
        b.step(A.STEP)
        if i==600 or b.boss and b.boss_phase>1 and not getattr(b,"captured_phase",False):
            if b.boss and b.boss_phase>1:b.captured_phase=True
            g.draw();pygame.image.save(B.screen,str(out/f"battle-{lv}.png"))
        if b.outcome is not None:break
    assert b.outcome is True,(lv,b.time,b.hp,b.enemy_hp,b.kills,b.boss and b.boss.hp)
    if lv in F.BOSSES:assert b.boss is not None and b.boss.hp<=0
    A.finish(g,E);assert p["progress"]==lv-40 and g.state=="ant_result"
    g.draw();pygame.image.save(B.screen,str(out/f"result-{lv}.png"))
    A.proceed(g,E);assert g.state=="ant_story";A.next_line(g,True);assert g.state=="ant_campaign"
assert len(hashes)==10 and p["progress"]==10
assert {k:v for k,v in g.sv.items() if k!="empire"}==bee
assert p["stats"]["wins"]==10
saved=json.loads(json.dumps(g.sv));E.normalize(saved);assert saved["empire"]==g.sv["empire"]
# Force phase thresholds in separate mechanics checks, never in the complete run above.
for lv,phases in ((45,3),(50,5)):
    b=A.Battle(p,lv,E.ANTS);b.time=40;b.update_objective(.01)
    assert b.boss is not None and b.boss_phase==1
    assert b.boss.hp>0
    for phase in range(2,phases+1):
        b.boss.hp=b.boss.maxhp*(1-(phase-1)/phases-.01)
        b.update_objective(.01);assert b.boss_phase==phase
    b.enemy_hp=1;u=A.Unit("worker",0,900,100,100,500,40,20,1,15);b.attack(u,None)
    assert b.enemy_hp==1 and b.outcome is None
    b.boss.hp=0;b.attack(u,None);assert b.enemy_hp==0
    g.ant_battle=b;g._go("ant_battle");assert B.music_for_game(g)==F.music(lv,phases)
    frames=[F.boss_frame(F.BOSSES[lv][0],i,phases,A.surface(vars(B),F.BOSSES[lv][0],i)) for i in range(8)]
    assert len({hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest() for f in frames})>=4
# Verify the actual runtime renderer for every approved enemy and boss.
import ant_enemy_art as art
for key in art.DESIGNS:
    assert art.has_approved(key),key
    frames=[art.frame(key,i) for i in range(8)]
    assert len({hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest() for f in frames})>=4,key
    assert all(f.get_bounding_rect().width>0 for f in frames),key
for key,phases,_ in F.BOSSES.values():
    frames=[art.boss_frame(key,i,phases) for i in range(8)]
    assert len({hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest() for f in frames})>=4,key
# Original music files are non-silent, distinct, and valid PCM.
names=("empire_rebellion","empire_alliance","empire_queen","empire_queen_final","empire_origin","empire_origin_final")
music=set()
for name in names:
    raw=B.make_music(name);a=array.array("h");a.frombytes(raw)
    assert len(a)>10000 and 100<max(abs(v) for v in a)<=30000
    music.add(hashlib.sha256(raw).digest())
assert len(music)==6
pygame.quit()
print("Ten complete legal campaign wins, phase thresholds, original art and six distinct music tracks verified.")
