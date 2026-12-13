"""Formicaria progression. Never mutates the bee profile or currencies."""
import datetime, math, random, time
import ant_roster
import ant_civilization

PRODUCTION_HOURS=48.
FOOD_CAP=4800.
CRYSTAL_CAP=48.

RARITY={
    "worker":"common","guard":"common","scout":"common","fire":"rare",
    "acid":"rare","shield":"rare","medic":"rare","royal":"legend",
}
RARITY.update(ant_roster.rarity())
CAPSULES={
    "soil":("Ou de terra","Earth egg","food",300,(80,19,1),30),
    "crystal":("Ou de cristall","Crystal egg","crystals",10,(45,45,10),12),
    "royal":("Ou reial","Royal egg","crystals",25,(0,65,35),4),
}
RELICS={
    "earth":("Segell de terra","Earth seal","Vida +6%","Health +6%","hp",.06,5),
    "fang":("Mandíbula ancestral","Ancestral mandible","Atac +6%","Attack +6%","attack",.06,6),
    "vein":("Veta de cristall","Crystal vein","Ingressos +8%","Income +8%","income",.08,7),
    "queen_seal":("Segell imperial","Imperial seal","Recàrrega −8%","Cooldown −8%","cd",.08,0),
    "origin_heart":("Fragment de l'Origen","Origin fragment","Atac +10%","Attack +10%","attack",.10,0),
    "guardian":("Emblema del guardià","Guardian emblem","Vida +10%","Health +10%","hp",.10,0),
}
SKINS={
    "earth":("Formiguer de terra","Earth anthill",36,0),
    "crystal":("Formiguer de cristall","Crystal anthill",33,3),
    "imperial":("Formiguer imperial","Imperial anthill",40,6),
    "origin":("Formiguer ancestral","Ancestral anthill",35,10),
}
ENEMY_NAMES={
    "corrupt_worker":("Obrera corrompuda","Corrupted worker"),
    "corrupt_guard":("Guàrdia corrompuda","Corrupted guard"),
    "corrupt_shooter":("Tiradora corrompuda","Corrupted shooter"),
    "corrupt_runner":("Exploradora corrompuda","Corrupted scout"),
    "corrupt_mystic":("Mística corrompuda","Corrupted mystic"),
    "root_worker":("Criatura de l'arrel","Root creature"),
    "root_sentinel":("Sentinella de l'arrel","Root sentinel"),
    "root_wisp":("Esperit de l'arrel","Root wisp"),
    "corrupt_queen":("Reina Corrompuda","Corrupted Queen"),
    "origin":("Cor de l'Origen","Heart of Origin"),
    "amber_sentry":("Sentinella d'ambre","Amber sentry"),
    "cave_mender":("Sanadora de les coves","Cave mender"),
    "seal_guardian":("Guardià del Segell","Seal Guardian"),
    "eternal_core":("Nucli Etern","Eternal Core"),
}
ITEMS={
    "provisions":("Provisions","Provisions","food",240,"+150 aliment inicial","+150 starting food"),
    "walls":("Mur reforçat","Reinforced wall","food",360,"+10% vida del formiguer","+10% colony health"),
    "pheromones":("Feromones","Pheromones","crystals",4,"+10% atac de l'exèrcit","+10% army attack"),
}
MUTATIONS={
    "armor":("Carapassa","Carapace","+15% vida","+15% health"),
    "force":("Mandíbules","Mandibles","+12% atac","+12% attack"),
    "agility":("Agilitat","Agility","+12% velocitat","+12% speed"),
}
DESCRIPTIONS={
    "worker":("Atac constant i desplegament econòmic.","Steady attacks and cheap deployment."),
    "guard":("Rep un 12% menys de dany.","Takes 12% less damage."),
    "scout":("Marca un enemic: rep un 12% més de dany.","Marks a foe: it takes 12% more damage."),
    "fire":("Atac d'àrea contra fins a dues altres criatures.","Area damage to up to two other creatures."),
    "acid":("Atac a distància que alenteix l'objectiu.","Ranged attack that slows its target."),
    "shield":("Protegeix les aliades properes que té darrere.","Protects nearby allies behind it."),
    "medic":("Cura fins a dues aliades ferides.","Heals up to two injured allies."),
    "royal":("Guàrdia d'elit amb un atac d'àrea.","Elite guard with area damage."),
}
DESCRIPTIONS.update(ant_roster.descriptions())
CHAMBERS={
    "fungus":("Jardí de fongs","Fungus garden","Produeix aliment","Produces food"),
    "mine":("Mina de cristalls","Crystal mine","Produeix cristalls","Produces crystals"),
    "armory":("Cambra de defensa","Defense chamber","Millora la vida del formiguer","Improves colony health"),
    "training":("Cambra d'entrenament","Training chamber","Millora l'atac de l'exèrcit","Improves army attack"),
}
def defaults():
    return dict(evo={},mut={},pity={k:0 for k in CAPSULES},fragments=0,
                living=dict(rooms={k:0 for k in CHAMBERS},food=0.,crystals=0.,last=0.),
                daily={"date":"","wins":0,"kills":0,"claimed":[],"gift":""},weekly={"date":"","wins":0,"kills":0,"claimed":[]},presets=[[],[],[]],exchange={"date":"","used":[0,0,0]},stars={},
                best_times={},civilization=None,story_seen_before=0,eggs_opened=0,mythics={},gene_levels={},genes={},relics=[],relic_equipped=[],skin="earth",seen_enemies=[],slot6=False,items={k:0 for k in ITEMS},armed={k:False for k in ITEMS},survival={"best":0.,"bosses":0,"runs":0})
