"""Persistent full-campaign bot playthroughs; no injected collection or currency.
Run with --bot N and --profile baseline|candidate. Each game starts with default_save().
"""
import os,sys,random,json,math,collections,argparse
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
B.IMG=B.HeadlessImg()
ap=argparse.ArgumentParser()
ap.add_argument("--bot",type=int,required=True)
ap.add_argument("--profile",choices=["baseline","candidate","rebalanced"],default="rebalanced")
ap.add_argument("--out",default="/tmp/campaign-economy")
args=ap.parse_args()
bot=args.bot
style=("balanced","ranged","swarm","tank","collection")[bot%5]
random.seed(93041+bot)
rng=random.Random(3107+bot)
if args.profile=="candidate":
    # Experimental candidate, not an automatic production change.
    B.STAGE_REWARD[:]=[(round(m*(1.20 if i<12 else 1.10 if i<24 else 1.0)),p) for i,(m,p) in enumerate(B.STAGE_REWARD)]
    B.CAPSULES[0]["cost"]=("mel",250)
    B.CAPSULES[1]["cost"]=("pollen",34)
    B.CAPSULES[2]["cost"]=("pollen",7)
    B.SHOP_MEL[:]=[(3,450,3),(10,1600,2),(30,4900,1)]
    B.UPG_BASE.update({k:round(v*.90) for k,v in B.UPG_BASE.items()})
    B.BEE_PRICE.update(common=15,rare=36,legend=110)
    B.SHOP_SLOT_COST=70
    # Preserve the last boss's role; modestly reduce ordinary wave pressure.
    for i,st in enumerate(B.STAGES):
        if i<24:
            st["mult"]*=.96;st["amult"]*=.96
        elif i<39:
            st["mult"]*=.98;st["amult"]*=.97
g=B.Game(headless=True);g.simulate_continues=args.profile=="rebalanced";g.refresh_daily()
g.claim_gift()
counts=collections.Counter();uses=collections.Counter();deployed=collections.Counter()
rows=[];wins=collections.Counter();attempts=collections.Counter()
def action(name,fn,*a):
    before=(g.sv["mel"],g.sv["pollen"],g.sv["frag"],g.sv["stats"].get("upgrades",0),g.sv["stats"].get("capsules",0),len(g.sv["owned"]),g.sv["slot6"])
    fn(*a)
    after=(g.sv["mel"],g.sv["pollen"],g.sv["frag"],g.sv["stats"].get("upgrades",0),g.sv["stats"].get("capsules",0),len(g.sv["owned"]),g.sv["slot6"])
    if before!=after:counts[name]+=1;return True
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
        factor=1+.12*lv
        hp=d["hp"]*factor;atk=d["atk"]/max(.4,d["atkcd"])*factor
        role=d["role"];eff=(hp/22+atk*2)/(max(50,d["cost"])**.55)
        if style=="ranged" and d.get("air"):eff*=1.7
        if style=="tank" and role=="Tanc":eff*=1.6
        if style=="swarm":eff*= (150/max(45,d["cost"]))**.35
        if role=="Suport":eff*=.9
        return eff
    # At least one frontline, one anti-air, an affordable unit, then damage/support.
    picks=[]
    def add(pool,fn=score):
        opts=[k for k in pool if k not in picks]
        if opts:picks.append(max(opts,key=fn))
    add([k for k in keys if B.BEE_BY_KEY[k]["role"]=="Tanc"],lambda k:B.BEE_BY_KEY[k]["hp"]*(1+.12*own[k]))
    add([k for k in keys if B.BEE_BY_KEY[k].get("air")])
    add(keys,lambda k:score(k)/(B.BEE_BY_KEY[k]["cost"]**.5))
    add([k for k in keys if B.BEE_BY_KEY[k]["role"]=="Suport"])
    for _ in range(g.deck_size):add(keys)
    g.sv["deck"]=B.expansion.fit_deck(g.sv,picks,g.deck_size) or keys[:1]
