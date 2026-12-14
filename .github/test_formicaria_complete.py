"""End-to-end Formicaria feature regression with real Pygame captures."""
import os,sys,copy,json,random,hashlib
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, empire_expansion as E, ant_battle as A, ant_progression as P, empire_world as W, ant_environment as V
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv["progress"]=40;g._go("base");assert E.enter(g)
p=E.profile(g);bee=copy.deepcopy({k:v for k,v in g.sv.items() if k!="empire"})
out=Path("/tmp/formicaria-complete");out.mkdir(exist_ok=True)
# Cinematic replay is read-only and cannot reveal the next mission's story.
assert A.replay_sequence({"progress":0})==[(41,"prologue")]
queue=A.replay_sequence({"progress":6,"story_seen_before":7})
assert queue[-2:]==[(46,"after"),(47,"before")]
assert (47,"after") not in queue and all(lv<=47 for lv,_ in queue)
assert len(A.replay_sequence({"progress":15}))==31
snapshot=copy.deepcopy(g.sv)
assert A.begin_replay(g,E)
assert g.ant_story["replay"] and g.ant_story["phase"]=="prologue"
A.toggle_replay(g);t=g.ant_story["t"];A.tick(g,1.,E);assert g.ant_story["t"]==t
g.draw();pygame.image.save(B.screen,str(out/"story-replay.png"))
A.toggle_replay(g);A.tick(g,100.,E);assert g.ant_story["index"]==1
A.replay_previous(g);assert g.ant_story["index"]==0
A.key(g,pygame.K_ESCAPE,E);assert g.state=="ant_base" and g.sv==snapshot
# Visual scale changes must not affect unit physics or combat reach.
for key,side,radius,factor in (("worker",0,15,1.65),("leafcutter",0,20,1.55),("guard",0,21,1.45),("queen",0,30,1.45),("corrupt_worker",1,16,1.65)):
    u=A.Unit(key,side,300,100,100,10,40,20,1,radius)
    old=(u.radius,u.rng,u.hp,u.atk,u.speed)
    assert A.unit_visual_scale(u)==factor and A.unit_visual_scale(u,True)==1.25
    source=pygame.Surface((40,20),pygame.SRCALPHA)
    im=A.magnify_sprite(source,factor)
    assert im.get_size()==(round(40*factor),round(20*factor))
    assert A.magnify_sprite(source,factor) is im
    assert (u.radius,u.rng,u.hp,u.atk,u.speed)==old
assert not A.begin_survival(g,E)
assert P.open_eggs(p,"royal")==[] and not P.evolve(p,"worker")
assert P.gift(p,"2026-01-01") and not P.gift(p,"2026-01-01")
assert not P.gift(p,"2025-12-31") and P.gift(p,"2026-01-02")
p["food"]=20000;p["crystals"]=500 # test fixture, never gameplay reward
p["pity"]["soil"]=29
before=p["food"];r=P.open_eggs(p,"soil",1,random.Random(1))
assert len(r)==1 and P.RARITY[r[0][0]]=="legend" and r[0][1]=="new" and p["food"]==before-300 and p["pity"]["soil"]==0
p["owned"].update({k:15 for k in P.RARITY if P.RARITY[k]=="legend"});p["pity"]["royal"]=3
before=p["fragments"];r=P.open_eggs(p,"royal",1,random.Random(3));assert P.RARITY[r[0][0]]=="legend" and r[0][1]=="fragment"
assert p["fragments"]==before+1
assert P.evolve(p,"royal") and not P.evolve(p,"royal")
p["fragments"]=9
assert P.mutate(p,"royal","armor") and not P.mutate(p,"royal","armor")
assert P.multipliers(p,"royal")[0]>1.30
assert P.build(p,"fungus",1000) and P.build(p,"mine",1000)
P.accrue(p,1000+3600*10);assert P.collect(p,1000+3600*10)==(400,4)
assert P.collect(p,1000+3600*10)==(0,0)
assert P.build(p,"armory",1000+3600*10) and P.build(p,"training",1000+3600*10)
p["owned"].update({k:15 for k in E.ANTS});p["deck"]=["guard","scout","acid","medic","royal"]
p["progress"]=3
assert P.unlock_slot(p) and not P.unlock_slot(p)
assert E.equip(g,"queen") and len(p["deck"])==6
assert not E.equip(g,"worker")
for k in P.ITEMS:
    assert P.buy_item(p,k) and P.toggle_item(p,k)
