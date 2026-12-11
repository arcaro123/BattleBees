"""The Forgotten Empire: campaign outline and an independent Formicaria profile/UI.
First development milestone: navigation and management, not combat.
"""
import pygame

PREVIEW=True  # Development branch only; story unlock will be level 40.
CHAPTERS=(
("Sota la superfície","Below the surface",(
("La llavor negra","The black seed"),("El túnel prohibit","The forbidden tunnel"),
("La cova bioluminescent","The glowing cavern"),("El llac subterrani","The underground lake"),
("El Guardià de les Profunditats","Guardian of the depths"))),
("La civilització perduda","The lost civilization",(
("Les portes de Formicària","The gates of Formicaria"),("Els carrers de l'imperi","The imperial streets"),
("La fàbrica d'ambre","The amber factory"),("La biblioteca ancestral","The ancestral library"),
("El tron de la Reina Formiga","The Ant Queen's throne"))),
("La caiguda del rusc","The fall of the hive",(
("El retorn a casa","The return home"),("La rebel·lió de les obreres","The workers' rebellion"),
("Les muralles del Gran Rusc","The Great Hive walls"),("Les cambres de la reina","The queen's chambers"),
("La Reina Corrompuda","The corrupted queen"))),
("L'origen de tot","The origin of everything",(
("L'arrel de la corrupció","The root of corruption"),("El bosc impossible","The impossible forest"),
("El temple de l'ambre negre","The black amber temple"),("L'última resistència","The last stand"),
("El Cor de l'Origen","The heart of origin"))),
)
LEVELS=tuple((31+i,ca,en) for i,(ca,en) in enumerate(x for _,_,levels in CHAPTERS for x in levels))
# Planned bee roster; kept separate from live drops until its art/combat is ready.
BEE_PLAN=(
("resin","Abella de Resina","Resin bee","common","barrier"),
("scout","Abella Exploradora","Scout bee","common","mark"),
("emerald","Abella Esmeralda","Emerald bee","rare","pierce"),
("shadow","Abella Ombra","Shadow bee","rare","dodge"),
("alchemist","Abella Alquimista","Alchemist bee","rare","buff"),
("magnetic","Abella Magnètica","Magnetic bee","rare","pull"),
("bastion","Abella Bastió","Bastion bee","rare","protect"),
("empress","Abella Emperadriu","Empress bee","legend","summon"),
("obsidian","Abella d'Obsidiana","Obsidian bee","legend","charge"),
("celestial","Abella Celestial","Celestial bee","legend","beam"),
)
# Ants have unique IDs, separate collection, stats, and economy.
ANTS={
"worker":("Obrera","Worker","Atacant","Attacker",110,13,0,(160,98,57)),
"guard":("Guàrdia","Guard","Tanc","Tank",430,9,0,(124,86,67)),
"scout":("Exploradora","Scout","Control","Control",95,18,0,(193,133,67)),
"fire":("Formiga de foc","Fire ant","Atacant","Attacker",180,35,220,(209,83,44)),
"acid":("Escopidora","Acid ant","Tirador","Ranged",150,31,280,(128,159,68)),
"shield":("Centinella","Sentinel","Tanc","Tank",700,12,400,(110,125,140)),
"medic":("Cuidadora","Caretaker","Suport","Support",200,8,340,(191,152,112)),
"royal":("Guàrdia imperial","Imperial guard","Tanc","Tank",920,52,800,(187,136,51)),
}
ROOMS={"nursery":("Incubadora","Nursery"),"storage":("Magatzem","Storage"),"fortress":("Fortalesa","Fortress")}
STATES=("ant_base","ant_campaign","ant_upgrade","ant_equip","ant_colony","ant_lab","ant_shop","ant_missions","ant_codex","ant_stats","ant_options")
def defaults():
    return dict(faction="bees", ants=dict(food=600,crystals=0,owned={"worker":1,"guard":1,"scout":1},
                deck=["worker","guard","scout"],progress=0,rooms={k:1 for k in ROOMS},stats={"recruited":0,"upgrades":0}))

def normalize(sv):
    raw=sv.get("empire")
    data=defaults()
    if isinstance(raw,dict):
        a=raw.get("ants")
        if isinstance(a,dict):
            p=data["ants"]
            for key in ("food","crystals","progress"):
                v=a.get(key)
                if isinstance(v,int) and v>=0:p[key]=v
            if isinstance(a.get("owned"),dict):
                p["owned"].update({k:min(15,v) for k,v in a["owned"].items() if k in ANTS and isinstance(v,int) and v>0})
            if isinstance(a.get("deck"),list):
                p["deck"]=list(dict.fromkeys(k for k in a["deck"] if isinstance(k,str) and k in p["owned"]))[:5] or ["worker"]
            for group in ("rooms","stats"):
                if isinstance(a.get(group),dict):
                    for k in p[group]:
                        v=a[group].get(k)
                        if isinstance(v,int) and v>=0:p[group][k]=min(10,max(1,v)) if group=="rooms" else v
        if raw.get("faction")=="ants" and can_enter(sv):data["faction"]="ants"
    sv["empire"]=data
    return data

