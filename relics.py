"""Persistent random relic drops and upgrades, with legacy inventory preservation."""
from collections import defaultdict
import random
import localization as loc

MAX_LEVEL=5
WEIGHTS=(55,28,12,4,1)
RANK=("Comuna","Rara","Èpica","Llegenda","Mítica")


# id, name, rarity, description, effects, unlock criterion, value
ROWS=(
 ("wax","Segell de cera","Comuna","+5% vida de les abelles",{"hp":.05},"progress",2),
 ("pollen","Gra de pol·len","Comuna","+5% ingressos",{"income":.05},"progress",3),
 ("thorn","Espina del prat","Comuna","+6% atac",{"attack":.06},"progress",5),
 ("shell","Closca de roure","Comuna","+8% vida del rusc",{"base_hp":.08},"progress",6),
 ("drop","Gota de mel","Comuna","+8% diners per enemic",{"loot":.08},"kills",150),
 ("wing","Ala de seda","Rara","-12% recàrrega d'abelles",{"cd":.12},"progress",9),
 ("lens","Lent de cristall","Rara","+25% dany de la trompa",{"cannon":.25},"progress",12),
 ("root","Arrel viva","Rara","+0,12% vida del rusc/s",{"regen":.0012},"time",600),
 ("fang","Ullal del bosc","Rara","+18% atac de les abelles",{"attack":.18},"kills",700),
 ("vessel","Vas de cera antiga","Rara","+25% vida del rusc",{"base_hp":.25},"time",900),
 ("chalice","Calze de mel eterna","Èpica","+35% ingressos",{"income":.35},"time",1200),
 ("storm","Fragment de tempesta","Èpica","-22% recàrrega d'abelles",{"cd":.22},"progress",18),
 ("royal","Segell reial","Èpica","+35% atac",{"attack":.35},"progress",24),
 ("honey","Mel cristal·litzada","Èpica","+50% diners per enemic",{"loot":.50},"kills",2500),
 ("amber","Cor de l'Ambre","Llegenda","+60% vida de les abelles",{"hp":.60},"boss","amber"),
 ("armor","Cuirassa ancestral","Llegenda","-35% dany rebut per les abelles",{"resist":.35},"boss","obsidian"),
 ("void","Ala del buit","Llegenda","-40% recàrrega d'abelles",{"cd":.40},"boss","void"),
 ("seed","Llavor immortal","Llegenda","Un cop: +55% vida del rusc sota 20%",{"revive":.55},"boss","forest"),
 ("crown","Corona de l'eixam","Mítica","Cada 10 desplegaments, un de gratuït",{"free":1},"boss","dragon"),
 ("eternity","Ull de l'eternitat","Mítica","+100% atac i +50% vida del rusc",{"attack":1.,"base_hp":.50},"boss","eternity"),
)
CAT={k:dict(name=name,rarity=rarity,desc=desc,effects=effects,condition=condition,value=value)
     for k,name,rarity,desc,effects,condition,value in ROWS}
BOSS_NAMES={"amber":"Tità de l'Ambre","obsidian":"Colós d'Obsidiana","void":"Devoradora del Buit","forest":"Cor del Bosc Mort","dragon":"Drac de l'Eternitat","eternity":"un segon cicle de bossos"}
RARITY={"Comuna":(174,184,179),"Rara":(101,176,232),"Èpica":(188,129,231),"Llegenda":(243,182,76),"Mítica":(247,101,118)}
MAX_EQUIPPED=3
SETS=(
 (("wax","shell","root"),"Protecció del prat","Meadow protection",{"base_hp":.08,"regen":.0005}),
 (("pollen","drop","chalice"),"Collita daurada","Golden harvest",{"income":.10,"loot":.10}),
 (("wing","lens","storm"),"Tempesta de pol·len","Pollen storm",{"cannon":.15,"cd":.05}),
 (("thorn","fang","royal"),"Fúria reial","Royal fury",{"attack":.12}),
 (("armor","seed","crown"),"Pacte immortal","Immortal pact",{"hp":.12}),
)
TRAITS={
 "wax":({"base_hp":.03},{"resist":.03}),"pollen":({"loot":.04},{"income":.05}),
 "thorn":({"hp":.04},{"attack":.05}),"shell":({"regen":.0002},{"base_hp":.07}),
 "drop":({"income":.03},{"loot":.08}),"wing":({"attack":.035},{"cd":.04}),
 "lens":({"cd":.025},{"cannon":.12}),"root":({"base_hp":.04},{"regen":.0004}),
 "fang":({"resist":.025},{"attack":.08}),"vessel":({"hp":.05},{"base_hp":.10}),
 "chalice":({"loot":.06},{"income":.10}),"storm":({"cannon":.08},{"cd":.06}),
 "royal":({"hp":.08},{"attack":.12}),"honey":({"income":.06},{"loot":.15}),
 "amber":({"resist":.04},{"hp":.15}),"armor":({"hp":.08},{"resist":.05}),
 "void":({"income":.05},{"cd":.07}),"seed":({"base_hp":.10},{"regen":.001}),
 "crown":({"income":.08},{"free_interval":2}),"eternity":({"hp":.12},{"attack":.15}),
}
def L(ca,en):return en if loc.LANG=="en" else ca
def set_progress(sv):
    eq=set(sv.get("relic_equip",[]))
    return [(members,ca,en,bonus,len(eq.intersection(members))) for members,ca,en,bonus in SETS]
