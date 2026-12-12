"""The Forgotten Empire: campaign outline and an independent Formicaria profile/UI.
First development milestone: navigation and management, not combat.
"""
import pygame
import empire_world
import great_hive
import ant_battle
import ant_progression as ant_progress
import ant_ui
import ant_roster

PREVIEW=False  # Formicaria unlocks after the level 40 story battle.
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
"shield":("Sentinella","Sentinel","Tanc","Tank",700,12,400,(110,125,140)),
"medic":("Cuidadora","Caretaker","Suport","Support",200,8,340,(191,152,112)),
"royal":("Guàrdia imperial","Imperial guard","Tanc","Tank",920,52,800,(187,136,51)),
}
ANTS.update(ant_roster.ants())
ROOMS={"nursery":("Incubadora","Nursery"),"storage":("Magatzem","Storage"),"fortress":("Fortalesa","Fortress"),"signal":("Cambra de senyals","Signal chamber"),"infirmary":("Infermeria","Infirmary"),"logistics":("Logística","Logistics")}
STATES=("ant_base","ant_campaign","ant_upgrade","ant_equip","ant_colony","ant_lab","ant_shop","ant_missions","ant_codex","ant_stats","ant_options","ant_challenges","ant_eggs","ant_egg_result","ant_living","ant_daily")
def defaults():
    return dict(faction="bees", handoff_done=False, great_hive=great_hive.defaults(), ants=dict(food=600,crystals=0,owned={"worker":1,"guard":1,"scout":1},
                deck=["worker","guard","scout"],progress=0,rooms={k:1 for k in ROOMS},stats={"recruited":0,"upgrades":0,"wins":0,"losses":0,"kills":0},research={},claimed=[],challenges=[],**ant_progress.defaults()))

def normalize(sv):
    raw=sv.get("empire")
    data=defaults()
    if isinstance(raw,dict):
        data["great_hive"]=great_hive.normalize(raw.get("great_hive"))
        a=raw.get("ants")
        if isinstance(a,dict):
            p=data["ants"]
            for key in ("food","crystals","progress"):
                v=a.get(key)
                if isinstance(v,int) and v>=0:p[key]=min(10,v) if key=="progress" else v
            if isinstance(a.get("owned"),dict):
                p["owned"].update({k:min(15,v) for k,v in a["owned"].items() if k in ANTS and isinstance(v,int) and v>0})
            if isinstance(a.get("deck"),list):
                p["deck"]=list(dict.fromkeys(k for k in a["deck"] if isinstance(k,str) and k in p["owned"]))[:6 if a.get("slot6") is True and p["progress"]>=3 else 5] or ["worker"]
            for group in ("rooms","stats"):
                if isinstance(a.get(group),dict):
                    for k in p[group]:
                        v=a[group].get(k)
                        if isinstance(v,int) and v>=0:p[group][k]=min(10,max(1,v)) if group=="rooms" else v
            if isinstance(a.get("research"),dict):
                p["research"]={k:min(3,v) for k,v in a["research"].items() if k in TECH and isinstance(v,int) and v>0}
            if isinstance(a.get("claimed"),list):p["claimed"]=list(dict.fromkeys(k for k in a["claimed"] if isinstance(k,str) and k in QUESTS))
            if isinstance(a.get("challenges"),list):p["challenges"]=list(dict.fromkeys(k for k in a["challenges"] if k in ("43","49","50")))
        ant_progress.normalize(data["ants"],a)
        data["handoff_done"]=bool(raw.get("handoff_done",False)) and can_enter(sv)
        if raw.get("faction")=="ants" and can_enter(sv):data["faction"]="ants"
    sv["empire"]=data
    return data

def can_enter(sv):
    return sv.get("progress",0)>=40

def profile(g):
    return g.sv["empire"]["ants"]

