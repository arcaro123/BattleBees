"""Persistent full-campaign bot playthroughs; no injected collection or currency.
Twenty persistent players; all purchases and side activities use real game rules.
"""
import os,sys,random,json,math,collections,argparse,time
from types import SimpleNamespace
import copy
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
B.IMG=B.HeadlessImg()
ap=argparse.ArgumentParser()
ap.add_argument("--bot",type=int,required=True)
ap.add_argument("--profile",choices=["mastery"],default="mastery")
ap.add_argument("--out",default="/tmp/campaign-economy")
args=ap.parse_args()
bot=args.bot
style=("balanced","ranged","swarm","tank","collection")[bot%5]
mythic_goal=(None,"giant","killer","queen")[bot%4]
random.seed(93041+bot)
rng=random.Random(3107+bot)
g=B.Game(headless=True);g.simulate_continues=True;g.simulate_full_campaign=True;g.refresh_daily()
elapsed=0.;epoch=time.time();B._time=SimpleNamespace(time=lambda:epoch+elapsed)
X=B.expansion
g.claim_gift()
counts=collections.Counter();uses=collections.Counter();deployed=collections.Counter()
rows=[];wins=collections.Counter();attempts=collections.Counter()
def action(name,fn,*a):
    before=copy.deepcopy(g.sv)
    result=fn(*a)
    if g.sv!=before:counts[name]+=1;return True
    return False
def claim():
    for m in B.MISSIONS:
        if g.mission_done(m) and m["id"] not in g.sv["claimed"]:action("mission",g.claim,m)
    for k in g.sv["dm"]["ids"]:action("daily",g.claim_daily,k)
    for k in g.sv["wk"]["ids"]:action("weekly",g.claim_weekly,k)
def choose():
    own=g.sv["owned"];keys=list(own)
    def score(k):
        d=B.BEE_BY_KEY[k];lv=own[k]
        stats=X.enhance(g.sv,B.evolution.permanent(d,lv,g.sv,B.MUTATIONS,B.EVO_MULT))
        hp=stats["hp"];atk=stats["atk"]/max(.4,stats["atkcd"])
        role=d["role"];eff=(hp/22+atk*2)/(max(50,d["cost"])**.55)
        if style=="ranged" and d.get("air"):eff*=1.7
        if style=="tank" and role=="Tanc":eff*=1.6
        if style=="swarm":eff*= (150/max(45,d["cost"]))**.35
        if role=="Suport":eff*=.9
        if k in g.sv.get("legend_awakened",[]):eff*=1.22
        if style=="collection" and d["rarity"]=="legend":eff*=1.4
        return eff
    # At least one frontline, one anti-air, an affordable unit, then damage/support.
    picks=[]
    def add(pool,fn=score):
        opts=[k for k in pool if k not in picks]
        if opts:picks.append(max(opts,key=fn))
    if mythic_goal in g.sv.get("legend_awakened",[]):add([mythic_goal])
    add([k for k in keys if B.BEE_BY_KEY[k]["role"]=="Tanc"],lambda k:B.BEE_BY_KEY[k]["hp"]*(1+.12*own[k]))
    add([k for k in keys if B.BEE_BY_KEY[k].get("air")])
    add(keys,lambda k:score(k)/(B.BEE_BY_KEY[k]["cost"]**.5))
    add([k for k in keys if B.BEE_BY_KEY[k]["role"]=="Suport"])
    if g.sv["progress"]>=22 and style!="swarm":add([k for k in keys if B.BEE_BY_KEY[k]["rarity"]=="legend"])
    for _ in range(g.deck_size):add(keys)
    g.sv["deck"]=B.expansion.fit_deck(g.sv,picks,g.deck_size) or keys[:1]