def can_enter(sv):
    return sv.get("progress",0)>=(30 if PREVIEW else 40)

def profile(g):
    return g.sv["empire"]["ants"]

def enter(g):
    if not can_enter(g.sv) or g.state=="play":return False
    g.sv["empire"]["faction"]="ants";g._go("ant_base");g.save()
    return True

def leave(g):
    g.sv["empire"]["faction"]="bees";g._go("base");g.save()

def back(g):
    if g.state=="ant_base":leave(g)
    else:g._go("ant_base")

def recruit(g,k):
    p=profile(g)
    if k not in ANTS or k in p["owned"] or p["food"]<ANTS[k][6]:return False
    p["food"]-=ANTS[k][6];p["owned"][k]=1;p["stats"]["recruited"]+=1;g.save();return True

def upgrade(g,k):
    p=profile(g);lv=p["owned"].get(k,0);cost=80*lv
    if not 0<lv<15 or p["food"]<cost:return False
    p["food"]-=cost;p["owned"][k]=lv+1;p["stats"]["upgrades"]+=1;g.save();return True

def equip(g,k):
    p=profile(g);d=p["deck"]
    if k not in p["owned"]:return False
    if k in d:
        if len(d)==1:return False
        d.remove(k)
    elif len(d)<5:d.append(k)
    else:return False
    g.save();return True

def room(g,k):
    p=profile(g);lv=p["rooms"].get(k,0);cost=150*lv
    if not 0<lv<10 or p["food"]<cost:return False
    p["food"]-=cost;p["rooms"][k]+=1;g.save();return True