def enter(g):
    if not can_enter(g.sv) or g.state=="play":return False
    g.sv["empire"]["faction"]="ants";g.sv["empire"]["handoff_done"]=True;g._go("ant_base");g.save()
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
    elif len(d)<(6 if p.get("slot6") else 5):d.append(k)
    else:return False
    g.save();return True

def room(g,k):
    p=profile(g);lv=p["rooms"].get(k,0);cost=150*lv
    if not 0<lv<10 or p["food"]<cost:return False
    p["food"]-=cost;p["rooms"][k]+=1;g.save();return True

# Independent management missions and research. No bee rewards or resources.
TECH={
"armor":("Carapassa reforçada","Reinforced carapace","+8% vida per nivell","+8% health per level"),
"speed":("Marxa coordinada","Coordinated march","+5% velocitat per nivell","+5% speed per level"),
"force":("Mandíbules imperials","Imperial mandibles","+8% atac per nivell","+8% attack per level"),
}
QUESTS={
"arrival":("Una nova colònia","A new colony",lambda p:len(p["owned"]),3,180,4),
"recruits":("Ampliar l'exèrcit","Expand the army",lambda p:len(p["owned"]),4,250,6),
"training":("Entrenament imperial","Imperial training",lambda p:p["stats"]["upgrades"],2,280,8),
"rooms":("Reforça la colònia","Strengthen the colony",lambda p:sum(p["rooms"].values())-len(ROOMS),2,300,8),
"army":("Formació completa","Full formation",lambda p:len(p["deck"]),5,350,10),
}
def claim(g,k):
    p=profile(g)
    if k not in QUESTS or k in p["claimed"]:return False
    _,_,measure,goal,food,crystals=QUESTS[k]
    if measure(p)<goal:return False
    p["food"]+=food;p["crystals"]+=crystals;p["claimed"].append(k);g.save();return True

def research(g,k):
    p=profile(g);lv=p["research"].get(k,0);cost=4+3*lv
    if k not in TECH or lv>=3 or p["crystals"]<cost:return False
    p["crystals"]-=cost;p["research"][k]=lv+1;g.save();return True