def normalize(p,old=None):
    raw=old if isinstance(old,dict) else p
    d=defaults()
    def integer(k,limit):
        v=raw.get(k,0)
        return min(limit,max(0,v)) if isinstance(v,int) else 0
    d["fragments"]=integer("fragments",10**9);d["eggs_opened"]=integer("eggs_opened",10**9)
    d["story_seen_before"]=integer("story_seen_before",min(15,p["progress"]+1))
    for k in RARITY:
        if p["owned"].get(k,0)==15 and isinstance(raw.get("evo"),dict) and raw["evo"].get(k) is True:
            d["evo"][k]=True
            if isinstance(raw.get("mut"),dict) and raw["mut"].get(k) in MUTATIONS:d["mut"][k]=raw["mut"][k]
    if isinstance(raw.get("pity"),dict):
        for k,cap in CAPSULES.items():
            v=raw["pity"].get(k,0)
            if isinstance(v,int):d["pity"][k]=min(cap[-1]-1,max(0,v))
    living=raw.get("living")
    if isinstance(living,dict):
        rooms=living.get("rooms",{})
        if isinstance(rooms,dict):
            for k in CHAMBERS:
                v=rooms.get(k,0)
                if isinstance(v,int):d["living"]["rooms"][k]=min(5,max(0,v))
        for k,limit in (("food",FOOD_CAP),("crystals",CRYSTAL_CAP),("last",10**12)):
            v=living.get(k,0)
            if isinstance(v,(int,float)) and math.isfinite(v):d["living"][k]=min(limit,max(0.,float(v)))
    daily=raw.get("daily")
    if isinstance(daily,dict):
        for k in ("date","gift"):
            if isinstance(daily.get(k),str):d["daily"][k]=daily[k][:10]
        for k in ("wins","kills"):
            if isinstance(daily.get(k),int):d["daily"][k]=max(0,daily[k])
        if isinstance(daily.get("claimed"),list):d["daily"]["claimed"]=[k for k in ("wins","kills") if k in daily["claimed"]]
    weekly=raw.get("weekly")
    if isinstance(weekly,dict):
        if isinstance(weekly.get("date"),str):d["weekly"]["date"]=weekly["date"][:10]
        for k in ("wins","kills"):
            if isinstance(weekly.get(k),int):d["weekly"][k]=max(0,weekly[k])
        if isinstance(weekly.get("claimed"),list):d["weekly"]["claimed"]=[k for k in ("wins","kills") if k in weekly["claimed"]]
    if isinstance(raw.get("presets"),list):
        for i,deck in enumerate(raw["presets"][:3]):
            if isinstance(deck,list):d["presets"][i]=list(dict.fromkeys(k for k in deck if isinstance(k,str) and k in p["owned"]))[:6 if raw.get("slot6") is True and p["progress"]>=3 else 5]
    ex=raw.get("exchange")
    if isinstance(ex,dict) and isinstance(ex.get("date"),str) and isinstance(ex.get("used"),list):
        d["exchange"]["date"]=ex["date"][:10]
        for i,v in enumerate(ex["used"][:3]):
            if isinstance(v,int):d["exchange"]["used"][i]=max(0,v)
    for k in ("stars","best_times"):
        group=raw.get(k)
        if isinstance(group,dict):
            for lv in range(41,56):
                v=group.get(str(lv))
                if isinstance(v,(int,float)) and math.isfinite(v) and v>0:
                    d[k][str(lv)]=min(3,int(v)) if k=="stars" else float(v)
    if isinstance(raw.get("relics"),list):d["relics"]=[k for k in RELICS if k in raw["relics"]]
    if isinstance(raw.get("relic_equipped"),list):d["relic_equipped"]=list(dict.fromkeys(k for k in raw["relic_equipped"] if isinstance(k,str) and k in d["relics"]))[:2]
    skin=raw.get("skin")
    if isinstance(skin,str) and skin in SKINS and p["progress"]>=SKINS[skin][3]:d["skin"]=skin
    if isinstance(raw.get("seen_enemies"),list):d["seen_enemies"]=[k for k in ENEMY_NAMES if k in raw["seen_enemies"]]
    d["slot6"]=raw.get("slot6") is True and p["progress"]>=3
    for k in ITEMS:
        v=raw.get("items",{}).get(k,0) if isinstance(raw.get("items"),dict) else 0
        if isinstance(v,int):d["items"][k]=min(999,max(0,v))
        if d["items"][k]>0 and isinstance(raw.get("armed"),dict):d["armed"][k]=raw["armed"].get(k) is True
    surv=raw.get("survival")
    if isinstance(surv,dict):
        for k in ("best","bosses","runs"):
            v=surv.get(k,0)
            if isinstance(v,(int,float)) and math.isfinite(v) and v>=0:d["survival"][k]=float(v) if k=="best" else int(v)
    gl=raw.get("gene_levels");ga=raw.get("genes")
    if isinstance(gl,dict):
        d["gene_levels"]={k:min(3,v) for k,v in gl.items() if k in GENES and isinstance(v,int) and v>0}
    if isinstance(ga,dict):
        d["genes"]={k:v for k,v in ga.items() if k in p["owned"] and isinstance(v,str) and v in d["gene_levels"]}
    mythics=raw.get("mythics")
    if isinstance(mythics,dict) and p["progress"]>=10:
        for k in MYTHICS:
            v=mythics.get(k)
            if isinstance(v,dict) and k in d["evo"] and isinstance(v.get("level"),int):
                lv=max(1,min(3,v["level"]));choice=v.get("path","")
                d["mythics"][k]={"level":lv,"path":choice if lv>=3 and choice in ("a","b") else ""}
    # Preserve existing empire saves even while the mode is temporarily locked.
    if isinstance(raw.get("civilization"),dict):d["civilization"]=ant_civilization.normalize(raw["civilization"])
    p.update(d)
    p["deck"]=valid_deck(p,p["deck"]) or ["worker"]
    p["presets"]=[valid_deck(p,deck) for deck in p["presets"]]
    return p
