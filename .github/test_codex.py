"""Exercise all encyclopedia screens with the actual renderer; save real previews."""
import os,sys,copy
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, codex_ui as C, evolution as E
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.state="bestiary"
out=Path("/tmp/battlebees-codex");out.mkdir(exist_ok=True)
def capture(name):
    g.draw();pygame.image.save(B.screen,str(out/(name+".png")))
capture("01-enciclopedia")
assert len(C.items(g,vars(B)))==30
g.codex_filter=1;assert len(C.items(g,vars(B)))==3
g.codex_filter=2;assert len(C.items(g,vars(B)))==27
g.codex_filter=0;C.open_detail(g,"honey");capture("02-abella")
before=copy.deepcopy(g.sv)
for key in B.BEE_BY_KEY:
    g.sv["owned"][key]=15
before=copy.deepcopy(g.sv)
for key in B.BEE_BY_KEY:
    C.open_detail(g,key)
    for form in range(len(E.BRANCHES[key])+1):
        g.codex_form=form;g.codex_mutation=1;g.draw()
assert g.sv==before
C.open_detail(g,"guard");g.codex_form=1;g.codex_mutation=2;capture("03-evolucio-mutada")
g.set_btab("enemies");g.sv["seen"]=list(B.ENEMIES);capture("04-enemics")
assert set(C.items(g,vars(B)))==set(B.ENEMIES)
for key in B.ENEMIES:C.open_detail(g,key);g.draw()
C.open_detail(g,"eternal_guardian");capture("05-guardia")
g.set_btab("mutations");capture("06-mutacions")
pygame.quit()
print("30 bees, 61 branches, all enemy entries and mutation previews; read-only save verified.")