def draw(g,n):
    screen=n["screen"];W=n["W"];H=n["H"];txt=n["txt"];fit=n["txt_fit"]
    F=n["FONT"];S=n["FONT_S"];M=n["FONT_M"];B=n["FONT_B"]
    english=g.sv["opts"].get("language")=="en"
    L=lambda ca,en:en if english else ca
    p=profile(g);state=g.state
    # Distinct underground palette, no bee sprites, honey or hive UI.
    screen.fill((28,27,29))
    for j in range(0,H,48):
        for i in range(-48,W,84):
            x=i+(42 if j//48%2 else 0)
            pygame.draw.polygon(screen,(45,40,37),[(x,j),(x+40,j-23),(x+81,j),(x+81,j+24),(x+40,j+47),(x,j+24)],1)
    pygame.draw.rect(screen,(75,53,40),(0,0,W,48));pygame.draw.rect(screen,(75,53,40),(0,H-48,W,48))
    gold=(238,196,116);fg=(240,230,215);muted=(192,177,163)
    def panel(r):
        pygame.draw.rect(screen,(54,45,41),r,border_radius=7)
        pygame.draw.rect(screen,(120,86,58),r,2,border_radius=7)
    def button(r,ca,en,fn,enabled=True,primary=False):
        g.ui_button(pygame.Rect(*r),L(ca,en),fn,enabled,S,"primary" if primary else "normal")
    def title(ca,en):fit(L(ca,en),18,12,520,(M,F),gold)
    def center(s,x,y,font=F,color=fg):txt(s,x,y,font,color,center=True)
    def go(s):return lambda:g._go(s)
    def ant(x,y,c,scale=1):
        # Temporary ant silhouette; final sprites will replace this preview art.
        def point(a,b):return (int(x+a*scale),int(y+b*scale))
        for sign in (-1,1):
            for off in (-10,0,10):
                pygame.draw.lines(screen,(25,20,19),False,[point(off,sign*4),point(off+7,sign*14),point(off+2,sign*24)],max(1,int(3*scale)))
            pygame.draw.lines(screen,c,False,[point(17,sign*5),point(24,sign*16),point(31,sign*19)],max(1,int(2*scale)))
        for cx,rx,ry in ((-16,15,12),(1,8,9),(15,10,10)):
            pygame.draw.ellipse(screen,c,pygame.Rect(int(x+(cx-rx)*scale),int(y-ry*scale),int(2*rx*scale),int(2*ry*scale)))
        pygame.draw.circle(screen,(22,20,19),point(18,-4),max(1,int(2*scale)))
    txt(L("Aliment","Food")+f": {p['food']}   "+L("Cristalls","Crystals")+f": {p['crystals']}",W-16,12,F,gold,right=True)
    button((8,H-44,86,39),"<","<",lambda:back(g))
    if state=="ant_base":
        title("FORMICÀRIA · Colònia imperial","FORMICARIA · Imperial colony")
        for i,(ca,en,s) in enumerate((("Jugar","Play","ant_campaign"),("Millora","Upgrade","ant_upgrade"),("Equipa","Equip","ant_equip"),
              ("Colònia","Colony","ant_colony"),("Taller","Workshop","ant_lab"))):
            button((24,65+i*58,340,48),ca,en,go(s),primary=i==0)
        panel(pygame.Rect(394,64,656,298))
        center("FORMICÀRIA",722,94,B,gold)
        center(L("La civilització sota la superfície","The civilization beneath the surface"),722,139,S,muted)
        for i,k in enumerate(p["deck"]):ant(484+i*105,225,ANTS[k][7],1.3)
        center(L("Exèrcit propi · Economia independent","Own army · Independent economy"),722,310,S)
        for i,(ca,en,s) in enumerate((("Missions","Quests","ant_missions"),("Botiga","Shop","ant_shop"),("Bestiari","Bestiary","ant_codex"),("Estadístiques","Stats","ant_stats"),("Opcions","Settings","ant_options"))):
            button((24+i*206,390,194,61),ca,en,go(s))
        button((W-280,H-44,268,39),"Tornar a la superfície","Return to the surface",lambda:leave(g))
    elif state=="ant_campaign":
        title("Campanya imperial","Imperial campaign")
        center(L("Capítol III · La rebel·lió","Chapter III · The rebellion"),W//2,77,M,gold)
        for i,(num,ca,en) in enumerate(LEVELS[11:]):
            x=24+(i%3)*348;y=105+(i//3)*111;r=pygame.Rect(x,y,332,96);panel(r)
            fit(f"{num}. {L(ca,en)}",r.centerx,y+20,r.w-16,(F,S),fg,center=True)
            center(L("Combat en desenvolupament","Combat in development"),r.centerx,y+61,S,muted)
    elif state in ("ant_upgrade","ant_equip","ant_shop","ant_codex"):
        headings={"ant_upgrade":("Millora","Upgrade"),"ant_equip":("Equipa","Equip"),"ant_shop":("Botiga","Shop"),"ant_codex":("Bestiari","Bestiary")}
        title(*headings[state])
        keys=list(p["owned"]) if state in ("ant_upgrade","ant_equip") else list(ANTS)
        for i,k in enumerate(keys):
            ca,en,rc,re,hp,atk,cost,color=ANTS[k]
            x=22+(i%4)*264;y=65+(i//4)*206;r=pygame.Rect(x,y,250,195);panel(r)
            fit(L(ca,en),r.centerx,y+17,r.w-8,(F,S),gold,center=True)
            ant(r.centerx,y+70,color,1.15)
            lv=p["owned"].get(k,0);factor=1+.1*max(0,lv-1)
            center(f"{L(rc,re)} · {L('Nv','Lv')} {lv}",r.centerx,y+108,S)
            center(f"HP {int(hp*factor)} · ATK {int(atk*factor)}",r.centerx,y+131,S,muted)
            br=(x+10,y+148,230,36)
            if state=="ant_upgrade":
                button(br,f"Millora · {80*lv}",f"Upgrade · {80*lv}",lambda k=k:upgrade(g,k),lv<15 and p["food"]>=80*lv)
            elif state=="ant_equip":
                on=k in p["deck"];button(br,"Treu" if on else "Equipa","Remove" if on else "Equip",lambda k=k:equip(g,k),len(p["deck"])>1 if on else len(p["deck"])<5)
            elif state=="ant_shop":
                button(br,"Reclutada" if lv else f"Recluta · {cost}","Recruited" if lv else f"Recruit · {cost}",lambda k=k:recruit(g,k),not lv and p["food"]>=cost)
    elif state=="ant_colony":
        title("Colònia imperial","Imperial colony")
        for i,(k,(ca,en)) in enumerate(ROOMS.items()):
            r=pygame.Rect(30+i*348,110,326,290);panel(r);lv=p["rooms"][k]
            center(L(ca,en),r.centerx,r.y+38,M,gold)
            center(f"{L('Nivell','Level')} {lv}/10",r.centerx,r.y+125,F)
            button((r.x+15,r.bottom-62,r.w-30,44),f"Millora · {150*lv}",f"Upgrade · {150*lv}",lambda k=k:room(g,k),lv<10 and p["food"]>=150*lv)
    elif state=="ant_stats":
        title("Estadístiques imperials","Imperial statistics")
        for i,(ca,en,v) in enumerate((("Formigues reclutades","Ants recruited",len(p["owned"])),("Millores","Upgrades",p["stats"]["upgrades"]),("Nivells superats","Levels cleared",p["progress"]))):
            center(L(ca,en)+f": {v}",W//2,130+i*75,M)
    elif state=="ant_options":
        title("Opcions","Settings")
        for i,(ca,en,key) in enumerate((("Música","Music","music"),("Efectes de so","Sound effects","sfx"),("Pantalla completa","Fullscreen","fullscreen"))):
            on=g.sv["opts"].get(key,False)
            button((W//2-210,105+i*76,420,58),ca+(" · Sí" if on else " · No"),en+(" · On" if on else " · Off"),lambda key=key:g.toggle_opt(key))
        button((W//2-210,345,200,50),"Català","Català",lambda:g.choose_language("ca"))
        button((W//2+10,345,200,50),"English","English",lambda:g.choose_language("en"))
    else:
        title("Taller" if state=="ant_lab" else "Missions","Workshop" if state=="ant_lab" else "Quests")
        center(L("Contingut en desenvolupament","Content in development"),W//2,235,M,muted)
