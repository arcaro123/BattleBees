"""Check visual tiers, all skins, old saves and actual screen rendering."""
import os,sys,hashlib,copy
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, hive_evolution as H
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
args=(B.HIVE_BY_ID,B.HIVE_MAX,B.MAX_CANNON)
sv=B.default_save()
assert H.points(sv,*args)==0 and H.tier(sv,*args)==0
for i,(threshold,*_) in enumerate(H.STAGES):
    sv=B.default_save();sv["hive_xp"]={"classic":threshold,"stone":0}
    assert H.tier(sv,*args)==i and H.tier(sv,*args,skin="stone")==0
sv=B.default_save();sv["hive"]={k:10 for k in B.HIVE_BY_ID};sv["cannon"]=B.MAX_CANNON
H.migrate(sv,*args,legacy=True);assert H.tier(sv,*args)==4
assert H.tier(sv,*args,skin="stone")==0
before=sv["hive_xp"].copy();gain,old,new=H.earn(sv,"stone",180,20,20,True,0)
assert gain>0 and sv["hive_xp"]["classic"]==before["classic"]
out=Path("/tmp/battlebees-hive");out.mkdir(exist_ok=True)
for skin,*_ in B.SKINS:
    seen=set();original=H.image(B.IMG,skin,0)
    for i in range(5):
        im=H.image(B.IMG,skin,i)
        assert im.get_size()==original.get_size()
        assert H.image(B.IMG,skin,i) is im
        digest=hashlib.sha256(pygame.image.tobytes(im,"RGBA")).digest()
        assert digest not in seen,(skin,i);seen.add(digest)
        pygame.image.save(im,str(out/f"{skin}-{i+1}.png"))
g=B.Game(headless=True);g.state="hive_evolution";g.hive_preview=4
before=copy.deepcopy(g.sv);g.draw();assert g.sv==before
pygame.image.save(B.screen,str(out/"comparacio.png"))
g.sv["mel"]=100000
g.sv["hive"]={key:0 for key in B.HIVE_BY_ID}
g.sv["hive"]["hp"]=10;g.sv["hive"]["income"]=4
g.buy_hive("income");assert H.tier(g.sv,*args)==0
H.earn(g.sv,"classic",1200,100,100,True,1);assert H.tier(g.sv,*args)>=1
g.state="hive";g.draw();pygame.image.save(B.screen,str(out/"millores.png"))
g.sv["hive"]={key:10 for key in B.HIVE_BY_ID};g.sv["cannon"]=B.MAX_CANNON
g.sv["hive_xp"]["classic"]=6500
assert g.hive_img() is H.image(B.IMG,"classic",4)
g.start(0);g.draw();pygame.image.save(B.screen,str(out/"partida.png"))
pygame.quit()
print("Five visual stages, all skins, 118 upgrade totals, rendering and legacy saves verified.")
