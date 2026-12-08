"""Run four encounters and capture actual Pygame battle screens."""
import os,sys
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, survival_bosses as S
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
out=Path("/tmp/battlebees-new-bosses");out.mkdir(exist_ok=True)
g=B.Game(headless=True);g.start(-1,g.survival_stage());g.headless=False;g.save=lambda:None
g.surv15_done=g.surv20_done=g.surv30_started=True
for i,key in enumerate(S.ORDER):
    g.surv_guardians=i;g.surv_guardian_minute=30+i*10;g.time=60*g.surv_guardian_minute
    g.start_survival_guardian();boss=g.surv_guardian;assert boss.d["id"]==key
    boss.x=700
    g.cats=[]
    for j in range(6):
        u=B.Unit(g.deck[0],0);u.x=530+j*12;g.cats.append(u)
    g.surv_guardian_windup=S.SPECS[key]["windup"]*.5
    g.draw();pygame.image.save(B.screen,str(out/(key+".png")))
    old=sum(u.hp for u in g.cats)
    g.surv_guardian_windup=.001;g.update_survival_guardian(B.STEP)
    assert sum(u.hp for u in g.cats)<old,key
    boss.hp=boss.max*.25;g.update_survival_guardian(B.STEP)
    assert g.surv_guardian_phase==3
    if key=="silk_matriarch":assert any(u.slow_t>0 for u in g.cats)
    boss.hp=0;g.update(B.STEP)
    assert g.surv_guardian is None and g.surv_guardians==i+1
pygame.quit()
print("Four guardian encounters, special attacks and real rendered captures.")