def day(p,today=None):
    today=today or datetime.date.today().isoformat()
    d=p["daily"]
    # A clock rollback cannot reset already claimed rewards.
    if d["date"]<today:d.update(date=today,wins=0,kills=0,claimed=[])
    return d
def gift(p,today=None):
    d=day(p,today)
    if d["gift"]>=d["date"]:return False
    d["gift"]=d["date"];p["food"]+=150;p["crystals"]+=2
    return True
def daily_claim(p,k,today=None):
    d=day(p,today)
    goals={"wins":(2,200,2),"kills":(25,150,3)}
    if k not in goals or k in d["claimed"]:return False
    goal,f,c=goals[k]
    if d[k]<goal:return False
    d["claimed"].append(k);p["food"]+=f;p["crystals"]+=c
    return True
def record_battle(p,b):
    d=day(p);d["kills"]+=b.kills;d["wins"]+=int(bool(b.outcome))
    w=week(p);w["kills"]+=b.kills;w["wins"]+=int(bool(b.outcome))
    seen=set(p["seen_enemies"])|getattr(b,"seen",set());p["seen_enemies"]=[k for k in ENEMY_NAMES if k in seen]
    if b.outcome and not b.challenge:
        reward={45:"queen_seal",50:"origin_heart"}.get(b.level)
        if reward and reward not in p["relics"]:p["relics"].append(reward);p["relics"]=[k for k in RELICS if k in p["relics"]]
    if b.outcome and not b.challenge:
        k=str(b.level);rating=1+int(b.hp>=b.maxhp*.6)+int(b.time<=180)
        p["stars"][k]=max(p["stars"].get(k,0),rating)
        p["best_times"][k]=min(p["best_times"].get(k,b.time),b.time)