assert A.begin_survival(g,E);b=g.ant_battle
assert b.items==set(P.ITEMS) and len(b.deck)==6
assert all(v==0 for v in p["items"].values())
assert not A.begin_survival(g,E) # a second click cannot consume items or reset the battle
assert b.food==b.maxfood
assert b.survival and b.objective=="survive" and b.enemy_hp==10**9
assert b.deploy(0)
old=b.enemy_scale;b.time=300;b.update_survival(.1)
assert b.boss and b.enemy_scale>old
b.boss.hp=0;b.update_survival(.1);assert b.survival_bosses==1
b.speed=4;g.draw();pygame.image.save(B.screen,str(out/"survival.png"))
b.outcome=False;before=p["crystals"];A.finish(g,E)
assert p["crystals"]==before+3 and p["survival"]["runs"]==1
A.finish(g,E);assert p["crystals"]==before+3
assert g.state=="ant_result";A.proceed(g,E);assert g.state=="ant_campaign"
# Exercise actual combat bonuses, not simply display values.
b=A.Battle(p,41,E.ANTS);assert b.maxhp>A.MISSIONS[41]["hp"]
b.food=9999;assert b.deploy(4);u=b.units[-1]
assert u.hp>E.ANTS["royal"][4]*2.4 and u.atk>E.ANTS["royal"][5]*2.4
# New species use actual abilities in the simulation.
def fixture(key):
    q=copy.deepcopy(p);q["deck"]=[key];b=A.Battle(q,41,E.ANTS);b.food=b.maxfood
    assert b.deploy(0);u=b.units[0];u.x=300;return b,u
b,u=fixture("harvester");b.food=0;b.step(.01);assert b.food>=9
b,u=fixture("carpenter");e=b.spawn_enemy("corrupt_worker");hp=u.hp;b.hit(e,u,100);assert abs(hp-u.hp-82)<1e-6
b,u=fixture("weaver");e=b.spawn_enemy("corrupt_worker");b.attack(u,e);assert e.slow==3
b,u=fixture("trapjaw");e=b.spawn_enemy("corrupt_worker");e.hp=e.maxhp=10000
hp=e.hp;b.attack(u,e);d1=hp-e.hp;b.attack(u,e);hp=e.hp;b.attack(u,e);assert abs(hp-e.hp-1.75*d1)<1e-6
b,u=fixture("leafcutter");es=[b.spawn_enemy("corrupt_guard") for _ in range(5)]
for i,e in enumerate(es):e.x=400+i*10;e.hp=e.maxhp=10000
b.attack(u,es[0]);assert sum(e.hp<e.maxhp for e in es)==4
b,u=fixture("fungus");a=A.Unit("worker",0,315,50,100,10,20,20,1,15);b.units.append(a);b.food=0;b.step(.01);assert a.hp>50 and b.food>=6
b,u=fixture("legionary");a=A.Unit("worker",0,315,100,100,10,20,20,1,15);b.units.append(a);b.step(.01);assert a.buff>0
b,u=fixture("crystal");es=[b.spawn_enemy("corrupt_guard") for _ in range(3)]
for i,e in enumerate(es):e.x=400+i*30;e.hp=e.maxhp=10000
b.attack(u,es[0]);assert sum(e.hp<e.maxhp for e in es)==2
b,u=fixture("obsidian");a=A.Unit("worker",0,315,100,100,10,20,20,1,15);b.units.append(a);e=b.spawn_enemy("corrupt_worker");b.hit(e,a,50);assert a.hp==57.5
b,u=fixture("queen");b.step(.01);assert sum(a.summoned for a in b.units)==2
for a in b.units:
    if a.summoned:a.lifetime=.001
