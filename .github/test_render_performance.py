"""Actual rendered load and memory bounds; timing report is host-specific, not browser FPS."""
import os,sys,time,json,copy,random
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame,main as B,evolution_art as A,evolution as E
from render_cache import BoundedCache
cache=BoundedCache(2);cache[1]=1;cache[2]=2;assert cache[1]==1;cache[3]=3;assert 2 not in cache
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
for key,branches in E.BRANCHES.items():
    for bid in (None,*branches):
        for mut in (None,"fer","cui","vel"):
            fr=A.frames(B.IMG,key,bid,mut)
            B.fit(fr[0],100,60)
assert len(A._FORM_ORDER)<=A.FORM_LIMIT
assert len(B._FIT)<=B._FIT.limit
for i in range(1000):B.rendered_text(B.FONT_S,str(i),(255,255,255))
assert len(B._TEXT)==B._TEXT.limit
g=B.Game(headless=True)
deck=["honey","guard","mason","giant","nurse","killer"]
g.sv["owned"]={k:15 for k in deck};g.sv["deck"]=deck
g.sv["evo"]={k:True for k in deck};g.sv["mut"]={k:"cui" for k in deck};g.sv["branches"]={k:next(iter(E.BRANCHES[k])) for k in deck}
g.sv["hive"]={k:10 for k in B.HIVE_BY_ID}
g.start(-1,g.survival_stage());g.headless=False;g.save=lambda:None
g.time=1900;g.surv15_done=g.surv20_done=g.surv30_started=True;g.surv_next_guardian=2400
# Synthetic stress scene, intentionally populate the full allowed battlefield.
for i in range(30):
    d=E.permanent(B.BEE_BY_KEY[deck[i%6]],15,g.sv,B.MUTATIONS,B.EVO_MULT)
    u=B.Unit(d,0);u.x=300+i*9;g.cats.append(u)
for i in range(20):
    g.spawn_enemy("beetle");g.enemies[-1].x=620+i*5
g.set_battle_speed(4)
g.draw();pygame.display.flip()
for _ in range(1000):g.puff(400,200,(120,140,100),8);g.spawn_fx("fx_hit",400,200)
assert len(g.parts)<=480 and len(g.fx)<=160
acc=0.;start=time.perf_counter();before=g.time
for i in range(120):
    acc,advanced=B.advance_battle(g,1/30,acc)
    g.anim+=advanced;g.draw();pygame.display.flip()
elapsed=time.perf_counter()-start
assert abs(g.time-before-16)<.04,(g.time-before,g.state)
assert len(B._VAR)<=B._VAR.limit and len(A._FORM_ORDER)<=A.FORM_LIMIT
out=Path("/tmp/battlebees-final");out.mkdir(exist_ok=True)
pygame.image.save(B.screen,str(out/"stress-x4.png"))
data=dict(rendered_frames=120,simulation_seconds=round(g.time-before,3),host_elapsed_seconds=round(elapsed,3),host_rendered_fps=round(120/elapsed,2),initial_allies=30,initial_enemies=20,cache_forms=len(A._FORM_ORDER),cache_fit=len(B._FIT),cache_variants=len(B._VAR),cache_text=len(B._TEXT))
(out/"rendiment.json").write_text(json.dumps(data,indent=2));print(json.dumps(data))
pygame.quit()
