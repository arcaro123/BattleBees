"""Independent Formicaria civilization simulation. No campaign or bee currency writes."""
import math

W,H=16,9
MAX_POP=180
CAMPAIGN_REQUIRED=15

def unlocked(profile):return profile.get("progress",0)>=CAMPAIGN_REQUIRED
ROLES=("gather","builder","scholar","guard")
TRAITS={
 "wings":("Ales","Wings","gather",.55),"vision":("Visió","Vision","scholar",.35),"agility":("Agilitat","Agility","guard",.35),
 "shell":("Carapassa","Shell","guard",.65),"endurance":("Resistència","Endurance","builder",.40),"longevity":("Longevitat","Longevity","gather",.30),
 "camouflage":("Camuflatge","Camouflage","guard",.45),"perception":("Percepció","Perception","scholar",.40),"adaptation":("Adaptació","Adaptation","builder",.35),
 "silk":("Seda","Silk","builder",.65),"climb":("Escalada","Climbing","gather",.35),"vibration":("Vibracions","Vibrations","guard",.35),
 "strength":("Força","Strength","builder",.60),"senses":("Sentits","Senses","scholar",.40),"speed":("Velocitat","Speed","gather",.40),
 "water":("Adaptació aquàtica","Aquatic adaptation","gather",.40),"leap":("Salt","Leap","guard",.40),"balance":("Equilibri","Balance","builder",.35),
}
# name, appearance, challenge rating, three hereditary traits, intelligence threshold
ANIMALS={
 "beetle":("Escarabat","Beetle",24,("shell","strength","senses"),0),
 "spider":("Aranya","Spider",35,("silk","climb","vibration"),0),
 "frog":("Granota","Frog",57,("water","leap","balance"),1),
 "lizard":("Sargantana","Lizard",76,("camouflage","perception","adaptation"),1),
 "bird":("Ocell","Bird",105,("wings","vision","agility"),2),
 "turtle":("Tortuga","Turtle",127,("shell","endurance","longevity"),2),
 "mouse":("Ratolí","Mouse",155,("speed","senses","strength"),3),
 "deer":("Cérvol","Deer",205,("strength","endurance","perception"),3),
 "human":("Presència humana","Human presence",260,(),4),
}
# food, stone, unlock tier, allowed layer, effect, names
BUILDINGS={
 "tunnel":(0,14,0,"under",0,"Túnel","Tunnel"),
 "farm":(32,18,0,"both",1,"Jardí de fongs","Fungus garden"),
 "store":(20,30,0,"both",1,"Magatzem","Storage"),
 "nursery":(50,35,0,"both",1,"Incubadora","Nursery"),
 "workshop":(40,40,0,"both",1,"Taller","Workshop"),
 "watch":(35,45,0,"both",1,"Refugi defensiu","Defense shelter"),
 "lab":(65,45,1,"both",1,"Laboratori","Laboratory"),
 "archive":(70,65,2,"both",1,"Arxiu","Archive"),
 "garden":(80,40,2,"surface",1,"Jardí exterior","Surface garden"),
 "genetics":(95,75,2,"both",1,"Cambra genètica","Genetics chamber"),
 "school":(100,75,3,"both",1,"Escola","School"),
 "embassy":(150,120,4,"surface",1,"Pavelló de contacte","Contact pavilion"),
 "quarry":(65,55,1,"surface",1,"Pedrera","Quarry"),
 "residence":(85,75,2,"surface",1,"Habitatge","Residence"),
}
# Descriptions match the actual simulation rates and unlock rules.
BUILDING_INFO={
 "entrance":("Connecta la superfície i les galeries.","Connects surface and tunnels."),
 "core":("Cambra de Meruem. +10 defensa.","Meruem's chamber. +10 defense."),
 "tunnel":("Espai excavat per construir una sala.","Excavated space for a room."),
 "farm":("+1,35 aliment/s.","+1.35 food/s."),
 "store":("+200 capacitat d'aliment i +220 de materials.","+200 food and +220 material capacity."),
 "nursery":("+8 població; redueix l'interval de naixement fins al mínim de 8 s.","+8 population; reduces birth interval down to 8 s."),
 "workshop":("+0,8 materials/s.","+0.8 materials/s."),
 "watch":("+12 defensa de la colònia.","+12 colony defense."),
 "lab":("+0,75 coneixement/s.","+0.75 knowledge/s."),
 "archive":("+0,65 coneixement/s.","+0.65 knowledge/s."),
 "garden":("+2,7 aliment/s.","+2.7 food/s."),
 "genetics":("Permet incubar una híbrida per mostra única.","Hatch one hybrid per unique sample."),
 "school":("+5 població i +0,8 coneixement/s.","+5 population and +0.8 knowledge/s."),
 "embassy":("Permet establir acords en l'última era.","Enables agreements in the final era."),
 "quarry":("+1,1 materials/s.","+1.1 materials/s."),
 "residence":("+6 capacitat de població.","+6 population capacity."),
}
def building_catalog(layer="all"):
    return [k for k,v in BUILDINGS.items() if k!="tunnel" and (layer=="all" or v[3] in ("both",layer))]