b.step(.01);assert not any(a.summoned for a in b.units)
# F2: economy and support roles keep viable distances and target useful allies.
assert A.SPECS["harvester"][0]==50
assert all(A.SPECS[k][3]>=65 for k in ("harvester","medic","fungus","legionary","queen"))
assert A.SPECS["worker"][0]==35 and A.SPECS["guard"][0]==85 and A.SPECS["scout"][0]==45
b,u=fixture("legionary")
weak=A.Unit("worker",0,301,100,100,5,20,20,1,15)
strong=A.Unit("worker",0,330,100,100,40,20,20,1,15)
fast=A.Unit("worker",0,350,100,100,25,20,20,.5,15)
b.units.extend((weak,strong,fast));b.step(.01)
assert weak.buff==0 and strong.buff>0 and fast.buff>0
b,u=fixture("medic")
assert not b.heal() and b.medic_cd==0
u.hp=u.maxhp/2
assert b.heal() and b.medic_cd>0
# F3: all new roles use the actual battle engine.
b,u=fixture("mason");e=b.spawn_enemy("corrupt_worker");hp=u.hp
b.hit(e,u,50);assert abs(hp-u.hp-30)<1e-6 and u.skill_cd==6.
hp=u.hp;b.hit(e,u,50);assert abs(hp-u.hp-50)<1e-6
b,u=fixture("amber");es=[b.spawn_enemy("corrupt_guard") for _ in range(4)]
for i,e in enumerate(es):e.x=400+i*15
b.attack(u,es[0]);assert sum(e.slow==2.5 for e in es)==3
b,u=fixture("hunter");e=b.spawn_enemy("corrupt_guard");e.hp=e.maxhp=10000
hp=e.hp;b.attack(u,e);base=hp-e.hp;e.mark=4.;hp=e.hp
b.attack(u,e);assert abs(hp-e.hp-base*1.35*1.12)<1e-6
# F5: production preserves fractional resources, respects limits and ignores reversed clocks.
q=copy.deepcopy(p);d=q["living"];d["rooms"]["fungus"]=5;d["rooms"]["mine"]=5
d.update(food=0.,crystals=0.,last=1000.)
P.accrue(q,1000+3600*60)
assert d["food"]==P.FOOD_CAP and d["crystals"]==P.CRYSTAL_CAP
assert P.collect(q,1000+3600*60)==(4800,48)
assert P.collect(q,1000+3600*59)==(0,0)
# F6–F8: research, new enemies, and the post-campaign epilogue.
q=copy.deepcopy(p);q["deck"]=["worker"];q["research"]={}
baseline=A.Battle(q,41,E.ANTS)
q["research"]={"economy":3,"readiness":3,"support":3}
boosted=A.Battle(q,41,E.ANTS)
assert abs(boosted.income/baseline.income-1.15)<1e-6
for bb in (baseline,boosted):bb.food=bb.maxfood;assert bb.deploy(0)
assert abs(boosted.cds[0]/baseline.cds[0]-.88)<1e-6
for bb in (baseline,boosted):bb.units[0].hp=bb.units[0].maxhp/2;assert bb.heal()
assert boosted.units[0].hp>baseline.units[0].hp
b,u=fixture("worker");e=b.spawn_enemy("amber_sentry")
hp=e.hp;b.hit(u,e,100);assert abs(hp-e.hp-80)<1e-6
e.mark=4.;hp=e.hp;b.hit(u,e,100);assert abs(hp-e.hp-112)<1e-6
m=b.spawn_enemy("cave_mender");e.x=m.x;e.hp=e.maxhp/2;hp=e.hp;b.step(.01);assert e.hp>hp
assert set(range(41,56))==set(A.MISSIONS)
for lv in (51,52,53,54,55):
    assert A.finale.scenery(lv).get_size()==(1080,540)
    assert A.finale.citadel(lv).get_width()>0
    for phase in ("before","after"):assert A.empire_story.scene(lv,phase)[0]
