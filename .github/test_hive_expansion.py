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
g.sv["owned"]["giant"]=B.MAX_LV;g.sv["pollen"]=200;g.sv["frag"]=250;g.sv["deck"]=["giant","honey"]
assert not X.awaken(g.sv,"giant",B.MAX_LV,g.deck_size)
g.sv["relic_bosses"]=["amber"];g.sv["conquest"]["mine"]=3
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
# Second-pass expansion: mastery, traits, map objectives, room capacity and research.
g=B.Game(headless=True)
sv=g.sv;sv["owned"]["giant"]=B.MAX_LV;sv["deck"]=["giant","honey"]
sv["frag"]=600;sv["pollen"]=300;sv["mel"]=10000
assert not X.awaken(sv,"giant",B.MAX_LV,g.deck_size)
sv["relic_bosses"]=["amber"];sv["conquest"]={"mine":3}
assert X.awaken(sv,"giant",B.MAX_LV,g.deck_size)
assert not X.choose_path(sv,"giant",0)
assert X.train_legend(sv,"giant") and X.choose_path(sv,"giant",0)
assert X.train_legend(sv,"giant") and not X.train_legend(sv,"giant")
assert X.legend_level(sv,"giant")==3
assert X.enhance(sv,dict(B.BEE_BY_KEY["giant"]))["legend_resist"]==.12
assert X.choose_path(sv,"giant",1)
assert X.enhance(sv,dict(B.BEE_BY_KEY["giant"]))["legend_path"]==1
assert X.upgrade_room(sv,"study") and X.workers(sv)==5 and sum(sv["hive_jobs"].values())==5
assert X.transfer_worker(sv,"harvest","study") and sum(sv["hive_jobs"].values())==5
assert X.upgrade_room(sv,"guard") and X.workers(sv)==6
assert X.research_gene(sv,"fury") and X.research_gene(sv,"fury") and not X.research_gene(sv,"fury")
sv["owned"]["honey"]=5;assert X.gene(sv,"honey","fury")
assert math.isclose(X.enhance(sv,dict(B.BEE_BY_KEY["honey"]))["atkcd"],B.BEE_BY_KEY["honey"]["atkcd"]*.84)
assert len(X.TERRITORIES)==9 and len(X.CHAPTERS)==9
sv["conquest"]={"meadow":3,"mine":1}
before=(sv["frag"],sv["pollen"])
assert X.claim_territory(sv,"meadow") and not X.claim_territory(sv,"meadow")
assert (sv["frag"],sv["pollen"])==(before[0]+24,before[1]+8)
assert X.unlocked(sv,"grove") and not X.unlocked(sv,"sanctuary")
g.launch_conquest("mine");assert g.stage["hunt_goal"]==24
g.kills=24;g.update(B.STEP);assert g.state=="win" and sv["conquest"]["mine"]==2
g.launch_conquest("mine");g.time=g.stage["defense"];g.update(B.STEP);assert g.state=="lose" and sv["conquest"]["mine"]==2
sv["chronicles"]=["meadow"];g.start_chapter("meadow")
assert g.state=="dialogue" and len(g.dlg["lines"])==3 and g.dlg["speakers"][1]=="Melissa"
g.dlg_finish();assert g.state=="chronicles" and sv["chronicle_read"]==["meadow"]
X.migrate(sv,B.BEE_BY_KEY,g.deck_size)
assert X.workers(sv)==6 and sum(sv["hive_jobs"].values())==6 and X.legend_level(sv,"giant")==3
sv["relics"]=["wax","shell","root","crown"];sv["relic_equip"]=["wax","shell","root"];sv["relic_levels"]={"wax":3,"shell":1,"root":1,"crown":5}
assert math.isclose(R.effects(sv)["base_hp"],.19)
assert math.isclose(R.effects(sv)["regen"],.0017)
assert R.piece_effects("crown",5)["free_interval"]==2
sv["relic_equip"]=["crown"];g.start(-1,g.survival_stage());g.relic_deployments=8;assert g.bee_price(g.deck[0])==0
# Distinct mythic trials: materials alone, boss alone, and lower control never suffice.
for key,(boss,land,rank,pol,frag,_,_) in X.MYTHIC_TRIALS.items():
    save=B.default_save();save["owned"][key]=B.MAX_LV
    save["pollen"]=pol;save["frag"]=frag
    assert X.rarity(save,key,"legend")=="legend"
    assert not X.can_awaken(save,key,B.MAX_LV,5)
    save["relic_bosses"]=[boss];save["conquest"]={land:2}
    assert not X.awaken(save,key,B.MAX_LV,5)
    save["conquest"][land]=3
    assert X.can_awaken(save,key,B.MAX_LV,5)
    assert X.awaken(save,key,B.MAX_LV,5)
    assert save["pollen"]==0 and save["frag"]==0
    assert X.rarity(save,key,"legend")=="mythic" and X.weight(save,key)==2
    assert not X.awaken(save,key,B.MAX_LV,5)
    assert B.BEE_BY_KEY[key]["rarity"]=="legend"