def open_eggs(p,key,count=1,rng=None):
    if key not in CAPSULES or count not in (1,10):return []
    rng=rng or random
    _,_,cur,cost,odds,pity=CAPSULES[key]
    if p[cur]<cost*count:return []
    p[cur]-=cost*count;results=[]
    for _ in range(count):
        r=rng.randrange(100)
        rarity="legend" if p["pity"][key]>=pity-1 or r>=odds[0]+odds[1] else "rare" if r>=odds[0] else "common"
        p["pity"][key]=0 if rarity=="legend" else p["pity"][key]+1
        k=rng.choice([k for k in RARITY if RARITY[k]==rarity])
        lv=p["owned"].get(k,0)
        if lv==15:p["fragments"]+=1;result="fragment"
        else:
            p["owned"][k]=lv+1
            if lv==0:p["stats"]["recruited"]+=1
            result="new" if not lv else "upgrade"
        p["eggs_opened"]+=1;results.append((k,result))
    return results
def evolve(p,k):
    if p["owned"].get(k)!=15 or p["evo"].get(k) or p["food"]<1800 or p["crystals"]<12:return False
    p["food"]-=1800;p["crystals"]-=12;p["evo"][k]=True
    return True
def mutate(p,k,kind):
    if kind not in MUTATIONS or not p["evo"].get(k) or p["mut"].get(k)==kind or p["fragments"]<3:return False
    p["fragments"]-=3;p["mut"][k]=kind
    return True
def multipliers(p,k):
    evo=1.15 if p.get("evo",{}).get(k) else 1.
    m=p.get("mut",{}).get(k)
    h,a,s=mythic_bonus(p,k)
    return h*evo*(1.15 if m=="armor" else 1.)*(1+.05*gene_level(p,k,"chitin")),a*evo*(1.12 if m=="force" else 1.),s*(1.12 if m=="agility" else 1.)*(1+.05*gene_level(p,k,"legs"))
def rates(p):
    r=p["living"]["rooms"]
    return 40*r["fungus"],.4*r["mine"]
def accrue(p,now=None):
    d=p["living"];now=time.time() if now is None else now
    if not d["last"]:d["last"]=now;return
    if now<=d["last"]:return
    hours=min(PRODUCTION_HOURS,(now-d["last"])/3600);f,c=rates(p)
    d["food"]=min(FOOD_CAP,d["food"]+f*hours);d["crystals"]=min(CRYSTAL_CAP,d["crystals"]+c*hours);d["last"]=now
def chamber_cost(p,k):
    lv=p["living"]["rooms"][k]
    return 350*(lv+1),2*lv
def build(p,k,now=None):
    if k not in CHAMBERS or p["living"]["rooms"][k]>=5:return False
    f,c=chamber_cost(p,k)
    if p["food"]<f or p["crystals"]<c:return False
    accrue(p,now);p["food"]-=f;p["crystals"]-=c;p["living"]["rooms"][k]+=1
    return True
def collect(p,now=None):
    accrue(p,now);d=p["living"];f,c=int(d["food"]),int(d["crystals"])
    d["food"]-=f;d["crystals"]-=c;p["food"]+=f;p["crystals"]+=c
    return f,c