TECHS=(
 (0,0,"Colònia primitiva","Primitive colony"),
 (45,8,"Colònia organitzada","Organized colony"),
 (110,13,"Civilització avançada","Advanced civilization"),
 (220,20,"Imperi evolucionat","Evolved empire"),
 (400,28,"Civilització intel·ligent","Intelligent civilization"),
)
MILESTONES=(
 ("Els primers túnels","First tunnels","Meruem","Després de derrotar el Nucli Etern, reconstruirem Formicària pedra a pedra.","After defeating the Eternal Core, we will rebuild Formicaria stone by stone."),
 ("Una nova societat","A new society","Ariadna","Les formigues han après a repartir les tasques. Podem construir una societat.","The ants have learned to share tasks. We can build a society."),
 ("L'herència de la natura","Nature's inheritance","Arxivera","Cada criatura ens deixa una herència única. Només una nova formiga la podrà portar.","Each creature leaves a unique inheritance. Only one new ant can carry it."),
 ("Més enllà de les galeries","Beyond the galleries","Meruem","El nostre poble ha après a crear, no només a sobreviure.","Our people have learned to create, not merely survive."),
 ("Els visitants","The visitors","Ariadna","Els humans han descobert la colònia. Hem de protegir el nostre poble i demostrar que podem comunicar-nos.","Humans have discovered the colony. We must protect our people and show that we can communicate."),
 ("Un futur compartit","A shared future","Meruem","Un rei no necessita sotmetre el món per demostrar el seu valor. Formicària ha guanyat el dret a decidir el seu futur.","A king does not need to rule the world to prove his worth. Formicaria has earned the right to decide its future."),
)
def key(x,y):return f"{x},{y}"
def coords(k):return tuple(map(int,k.split(",")))
def defaults():
    return dict(tiles={"7,2":"entrance","7,3":"core","7,4":"tunnel","6,4":"farm","8,4":"nursery"},
        food=150.,stone=110.,science=0.,population=10,roles={"gather":5,"builder":2,"scholar":1,"guard":2},
        auto=False,tier=0,clock=0.,birth=0.,raid_in=95.,raid=None,raids=0,wins=0,defended=0,
        samples=[],hybrids=[],next_sample=1,next_ant=1,integrity=100.,milestones=[0],
        trust=0,ending=False,log=[],selected="farm",excavation=None)
def num(v,default,lo,hi):
    return min(hi,max(lo,float(v))) if isinstance(v,(int,float)) and math.isfinite(v) else default
