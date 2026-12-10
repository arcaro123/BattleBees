"""Test all five boss identities, abilities, rewards, repeats, and real screenshots."""
import os,sys,hashlib,random
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, survival_bosses as S, relics as R, guardian_art as A
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
for k in S.ORDER[1:]:
    for row in A.ROWS:
        frames=B.IMG["guardian_"+k+"_"+row]
        assert len(frames)==A.N and len({hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest() for f in frames})>=2,(k,row)
g=B.Game(headless=True);g.start(-1,g.survival_stage());g.save=lambda:None
g.time=1200;g.update_level(B.STEP);assert g.surv_prompt
g.surv_continue()
out=Path("/tmp/battlebees-new-bosses");out.mkdir(exist_ok=True)
for i in range(10):
    key=S.ORDER[i%5]
    g.time=(30+10*i)*60;g.surv_next_guardian=g.time
    before=[(u.x,u.hp) for u in g.cats]
    g.update_level(B.STEP);b=g.surv_guardian
    assert [(u.x,u.hp) for u in g.cats]==before
    assert all(u.entry_push == (u.x,min(u.x,B.CAT_BASE_X+50),.90) for u in g.cats)
    assert b.guardian_key==key and b.d["id"]==S.SPECS[key]["id"]
    b.x=680
    # Actual game render at the normal viewport, not a mockup.
    if i<5:
        g.cats=[]
        for j in range(6):
            u=B.Unit(g.deck[j%len(g.deck)],0);u.x=240+j*47;g.cats.append(u)
        # Direct guardian damage must never trigger automatic knockback.
        u=g.cats[0];pos=u.x;g.hurt(b,u,u.max*.65)
        assert u.x==pos and u.kb_t==0
        u.hp=u.max
        g.draw();pygame.image.save(B.screen,str(out/(key+"-partida.png")))
        if key!="amber":
            g.surv_guardian_windup=.5;g.draw()
            pygame.image.save(B.screen,str(out/(key+"-avis.png")))
            g.surv_guardian_windup=0.
            b.hp=b.max*.15;S.tick(g,b,B.STEP,vars(B));assert b.guardian_phase==S.SPECS[key]["phases"]
            before=[u.x for u in g.cats]
            S.special(g,b,vars(B))
            assert [u.x for u in g.cats]==before and all(u.kb_t==0 for u in g.cats)
            if key=="obsidian":
                assert b.guardian_charge and S.damage_factor(b)==1.35
                for _ in range(38):S.tick(g,b,B.STEP,vars(B))
                assert b.guardian_charge is None and b.x<680
                assert [u.x for u in g.cats]==before and all(u.kb_t==0 for u in g.cats)
            elif key=="void":
                assert b.guardian_veil>0 and b.guardian_summons and S.damage_factor(b)==.15
                assert all(b.x < u.x <= B.ENEMY_BASE_X for u in b.guardian_summons)
            elif key=="forest":
                assert b.guardian_exposed>0 and b.guardian_summons
                assert all(b.x < u.x <= B.ENEMY_BASE_X for u in b.guardian_summons)
                assert S.damage_factor(b)==1.45
            else:
                assert b.d["hover"]==78
                S.special(g,b,vars(B));assert b.d["hover"]==0
    b.hp=0;g.update(B.STEP)
    assert g.surv_guardians==i+1 and g.surv_guardian is None
    assert key in g.sv["relic_bosses"]
    assert g.surv_next_guardian==(40+10*i)*60
    g.cats=[]
# A high-health front line blocks the Obsidian charge even at a large timestep.
g.start(-1,g.survival_stage());g.surv_guardians=1;g.surv_guardian_minute=40
g.start_survival_guardian();b=g.surv_guardian;b.x=700
front=B.Unit(g.deck[0],0);front.x=555;front.hp=front.max=1000000
rear=B.Unit(g.deck[0],0);rear.x=420;rear.hp=rear.max=1000000
g.cats=[rear,front];tower_hp=g.cat_base.hp
S.special(g,b,vars(B));S.tick(g,b,.6,vars(B))
assert b.guardian_charge is None and b.x>=front.x+front.r+b.r-1e-6
assert front.hp<front.max and rear.hp==rear.max and g.cat_base.hp==tower_hp
# Killing the blocking bee still ends the same charge.
b.x=700;front.hp=1;S.special(g,b,vars(B));S.tick(g,b,.6,vars(B))
assert front.hp<=0 and b.guardian_charge is None and b.x>=front.x+front.r+b.r-1e-6
assert rear.hp==rear.max and g.cat_base.hp==tower_hp
assert "eternity" in g.sv["relic_bosses"]
assert len(g.sv["relics"])>0 and len(set(g.sv["relics"]))==len(g.sv["relics"])
pygame.quit()
print("Five bosses, ten consecutive victories, unique mechanics, relics and real captures verified.")