def record_survival(p,b):
    d=p["survival"]
    d["best"]=max(d["best"],b.time);d["bosses"]=max(d["bosses"],b.survival_bosses);d["runs"]+=1
    food=int(b.time//3)+12*b.kills+300*b.survival_bosses
    crystals=3*b.survival_bosses
    p["food"]+=food;p["crystals"]+=crystals
    daily=day(p);daily["kills"]+=b.kills;week(p)["kills"]+=b.kills
    seen=set(p["seen_enemies"])|getattr(b,"seen",set());p["seen_enemies"]=[k for k in ENEMY_NAMES if k in seen]
    if b.survival_bosses and "guardian" not in p["relics"]:p["relics"].append("guardian");p["relics"]=[k for k in RELICS if k in p["relics"]]
    return food,crystals

def unlock_slot(p):
    if p["slot6"] or p["progress"]<3 or p["food"]<1200 or p["crystals"]<12:return False
    p["food"]-=1200;p["crystals"]-=12;p["slot6"]=True;return True
def buy_item(p,k):
    if k not in ITEMS:return False
    _,_,cur,cost,_,_=ITEMS[k]
    if p[cur]<cost or p["items"][k]>=999:return False
    p[cur]-=cost;p["items"][k]+=1;return True
def toggle_item(p,k):
    if k not in ITEMS or p["items"][k]<=0:return False
    p["armed"][k]=not p["armed"][k];return True
def selected_items(p):
    return {k for k in ITEMS if p.get("items",{}).get(k,0)>0 and p.get("armed",{}).get(k)}
def consume_items(p,selected):
    for k in selected:
        if p["items"][k]>0:p["items"][k]-=1
        if p["items"][k]<=0:p["armed"][k]=False

def forge_relic(p,k):
    if k not in RELICS or k in p["relics"]:return False
    cost=RELICS[k][-1]
    if not cost or p["fragments"]<cost:return False
    p["fragments"]-=cost;p["relics"].append(k);p["relics"]=[k for k in RELICS if k in p["relics"]];return True
def toggle_relic(p,k):
    if k not in p["relics"]:return False
    if k in p["relic_equipped"]:p["relic_equipped"].remove(k)
    elif len(p["relic_equipped"])<2:p["relic_equipped"].append(k)
    else:return False
    return True
def relic_bonuses(p):
    d={}
    for k in p.get("relic_equipped",[]):
        if k not in p.get("relics",[]) or k not in RELICS:continue
        effect,value=RELICS[k][4:6];d[effect]=d.get(effect,0.)+value
    return d
def choose_skin(p,k):
    if k not in SKINS or p["progress"]<SKINS[k][3] or p["skin"]==k:return False
    p["skin"]=k;return True

WEEKLY={"wins":(8,900,8),"kills":(180,700,10)}
EXCHANGES=((3,300,None),(10,1100,None),(30,3600,None))
CRAFT={"common":10,"rare":25,"legend":60}
def week(p,today=None):
    today=today or datetime.date.today()
    monday=(today-datetime.timedelta(days=today.weekday())).isoformat()
    d=p["weekly"]
    if d["date"]<monday:d.update(date=monday,wins=0,kills=0,claimed=[])
    return d
def weekly_claim(p,k):
    d=week(p)
    if k not in WEEKLY or k in d["claimed"]:return False
    goal,f,c=WEEKLY[k]
    if d[k]<goal:return False
    d["claimed"].append(k);p["food"]+=f;p["crystals"]+=c;return True
def exchange_state(p):
    d=p["exchange"];today=datetime.date.today().isoformat()
    if d["date"]<today:d.update(date=today,used=[0,0,0])
    return d
def exchange(p,i):
    if i not in range(3):return False
    d=exchange_state(p);cost,food,limit=EXCHANGES[i]
    if p["crystals"]<cost:return False
    p["crystals"]-=cost;p["food"]+=food;d["used"][i]+=1;return True
def craft(p,rarity):
    if rarity not in CRAFT or p["fragments"]<CRAFT[rarity]:return False
    keys=[k for k in RARITY if RARITY[k]==rarity and p["owned"].get(k,0)<15]
    if not keys:return False
    k=random.choice(keys);p["fragments"]-=CRAFT[rarity]
    if not p["owned"].get(k):p["stats"]["recruited"]+=1
    p["owned"][k]=p["owned"].get(k,0)+1;return True
def preset(p,i,load=False):
    if i not in range(3):return False
    if load:
        keys=valid_deck(p,p["presets"][i])
        if not keys:return False
        p["deck"]=keys[:]
    else:p["presets"][i]=p["deck"][:]
    return True
def balanced(p,ants):
    return len({ants[k][2] for k in p["deck"] if k in ants})>=3

EXTRA_ROOMS={
    "loot":("+8% aliment per enemic","+8% food per enemy"),
    "reserve":("+5% aliment inicial","+5% starting food"),
    "victory":("+5% aliment de victòria","+5% victory food"),
    "repair":("Regenera un 0,02% de vida/s","Regenerates 0.02% health/s"),
    "rally_cd":("-1 s de recàrrega de l'ordre","-1 s rally cooldown"),
    "heal_cd":("-1 s de recàrrega de la cura","-1 s heal cooldown"),
}

MYTHICS={
    "obsidian":("Colós d'Obsidiana","Obsidian Colossus","Bastió","Bastion","Mandíbula","Mandible"),
    "trapjaw":("Fúria de Formicària","Formicaria's Fury","Ferocitat","Ferocity","Agilitat","Agility"),
    "queen":("Corona Escarlata","Scarlet Crown","Protecció","Protection","Comandament","Command"),
}
def weight(p,k):return 2 if k in p.get("mythics",{}) else 1
def used(p):return sum(weight(p,k) for k in p["deck"])
def valid_deck(p,deck):
    cap=6 if p.get("slot6") else 5;out=[];total=0
    for k in deck:
        if k not in p["owned"] or k in out:continue
        w=weight(p,k)
        if total+w<=cap:out.append(k);total+=w
    return out
def ascend(p,k):
    if k not in MYTHICS or p["progress"]<10 or not p["evo"].get(k) or k in p["mythics"] or p["crystals"]<30 or p["fragments"]<40:return False
    if k in p["deck"] and used(p)>=(6 if p["slot6"] else 5):return False
    p["crystals"]-=30;p["fragments"]-=40;p["mythics"][k]={"level":1,"path":""}
    p["presets"]=[valid_deck(p,deck) for deck in p["presets"]];return True
def train_mythic(p,k):
    d=p["mythics"].get(k)
    if not d or d["level"]>=3:return False
    c=10*d["level"];f=15*d["level"]
    if p["crystals"]<c or p["fragments"]<f:return False
    p["crystals"]-=c;p["fragments"]-=f;d["level"]+=1;return True
def mythic_path(p,k,path):
    d=p["mythics"].get(k)
    if not d or d["level"]<3 or path not in ("a","b") or d["path"]==path:return False
    d["path"]=path;return True
def mythic_bonus(p,k):
    d=p.get("mythics",{}).get(k)
    if not d:return (1.,1.,1.)
    hp=atk=1.+.12*d["level"];speed=1.
    if d["path"]=="a":hp*=1.15
    elif d["path"]=="b":atk*=1.10;speed*=1.08
    return hp,atk,speed

GENES={
    "chitin":("Quitina reforçada","Reinforced chitin","+5% vida per nivell","+5% health per level"),
    "legs":("Potes lleugeres","Light legs","+5% velocitat per nivell","+5% speed per level"),
    "sap":("Saba vital","Vital sap","Recupera un 2% del dany causat","Heals 2% of damage dealt per level"),
    "senses":("Antenes sensibles","Sensitive antennae","+5% abast per nivell","+5% range per level"),
    "fiber":("Fibra elàstica","Elastic fiber","−3% interval d'atac per nivell","−3% attack interval per level"),
    "resin":("Resina protectora","Protective resin","−3% dany rebut per nivell","−3% incoming damage per level"),
}
def gene_level(p,k,kind):
    return p.get("gene_levels",{}).get(kind,0) if p.get("genes",{}).get(k)==kind else 0
def research_gene(p,k):
    if k not in GENES:return False
    lv=p["gene_levels"].get(k,0);cost=4+3*lv
    if lv>=3 or p["fragments"]<cost:return False
    p["fragments"]-=cost;p["gene_levels"][k]=lv+1;return True
def apply_gene(p,ant,k):
    if ant not in p["owned"] or k not in GENES or not p["gene_levels"].get(k) or p["genes"].get(ant)==k or p["fragments"]<3:return False
    p["fragments"]-=3;p["genes"][ant]=k;return True
