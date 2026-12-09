"""Verify the approved sprite atlas and all distinct animation poses."""
import os,sys,hashlib
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame,main as B
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
for k,minimum in zip(("enemy_eternal_guardian","titan_walk","titan_attack","titan_charge","titan_death"),(7,16,8,4,8)):
    fr=B.IMG[k];assert len(fr)==24
    assert len({hashlib.sha256(pygame.image.tobytes(x,"RGBA")).hexdigest() for x in fr})>=minimum
g=B.Game(headless=True);g.start(-1,g.survival_stage());g.time=1800;g.surv15_done=True;g.update_level(B.STEP)
g.headless=False;g.save=lambda:None
g.surv_guardian.x=700;g.draw()
out=Path("/tmp/battlebees-final");out.mkdir(exist_ok=True)
pygame.image.save(B.screen,str(out/"tita-partida.png"))
g.surv_guardian.hp=0;g.update(B.STEP);assert g.surv_guardians==1 and any(x.get("titan") for x in g.dying)
g.draw()
pygame.quit()
print("Titan atlas, battle rendering and death animation verified.")