def piece_effects(key,lv):
    out=defaultdict(float)
    for e,v in CAT[key]["effects"].items():out[e]+=v*(1+.10*(lv-1)) if e!="free" else v
    for threshold,trait in zip((3,5),TRAITS[key]):
        if lv>=threshold:
            for e,v in trait.items():out[e]+=v
    return dict(out)
def format_effect(effect,v):
    labels={"hp":("vida abelles","bee health"),"base_hp":("vida rusc","hive health"),"income":("ingressos","income"),"loot":("botí","loot"),"attack":("atac","attack"),"cannon":("trompa","horn damage"),"cd":("recàrrega","cooldown"),"resist":("resistència","resistance"),"regen":("vida rusc/s","hive health/s"),"revive":("cura única","one-time heal")}
    if effect=="free":return L("1 desplegament gratis cada 10","1 free deployment per 10")
    if effect=="free_interval":return L("Gratis cada 8 desplegaments","Free every 8 deployments")
    amount=("{:.2f}".format(v*100).rstrip("0").rstrip("."))
    return ("-" if effect=="cd" else "+")+amount+"% "+L(*labels.get(effect,(effect,effect)))

def valid_list(value,allowed):
    return list(dict.fromkeys(x for x in value if isinstance(x,str) and x in allowed)) if isinstance(value,list) else []

def migrate(sv):
    sv["relics"]=valid_list(sv.get("relics"),CAT)
    sv["relic_bosses"]=valid_list(sv.get("relic_bosses"),BOSS_NAMES)
    sv["relic_equip"]=valid_list(sv.get("relic_equip"),sv["relics"])[:MAX_EQUIPPED]
    levels=sv.get("relic_levels",{})
    if not isinstance(levels,dict):levels={}
    sv["relic_levels"]={k:max(1,min(MAX_LEVEL,levels.get(k,1))) if isinstance(levels.get(k,1),int) else 1 for k in sv["relics"]}
    dust=sv.get("relic_dust",0)
    sv["relic_dust"]=max(0,dust) if isinstance(dust,int) else 0

def unlock(sv):
    # Old deterministic achievements no longer award relics.
    return []

def roll(sv,source,rng=random):
    chances={"enemy":.002,"elite":.015,"amber":.035,"royal":.10,"boss":1.0}
    if rng.random()>=chances[source]:return [],0
    weights=WEIGHTS if source not in ("boss","royal") else (30,32,24,11,3)
    rarity=rng.choices(RANK,weights=weights,k=1)[0]
    pool=[k for k,d in CAT.items() if d["rarity"]==rarity]
    missing=[k for k in pool if k not in sv.setdefault("relics",[])]
    if missing:
        k=rng.choice(missing)
        sv["relics"].append(k)
        sv.setdefault("relic_levels",{})[k]=1
        return [k],0
    dust=(1,2,4,8,15)[RANK.index(rarity)]
    sv["relic_dust"]=sv.get("relic_dust",0)+dust
    return [],dust

def record_boss(sv,key,rng=random):
    if key not in BOSS_NAMES:return []
    bosses=sv.setdefault("relic_bosses",[])
    if key not in bosses:bosses.append(key)
    return roll(sv,"boss",rng)[0]

def upgrade_cost(sv,key):
    lv=sv.get("relic_levels",{}).get(key,1)
    return 3*lv*(RANK.index(CAT[key]["rarity"])+1)