def integer(v,default,lo,hi):return int(num(v,default,lo,hi))
def normalize(raw):
    d=defaults()
    if not isinstance(raw,dict):return d
    for k,hi in (("food",100000),("stone",100000),("science",100000),("clock",10**9),("birth",60),("raid_in",180),("integrity",100)):
        d[k]=num(raw.get(k),d[k],0,hi)
    for k,hi in (("population",MAX_POP),("tier",4),("raids",10**8),("wins",10**8),("defended",10**8),("trust",3),("next_sample",10**9),("next_ant",10**9)):
        d[k]=integer(raw.get(k),d[k],1 if k.startswith("next_") else 0,hi)
    d["population"]=max(4,d["population"])
    d["auto"]=raw.get("auto") is True
    if isinstance(raw.get("tiles"),dict):
        t={"7,2":"entrance","7,3":"core"}
        for k,v in raw["tiles"].items():
            if not isinstance(k,str) or not isinstance(v,str) or v not in BUILDINGS:continue
            try:x,y=coords(k)
            except (ValueError,TypeError):continue
            if 0<=x<W and 2<=y<H and k==key(x,y) and k not in t:
                layer=BUILDINGS[v][3]
                if (y==2 and layer!="under") or (y>=3 and layer!="surface"):t[k]=v
        # Drop disconnected imported tiles, keep the permanent entrance and core.
        connected={"7,2","7,3"}
        for _ in range(W*H):
            added={k for k in t if k not in connected and any(key(x+dx,y+dy) in connected for x,y in [coords(k)] for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))}
            if not added:break
            connected.update(added)
        d["tiles"]={k:v for k,v in t.items() if k in connected}
    job=raw.get("excavation")
    if isinstance(job,dict):
        x=integer(job.get("x"),-1,-1,W);y=integer(job.get("y"),-1,-1,H)
        if dig_site(d,x,y):
            total=dig_duration(x,y);d["excavation"]={"x":x,"y":y,"remaining":num(job.get("remaining"),total,0,total),"total":total}
    if isinstance(raw.get("roles"),dict):d["roles"]={r:integer(raw["roles"].get(r),0,0,MAX_POP) for r in ROLES}
    seen=set()
    if isinstance(raw.get("hybrids"),list):
        for a in raw["hybrids"][:MAX_POP]:
            if not isinstance(a,dict):continue
            source=a.get("source");sid=integer(a.get("sample"),0,0,10**9);aid=integer(a.get("id"),0,0,10**9)
            if source not in ANIMALS or not ANIMALS[source][3] or not sid or not aid or sid in seen:continue
            if any(z["id"]==aid for z in d["hybrids"]):continue
            seen.add(sid)
            d["hybrids"].append(dict(id=aid,sample=sid,source=source,traits=list(ANIMALS[source][3]),role=a.get("role") if a.get("role") in ROLES else "gather"))
    d["hybrids"]=d["hybrids"][:d["population"]]
    if isinstance(raw.get("samples"),list):
        for a in raw["samples"][:10000]:
            if not isinstance(a,dict):continue
            sid=integer(a.get("id"),0,0,10**9);source=a.get("source")
            if not sid or sid in seen or source not in ANIMALS or not ANIMALS[source][3]:continue
            seen.add(sid);d["samples"].append({"id":sid,"source":source})
    d["next_sample"]=max(d["next_sample"],max(seen,default=0)+1)
    d["next_ant"]=max(d["next_ant"],max((a["id"] for a in d["hybrids"]),default=0)+1)
    raid=raw.get("raid")
    if isinstance(raid,dict) and raid.get("kind") in ANIMALS:
        power=num(raid.get("power"),ANIMALS[raid["kind"]][2],1,100000)
        d["raid"]={"kind":raid["kind"],"power":power,"hp":num(raid.get("hp"),power,0,power),"elapsed":num(raid.get("elapsed"),0,0,120)}
    d["ending"]=raw.get("ending") is True and d["trust"]>=3 and d["tier"]==4
    d["milestones"]=list(range(d["tier"]+1))+([5] if d["ending"] else [])
    if isinstance(raw.get("log"),list):d["log"]=[a for a in raw["log"][-12:] if isinstance(a,str) and a in ("birth","win","loss","hatch","tier","contact","peace","repair","build","dig","excavated")]
    fix_roles(d);return d

def count(d,kind):return sum(v==kind for v in d["tiles"].values())
def capacity(d):return min(MAX_POP,14+count(d,"nursery")*8+count(d,"school")*5+count(d,"residence")*6)
def limits(d):return 240+count(d,"store")*200,200+count(d,"store")*220
def fix_roles(d):
    available=max(0,d["population"]-len(d["hybrids"]))
    for r in ROLES:
        d["roles"][r]=min(available,max(0,int(d["roles"].get(r,0))))
        available-=d["roles"][r]
    d["roles"]["gather"]+=available
def note(d,k):d["log"]=(d["log"]+[k])[-12:]
def terrain(x,y):
    # Stable geology: immutable coordinate seed, never regenerated by reload.
    if y<3:return "surface"
    if (x,y) in ((5,4),(7,5)):return "earth"
    return "rock" if ((x*37+y*53+x*y*11)%19)<(3+min(3,y-3)) else "earth"
def dig_duration(x,y):return 12. if terrain(x,y)=="rock" else 5.
def dig_site(d,x,y):
    return 0<=x<W and 3<=y<H and y<=4+d["tier"] and key(x,y) not in d["tiles"] and any(key(x+dx,y+dy) in d["tiles"] for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))