# Royal healing: exactly two lowest HP percentages, no self, dead or full targets.
from types import SimpleNamespace as NS
def bee(hp,maximum,x=0):
    return NS(hp=hp,max=maximum,x=x,y=200,side=0,d={"hover":20})
class HealProbe:
    def __init__(self,cats):self.cats=cats;self.cat_base=NS(hp=50,max=100)
    def allies_of(self,u):return self.cats
    def deal(self,*a,**kw):pass
    def splash(self,*a,**kw):pass
    def spawn_fx(self,*a,**kw):pass
queen=bee(10,100);low=bee(100,1000);second=bee(20,100);third=bee(30,100);full=bee(100,100);dead=bee(0,100);far=bee(1,100,150)
probe=HealProbe([queen,third,full,dead,second,low,far])
B._a_royal(probe,queen,third,True,0,200)
assert (low.hp,second.hp,third.hp,queen.hp,full.hp,dead.hp,far.hp)==(160,26,30,10,100,0,1)
# The mythic third strike may reach farther, but must never heal a third ally.
queen.d.update(legend_power="queen",legend_level=1,legend_path=1)
queen.legend_hits=2
low.hp=100;second.hp=20
B._a_royal(probe,queen,third,True,0,200)
X.after_attack(probe,queen,third)
assert math.isclose(low.hp,230) and math.isclose(far.hp,8)
assert (second.hp,third.hp,queen.hp,dead.hp)==(20,30,10,0)
# Catalogues and quests must be translated before rendering and wrapping.
L.set_language("en")
for bee in B.BEE_UNITS:
    assert L.tr(bee["name"])!=bee["name"],bee["name"]
    assert L.tr(bee["desc"])!=bee["desc"],bee["desc"]
for mission in B.MISSIONS+B.DAILY_POOL+B.WEEKLY_POOL:
    assert L.tr(mission["text"])!=mission["text"],mission["text"]
for stage in B.STAGES:
    assert L.tr(stage["name"])!=stage["name"],stage["name"]
for bee,branches in B.evolution.BRANCHES.items():
    for spec in branches.values():
        for field in ("skill","limit"):
            assert L.tr(spec[field])!=spec[field],(bee,field,spec[field])
for event in B.EVENT_GOALS.values():
    assert L.tr(event[0])!=event[0],event
assert L.tr("Premi: 300 mel + 5 pol·len")=="Reward: 300 honey + 5 pollen"
assert L.tr("Llegendària · Suport")=="Legendary · Support"
assert L.tr("Diàries (3)")=="Daily (3)"
L.set_language("ca")
assert L.tr("Derrota 60 enemics")=="Derrota 60 enemics"

# Render the menus and intro using the real assets and UI functions.
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
out=Path("/tmp/battlebees-expansion");out.mkdir(exist_ok=True)
g=B.Game(headless=True);g.sv["owned"]["giant"]=B.MAX_LV;g.sv["frag"]=500;g.sv["pollen"]=300;g.sv["mel"]=10000
g.sv["relic_bosses"]=["amber"];g.sv["conquest"]={"mine":3}
assert X.awaken(g.sv,"giant",B.MAX_LV,g.deck_size);assert X.train_legend(g.sv,"giant");assert X.choose_path(g.sv,"giant",0)
assert X.upgrade_room(g.sv,"study");assert X.research_gene(g.sv,"shell")
g.sv["relics"]=["wax","shell","root"];g.sv["relic_equip"]=["wax","shell","root"];g.sv["relic_levels"]={"wax":3,"shell":1,"root":1}
g.sv["conquest"]={"meadow":1};g.sv["chronicles"]=["meadow"];g.sv["progress"]=24
for lang in ("ca","en"):
    L.set_language(lang)
    for state in ("language","title","options","stages","conquest","living_hive","laboratory","legends","equip","upgrade","chronicles","relics","missions","bestiary","shop","news","hive","tutorial"):
        g._go(state);g.draw();pygame.image.save(B.screen,str(out/(lang+"-"+state+".png")))
    for tab in ("daily","weekly","hist"):
        g._go("missions");g.mtab=tab;g.draw()
        pygame.image.save(B.screen,str(out/(lang+"-missions-"+tab+".png")))
    g._go("bestiary");g.btab="bees";g.codex_detail="honey";g.codex_form=0;g.codex_mutation=0;g.draw()
    pygame.image.save(B.screen,str(out/(lang+"-bee-description.png")))
    g.open_relic_detail("wax");g.draw();pygame.image.save(B.screen,str(out/(lang+"-relic-detail.png")))
    g.start_chapter("meadow");g.dlg["i"]=1;g.dlg["full"]=True;g.draw();pygame.image.save(B.screen,str(out/(lang+"-chapter.png")))
    g.story_kind="intro";g.intro_i=0;g.intro_t=6.;g.intro_full=True;g._go("intro");g.draw()
    pygame.image.save(B.screen,str(out/(lang+"-story.png")))