def upgrade(sv,key):
    if key not in sv.get("relics",[]):return False
    lv=sv.setdefault("relic_levels",{}).get(key,1)
    cost=upgrade_cost(sv,key)
    if lv>=MAX_LEVEL or sv.get("relic_dust",0)<cost:return False
    sv["relic_dust"]-=cost
    sv["relic_levels"][key]=lv+1
    return True

def toggle(sv,key):
    if key not in sv.get("relics",[]):return False
    eq=sv.setdefault("relic_equip",[])
    if key in eq:eq.remove(key);return True
    if len(eq)>=MAX_EQUIPPED:return False
    eq.append(key);return True

def effects(sv):
    out=defaultdict(float)
    for k in valid_list(sv.get("relic_equip"),sv.get("relics",[]))[:MAX_EQUIPPED]:
        for e,v in piece_effects(k,sv.get("relic_levels",{}).get(k,1)).items():out[e]+=v
    for members,ca,en,bonus,count in set_progress(sv):
        if count==len(members) and all(k in sv.get("relics",[]) for k in members):
            for e,v in bonus.items():out[e]+=v
    out["cd"]=min(.75,out["cd"]);out["resist"]=min(.80,out["resist"])
    return dict(out)

def requirement(key):
    return "Enemics i càpsules d\'ambre"