def can_dig(d,x,y):
    return d.get("excavation") is None and dig_site(d,x,y) and workers(d,"builder")>0 and d["food"]>=(5 if terrain(x,y)=="rock" else 2)
def excavate(d,x,y):
    if not can_dig(d,x,y):return False
    total=dig_duration(x,y);d["food"]-=5 if terrain(x,y)=="rock" else 2
    d["excavation"]={"x":x,"y":y,"remaining":total,"total":total};note(d,"dig");return True
def advance_excavation(d,dt):
    job=d.get("excavation")
    if not job:return
    speed=workers(d,"builder")*(1+.18*d["tier"])
    job["remaining"]=max(0.,job["remaining"]-dt*speed)
    if job["remaining"]<=0:
        x,y=job["x"],job["y"]
        if dig_site(d,x,y):
            d["tiles"][key(x,y)]="tunnel"
            d["stone"]=min(limits(d)[1],d["stone"]+(12 if terrain(x,y)=="rock" else 2))
            note(d,"excavated")
        d["excavation"]=None
def can_build(d,x,y,kind):
    if kind not in BUILDINGS or not(0<=x<W and 2<=y<H):return False
    existing=d["tiles"].get(key(x,y))
    # Underground rooms can only occupy a previously excavated tunnel.
    if y>=3:
        if existing!="tunnel" or kind=="tunnel":return False
    elif existing is not None and not(kind=="embassy" and existing in BUILDINGS and existing!="embassy"):return False
    f,s,t,layer,*_=BUILDINGS[kind]
    if d["tier"]<t or y>4+d["tier"] or (layer=="under" and y<3) or (layer=="surface" and y>=3):return False
    if d["food"]<f or d["stone"]<s:return False
    return any(key(x+dx,y+dy) in d["tiles"] for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))
def build(d,x,y,kind):
    if not can_build(d,x,y,kind):return False
    f,s,*_=BUILDINGS[kind];previous=d["tiles"].get(key(x,y))
    d["food"]-=f;d["stone"]-=s
    if previous in BUILDINGS and previous!="tunnel":
        pf,ps,*_=BUILDINGS[previous];d["food"]+=pf//3;d["stone"]+=ps//3
    d["tiles"][key(x,y)]=kind;note(d,"build");return True
def remove(d,x,y):
    k=key(x,y);kind=d["tiles"].get(k)
    if kind not in BUILDINGS or kind=="tunnel":return False
    if y>=3:
        # Demolition removes furnishings, never fills an excavated chamber with soil.
        d["tiles"][k]="tunnel";f,s,*_=BUILDINGS[kind];d["food"]+=f//3;d["stone"]+=s//3;return True
    tiles=dict(d["tiles"]);del tiles[k]
    seen={"7,2","7,3"}
    for _ in range(W*H):
        added={a for a in tiles if a not in seen and any(key(xx+dx,yy+dy) in seen for xx,yy in [coords(a)] for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))}
        if not added:break
        seen.update(added)
    if len(seen)!=len(tiles):return False
    d["tiles"]=tiles;f,s,*_=BUILDINGS[kind];d["food"]+=f//3;d["stone"]+=s//3;return True
def transfer(d,role,delta):
    if role not in ROLES:return False
    other="gather" if role!="gather" else "builder"
    source,target=(other,role) if delta>0 else (role,other)
    if d["roles"][source]<=0:return False
    d["roles"][source]-=1;d["roles"][target]+=1;return True
def workers(d,role):
    return d["roles"][role]+sum(1+sum(TRAITS[t][3] for t in a["traits"] if TRAITS[t][2]==role) for a in d["hybrids"] if a["role"]==role)
def rates(d):
    return (workers(d,"gather")*.32+count(d,"farm")*1.35+count(d,"garden")*2.7-d["population"]*.065,
            workers(d,"builder")*.40+count(d,"workshop")*.8+count(d,"quarry")*1.1,
            workers(d,"scholar")*.20+count(d,"lab")*.75+count(d,"archive")*.65+count(d,"school")*.8)
def defense(d):
    return workers(d,"guard")*4.5+count(d,"watch")*12+count(d,"core")*10+d["tier"]*7
def research(d):
    if d["tier"]>=4:return False
    price,pop,*_=TECHS[d["tier"]+1]
    if d["science"]<price or d["population"]<pop:return False
    d["science"]-=price;d["tier"]+=1;d["milestones"].append(d["tier"]);note(d,"tier");return True