def draw(g,n):
    if ant_ui.draw(g,n,__import__(__name__)):return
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
    def ant(x,y,key,scale=1):
        frames=empire_world.menu_ant(key)
        im=n["fit"](frames[int(g.anim*9)%6],int(116*scale),int(86*scale))
        screen.blit(im,im.get_rect(center=(x,y)))
    txt(L("Aliment","Food")+f": {p['food']}   "+L("Cristalls","Crystals")+f": {p['crystals']}",W-16,12,F,gold,right=True)
    button((8,H-44,86,39),"<","<",lambda:back(g))
    if state=="ant_base":
        title("FORMICÀRIA · Colònia imperial","FORMICARIA · Imperial colony")
        for i,(ca,en,s) in enumerate((("Jugar","Play","ant_campaign"),("Millora","Upgrade","ant_upgrade"),("Equipa","Equip","ant_equip"),
              ("Colònia","Colony","ant_colony"),("Taller","Workshop","ant_lab"))):
            button((24,65+i*58,340,48),ca,en,go(s),primary=i==0)
        panel(pygame.Rect(394,64,656,298))
        view=n["fit"](n["IMG"]["bg_empire_40_sky"],646,268)
        screen.blit(view,view.get_rect(center=(722,211)))
        center("FORMICÀRIA",722,94,B,gold)
        center(L("La civilització sota la superfície","The civilization beneath the surface"),722,139,S,muted)
        for i,k in enumerate(p["deck"]):ant(484+i*105,225,k,1.15)
        center(L("Exèrcit propi · Economia independent","Own army · Independent economy"),722,310,S)
        for i,(ca,en,s) in enumerate((("Missions","Quests","ant_missions"),("Botiga","Shop","ant_shop"),("Bestiari","Bestiary","ant_codex"),("Estadístiques","Stats","ant_stats"),("Opcions","Settings","ant_options"))):
            button((24+i*206,390,194,61),ca,en,go(s))
        button((W-280,H-44,268,39),"Tornar a la superfície","Return to the surface",lambda:leave(g))
    elif state=="ant_campaign":
        title("Campanya imperial","Imperial campaign")
        center(L("Capítol III · La caiguda del rusc","Chapter III · The fall of the hive"),W//2,71,M,gold)
        center(L("Capítol IV · L'origen de tot","Chapter IV · The origin of everything"),W//2,259,M,gold)
        for i,(num,ca,en) in enumerate(LEVELS[10:]):
            x=24+(i%5)*208;y=94+(i//5)*188;r=pygame.Rect(x,y,196,140);panel(r)
            preview=n["fit"](ant_battle.finale.scenery(num),180,68)
            screen.blit(preview,preview.get_rect(center=(r.centerx,y+39)))
            fit(f"{num}. {L(ca,en)}",r.centerx,y+83,r.w-12,(S,),fg,center=True)
            available=num in ant_battle.MISSIONS and num<=41+p["progress"]
            status=L("Superat","Completed") if num<41+p["progress"] else L("Jugar","Play") if available else L("Bloquejat","Locked")
            button((r.x+8,y+100,r.w-16,33),status,status,lambda num=num:ant_battle.begin(g,num,__import__(__name__)),available,available)
        if p["progress"]>=10:
            center(L("Campanya completada","Campaign complete"),W//2,440,S,gold)
            button((400,470,280,40),"Desafiaments imperials","Imperial challenges",go("ant_challenges"),True,True)
    elif state in ("ant_upgrade","ant_equip","ant_shop","ant_codex"):
        headings={"ant_upgrade":("Millora","Upgrade"),"ant_equip":("Equipa","Equip"),"ant_shop":("Botiga","Shop"),"ant_codex":("Bestiari","Bestiary")}
        title(*headings[state])
        keys=list(p["owned"]) if state in ("ant_upgrade","ant_equip") else list(ANTS)
        for i,k in enumerate(keys):
            ca,en,rc,re,hp,atk,cost,color=ANTS[k]
            x=22+(i%4)*264;y=65+(i//4)*206;r=pygame.Rect(x,y,250,195);panel(r)
            fit(L(ca,en),r.centerx,y+17,r.w-8,(F,S),gold,center=True)
            ant(r.centerx,y+70,k,1.02)
            lv=p["owned"].get(k,0);factor=1+.1*max(0,lv-1)
            center(f"{L(rc,re)} · {L('Nv','Lv')} {lv}",r.centerx,y+108,S)
            center(f"HP {int(hp*factor*(1+.08*p['research'].get('armor',0)))} · ATK {int(atk*factor*(1+.08*p['research'].get('force',0)))}",r.centerx,y+131,S,muted)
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
    elif state=="ant_challenges":
        title("Desafiaments imperials","Imperial challenges")
        if p["progress"]<10:
            center(L("Completa la campanya per desbloquejar-los","Complete the campaign to unlock challenges"),540,220,M,gold)
        else:
            for i,(lv,ca,en,desc,descen) in enumerate((
                (43,"Setge implacable","Relentless siege","Muralles més resistents","Stronger walls"),
                (49,"Resistència suprema","Ultimate defense","Resisteix 195 segons","Hold out for 195 seconds"),
                (50,"L'Origen renascut","Origin reborn","Cap i reforços més forts","Stronger boss and reinforcements"))):
                r=pygame.Rect(24+i*348,80,336,340);panel(r)
                im=n["fit"](ant_battle.finale.scenery(lv),314,160)
                screen.blit(im,im.get_rect(center=(r.centerx,165)))
                center(L(ca,en),r.centerx,265,M,gold)
                center(L(desc,descen),r.centerx,296,S,fg)
                center(L("Superat","Completed") if str(lv) in p["challenges"] else L("Primera victòria: cristalls","First win: crystals"),r.centerx,326,S,muted)
                button((r.x+12,365,r.w-24,42),"Jugar","Play",lambda lv=lv:ant_battle.begin_challenge(g,lv,__import__(__name__)),True,True)
    elif state=="ant_stats":
        title("Estadístiques imperials","Imperial statistics")
        for i,(ca,en,v) in enumerate((("Formigues reclutades","Ants recruited",len(p["owned"])),("Millores","Upgrades",p["stats"]["upgrades"]),("Nivells superats","Levels cleared",p["progress"]),("Victòries","Wins",p["stats"]["wins"]),("Enemics superats","Enemies defeated",p["stats"]["kills"]))):
            center(L(ca,en)+f": {v}",W//2,100+i*70,M)
    elif state=="ant_options":
        title("Opcions","Settings")
        for i,(ca,en,key) in enumerate((("Música","Music","music"),("Efectes de so","Sound effects","sfx"),("Pantalla completa","Fullscreen","fullscreen"))):
            on=g.sv["opts"].get(key,False)
            button((W//2-210,105+i*76,420,58),ca+(" · Sí" if on else " · No"),en+(" · On" if on else " · Off"),lambda key=key:g.toggle_opt(key))
        button((W//2-210,345,200,50),"Català","Català",lambda:g.choose_language("ca"))
        button((W//2+10,345,200,50),"English","English",lambda:g.choose_language("en"))
    elif state=="ant_lab":
        title("Taller imperial","Imperial workshop")
        for i,(k,(ca,en,desc,descen)) in enumerate(TECH.items()):
            r=pygame.Rect(30+i*348,110,326,288);panel(r);lv=p["research"].get(k,0);cost=4+3*lv
            fit(L(ca,en),r.centerx,r.y+32,r.w-16,(M,F),gold,center=True)
            center(L(desc,descen),r.centerx,r.y+92,S)
            center(f"{L('Nivell','Level')} {lv}/3",r.centerx,r.y+155,F)
            button((r.x+15,r.bottom-62,r.w-30,44),f"Investiga · {cost} cristalls",f"Research · {cost} crystals",lambda k=k:research(g,k),lv<3 and p["crystals"]>=cost)
    elif state=="ant_missions":
        title("Missions de la colònia","Colony quests")
        for i,(k,(ca,en,measure,goal,food,crystals)) in enumerate(QUESTS.items()):
            y=64+i*81;r=pygame.Rect(26,y,W-52,70);panel(r)
            done=k in p["claimed"];v=min(goal,measure(p))
            fit(L(ca,en),r.x+14,y+11,350,(F,S),gold)
            txt(f"{v}/{goal}   ·   +{food} "+L("aliment","food")+f"  +{crystals} "+L("cristalls","crystals"),r.x+14,y+38,S,fg)
            button((W-250,y+12,205,44),"Cobrada" if done else "Cobra","Claimed" if done else "Claim",lambda k=k:claim(g,k),not done and v>=goal)

# Chapter I–II: campaign content with native Formicaria sprites and scenery.
ENEMY_PLAN={
    "empire_burrower":("termite","Excavadora de l'arrel","Root burrower",dict(hp=320,atk=23,speed=85,range=18,style="burrow",reward=35,scale=1.15)),
    "empire_spore":("moth","Arna bioluminescent","Glowing moth",dict(hp=430,atk=30,range=150,reward=48,scale=1.10)),
    "empire_guard":("ant","Guàrdia imperial","Imperial guard",dict(hp=1250,atk=32,speed=35,r=29,style="bash",reward=85,scale=1.48)),
    "empire_runner":("fireant","Exploradora imperial","Imperial scout",dict(hp=270,atk=27,speed=118,reward=36,scale=1.08)),
    "empire_acid":("ant","Formiga d'àcid","Acid ant",dict(hp=480,atk=34,range=145,ranged=True,style="orb",proj="proj_orb",reward=54,scale=1.18)),
    "empire_sentinel":("stag","Sentinella de cristall","Crystal sentinel",dict(hp=2300,atk=48,speed=28,r=35,reward=150,scale=1.20)),
    "empire_depth":("rhino","Guardià de les Profunditats","Guardian of the depths",dict(hp=11500,atk=82,speed=30,range=42,r=62,reward=900,scale=1.55)),
    "empire_queen":("ant","Reina de Formicària","Queen of Formicaria",dict(hp=8500,atk=65,speed=24,range=45,r=65,atkcd=2.6,kb=3,style="slam",reward=1200,scale=2.65)),
}
def enemy_definitions(existing):
    return {key:dict(existing[src],name=ca)|overrides|{"sprite":key,"scale":1.55 if key in ("empire_depth","empire_queen") else 1.0} for key,(src,ca,en,overrides) in ENEMY_PLAN.items()}

# The ten fights use individual scenery and the game-engine hazards.
# Entries: background, fortress, ambience, recurring enemies, timed reinforcements, optional hazard.
CAMPAIGN_ROWS=(
("bg_cave","base_crystal","spores",(("empire_burrower",5,8),("ghost_wasp",14,12),("empire_spore",22,13)),((75,"empire_burrower",5),),None),
("bg_mine","base_mine","dust",(("empire_burrower",3,6),("centipede",18,16),("bat",12,11)),((85,"empire_sentinel",1),),"rock"),
("bg_cave","base_crystal","spores",(("empire_spore",5,7),("firefly",12,9),("widow",22,14)),((95,"empire_spore",6),),None),
("bg_swamp","base_swamp","fireflies",(("frog",5,9),("dragonfly",12,7),("empire_spore",20,11)),((80,"toad_king",1),),None),
("bg_cave","base_crystal","spores",(("empire_burrower",5,10),("empire_spore",15,13)),((65,"empire_sentinel",1),),"rock"),
("bg_ruins","base_obelisk","dust",(("empire_guard",4,10),("empire_runner",8,7),("empire_acid",24,13)),((90,"empire_guard",4),),None),
("bg_ruins","base_obelisk","dust",(("empire_runner",3,6),("empire_guard",10,10),("empire_acid",20,12)),((55,"empire_guard",3),(115,"empire_runner",6)),None),
("bg_mine","base_mine","dust",(("empire_sentinel",12,18),("empire_acid",7,10),("empire_guard",20,13)),((100,"empire_sentinel",2),),"rock"),
("bg_ruins","base_obelisk","dust",(("empire_acid",5,8),("empire_runner",14,7),("empire_sentinel",28,20)),((90,"empire_guard",5),),None),
("bg_lair","base_obelisk","spores",(("empire_guard",5,12),("empire_acid",15,13),("empire_runner",20,12)),((85,"empire_sentinel",1),),None),
)
STORY=(
(("La llavor negra ha obert una esquerda sota el rusc. No és una resta de la guerra: està viva.","The black seed has opened a crack beneath the hive. It is not a remnant of the war: it is alive."),
 ("Flor: Seguim les arrels abans que arribin a les cambres del rusc.","Flor: Follow the roots before they reach the hive chambers.")),
(("Aquest túnel no és natural. Algú ha construït aquestes galeries.","This tunnel is not natural. Someone built these galleries."),
 ("Les excavadores surten de la terra. No deixis el rusc sense defensa.","Burrowers emerge from the earth. Keep the hive defended.")),
(("Els cristalls il·luminen una fauna que mai havia vist el sol.","Crystals illuminate creatures that have never seen sunlight."),
 ("Les arnes s'amaguen entre els reflexos; necessitarem tiradores.","Moths hide among the reflections; we need ranged units.")),
(("El llac talla el pas. Cal resistir fins que les exploradores trobin un camí segur.","The lake blocks our path. Hold out until the scouts find a safe crossing."),),
(("Una criatura colossal custodia les portes. No podrem avançar sense superar-la.","A colossal creature guards the gates. We cannot pass without defeating it."),),
(("Hem trobat una ciutat subterrània. Les formigues creuen que som nosaltres qui portem la corrupció.","We found an underground city. The ants believe we brought the corruption."),),
(("Les patrulles protegeixen els carrers amb formacions de guàrdies i exploradores.","Patrols protect the streets with formations of guards and scouts."),),
(("L'ambre negre circula per les màquines de la fàbrica. Les formigues també en pateixen els efectes.","Black amber runs through the factory machines. The ants are affected too."),),
(("Els arxius parlen d'una arrel antiga que domina la voluntat de les colònies.","The archives describe an ancient root that controls the will of colonies."),
 ("Recuperem les proves abans que les sentinelles ens encerclin.","Recover the evidence before the sentinels surround us.")),
(("La reina de Formicària ens espera. Si aconseguim que ens escolti, encara podrem salvar la superfície.","The Queen of Formicaria awaits. If we can make her listen, we may still save the surface."),),
)
HANDOFF=(
("Reina de Formicària: No sou els nostres enemics. L'arrel està controlant la vostra reina.","Queen of Formicaria: You are not our enemies. The root is controlling your queen."),
("Flor: Les abelles que queden a la superfície no ens deixaran entrar al Gran Rusc.","Flor: The bees on the surface will not let us enter the Great Hive."),
("Reina de Formicària: Pren el comandament de les nostres colònies. Formicària t'obre les seves portes.","Queen of Formicaria: Take command of our colonies. Formicaria opens its gates to you."),
)
def make_campaign():
    out=[]
    for i,(bg,base,amb,spawns,events,hazard) in enumerate(CAMPAIGN_ROWS):
        num,ca,en=LEVELS[i]
        st=dict(name=f"{num}. {ca}",diff=num,rec=15,par=580+i*12,
                base_hp=55000+4000*i,mult=5.8+.28*i,amult=4.+.16*i,cap=14+(i>=5),
                boss=False,cat_hp=8500+300*i,bg="bg_empire_"+str(num),base="base_empire_"+str(num),base_off=6,amb=amb,clouds=False,
                spawns=[(key,start,interval,99) for key,start,interval in spawns],
                events=[dict(t=t,units=[(key,count)],msg="ALERTA: "+(ENEMY_PLAN[key][1] if key in ENEMY_PLAN else "Reforços")) for t,key,count in events],
                empire_level=num)
        if hazard:st["hazard"]=dict(kind=hazard,every=10,count=2,dmg=240+i*8)
        if num==34:
            st.update(defense=150,defense_pool=["frog","dragonfly","empire_spore"],base_hp=10**9,spawns=[])
        if num==39:st.update(hunt_goal=45,defense_pool=["empire_acid","empire_runner","empire_sentinel"],base_hp=10**9)
        if num in (35,40):st["empire_boss"]="empire_depth" if num==35 else "empire_queen"
        out.append(st)
    return out

REWARDS=tuple((54000+3500*i,155+6*i) for i in range(10))
def tick_boss(g,dt,n):
    key=g.stage.get("empire_boss")
    if not key:return
    b=getattr(g,"empire_boss_unit",None)
    if b is None:
        if g.time<45 and g.enemy_base.hp>0:return
        g.spawn_enemy(key);b=g.enemies[-1];g.empire_boss_unit=b
        b.empire_phase=1;b.empire_timer=7.;b.empire_windup=0.
        b.empire_atk=b.d["atk"];b.empire_speed=b.d["speed"]
        g.banner_say("ALERTA: "+b.d["name"],"roar")
        return
    if b.hp<=0:return
    phase=1+int(b.hp/b.max<=.66)+int(b.hp/b.max<=.33)
    if phase>b.empire_phase:
        b.empire_phase=phase
        b.d["atk"]=b.empire_atk*(1+.15*(phase-1));b.d["speed"]=b.empire_speed*(1+.12*(phase-1))
        g.banner_say("FASE "+str(phase)+": "+b.d["name"],"roar")
        g.add_shake(.3)
    if b.empire_windup>0:
        b.empire_windup=max(0.,b.empire_windup-dt)
        if b.empire_windup>0:return
        if key=="empire_queen":
            for j in range(min(1+int(phase==3),max(0,g.stage["cap"]-len(g.enemies)))):
                g.spawn_enemy("empire_guard" if phase==3 and j==0 else "empire_runner")
                u=g.enemies[-1];u.x=min(n["ENEMY_BASE_X"],b.x+b.r+u.r+8+j*10)
        else:
            for u in g.cats:
                if u.hp>0 and abs(u.x-b.x)<=150:
                    g.hurt(b,u,b.d["atk"]*.85);u.stun_t=max(u.stun_t,.6)
        g.spawn_fx("fx_ring_big",b.x,n["GROUND"]+8,fps=12)
        g.add_shake(.32);b.empire_timer=(12.-phase if key=="empire_queen" else 8.-phase)
    else:
        b.empire_timer-=dt
        if b.empire_timer<=0:
            b.empire_windup=1.2
            g.banner_say("REFORÇOS IMPERIALS!" if key=="empire_queen" else "ONADA DE CRISTALL!","warn")
def boss_pending(g):
    b=getattr(g,"empire_boss_unit",None)
    return bool(g.stage.get("empire_boss")) and (b is None or b.hp>0)

def on_spawn(g,u,n):
    if g.stage.get("empire_level")==32 and u.d.get("id")=="empire_burrower":
        front=max((a.x for a in g.cats if a.hp>0),default=n["CAT_BASE_X"]+50)
        u.x=min(n["ENEMY_BASE_X"]-70,max(n["ENEMY_BASE_X"]-300,front+115))
        u.stun_t=max(u.stun_t,.6)
        g.spawn_fx("fx_ring_big",u.x,n["GROUND"]+8,fps=12)
        g.puff(u.x,n["GROUND"],(142,105,82),12)

def tick_level(g,dt,n):
    level=g.stage.get("empire_level")
    if not level:return
    g.empire_mechanic_t=max(0.,getattr(g,"empire_mechanic_t",18.)-dt)
    if g.empire_mechanic_t>0:return
    if level==31:
        g.empire_mechanic_t=25.
        g.add_marker((n["CAT_BASE_X"]+n["ENEMY_BASE_X"])/2,"rock",230,1.8)
        g.banner_say("L'ARREL BATEGA!","warn")
    elif level==37:
        g.empire_mechanic_t=32.
        if len(g.enemies)<=g.stage["cap"]-3:
            for j,key in enumerate(("empire_guard","empire_runner","empire_acid")):
                g.spawn_enemy(key);g.enemies[-1].x=n["ENEMY_BASE_X"]-100+j*28
            g.banner_say("FORMACIÓ IMPERIAL!","warn")
    elif level==38:
        g.empire_mechanic_t=24.
        for u in g.enemies:
            if u.hp>0 and u.d.get("id")=="empire_sentinel":
                u.empire_factory_until=g.time+6.
                g.spawn_fx("fx_ring_big",u.x,n["GROUND"]+8,fps=12)
        g.banner_say("POLS DE LA FÀBRICA!","warn")
    else:g.empire_mechanic_t=18.

def damage_modifier(g,target,amount):
    level=g.stage.get("empire_level")
    if getattr(target,"side",None)!=1 or not level:return amount
    key=target.d.get("id")
    if level==33 and key=="empire_spore" and g.time%8<3:return amount*.65
    if level in (36,37,40) and key=="empire_guard":return amount*.8
    if level==38 and getattr(target,"empire_factory_until",0)>g.time:return amount*.7
    return amount
