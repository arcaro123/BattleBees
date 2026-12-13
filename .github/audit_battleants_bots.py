"""Ten deterministic BattleAnts playstyles, using the shipped Python engine.
Each fresh campaign has a bounded replay budget; maxed survival is a separate fixture.
No game data, saves, balancing constants or web assets are modified.
"""
import copy, json, os, random, sys
from pathlib import Path
from collections import Counter
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"]="1"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import empire_expansion as E
import ant_battle as A
import ant_progression as P

# recruitment priorities, research priorities, room priorities, action interval,
# wallet target and threshold, unit-level priority
BOTS=[
("balanced",["guard","acid","medic","scout","royal","worker"],["force","armor","economy","readiness","support","speed"],["storage","fortress","nursery"],.65,4,235),
("beginner",["worker","guard","scout","fire","medic"],["armor","force","speed"],["fortress","storage"],1.6,2,200),
("rush",["scout","worker","hunter","trapjaw","fire","guard"],["force","readiness","speed"],["nursery","logistics","storage"],.45,3,200),
("defensive",["guard","shield","medic","mason","acid","obsidian"],["armor","support","economy"],["fortress","infirmary","storage"],.8,4,240),
("ranged",["guard","acid","weaver","crystal","medic","amber"],["force","armor","readiness"],["storage","nursery","fortress"],.55,4,235),
("economy",["harvester","guard","acid","fungus","royal","worker"],["economy","readiness","force","armor"],["logistics","storage","nursery"],.65,6,190),
("support",["guard","medic","fungus","legionary","acid","queen"],["support","armor","force"],["infirmary","nursery","fortress"],.7,4,230),
("area",["guard","fire","leafcutter","royal","medic","acid"],["force","readiness","economy","armor"],["storage","nursery","fortress"],.6,4,235),
("mark_combo",["scout","hunter","guard","amber","acid","medic"],["force","speed","readiness"],["nursery","storage","fortress"],.55,4,225),
("elite",["guard","royal","obsidian","crystal","queen","medic"],["force","armor","economy","support"],["storage","fortress","nursery"],.6,5,280),
]
class Game:
    def __init__(self):
        self.sv={"progress":40,"empire":E.defaults()};self.state="base"
        assert E.enter(self)
    def _go(self,state):self.state=state
    def save(self):pass

def invest(g,bot):
    name,order,tech,rooms,_,_,_=bot
    p=E.profile(g)
    for k in E.QUESTS:E.claim(g,k)
    for k in order:
        if k not in p["owned"] and p["food"]>=E.ANTS[k][6]+80:
            E.recruit(g,k)
            if name=="beginner":break
    if p["progress"]>=3:P.unlock_slot(p)
    desired=[k for k in order if k in p["owned"]]
    desired+= [k for k in ("guard","worker","scout") if k in p["owned"] and k not in desired]
    p["deck"]=P.valid_deck(p,desired)
    for k in tech:
        E.research(g,k)
    for k in rooms:
        if p["rooms"][k]<4 and p["food"]>=150*p["rooms"][k]+180:
            E.room(g,k)
    for k in E.QUESTS:E.claim(g,k)
    for _ in range(24):
        candidates=sorted((k for k in p["deck"] if p["owned"][k]<15),key=lambda k:(p["owned"][k],order.index(k) if k in order else 100))
        if not candidates or not E.upgrade(g,candidates[0]):break
    for k in E.QUESTS:E.claim(g,k)
    # Equip earned relics without adding any resources.
    for k in ("origin_heart","queen_seal","guardian"):
        if k in p["relics"] and k not in p["relic_equipped"] and len(p["relic_equipped"])<2:P.toggle_relic(p,k)

def fight(g,bot,rng,lv=None,survival=False,max_seconds=600):
    name,order,_,_,cadence,wallet,threshold=bot
    if g.state=="ant_battle":g._go("ant_campaign")
    assert (A.begin_survival(g,E) if survival else A.start(g,lv,E))
    b=g.ant_battle;counts=Counter();next_action=0.
    for _ in range(int(max_seconds/A.STEP)):
        if b.time+1e-8>=next_action:
            indices=sorted(range(len(b.deck)),key=lambda j:order.index(b.deck[j]) if b.deck[j] in order else 99)
            if name=="beginner":rng.shuffle(indices)
            if name=="economy" and b.wallet<wallet and b.food>threshold:b.expand_wallet()
            for j in indices:
                if b.deploy(j):counts[b.deck[j]]+=1
            if name!="beginner" or rng.random()<.5:
                b.command();b.heal()
            if name!="beginner" and any(u.side==1 and u.hp>0 for u in b.units):b.resin()
            if b.wallet<wallet and b.food>threshold:b.expand_wallet()
            next_action=b.time+cadence*(.85+.30*rng.random())
        b.step(A.STEP)
        if b.outcome is not None:break
    result=dict(level=lv,survival=survival,won=b.outcome is True,timed_out=b.outcome is None,
                seconds=round(b.time,2),hp_percent=round(100*b.hp/b.maxhp,1),
                enemy_hp_percent=round(100*b.enemy_hp/b.enemy_maxhp,1),kills=b.kills,
                bosses=b.survival_bosses,deck=list(b.deck),deployments=dict(counts))
    if b.outcome is None:
        # End a capped survival run via the normal finish path; no campaign victory awarded.
        if survival:b.outcome=False;A.finish(g,E)
        else:g._go("ant_campaign")
    else:A.finish(g,E)
    return result

def run(i):
    bot=BOTS[i];rng=random.Random(74100+i);g=Game();p=E.profile(g)
    campaign=[];replays=[];survival=[];budget=12
    for lv in sorted(A.MISSIONS):
        success=False
        for attempt in range(1,6):
            invest(g,bot)
            r=fight(g,bot,rng,lv);r["attempt"]=attempt;campaign.append(r)
            if r["won"]:success=True;break
            if lv>min(A.MISSIONS) and budget:
                replay=fight(g,bot,rng,lv-1);replays.append(replay);budget-=1
        if not success:break
    if p["progress"]>=3:
        invest(g,bot);survival.append({"profile":"earned",**fight(g,bot,rng,survival=True,max_seconds=1800)})
    earned=dict(progress=p["progress"],food=p["food"],crystals=p["crystals"],owned=dict(p["owned"]),research=dict(p["research"]),rooms=dict(p["rooms"]))
    # Explicit synthetic endgame control: equal max levels and research for all strategies.
    # This profile is separate from the fresh campaign, with no claimed natural progression.
    h=Game();q=E.profile(h);q["progress"]=len(A.MISSIONS);q["slot6"]=True
    q["owned"]={k:15 for k in E.ANTS};q["research"]={k:3 for k in E.TECH};q["rooms"]={k:10 for k in E.ROOMS}
    q["evo"]={k:True for k in E.ANTS};q["living"]["rooms"]={k:5 for k in P.CHAMBERS}
    q["deck"]=P.valid_deck(q,bot[1])
    q["relics"]=list(P.RELICS);q["relic_equipped"]=["origin_heart","guardian"]
    survival.append({"profile":"max_level_control",**fight(h,bot,rng,survival=True,max_seconds=1800)})
    report=dict(bot=i+1,strategy=bot[0],earned=earned,campaign=campaign,replays=replays,survival=survival)
    Path("bot-results").mkdir(exist_ok=True)
    Path(f"bot-results/bot-{i+1:02}.json").write_text(json.dumps(report,indent=2))
    print("BOT_RESULT "+json.dumps(report,separators=(",",":")),flush=True)

if __name__=="__main__":
    run(int(sys.argv[1])-1)
