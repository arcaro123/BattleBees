"""Test actual expansion dialogue, collection, sprites, and combat skill behaviour."""
import os,sys,hashlib
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, empire_bees as E, empire_story as S
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True)
for key in B.empire_fx.COLORS:
    frames=B.IMG["fx_empire_"+key]
    assert len(frames)==8 and len({hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest() for f in frames})==8
for key in ("emerald","magnetic","celestial"):assert B.IMG["proj_empire_"+key].get_size()==(28,16)
assert len(B.BEE_UNITS)==30 and len(B.BEE_BY_KEY)==30
assert set(S.BY_LEVEL)==set(range(31,51))
for level in S.BY_LEVEL:
    for phase in ("before","after"):
        ca,sp=S.scene(level,phase);en,esp=S.scene(level,phase,True)
        assert len(ca)==len(en)==len(sp)==len(esp)>0
        assert all(ca) and all(en) and ca!=en
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
for key in E.DATA:
    d=B.BEE_BY_KEY[key]
    assert not E.available(g.sv,d)
    frames=B.IMG["ally_"+key]
    assert len(frames)==8
    assert len({hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest() for f in frames})>=6
    assert pygame.image.tobytes(frames[0],"RGBA")!=pygame.image.tobytes(B.evolution_art.frames(B.IMG,key,None,"cui")[0],"RGBA")
g.sv["progress"]=30
assert all(E.available(g.sv,B.BEE_BY_KEY[k]) for k in E.DATA)
g.sv["owned"].update({k:15 for k in E.DATA})
g.sv["deck"]=["resin","scout","emerald","shadow","alchemist"]
for lang in ("ca","en"):
    B.loc.set_language(lang);g.sv["opts"]["language"]=lang
    # Capture the actual campaign location, not the generic cave placeholder.
    for level in range(31,41):
        bg=B.STAGES[level-1]["bg"]
        for phase in ("before","after"):
            S.start(g,level,phase,lambda:None,bg)
            assert g.dlg["bg"]==bg
            for line in g.dlg["lines"]:
                wrapped=B.wrap_text(line,B.FONT_M,576)
                assert len(wrapped)<=4,(lang,level,phase,line)
                assert all(B.FONT_M.size(w)[0]<=576 for w in wrapped)
            g.dlg["full"]=True;g.draw()
            suffix="" if phase=="before" else "-after"
            pygame.image.save(B.screen,str(out/(lang+f"-story-{level}"+suffix+".png")))
    g._go("upgrade");g.upage=1;g.draw()
    pygame.image.save(B.screen,str(out/(lang+"-new-bees.png")))
B.loc.set_language("ca");g.sv["opts"]["language"]="ca"
g.start(30)
def ally(k,x):
    u=B.Unit(dict(B.BEE_BY_KEY[k]),0);u.x=x;g.cats.append(u);return u
def enemy(x):
    g.spawn_enemy("ant");u=g.enemies[-1];u.x=x;u.max=u.hp=10000;return u
def reset():
    g.cats=[];g.enemies=[];g.shots=[];g.fx=[];g.dmg_by={}
def capture_fx(key):
    assert any(f["name"]=="fx_empire_"+key for f in g.fx),key
    g.draw();pygame.image.save(B.screen,str(out/("ability-"+key+".png")))
def impact():
    shots=list(g.shots);g.shots.clear()
    for shot in shots:shot["cb"]()
reset();u=ally("resin",200);v=ally("honey",230);w=ally("honey",250)
E.tick(g,u,.1,vars(B));assert v.branch_shield==3 and w.branch_shield==3
capture_fx("resin")
reset();u=ally("scout",200);v=enemy(240);g.do_attack(u,v);assert v.empire_mark==4
assert abs(E.damage(g,u,v,100)-112)<1e-6
capture_fx("mark")
reset();u=ally("emerald",200);vs=[enemy(x) for x in (350,380,420,450)];g.do_attack(u,vs[0]);impact()
assert all(v.hp<v.max for v in vs[:3]) and vs[3].hp==vs[3].max
capture_fx("emerald")
reset();u=ally("shadow",200);v=enemy(240);assert E.damage(g,v,u,100)==0 and E.damage(g,v,u,100)==100
capture_fx("shadow")
reset();u=ally("alchemist",200);v=ally("honey",220);w=ally("honey",240)
E.tick(g,u,.1,vars(B));assert v.empire_buff==5 and w.empire_buff==5
capture_fx("alchemy")
reset();u=ally("magnetic",200);v=enemy(320);w=enemy(380);g.do_attack(u,v);impact();assert w.x<380 and w.slow_t==2
capture_fx("magnetic")
reset();u=ally("bastion",350);v=ally("honey",300);w=ally("honey",280);z=ally("honey",260);e=enemy(410)
assert E.damage(g,e,v,100)==80 and E.damage(g,e,w,100)==80 and E.damage(g,e,z,100)==100
capture_fx("bastion")
reset();u=ally("empress",300);E.tick(g,u,.1,vars(B));assert len(g.cats)==3
assert all(a.x<u.x and a.empire_life==10 for a in g.cats[1:])
capture_fx("imperial")
E.tick(g,g.cats[1],11,vars(B));assert g.cats[1].hp==0
reset();u=ally("obsidian",300);v=enemy(350);E.damage(g,v,u,u.max*.2)
E.tick(g,u,.1,vars(B));assert v.hp<v.max and u.empire_charge==0
capture_fx("obsidian")
reset();u=ally("celestial",200);v=enemy(350)
hp=v.hp;g.do_attack(u,v);impact();a=hp-v.hp
hp=v.hp;g.do_attack(u,v);impact();b=hp-v.hp
assert b>a
capture_fx("celestial")
# All species can render in the actual battle and run through simulation.
for k in E.DATA:
    g.sv["deck"]=[k];g.start(30);g.money=100000;g.spawn_bee(0);assert g.cats
    g.cats[0].x=320
    for _ in range(60):g.update(B.STEP)
    g.draw();pygame.image.save(B.screen,str(out/(k+"-combat.png")))
pygame.quit()
print("20 bilingual story scenes, 30 species, 10 unique skill behaviours, native animations and real captures verified.")