# All three amber balls record the exact shard award without changing the loot rolls.
assert B.AMBER_ORDER==(0,2,1)
assert dict(B.CAPSULES[2]["odds"])=={"common":.45,"rare":.50,"legend":.05}
assert dict(B.CAPSULES[1]["odds"])=={"common":.15,"rare":.30,"legend":.55}
assert B.default_save()["pity"]=={"0":0,"1":0,"2":0}
g.sv["mel"]=300000;g.sv["pollen"]=100
# A max-level duplicate grants 150 honey; include that legitimate random reward.
before=(g.sv["mel"],g.sv["pollen"])
g.open_capsules(2,1,"mel")
assert (g.sv["mel"],g.sv["pollen"])==(before[0]-B.CAPSULES[2]["alternate"][1]+150*(g.cap["res"]=="max"),before[1])
before=(g.sv["mel"],g.sv["pollen"])
g.open_capsules(2,1,"pollen")
assert (g.sv["mel"],g.sv["pollen"])==(before[0]+150*(g.cap["res"]=="max"),before[1]-B.CAPSULES[2]["cost"][1])
before=(g.sv["mel"],g.sv["pollen"])
previous_cap=g.cap
g.open_capsules(1,1,"mel")
assert (g.sv["mel"],g.sv["pollen"])==before and g.cap is previous_cap
g.open_capsules(1,1)
assert (g.sv["mel"],g.sv["pollen"])==(before[0]+150*(g.cap["res"]=="max"),before[1]-B.CAPSULES[1]["cost"][1])
g.sv["owned"]={b["key"]:B.MAX_LV for b in B.BEE_UNITS}
g.sv["mel"]=100000;g.sv["pollen"]=10000
for lang in ("ca","en"):
    L.set_language(lang)
    g._go("capsules");g.draw()
    pygame.image.save(B.screen,str(out/(lang+"-amber-balls.png")))
    for ci in B.AMBER_ORDER:
        for weekend in (False,True):
            g.event_on=lambda eid,weekend=weekend: eid=="weekend" and weekend
            for n in (1,10):
                before=g.sv["frag"];g.open_capsules(ci,n);c=g.cap
                results=c["results"] if n>1 else [(c["key"],c["res"])]
                expected=[B.FRAG_GAIN[B.BEE_BY_KEY[k]["rarity"]]*(2 if weekend else 1) for k,res in results]
                assert c["fragment_gains"]==expected and g.sv["frag"]-before==sum(expected)
                if n==1:c["bt"]=.5
                else:c["it"]=.8
                g.draw()
                if n==10:g.cap_skip_all();g.draw()
                pygame.image.save(B.screen,str(out/(f"{lang}-amber-{ci}-{n}-{weekend}.png")))
    g._go("base");g.draw()
    pygame.image.save(B.screen,str(out/(lang+"-fragment-counter.png")))
L.set_language("ca")
import legend_art
for key in X.LEGENDS:
    raw=B.IMG["ally_"+key][0];decorated=legend_art.frame(raw,key,0)
    assert pygame.image.tobytes(raw,"RGBA")!=pygame.image.tobytes(decorated,"RGBA"),key
    assert legend_art.frame(raw,key,0) is decorated
# Repeated holds share immutable sprite surfaces.
frames=B.IMG["titan_walk"]
assert len(frames)==24 and len({id(f) for f in frames})<24
pygame.quit()
print("Expansion: random relic sources, relic upgrades, language/story, conquest capture/defense, legendary slots, lab genes, hive assignments and bilingual screenshots verified.")