b=A.Battle(q,53,E.ANTS);b.time=36;b.update_objective(.01)
assert b.boss and b.boss.key=="seal_guardian"
b.boss.hp=b.boss.maxhp*.4;b.update_objective(.01);assert b.boss_phase==2
# The final guardian has four distinct phase thresholds and cannot be bypassed.
b=A.Battle(q,55,E.ANTS);b.time=43;b.update_objective(.01)
assert b.boss and b.boss.key=="eternal_core" and b.boss_phase==1
for phase in (2,3,4):
    b.boss.hp=b.boss.maxhp*(1-(phase-1)/4-.01);b.update_objective(.01)
    assert b.boss_phase==phase
b.enemy_hp=1;u=A.Unit("worker",0,900,100,100,500,40,20,1,15);b.attack(u,None)
assert b.enemy_hp==1
b.boss.hp=0;b.attack(u,None);assert b.enemy_hp==0
q["progress"]=15;q["stars"]["55"]=3;q["seen_enemies"]=["eternal_core"]
saved_extension=copy.deepcopy(g.sv);saved_extension["empire"]["ants"]=q;E.normalize(saved_extension)
assert saved_extension["empire"]["ants"]["progress"]==15
assert saved_extension["empire"]["ants"]["stars"]["55"]==3
assert "eternal_core" in saved_extension["empire"]["ants"]["seen_enemies"]
# F9–F10: guardian rotation, special warning, enemy waves and visual lifecycle.
q=copy.deepcopy(p);q["deck"]=["acid"];b=A.Battle(q,47,E.ANTS,survival=True)
for i,key in enumerate(A.SURVIVAL_GUARDIANS):
    b.time=b.survival_next_boss;b.update_survival(.01)
    assert b.boss and b.boss.key==key and b.boss_phase==1
    assert b.survival_bosses==i
    b.boss.hp=b.boss.maxhp*.2;b.boss_timer=0.;b.update_survival(.01)
    assert b.boss_phase==3 and b.windup>0
    b.boss.hp=0;b.update_survival(.01);assert b.boss is None and b.survival_bosses==i+1
assert b.survival_stage==3
b.units=[];b.survival_wave=0;b.update_survival(.01)
assert any(e.key in A.SURVIVAL_POOLS[3] for e in b.units)
b,u=fixture("acid");e=b.spawn_enemy("corrupt_guard");b.attack(u,e)
assert any(fx[0]=="acid" for fx in b.visuals)
for i in range(100):b.visual("deploy",200)
assert len(b.visuals)==64
b.step(.41);assert len(b.visuals)<64
# Native environment art, rather than the older geometric fallback.
assert len({hashlib.sha256(pygame.image.tobytes(V.image("map-"+str(lv)),"RGB")).digest() for lv in range(41,56)})==15
for k in P.CHAMBERS:
    assert len({hashlib.sha256(pygame.image.tobytes(V.room(k,lv),"RGBA")).digest() for lv in range(6)})==6
for tier in range(5):assert V.image("exterior-"+str(tier)).get_size()==(840,330)
for kind in P.CAPSULES:
    assert len({hashlib.sha256(pygame.image.tobytes(V.image("egg-"+kind+"-"+str(i),True),"RGBA")).digest() for i in range(4)})==4
# Each native variant loads eight frames and distinct appearances.
assert len(E.ANTS)==21 and set(E.ANTS)==set(P.RARITY)==set(A.SPECS)
for k in E.ANTS:
    hashes=[]
    for mode in ("base","evo","armor","force","agility"):
        frames=W.menu_ant(k,mode!="base",mode if mode not in ("base","evo") else None)
        assert len(frames)==8
        hashes.append(hashlib.sha256(pygame.image.tobytes(frames[0],"RGBA")).digest())
        assert len({hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest() for f in frames})>=4,(k,mode)
    assert len(set(hashes))==5,k