def shop(lv,fail):
    claim();choose()
    # Real daily shop limits; no clock changes or reset between attempts.
    if lv>=8 and g.sv["pollen"]>=B.SHOP_SLOT_COST+18 and not g.sv["slot6"]:action("sixth_slot",g.buy_slot)
    if lv>=4 and g.sv["pollen"]>=B.BEE_PRICE["rare"]+15:action("shop_bee",g.buy_offer)
    if style=="collection" and g.sv["pollen"]>45:action("shop_level",g.buy_offer2)
    if fail and g.sv["pollen"]>18:
        for i in range(3):action("shop_food_"+str(i),g.buy_mel,i)
    # Amber opening calls the normal purchase and roll path, with the original pity.
    if lv%3==0 or fail or style=="collection":
        budget=g.sv["mel"]*(.32 if style=="collection" else .13)
        for _ in range(min(8,int(budget/B.CAPSULES[0]["cost"][1]))):action("amber_normal",g.open_capsules,0,1)
    if lv>=5 and (lv%4==0 or fail):
        ci=1 if style in ("collection","tank") else 2
        reserve=18 if lv>=24 else 12
        if g.sv["pollen"]>=B.CAPSULES[ci]["cost"][1]+reserve:action("amber_"+str(ci),g.open_capsules,ci,1)
    if lv>=12 and g.sv["frag"]>=B.FRAG_COST["rare"]:action("craft_rare",g.craft_bee,"rare")
    choose()
    # Spend normal earned honey on both hive economy and a playable team.
    target=min(15,max(2,B.STAGES[lv-1]["rec"]+min(fail,3)))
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
        if g.sv["owned"][k]>=15 and not g.sv["evo"].get(k):action("evolution",g.evolve,k)
        if g.sv["evo"].get(k) and not g.sv["mut"].get(k) and g.sv["pollen"]>=B.MUT_POLLEN+18:
            action("mutation",g.set_mutation,k,"fer")
    if lv in (24,30,40) or fail>=2:
        if not g.sv["items"].get("hp",0):action("shield",g.buy_item,"hp")
        if g.sv["items"].get("hp",0):g.sv["armed"]["hp"]=True
def battle(lv):
    used=[k for k,v in g.sv["armed"].items() if v and g.sv["items"].get(k,0)>0]
    g.start(lv-1)
    # Headless normally bypasses consumables and the metamorphosis shield. Match browser rules.
    for k in used:g.sv["items"][k]-=1
    g.used_items=used;g.shielded="hp" in used
    if "hp" in used:g.cat_base.hp*=1.3;g.cat_base.max*=1.3
    if "money" in used:g.money=300.
    if "cannon" in used:g.cannon=g.cannon_time
    if args.profile=="rebalanced" and lv>=8:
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
    attempts[lv]+=1;wins[lv]+=int(win)
    rows.append(dict(level=lv,win=win,seconds=round(g.time,1),mel=g.sv["mel"],pollen=g.sv["pollen"],avg_level=round(sum(g.sv["owned"].get(k,1) for k in g.sv["deck"])/max(1,len(g.sv["deck"])),2),deck=list(g.sv["deck"]),hive_hp=round(g.cat_base.hp/g.cat_base.max,3),boss=bool(getattr(g,"empire_royal_started",False))))
    return win
for lv in range(1,41):
    if g.sv["progress"]<lv-1:break
    for retry in range(10 if args.profile=="rebalanced" else 6):
        shop(lv,retry)
        if battle(lv):break
        # A normal replay to earn resources, not free grants.
        if retry in (1,3,5,7) and lv>1:
            # Revisit a previously cleared stage, preferably one with strong rewards and a reasonable win time.
            farm=lv-1
            if args.profile=="rebalanced":
                won=[r for r in rows if r["win"] and r["level"]<lv]
                if won:farm=max(won,key=lambda r:B.STAGE_REWARD[r["level"]-1][0]/max(60,r["seconds"]))["level"]
            shop(farm,0);battle(farm)
    if g.sv["progress"]<lv:break
    print(json.dumps({"bot":bot,"profile":args.profile,"level":lv,"attempts":attempts[lv],"mel":g.sv["mel"],"pollen":g.sv["pollen"]}),flush=True)
claim()
out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
report=dict(bot=bot,style=style,profile=args.profile,progress=g.sv["progress"],attempts=dict(attempts),wins=dict(wins),actions=dict(counts),equipped=dict(uses),deployed=dict(deployed),seconds=round(sum(r["seconds"] for r in rows),1),mel=g.sv["mel"],pollen=g.sv["pollen"],owned=g.sv["owned"],rows=rows)
(out/f"{args.profile}-{bot:02}.json").write_text(json.dumps(report,indent=2))
print("CAMPAIGN_RESULT "+json.dumps({k:v for k,v in report.items() if k not in ("rows","owned")}),flush=True)
assert g.sv["progress"]<=40 and g.sv["empire"]["faction"]=="bees"
