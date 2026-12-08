"""Actual relic menu rendering and deterministic rewards."""
import os,sys,math,copy
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B,relics as R
sv=B.default_save();R.migrate(sv)
assert R.award_survival(sv,1)==["amber"]
assert R.award_survival(sv,1)==[]
assert R.award_survival(sv,5)==["fang","seed","prism","comb"]
R.unlock(sv,"wing")
for k in ("amber","wing","fang"):assert R.toggle(sv,k)
assert not R.toggle(sv,"seed")
assert R.toggle(sv,"wing") and R.toggle(sv,"seed")
assert math.isclose(R.bonus(sv["relic_slots"],"attack"),.07)
B.IMG=B.HeadlessImg()
g=B.Game(headless=True);g.sv.update(relics=sv["relics"],relic_slots=sv["relic_slots"])
g.start(-1,g.survival_stage())
assert math.isclose(g.cat_base.max,g.stage["cat_hp"]*(1+.10*g.hive_lv("hp"))*(1+g.skin_bonus("hp"))*1.10)
assert g.relic_bonus("attack")==.07
g.sv["relic_slots"]=[];assert g.relic_bonus("attack")==.07
g.start(-1,g.survival_stage());assert g.relic_bonus("attack")==0
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g.sv.update(relics=sv["relics"],relic_slots=sv["relic_slots"]);g.state="relics"
out=Path("/tmp/battlebees-relics");out.mkdir(exist_ok=True)
before=copy.deepcopy(g.sv);g.draw();assert g.sv==before
pygame.image.save(B.screen,str(out/"reliquies-equipades.png"))
g.sv["relics"]=[];g.sv["relic_slots"]=[];g.draw()
pygame.image.save(B.screen,str(out/"reliquies-bloquejades.png"))
pygame.quit()
print("Relic rewards, equipment cap, saved ownership, battle snapshot and actual menu validated.")