def hatch(d,sid):
    if d["tier"]<2 or not count(d,"genetics") or d["food"]<40 or d["population"]>=capacity(d):return False
    sample=next((a for a in d["samples"] if a["id"]==sid),None)
    if sample is None:return False
    source=sample["source"];traits=list(ANIMALS[source][3])
    if len(traits)!=3:return False
    d["samples"].remove(sample);d["food"]-=40
    role=max(ROLES,key=lambda r:sum(TRAITS[t][3] for t in traits if TRAITS[t][2]==r))
    d["hybrids"].append(dict(id=d["next_ant"],sample=sid,source=source,traits=traits,role=role))
    d["next_ant"]+=1;d["population"]+=1;note(d,"hatch");return True
def assign_hybrid(d,aid,role):
    if role not in ROLES:return False
    for a in d["hybrids"]:
        if a["id"]==aid:a["role"]=role;return True
    return False
def repair(d):
    if d["integrity"]>=100 or d["stone"]<18:return False
    d["stone"]-=18;d["integrity"]=min(100,d["integrity"]+24);note(d,"repair");return True
def contact(d):
    if d["tier"]<4 or not count(d,"embassy") or d["trust"]>=3 or d["science"]<70 or d["defended"]<=d["trust"]:return False
    d["science"]-=70;d["trust"]+=1;note(d,"contact")
    if d["trust"]>=3:d["ending"]=True;d["milestones"].append(5);note(d,"peace")
    return True
def new_raid(d):
    eligible=[k for k,v in ANIMALS.items() if v[4]<=d["tier"] and (k!="human" or not d["ending"])]
    top=[k for k in eligible if ANIMALS[k][4]==d["tier"]]
    # New threats are introduced at each intelligence level, older animals remain.
    pool=top if top and d["raids"]%3!=2 else eligible
    kind=pool[d["raids"]%len(pool)]
    power=ANIMALS[kind][2]*(1+min(.9,d["raids"]*.022))
    d["raid"]={"kind":kind,"power":power,"hp":power,"elapsed":0.};d["raids"]+=1
def finish_raid(d,win):
    a=d["raid"];kind=a["kind"]
    if win:
        d["wins"]+=1
        if kind=="human":d["defended"]+=1
        else:
            d["samples"].append({"id":d["next_sample"],"source":kind});d["next_sample"]+=1
        d["food"]+=18;d["science"]+=8;note(d,"win")
    else:
        # Abstract setback, never permanently destroys the player's colony.
        d["food"]*=.87;d["stone"]*=.90;d["integrity"]=max(20,d["integrity"]-16);note(d,"loss")
    d["raid"]=None;d["raid_in"]=max(40,100-d["tier"]*11)
def step(d,dt):
    dt=max(0.,min(1.,dt));d["clock"]+=dt
    if d["auto"] and d["tier"]>=1:
        n=max(0,d["population"]-len(d["hybrids"]))
        guards=min(n,int(n*(.38 if d["raid"] else .25)))
        scholars=min(n-guards,max(1,int(n*.20)))
        builders=min(n-guards-scholars,max(1,int(n*.20)))
        d["roles"]=dict(guard=guards,scholar=scholars,builder=builders,gather=n-guards-scholars-builders)
    f,s,r=rates(d);fl,sl=limits(d)
    d["food"]=min(fl,max(0,d["food"]+f*dt));d["stone"]=min(sl,max(0,d["stone"]+s*dt));d["science"]=min(100000,d["science"]+r*dt)
    advance_excavation(d,dt)
    d["birth"]+=dt
    interval=max(8,28-count(d,"nursery")*3-d["tier"]*2)
    if d["birth"]>=interval:
        d["birth"]=min(interval,d["birth"]-interval if d["population"]<capacity(d) and d["food"]>=12 else interval)
        if d["population"]<capacity(d) and d["food"]>=12:
            d["food"]-=12;d["population"]+=1;d["roles"]["gather"]+=1;note(d,"birth")
    if d["raid"]:
        a=d["raid"];a["elapsed"]+=dt
        a["hp"]=max(0.,a["hp"]-defense(d)*.075*(.6+.4*d["integrity"]/100)*dt)
        if a["hp"]<=0:finish_raid(d,True)
        elif a["elapsed"]>=34:finish_raid(d,False)
    else:
        d["raid_in"]-=dt
        if d["raid_in"]<=0:new_raid(d)
    return d
