"""Exercise new systems in the actual game engine and capture their real screens."""
import os,sys,copy,random,math
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, hive_expansion as X, localization as L, relics as R
class Fixed:
    def __init__(self,n,rarity="Comuna"):self.n=n;self.rarity=rarity
    def random(self):return self.n
    def choices(self,*a,**kw):return [self.rarity]
    def choice(self,pool):return pool[0]
sv=B.default_save()
assert not sv["relics"] and sv["opts"]["language"] is None
assert R.roll(sv,"enemy",Fixed(.003))==([],0)
assert R.roll(sv,"enemy",Fixed(.001))[0]==["wax"]
assert R.roll(sv,"amber",Fixed(.04))==([],0)
assert R.roll(sv,"amber",Fixed(.034))[0]==["pollen"]
assert R.roll(sv,"royal",Fixed(.099,"Mítica"))[0]==["crown"]
assert R.roll(sv,"boss",Fixed(.999,"Mítica"))[0]==["eternity"]
assert R.roll(sv,"boss",Fixed(.999,"Mítica"))==([],15)
assert sv["relic_dust"]==15
R.migrate(sv);assert "wax" in sv["relics"] and "crown" in sv["relics"]
assert R.upgrade(sv,"wax") and sv["relic_levels"]["wax"]==2
assert R.toggle(sv,"wax") and math.isclose(R.effects(sv)["hp"],.055)
B.IMG=B.HeadlessImg()
g=B.Game(headless=True);g.state="language";g.choose_language("en")
assert g.state=="intro" and g.sv["opts"]["language"]=="en" and "Long ago" in g.story_list()[0][1]
g.choose_language("ca");assert "Fa molt" in g.story_list()[0][1]
g.choose_language("en");assert L.tr("Opcions")=="Settings"
g.sv["intro_done"]=True;g.state="language";g.choose_language("ca");assert g.state=="title"
assert X.unlocked(g.sv,"meadow") and not X.unlocked(g.sv,"citadel")
g.launch_conquest("meadow");assert g.state=="play" and g.stage["conquest"]=="meadow"
p=g.sv["progress"];g.finish(True)
assert g.sv["conquest"]["meadow"]==1 and X.unlocked(g.sv,"coast") and g.sv["progress"]==p
assert "meadow" in g.sv["chronicles"]
before=copy.deepcopy(g.sv);g.finish(True);assert g.sv==before
g.after_result();assert g.state=="conquest"
g.launch_conquest("meadow");assert g.stage["defense"]==90
g.time=89.99;g.update(B.STEP);assert g.state=="win" and g.sv["conquest"]["meadow"]==2
g.launch_conquest("meadow");assert g.stage["defense"]==120
g.finish(False);assert g.sv["conquest"]["meadow"]==2
assert not X.unlocked(g.sv,"citadel")
g.sv["owned"]["giant"]=B.MAX_LV;g.sv["pollen"]=100;g.sv["frag"]=100;g.sv["deck"]=["giant","honey"]
assert X.awaken(g.sv,"giant",B.MAX_LV,g.deck_size)
assert X.deck_used(g.sv)==3
g.sv["deck"]=X.fit_deck(g.sv,["giant","honey","leafcutter","bumble"],3)
assert g.sv["deck"]==["giant","honey"]
g.sv["owned"]["honey"]=5;assert X.gene(g.sv,"honey","shell")
g.start(-1,g.survival_stage());g.wallet=B.WALLET_MAX;g.money=g.max_money
g.spawn_bee(0);assert g.cats and g.cats[-1].d["legend_power"]=="giant"
g.money=g.max_money;g.spawn_bee(1);assert g.cats[-1].d["key"]=="honey" and g.cats[-1].d["hp"]>0
assert math.isclose(X.enhance(g.sv,{"key":"honey","hp":100,"speed":50})["hp"],115)
assert X.job_move(g.sv,"harvest") and sum(g.sv["hive_jobs"].values())==4
assert g.sv["hive_active"] and X.bonuses(g.sv)["income"]>0
old=g.sv["frag"];assert X.research_reward(g.sv,70,True)>0 and g.sv["frag"]>old
X.migrate(g.sv,B.BEE_BY_KEY,g.deck_size)
assert X.deck_used(g.sv)<=g.deck_size
# Render the menus and intro using the real assets and UI functions.
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
out=Path("/tmp/battlebees-expansion");out.mkdir(exist_ok=True)
g=B.Game(headless=True);g.sv["owned"]["giant"]=B.MAX_LV;g.sv["frag"]=100;g.sv["pollen"]=100
g.sv["conquest"]={"meadow":1};g.sv["chronicles"]=["meadow"]
for lang in ("ca","en"):
    L.set_language(lang)
    for state in ("language","title","options","conquest","living_hive","laboratory","legends","chronicles","relics","tutorial"):
        g._go(state);g.draw();pygame.image.save(B.screen,str(out/(lang+"-"+state+".png")))
    g.story_kind="intro";g.intro_i=0;g.intro_t=6.;g.intro_full=True;g._go("intro");g.draw()
    pygame.image.save(B.screen,str(out/(lang+"-story.png")))
L.set_language("ca")
# Repeated holds share immutable sprite surfaces.
frames=B.IMG["titan_walk"]
assert len(frames)==24 and len({id(f) for f in frames})<24
pygame.quit()
print("Expansion: random relic sources, relic upgrades, language/story, conquest capture/defense, legendary slots, lab genes, hive assignments and bilingual screenshots verified.")