def draw(g,n):
    import pygame,math
    screen=n["screen"];W,H=n["W"],n["H"]
    txt,tf=n["txt"],n["txt_fit"]
    small,font,medium=n["FONT_S"],n["FONT"],n["FONT_M"]
    g.chrome("Cambra de relíquies",theme="hive",back_to="base")
    eq=g.sv.get("relic_equip",[]);owned=g.sv.get("relics",[])
    txt(f"Col·lecció {len(owned)}/{len(CAT)}  ·  Equipades {len(eq)}/3",W//2,61,font,n["C_GOLD"],center=True)
    txt("Pols de relíquia: "+str(g.sv.get("relic_dust",0)),W-20,61,small,n["C_GOLD"],right=True)
    for i in range(3):
        r=pygame.Rect(18+i*353,83,338,53)
        pygame.draw.rect(screen,(49,37,29),r,border_radius=6)
        k=eq[i] if i<len(eq) else None
        pygame.draw.rect(screen,RARITY[CAT[k]["rarity"]] if k else (99,80,54),r,2,border_radius=6)
        tf(CAT[k]["name"] if k else "Espai lliure",r.centerx,r.y+13,r.w-16,(font,small),n["C_GOLD"],center=True)
        if k:
            txt("Clica per desequipar",r.centerx,r.y+35,small,n["C_TXT"],center=True)
            g.btn(r,lambda k=k:g.toggle_relic(k))
    p=g.page_ctl("relic_page",(len(CAT)+7)//8)
    for i,k in enumerate(list(CAT)[p*8:p*8+8]):
        d=CAT[k];r=pygame.Rect(18+(i%4)*265,150+(i//4)*165,253,153)
        color=RARITY[d["rarity"]];have=k in owned;active=k in eq
        g.card(r,hl=active)
        pygame.draw.rect(screen,color if have else (100,87,68),r,2,border_radius=6)
        # small engraved hexagonal rarity token, no placeholder illustrations
        cx,cy=r.x+19,r.y+18
        pts=[(cx+10*math.cos(j*math.pi/3),cy+10*math.sin(j*math.pi/3)) for j in range(6)]
        pygame.draw.polygon(screen,color,pts,2)
        pygame.draw.circle(screen,color,(cx,cy),3)
        tf(d["name"],r.x+36,r.y+8,r.w-44,(font,small),n["C_GOLD"] if have else n["C_TXT"])
        g.btn(pygame.Rect(r.x,r.y,r.w,49),lambda k=k:g.open_relic_detail(k))
        txt(d["rarity"]+(" · Nv "+str(g.sv.get("relic_levels",{}).get(k,1))+"/5" if have else ""),r.x+12,r.y+34,small,color)
        lv=g.sv.get("relic_levels",{}).get(k,1)
        desc=" · ".join(format_effect(e,v) for e,v in piece_effects(k,lv).items()) if have else loc.tr(d["desc"])
        for j,ln in enumerate(n["wrap_text"](desc,small,r.w-22)[:2]):
            txt(ln,r.x+12,r.y+54+j*16,small,n["C_TXT"])
        if have:
            g.ui_button(pygame.Rect(r.x+8,r.bottom-39,110,30),"Desequipa" if active else "Equipa",lambda k=k:g.toggle_relic(k),active or len(eq)<MAX_EQUIPPED,small)
            lv=g.sv.get("relic_levels",{}).get(k,1);cost=upgrade_cost(g.sv,k)
            g.ui_button(pygame.Rect(r.x+126,r.bottom-39,118,30),"MÀXIM" if lv>=MAX_LEVEL else "Millora "+str(cost),lambda k=k:g.upgrade_relic(k),lv<MAX_LEVEL and g.sv.get("relic_dust",0)>=cost,small)
        else:
            for j,ln in enumerate(n["wrap_text"](requirement(k),small,r.w-22)[:2]):
                txt(ln,r.x+12,r.bottom-40+j*16,small,(166,151,126))
    active=[L(ca,en) for members,ca,en,bonus,count in set_progress(g.sv) if count==len(members)]
    tf(L("Conjunt: ","Set: ")+", ".join(active) if active else L("Clica el nom per veure poders i conjunts","Click a name to inspect powers and sets"),W-16,H-24,W-300,(small,),n["C_GOLD"],right=True)

def draw_detail(g,n):
    import pygame,math
    key=g.relic_detail
    d=CAT[key];sv=g.sv;owned=key in sv.get("relics",[]);lv=sv.get("relic_levels",{}).get(key,1);cost=upgrade_cost(sv,key)
    screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];W=n["W"];font=n["FONT"];small=n["FONT_S"];gold=n["C_GOLD"];fg=n["C_TXT"]
    g.chrome(L("Fitxa de relíquia","Relic dossier"),theme="hive",back_to="relics")
    left=pygame.Rect(22,70,302,395);g.card(left)
    tf(d["name"],left.centerx,95,left.w-20,(font,small),gold,center=True)
    col=RARITY[d["rarity"]];x,y=left.centerx,202
    pts=[(x+69*math.cos(j*math.pi/3),y+69*math.sin(j*math.pi/3)) for j in range(6)]
    pygame.draw.polygon(screen,(47,35,26),pts)
    pygame.draw.polygon(screen,col,pts,3)
    for j in range(6):
        pygame.draw.line(screen,col,(x,y),pts[j],2)
    pygame.draw.circle(screen,col,(x,y),19)
    txt(loc.tr(d["rarity"]),left.centerx,295,font,col,center=True)
    txt(L("Nivell ","Level ")+str(lv)+"/5" if owned else L("No descoberta","Undiscovered"),left.centerx,326,font,fg,center=True)
    txt(L("Pols disponible: ","Available dust: ")+str(sv.get("relic_dust",0)),left.centerx,350,small,gold,center=True)
    equipped=key in sv.get("relic_equip",[])
    g.ui_button(pygame.Rect(36,375,274,34),L("Desequipa","Unequip") if equipped else L("Equipa","Equip"),lambda:g.toggle_relic(key),owned and (equipped or len(sv.get("relic_equip",[]))<3),small)
    g.ui_button(pygame.Rect(36,418,274,34),L("Millora · ","Upgrade · ")+str(cost) if lv<MAX_LEVEL else L("MÀXIM","MAX"),lambda:g.upgrade_relic(key),owned and lv<MAX_LEVEL and sv.get("relic_dust",0)>=cost,small)
    txt(L("Poders actuals","Current powers"),350,78,font,gold)
    for j,(effect,v) in enumerate(piece_effects(key,lv).items()):txt(format_effect(effect,v),360,111+j*24,small,fg)
    for j,(level,trait) in enumerate(zip((3,5),TRAITS[key])):
        txt(L("Nivell ","Level ")+str(level)+": "+", ".join(format_effect(e,v) for e,v in trait.items()),350,238+j*42,small,gold if lv>=level and owned else fg)
    for members,ca,en,bonus,count in set_progress(sv):
        if key not in members:continue
        txt(L(ca,en)+" · "+str(count)+"/3",350,333,font,gold)
        tf(" + ".join(loc.tr(CAT[k]["name"]) for k in members),350,362,W-365,(small,),fg)
        tf(L("Conjunt complet: ","Complete set: ")+", ".join(format_effect(e,v) for e,v in bonus.items()),350,386,W-365,(small,),fg)
        break
    else:txt(L("Relíquia independent","Independent relic"),350,333,font,gold)
    txt(L("Troballa aleatòria en enemics, guardians i ambre.","Random discoveries from enemies, guardians and amber."),350,446,small,fg)
