"""Exercise grouped menus and living hive; verify the admin mode is absent."""
import copy,os,sys,math
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, hive_ui as UI, hive_expansion as X, localization as L
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv["opts"]["language"]="en";L.set_language("en")
g.sv["frag"]=100;g.sv["mel"]=10000
original=g.sv;before=copy.deepcopy(original)
out=Path("/tmp/battlebees-admin");out.mkdir(exist_ok=True)
for lang in ("ca","en"):
    L.set_language(lang)
    g.sv["owned"]={key:B.MAX_LV for key in B.BEE_BY_KEY}
    g.sv["progress"]=23
    for state in ("base","stages","conquest","chronicles","equip","relics","upgrade","laboratory","living_hive"):
        g._go(state);g.draw()
        pygame.image.save(B.screen,str(out/(lang+"-"+state+".png")))
    g._go("base");g.draw();assert g.click((120,79));assert g.state=="stages"
    g.draw();assert g.click((710,24));assert g.state=="conquest"
    g.draw();assert g.click((710,24));assert g.state=="chronicles"
    g.draw();assert g.click((710,24));assert g.state=="stages"
    g.draw();assert g.click((368,24));assert g.state=="chronicles"
    g._go("base");g.draw();assert g.click((120,186));assert g.state=="equip"
    g.draw();assert g.click((710,24));assert g.state=="relics"
    g.draw();assert g.click((368,24));assert g.state=="equip"
    g._go("relics");g.draw();assert g.click((40,515));assert g.state=="equip"
    g._go("base");g.draw();assert g.click((120,290));assert g.state=="laboratory"
    g.draw();i=getattr(g,"lab_index",0);assert g.click((710,24));assert g.lab_index==(i+1)%len(g.sv["owned"])
    g._go("base");g.draw();assert g.click((760,350));assert g.state=="base" # locked until level 30
    g.sv["progress"]=30;g.draw();assert g.click((760,350));assert g.state=="great_hive"
    g.draw();assert g.click((40,515));assert g.state=="base"
    g.sv["progress"]=23
    g._go("legends");assert g.state=="base"
    g.sv["progress"]=24;g._go("base");g.draw()
    assert g.click((98+4*88+40,515));assert g.state=="legends"
    g.draw();pygame.image.save(B.screen,str(out/(lang+"-mythics.png")))
    g._go("upgrade");g.upage=0;g.draw()
    # Nine upgrade cards with separate action rows, then the next page.
    card_actions=[rect for rect,fn,en in g.hits if rect.y in (158,301,444) and rect.w==322]
    assert len(card_actions)==9,len(card_actions)
    assert g.click((229,515));assert g.upage==1
g.sv.clear();g.sv.update(copy.deepcopy(before))
# The removed admin mode must not be reachable from options or packaged as a module.
g._go("options");g.draw()
assert not hasattr(g,"enter_admin") and not hasattr(g,"draw_admin") and not hasattr(g,"exit_admin")
assert not (Path(B.__file__).parent/"admin_lab.py").exists()
writes=[];real_write=B.write_save;B.write_save=lambda sv:writes.append(copy.deepcopy(sv))
g.headless=False;g.save();assert writes==[before]
B.write_save=real_write;pygame.quit()
print("Original menu, grouped tabs, bilingual Great Hive access, normal saving and removed admin mode verified.")