def shop(lv,fail):
    claim();choose()
    # Species offers remain limited; pollen-to-honey exchange is now unlimited.
    if lv>=8 and g.sv["pollen"]>=B.SHOP_SLOT_COST+18 and not g.sv["slot6"]:action("sixth_slot",g.buy_slot)
    if lv>=4 and g.sv["pollen"]>=B.BEE_PRICE["rare"]+15:action("shop_bee",g.buy_offer)
    if style=="collection" and g.sv["pollen"]>45:action("shop_level",g.buy_offer2)
    if fail and g.sv["pollen"]>18:
        reserve=(X.MYTHIC_TRIALS[mythic_goal][3]+40) if mythic_goal and lv>=24 else 18
        target_honey=6000+lv*500
        for i in (2,1,0):
            cost,amount,_=B.SHOP_MEL[i]
            while g.sv["mel"]<target_honey and g.sv["pollen"]>=reserve+cost:
                if not action("shop_food_"+str(i),g.buy_mel,i):break
    # Amber opening calls the normal purchase and roll path, with the original pity.
    if lv%3==0 or fail or style=="collection":
        budget=g.sv["mel"]*(.32 if style=="collection" else .13)
        for _ in range(min(8,int(budget/B.CAPSULES[0]["cost"][1]))):action("amber_normal",g.open_capsules,0,1)
    if lv>=5 and (lv%4==0 or fail):
        ci=1 if style in ("collection","tank") else 2
        reserve=18 if lv>=24 else 12
        if g.sv["pollen"]>=B.CAPSULES[ci]["cost"][1]+reserve:action("amber_"+str(ci),g.open_capsules,ci,1)
    if lv>=12 and g.sv["frag"]>=B.FRAG_COST["rare"] and (not mythic_goal or lv<20):action("craft_rare",g.craft_bee,"rare")
    if lv>=24 and mythic_goal and mythic_goal not in g.sv["owned"]:
        # Obtain legendaries through real fragment crafting or earned amber only.
        if g.sv["frag"]>=B.FRAG_COST["legend"]:action("craft_legend",g.craft_bee,"legend")
        if mythic_goal not in g.sv["owned"] and g.sv["pollen"]>=X.MYTHIC_TRIALS[mythic_goal][3]+B.CAPSULES[1]["cost"][1]:action("amber_royal_mythic",g.open_capsules,1,1)
    choose()
    # Spend normal earned honey on both hive economy and a playable team.
    target=min(15,max(2,B.STAGES[lv-1]["rec"]+min(fail,3)))
    if lv>=24 and mythic_goal in g.sv["owned"]:
        while g.sv["owned"][mythic_goal]<15 and g.sv["mel"]>=g.upg_cost(mythic_goal):
            if not action("mythic_training",g.upgrade_bee,mythic_goal):break
    for _ in range(80):
        candidates=[]
        for k in g.sv["deck"]:
            n=g.sv["owned"][k]
            if n<target and g.sv["mel"]>=g.upg_cost(k):
                candidates.append((g.upg_cost(k)/(1.0 if n<target-2 else .75),"bee_"+k,g.upgrade_bee,k))
        for k in ("income","hp","wallet","swarm","heal","cdr","reward","bounty","cannon_dmg","cannon_cd","regen"):
            n=g.hive_lv(k);cap=min(B.HIVE_MAX,1+lv//(3 if style=="tank" else 4)+fail)
            if n<cap and g.sv["mel"]>=g.hive_cost(k):
                priority=1.5 if k in ("income","hp","wallet","swarm","heal") else .7
                candidates.append((g.hive_cost(k)/priority,"hive_"+k,g.buy_hive,k))
        if g.sv["cannon"]<min(B.MAX_CANNON,1+lv//4+fail) and g.sv["mel"]>=g.cannon_cost():
            candidates.append((g.cannon_cost(),"cannon",g.upgrade_cannon,None))
        if not candidates:break
        _,name,fn,k=min(candidates,key=lambda x:x[0])
        if not action(name,fn,*(() if k is None else (k,))):break
    for k in g.sv["deck"]:
        role=B.BEE_BY_KEY[k]["role"]
        if g.sv["owned"][k]>=15:
            branches=B.evolution.BRANCHES.get(k,{})
            if branches and not B.evolution.active(g.sv,k):
                bid=list(branches)[bot%len(branches)]
                action("branch_"+k,B.evolution.choose,g.sv,k,bid,B.MAX_LV,B.EVO_MEL,B.EVO_POLLEN)
            elif not g.sv["evo"].get(k):action("evolution",g.evolve,k)
        if lv>=9 and g.sv["owned"][k]>=5:
            gene={"Tanc":"resin","Tirador":"focus","Control":"fury","Suport":"swift"}.get(role,"fury" if style!="tank" else "shell")
            if g.sv.get("lab_genes",{}).get(k)!=gene:action("apply_gene_"+gene,g.apply_gene,k,gene)
            if lv>=15 and g.sv.get("lab_genes",{}).get(k)==gene:
                g._go("laboratory");action("research_gene_"+gene,g.research_gene,gene)
    if lv>=12:
        for key in g.sv.get("relics",[])[:B.relics.MAX_EQUIPPED]:
            if key not in g.sv["relic_equip"]:
                g._go("relics");action("equip_relic",g.toggle_relic,key)
            g._go("relics");action("upgrade_relic",g.upgrade_relic,key)
    if lv>=31:
        for key in ("royal","lab","nursery","fortress","honey","amber"):
            if B.great_hive.level(g.sv,key)<(3 if fail else 2):
                action("great_hive_"+key,B.great_hive.upgrade,g,key,epoch+elapsed)
        action("great_hive_claim",B.great_hive.claim,g,epoch+elapsed)
    if lv>=25:
        action("tame_finish",g.check_tame)
        if not g.sv.get("tame_job"):
            candidates=[e for e in g.tame_candidates() if isinstance(e,str) and e not in g.sv["tamed"]]
            for eid in candidates:
                if action("tame_start",g.start_tame,eid):break
        if g.sv.get("wild") and g.sv["tamed"].get(g.sv["wild"],0)<=1:action("tame_feed",g.feed_tamed,g.sv["wild"])
        if not g.sv.get("wild"):
            options=[k for k,v in g.sv["tamed"].items() if v>0]
            if options:action("tame_equip",g.equip_wild,max(options,key=lambda k:B.ENEMIES[k]["hp"]))
        for key in ([mythic_goal] if mythic_goal else []):
            if key not in g.sv["owned"] or g.sv["owned"][key]<15:continue
            if key not in g.sv["legend_awakened"]:
                # Remove the candidate from the deck before paying the genuine two-slot upgrade.
                old=g.sv["deck"][:]
                if key in old and X.deck_used(g.sv)+1>g.deck_size:g.sv["deck"]=[k for k in old if k!=key]
                action("ascension_"+key,g.awaken_legend,key)
                g.sv["deck"]=X.fit_deck(g.sv,old,g.deck_size) or old[:1]
            else:
                g._go("legends");action("mastery_"+key,g.train_legend,key)
                if key not in g.sv["legend_paths"]:action("mythic_path",g.choose_legend_path,key,bot%2)
    choose()
    if lv>=24 and mythic_goal and g.sv["frag"]<X.MYTHIC_TRIALS[mythic_goal][4]:
        for _ in range(3):
            if g.sv["pollen"]<X.MYTHIC_TRIALS[mythic_goal][3]+B.CAPSULES[1]["cost"][1]:break
            action("amber_royal_mythic",g.open_capsules,1,1)
    if lv in (24,30,40) or fail>=2:
        if not g.sv["items"].get("hp",0):action("shield",g.buy_item,"hp")
        if g.sv["items"].get("hp",0):g.sv["armed"]["hp"]=True
def battle(lv,territory=None):
    global elapsed
    used=[k for k,v in g.sv["armed"].items() if v and g.sv["items"].get(k,0)>0]
    if territory:
        g.launch_conquest(territory)
    else:g.start(lv-1)
    # Headless normally bypasses consumables and the metamorphosis shield. Match browser rules.
    for k in used:g.sv["items"][k]-=1
    g.used_items=used;g.shielded="hp" in used
    if "hp" in used:g.cat_base.hp*=1.3;g.cat_base.max*=1.3
    if "money" in used:g.money=300.
    if "cannon" in used:g.cannon=g.cannon_time
    if lv>=8:
        g.sv["swarm_key"]=max(g.sv["deck"],key=lambda k:(B.BEE_BY_KEY[k]["hp"]*(1+.1*g.sv["owned"][k]))/max(1,B.BEE_BY_KEY[k]["cost"]**.5))
    for k in g.sv["deck"]:uses[k]+=1
    limit=1000 if lv>=31 else 780
    for frame in range(int(limit/B.STEP)):
        if g.state!="play":break
        if frame%max(1,int((.20+.04*(bot%4))/B.STEP))==0:
            enemies=[e for e in g.enemies if e.hp>0]
            threat=any(e.x<310 for e in enemies)
            cap=5+(bot%3)
            if g.wallet<cap and not threat and (g.time<55 or g.money>g.wallet_cost+160):g.upgrade_wallet()
            if g.cannon>=g.cannon_time and (len(enemies)>=2 or threat or lv in (24,30,35,40)):g.fire_cannon()
            if g.abil_cd[0]<=0:g.use_swarm()
            if g.wild and g.wild_cd<=0:
                before=len(g.cats);g.spawn_wild()
                if len(g.cats)>before:counts["wild_deploy"]+=1
            if g.abil_cd[1]<=0 and (g.cat_base.hp<g.cat_base.max*.92 or any(a.hp<a.max*.72 for a in g.cats)):g.use_heal()
            def pr(i):
                d=g.deck[i];k=d["key"];role=d["role"]
                v=(2 if role=="Tanc" and not any(a.d.get("role")=="Tanc" for a in g.cats) else 0)+(1.2 if d.get("air") and any(e.d["hover"]>=30 for e in enemies) else 0)
                v+=d["atk"]/max(1,d["atkcd"])/max(40,d["cost"])*3
                if style=="swarm":v+=70/max(40,d["cost"])
                elif style=="ranged" and d.get("air"):v+=.7
                elif style=="tank" and role=="Tanc":v+=.6
                return v
            for i in sorted(range(len(g.deck)),key=pr,reverse=True):
                d=g.deck[i]
                if g.cds[i]>0:continue
                if g.money>=g.bee_price(d):
                    old=len(g.cats);g.spawn_bee(i)
                    if len(g.cats)>old:deployed[d["key"]]+=1
                elif g.money>=.72*g.bee_price(d) and not threat:break
        g.update(B.STEP)
        if g.cont_prompt:
            if g.sv["pollen"]>=B.CONT_COST and g.continues<B.CONT_MAX and (lv>=15 or bot%5!=4):
                action("continue",g.accept_continue)
            else:g.decline_continue()
    if g.state=="play":g.finish(False)
    win=g.state=="win"
    if not win and g.stage.get("boss"):g.capture_deck()
    elapsed+=g.time/2
    if territory:
        counts["conquest_battle"]+=1
        if win:counts["conquest_win"]+=1
        return win
    attempts[lv]+=1;wins[lv]+=int(win)
    rows.append(dict(level=lv,win=win,seconds=round(g.time,1),mel=g.sv["mel"],pollen=g.sv["pollen"],avg_level=round(sum(g.sv["owned"].get(k,1) for k in g.sv["deck"])/max(1,len(g.sv["deck"])),2),deck=list(g.sv["deck"]),hive_hp=round(g.cat_base.hp/g.cat_base.max,3),boss=bool(getattr(g,"empire_royal_started",False))))
    return win
for lv in range(1,41):
    if g.sv["progress"]<lv-1:break
    for retry in range(10):
        shop(lv,retry)
        if lv>=24 and (retry==1 or (retry==0 and lv in (24,27,30,33,36,39))):
            lands=list(X.LAND.items())
            if mythic_goal:
                target_land=X.MYTHIC_TRIALS[mythic_goal][1]
                needed=set()
                def ancestors(k):
                    if k in needed:return
                    needed.add(k)
                    for p in X.LAND[k][2]:ancestors(p)
                ancestors(target_land)
                lands.sort(key=lambda kv:(kv[0]!=target_land,kv[0] not in needed))
            for key,info in lands:
                if X.unlocked(g.sv,key) and g.sv["progress"]>=info[1]+1 and g.sv["conquest"].get(key,0)<3:
                    if battle(info[1]+1,key):
                        g._go("conquest");action("territory_reward",g.claim_territory,key)
                    if counts["conquest_battle"]%3==bot%3:break
            shop(lv,retry)
        if battle(lv):break
        # A normal replay to earn resources, not free grants.
        if retry in (1,3,5,7) and lv>1:
            # Revisit a previously cleared stage, preferably one with strong rewards and a reasonable win time.
            farm=lv-1
            if True:
                won=[r for r in rows if r["win"] and r["level"]<lv]
                if won:farm=max(won,key=lambda r:B.STAGE_REWARD[r["level"]-1][0]/max(60,r["seconds"]))["level"]
            shop(farm,0);battle(farm)
    if g.sv["progress"]<lv:break
    print(json.dumps({"bot":bot,"profile":args.profile,"level":lv,"attempts":attempts[lv],"mel":g.sv["mel"],"pollen":g.sv["pollen"]}),flush=True)
claim()
out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
report=dict(bot=bot,style=style,mythic_goal=mythic_goal,mythic_requirements=X.mythic_requirements(g.sv,mythic_goal,B.MAX_LV,g.deck_size) if mythic_goal else [],stars=sum(g.sv["stars"].values()),profile=args.profile,progress=g.sv["progress"],attempts=dict(attempts),wins=dict(wins),actions=dict(counts),equipped=dict(uses),deployed=dict(deployed),seconds=round(elapsed*2,1),mel=g.sv["mel"],pollen=g.sv["pollen"],owned=g.sv["owned"],genes=g.sv.get("lab_genes",{}),gene_research=g.sv.get("gene_research",{}),mythics=g.sv.get("legend_awakened",[]),relics=g.sv.get("relic_equip",[]),conquest=g.sv.get("conquest",{}),great_hive=g.sv["empire"]["great_hive"]["rooms"],tamed=g.sv.get("tamed",{}),rows=rows)
(out/f"{args.profile}-{bot:02}.json").write_text(json.dumps(report,indent=2))
print("CAMPAIGN_RESULT "+json.dumps({k:v for k,v in report.items() if k not in ("rows","owned")}),flush=True)
assert g.sv["progress"]<=40 and g.sv["empire"]["faction"]=="bees"