# Draw every screen in both languages and exercise real navigation callbacks.
# Real button flow: one payment, three cracks, then rewards; no duplicate purchase on a rapid click.
g._go("ant_eggs");g.draw();before=p["food"];opened=p["eggs_opened"]
assert g.click((110,417)) and g.state=="ant_egg_open" and p["food"]==before-300
g.click((110,417));assert p["eggs_opened"]==opened+1
g.draw();pygame.image.save(B.screen,str(out/"ca-egg-hatching.png"))
for i in range(3):g.draw();assert g.click((540,248))
assert g.state=="ant_egg_result" and p["eggs_opened"]==opened+1
assert "guardian" in p["relics"]
p["fragments"]=30
assert P.forge_relic(p,"earth") and P.forge_relic(p,"fang") and not P.forge_relic(p,"earth")
assert P.toggle_relic(p,"earth") and P.toggle_relic(p,"fang") and not P.toggle_relic(p,"guardian")
assert P.relic_bonuses(p)=={"hp":.06,"attack":.06}
assert P.choose_skin(p,"crystal") and not P.choose_skin(p,"origin")
assert p["seen_enemies"]
b=A.Battle(p,41,E.ANTS);assert b.skin=="crystal" and b.relics=={"hp":.06,"attack":.06}
# New screen parity mechanics and save migration.
q=copy.deepcopy(p)
assert P.preset(q,0);original=q["deck"][:];q["deck"]=["worker"]
assert P.preset(q,0,True) and q["deck"]==original
q["crystals"]=1000;before=q["food"];assert P.exchange(q,0) and q["food"]==before+300
assert P.exchange(q,0) and P.exchange(q,0) and P.exchange(q,0)
q["crystals"]=2;assert not P.exchange(q,0)
q["crystals"]=1000
q["weekly"]["date"]="";w=P.week(q);w["wins"]=8
assert P.weekly_claim(q,"wins") and not P.weekly_claim(q,"wins")
q["owned"]["worker"]=1;q["owned"]["guard"]=1;q["owned"]["scout"]=1;q["fragments"]=100
assert P.craft(q,"common") and q["fragments"]==90
q["progress"]=10;q["owned"]["obsidian"]=15;q["evo"]["obsidian"]=True;q["deck"]=["obsidian","guard","scout"]
assert P.ascend(q,"obsidian") and P.used(q)==4 and not P.ascend(q,"obsidian")
assert P.train_mythic(q,"obsidian") and P.train_mythic(q,"obsidian") and not P.train_mythic(q,"obsidian")
assert P.mythic_path(q,"obsidian","a") and P.mythic_bonus(q,"obsidian")[0]>1.5
assert P.valid_deck(q,["obsidian","worker","guard","scout","royal","queen"])==["obsidian","worker","guard","scout","royal"]
assert len(E.ROOMS)==12
q["fragments"]=100
assert P.research_gene(q,"chitin") and P.apply_gene(q,"guard","chitin")
assert not P.apply_gene(q,"guard","chitin")
assert P.multipliers(q,"guard")[0]==1.05
assert P.research_gene(q,"resin") and P.apply_gene(q,"guard","resin")
assert P.gene_level(q,"guard","chitin")==0 and P.gene_level(q,"guard","resin")==1
q["deck"]=["guard"];b=A.Battle(q,41,E.ANTS);b.food=b.maxfood;assert b.deploy(0)
u=b.units[0];e=b.spawn_enemy("corrupt_worker");hp=u.hp;b.hit(e,u,100)
assert abs(hp-u.hp-85.36)<1e-6
# Each new data group must survive the existing JSON save normalization.
temp=copy.deepcopy(g.sv);temp["empire"]["ants"]=q;E.normalize(temp)
assert temp["empire"]["ants"]["genes"]==q["genes"]
assert temp["empire"]["ants"]["mythics"]==q["mythics"]
assert temp["empire"]["ants"]["presets"]==q["presets"]
g.ant_egg_results=P.open_eggs(p,"soil",10,random.Random(5))
for lang in ("ca","en"):
    B.loc.set_language(lang);g.sv["opts"]["language"]=lang
    for state in E.STATES:
        g._go(state);g.draw();pygame.image.save(B.screen,str(out/(lang+"-"+state+".png")))
    g._go("ant_base");g.draw();assert g.click((120,80)) and g.state=="ant_campaign"
    g.draw();assert g.click((8+40,516)) and g.state=="ant_base"
    g.draw();assert g.click((721,386)) and g.state=="ant_living"
    g._go("ant_lab")
    for mode in (0,1,2,3):
        g.ant_lab_tab=mode;g.draw();pygame.image.save(B.screen,str(out/(lang+f"-lab-{mode}.png")))
    g._go("ant_living");g.ant_living_view="exterior";g.draw();pygame.image.save(B.screen,str(out/(lang+"-living-exterior.png")));g.ant_living_view="interior"
    g._go("ant_campaign");g.ant_campaign_page=1;g.draw();pygame.image.save(B.screen,str(out/(lang+"-campaign-2.png")))
    g._go("ant_codex");g.ant_codex_mode="ants";g.draw();assert g.click((120,150)) and g.state=="ant_detail"
    g.draw();assert g.click((48,516)) and g.state=="ant_codex"
    g._go("ant_missions")
    for tab in ("daily","weekly","hist"):
        g.ant_mission_tab=tab;g.draw();pygame.image.save(B.screen,str(out/(lang+"-missions-"+tab+".png")))
    for state in ("ant_upgrade","ant_equip","ant_shop","ant_codex"):
        g._go(state)
        for page in (1,2):
            setattr(g,"page_"+state,page);g.draw();pygame.image.save(B.screen,str(out/(lang+"-"+state+f"-{page+1}.png")))
