"""Reproducible 10-agent campaign audit. Only reads live BattleAnts game code."""
import os,sys,json,random,statistics,collections
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy";os.environ["PYGAME_HIDE_SUPPORT_PROMPT"]="1"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import ant_battle as A, empire_expansion as E, ant_progression as P

PLANS=[
 ("Principiant",["worker","guard","scout","fire","acid"],"basic",1.3),
 ("Ofensiu",["fire","scout","worker","acid","trapjaw"],"attack",.40),
 ("Defensiu",["guard","shield","medic","acid","fire"],"tank",.65),
 ("Economia",["harvester","worker","guard","acid","medic"],"economy",.55),
 ("Equilibrat",["guard","acid","fire","medic","scout"],"balanced",.55),
 ("Rapidesa",["scout","worker","trapjaw","fire","hunter"],"fast",.35),
 ("Distancia",["acid","weaver","guard","medic","crystal"],"range",.55),
 ("Suport",["guard","fungus","medic","fire","legionary"],"support",.65),
 ("Elit",["royal","queen","obsidian","acid","medic"],"elite",.70),
 ("Adaptatiu",["guard","fire","acid","medic","scout"],"adaptive",.40),
]
class Game:
    def __init__(self):
        self.sv={"empire":E.defaults(),"progress":40}
        self.sv["empire"]["faction"]="ants";self.state="ant_base"
    def save(self):pass
    def _go(self,state):self.state=state

def prepare(g,plan,attempt,rng):
    name,prefs,style,delay=plan;p=E.profile(g)
    for k in E.QUESTS:E.claim(g,k)
    for k in ("wins","kills"):P.daily_claim(p,k)
    # No daily gift, offline accrual, purchased resources or manually assigned upgrades.
    if style=="basic" and p["progress"]<2 and attempt==0:return
    if style=="adaptive" and attempt:
        prefs=["guard","acid","medic","royal","fire"] if p["progress"]>=4 else prefs
    for k in prefs:
        if k not in p["owned"] and p["food"]>=E.ANTS[k][6]+(80 if p["progress"] else 0):
            E.recruit(g,k)
            if sum(k in p["owned"] for k in prefs)>=5:break
    deck=[k for k in prefs if k in p["owned"]]
    for k in ("guard","worker","scout"):
        if k not in deck and len(deck)<5:deck.append(k)
    for k in list(p["deck"]):
        if k not in deck and len(p["deck"])>1:E.equip(g,k)
    for k in deck:
        if k not in p["deck"]:E.equip(g,k)
    for k in list(p["deck"]):
        if k not in deck and len(p["deck"])>1:E.equip(g,k)
    techs={"tank":["armor","support","economy"],"economy":["economy","readiness","force"],"support":["support","armor","force"]}.get(style,["force","armor","economy","readiness"])
    for k in techs:
        if E.research(g,k):break
    room={"tank":"fortress","economy":"logistics","support":"infirmary","fast":"nursery"}.get(style,"logistics")
    if p["progress"]>=2 and p["food"]>=300 and p["rooms"][room]<min(5,1+p["progress"]//3):E.room(g,room)
    # Purchase actual upgrades using real currency and the normal cost function.
    for _ in range(10):
        choices=[k for k in p["deck"] if p["owned"][k]<min(15,2+p["progress"]//2+attempt) and p["food"]>=80*p["owned"][k]]
        if not choices:break
        k=min(choices,key=lambda k:(p["owned"][k],prefs.index(k) if k in prefs else 10))
        if not E.upgrade(g,k):break
    if p["progress"]>=3:P.unlock_slot(p)
    for k in E.QUESTS:E.claim(g,k)

def act(b,plan,rng):
    name,prefs,style,delay=plan
    allies=[u for u in b.units if u.side==0 and u.hp>0];enemies=[u for u in b.units if u.side==1 and u.hp>0]
    close=any(abs(a.x-e.x)<170 for a in allies for e in enemies)
    if style!="basic":
        if allies and (close or max(a.x for a in allies)>700):b.command()
        if len(enemies)>=2 and close:b.resin()
        if sum(a.maxhp-a.hp for a in allies)>sum(a.maxhp for a in allies)*.12:b.heal()
    elif rng.random()<.30:
        if close:b.command();b.heal()
    wallet_goal=4 if style=="economy" else 3 if style in ("elite","range","adaptive","balanced","tank","support") else 2 if style!="basic" else 1
    if b.wallet<wallet_goal and (len(allies)>=2 or (style=="economy" and b.time<10)) and b.food>=70*b.wallet+45:
        b.expand_wallet()
    scores=[]
    for j,k in enumerate(b.deck):
        cost=A.SPECS[k][0]
        if cost>b.food or b.cds[j]>0:continue
        n=sum(a.key==k for a in allies)
        score=12-(prefs.index(k) if k in prefs else 5)-n*4+rng.random()*(6 if style=="basic" else 1.8)
        if k in ("guard","shield","royal","obsidian","carpenter","mason") and not any(a.key in ("guard","shield","royal","obsidian","carpenter","mason") for a in allies):score+=9
        if k in ("medic","fungus") and len(allies)<2:score-=12
        if k=="harvester" and b.time<35 and n==0:score+=9
        if style=="basic":score=rng.random()*10
        scores.append((score,j))
    for _,j in sorted(scores,reverse=True):
        if b.deploy(j):break

def run(idx):
    plan=PLANS[idx];rng=random.Random(301+idx);g=Game();p=E.profile(g);rows=[]
    for level in range(41,56):
        won=False
        for attempt in range(4):
            prepare(g,plan,attempt,rng)
            assert A.start(g,level,E)
            b=g.ant_battle;start_food=p["food"];start_levels=dict(p["owned"]);start_rooms=dict(p["rooms"])
            step=0;next_action=0.;peak=0;minhp=1.;deploys=collections.Counter()
            while b.outcome is None and b.time<600:
                if b.time>=next_action:
                    before=b.deployed
                    act(b,plan,rng)
                    if b.deployed>before:deploys[b.units[-1].key]+=1
                    next_action=b.time+plan[3]*(.85+rng.random()*.30)
                    peak=max(peak,len([u for u in b.units if u.side==0]));minhp=min(minhp,b.hp/b.maxhp)
                b.step(A.STEP);step+=1
            timeout=b.outcome is None
            if not timeout:A.finish(g,E)
            row=dict(level=level-40,attempt=attempt+1,win=b.outcome is True,timeout=timeout,seconds=round(b.time,1),hp=round(max(0,b.hp/b.maxhp)*100,1),minhp=round(max(0,minhp)*100,1),enemy_hp=round(max(0,b.enemy_hp/b.enemy_maxhp)*100,1),kills=b.kills,deployed=b.deployed,peak=peak,wallet=b.wallet,deck=list(b.deck),levels=start_levels,rooms=start_rooms,spendable_food=start_food,deploys=dict(deploys))
            rows.append(row)
            if b.outcome is True:won=True;break
            if timeout:g._go("ant_base")
        if not won:break
    return dict(bot=idx+1,name=plan[0],cleared=p["progress"],rows=rows)

if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(run,range(10)))
    out=Path("battleants-audit");out.mkdir(exist_ok=True)
    (out/"results.json").write_text(json.dumps(results,indent=2))
    print("BOTS "+json.dumps([{"bot":r["name"],"cleared":r["cleared"],"attempts":len(r["rows"]),"losses":sum(not x["win"] for x in r["rows"])} for r in results]),flush=True)
    for level in range(1,16):
        rows=[x for r in results for x in r["rows"] if x["level"]==level]
        first=[x for x in rows if x["attempt"]==1];wins=[x for x in rows if x["win"]]
        print("LEVEL "+json.dumps(dict(level=level,reached=len(first),first_wins=sum(x["win"] for x in first),cleared=len(wins),attempts=len(rows),median_time=round(statistics.median(x["seconds"] for x in wins),1) if wins else None,median_hp=round(statistics.median(x["hp"] for x in wins),1) if wins else None,median_min_hp=round(statistics.median(x["minhp"] for x in wins),1) if wins else None,timeouts=sum(x["timeout"] for x in rows))),flush=True)
    print("AUDIT_COMPLETE",flush=True)