# A late-campaign save has every enemy discovered; exercise both real entry
# points, every page and several animation ticks in both languages.
import ant_enemy_art as enemy_art
import ant_menu_art as menu_art
assert set(P.ENEMY_NAMES)==set(A.ENEMIES)==set(enemy_art.DESIGNS)
# Simulate a browser where embedded sprite decoding is unavailable.
original_decoder=enemy_art.approved.original
def forbidden_decoder(*args,**kwargs):
    raise AssertionError("UI attempted embedded image decoding")
enemy_art.approved.original=forbidden_decoder
enemy_art._portrait_source.cache_clear();enemy_art.portrait.cache_clear()
old_seen=p["seen_enemies"][:]
p["seen_enemies"]=list(P.ENEMY_NAMES)
for key in P.ENEMY_NAMES:
    assert len(enemy_art._atlas(key))==16,key
    assert enemy_art.portrait(key,150,105).get_bounding_rect().width>0,key
for key in E.ANTS:
    assert len(menu_art.idle_frames(key,"base"))==6,key
for lang in ("ca","en"):
    B.loc.set_language(lang);g.sv["opts"]["language"]=lang
    g._go("ant_base");g.draw()
    pygame.image.save(B.screen,str(out/(lang+"-new-menu.png")))
    g._go("ant_codex");g.ant_codex_mode="ants";g.page_codex_enemies=0;g.draw()
    assert g.click((260,73));assert g.ant_codex_mode=="enemies"
    for state,attr in (("ant_codex","page_codex_enemies"),("ant_enemy_codex","page_ant_enemy_codex")):
        g._go(state)
        for pg in (0,1):
            setattr(g,attr,pg)
            for tick in range(6):
                g.anim=tick/6.;g.draw()
            pygame.image.save(B.screen,str(out/(lang+"-"+state+"-all-"+str(pg+1)+".png")))
        g.draw();assert g.click((48,516))
# Exercise the exact Jugar callback from a late-campaign save on all pages.
g._go("ant_base");g.draw();assert g.click((120,80)) and g.state=="ant_campaign"
for pg in range(3):
    g.ant_campaign_page=pg;g.draw()
    pygame.image.save(B.screen,str(out/("campaign-page-"+str(pg+1)+".png")))
enemy_art.approved.original=original_decoder
p["seen_enemies"]=old_seen
g.ant_codex_mode="ants"
B.loc.set_language(bee["opts"]["language"]);g.sv["opts"]["language"]=bee["opts"]["language"]
assert {k:v for k,v in g.sv.items() if k!="empire"}==bee
saved=json.loads(json.dumps(g.sv));E.normalize(saved);assert saved["empire"]==g.sv["empire"]
E.leave(g);assert g.state=="base";assert E.enter(g)
assert E.profile(g)==p
pygame.quit()
print("Formicaria: 105 animated forms, egg odds and pity, fragments, evolution, mutation, capped production, survival rewards, bilingual UI and save isolation verified.")
