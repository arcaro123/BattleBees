"""Persistent expansion systems. No real-time timers or external services."""
from collections import defaultdict
import math
import localization as loc

# Named territories use existing campaign biomes; adjacency is a branching map.
TERRITORIES=(
 ("meadow",0,(),(108,255),"Prat de Flors","Flower Meadow","income",.03),
 ("coast",4,("meadow",),(316,126),"Costa de l'Escuma","Foam Coast","loot",.04),
 ("mine",7,("meadow",),(316,255),"Mina de Cristall","Crystal Mine","cannon",.04),
 ("grove",5,("meadow",),(316,384),"Jardí Perdut","Lost Garden","regen",.00015),
 ("frost",9,("coast",),(524,126),"Vall Gelada","Frozen Valley","base_hp",.04),
 ("forest",16,("mine",),(524,255),"Bosc de l'Alba","Dawn Forest","hp",.04),
 ("citadel",20,("frost","forest"),(732,176),"Ciutadella Reial","Royal Citadel","attack",.05),
 ("volcano",18,("grove","forest"),(732,354),"Pas de Cendra","Ash Pass","resist",.015),
 ("sanctuary",27,("citadel","volcano"),(940,255),"Santuari Ocult","Hidden Sanctuary","cd",.025),
)
LAND={r[0]:r for r in TERRITORIES}
LEGENDS={
 "giant":("Colós de Mel","Honey Colossus","Cop en àrea cada tercer atac","Area strike every third attack",(231,178,76)),
 "killer":("Fúria de l'Eixam","Swarm Fury","Ràfega extra cada tercer atac","Extra flurry every third attack",(223,108,80)),
 "queen":("Llum de Melissa","Melissa's Light","Cura aliats cada tercer atac","Heal allies every third attack",(233,196,126)),
}
MUTATIONS={
 "shell":("Cuirassa de cera","Wax armour","15% més vida","15% more health"),
 "swift":("Ales lleugeres","Light wings","15% més velocitat","15% more speed"),
 "nectar":("Nèctar vital","Vital nectar","Recupera vida en atacar","Recover health when attacking"),
}
MUTATIONS.update({
 "focus":("Ull compost","Compound eye","Més abast d'atac","Increased attack range"),
 "fury":("Fibra elàstica","Elastic fibre","Atacs més ràpids","Faster attacks"),
 "resin":("Resina protectora","Protective resin","Menys dany rebut","Reduced incoming damage"),
})
JOBS=("harvest","study","guard")
LEGEND_MAX=3
GENE_MAX=3
ROOM_MAX=3
LEGEND_PATHS={
 "giant":(("Bastió","Bastion","Més resistència i escut","More resistance and shield"),("Terratrèmol","Quake","Ona d'impacte més ampla","Wider impact wave")),
 "killer":(("Falç roja","Red scythe","Ràfega extra més forta","Stronger extra strike"),("Vent d'or","Golden wind","Ataca i es mou més ràpid","Faster movement and attacks")),
 "queen":(("Santuari","Sanctuary","Cura i protegeix el rusc","Heal and protect the hive"),("Alba","Dawn","Cura una àrea més gran","Heal a wider area")),
}
def legend_level(sv,key):return sv.get("legend_levels",{}).get(key,1)
def room_level(sv,job):return sv.get("hive_rooms",{}).get(job,1)
def gene_level(sv,gene):return sv.get("gene_research",{}).get(gene,1)
def workers(sv):return 4+sum(room_level(sv,j)-1 for j in JOBS)
def legend_cost(sv,key):
    lv=legend_level(sv,key);return 25*lv,30*lv
def train_legend(sv,key):
    if key not in sv.get("legend_awakened",[]):return False
    lv=legend_level(sv,key);pol,frag=legend_cost(sv,key)
    if lv>=LEGEND_MAX or sv["pollen"]<pol or sv["frag"]<frag:return False
    sv["pollen"]-=pol;sv["frag"]-=frag
    sv.setdefault("legend_levels",{})[key]=lv+1
    return True
def choose_path(sv,key,path):
    if key not in sv.get("legend_awakened",[]) or legend_level(sv,key)<2 or path not in (0,1):return False
    sv.setdefault("legend_paths",{})[key]=path
    return True
def room_cost(sv,job):return 650*room_level(sv,job),12*room_level(sv,job)
def upgrade_room(sv,job):
    if job not in JOBS:return False
    lv=room_level(sv,job);mel,frag=room_cost(sv,job)
    if lv>=ROOM_MAX or sv["mel"]<mel or sv["frag"]<frag:return False
    sv["mel"]-=mel;sv["frag"]-=frag
    sv.setdefault("hive_rooms",{})[job]=lv+1
    sv["hive_jobs"][job]+=1;sv["hive_active"]=True
    return True
def research_cost(sv,gene):return 16*gene_level(sv,gene)
def research_gene(sv,gene):
    if gene not in MUTATIONS:return False
    lv=gene_level(sv,gene);cost=research_cost(sv,gene)
    if lv>=GENE_MAX or sv["frag"]<cost:return False
    sv["frag"]-=cost;sv.setdefault("gene_research",{})[gene]=lv+1
    return True
def transfer_worker(sv,source,target):
    if source not in JOBS or target not in JOBS or source==target or sv["hive_jobs"][source]<=0:return False
    sv["hive_jobs"][source]-=1;sv["hive_jobs"][target]+=1;sv["hive_active"]=True
    return True
def _levels(raw,keys,maxlv):
    return {k:max(1,min(maxlv,v)) for k,v in raw.items() if k in keys and isinstance(v,int)} if isinstance(raw,dict) else {}

def L(ca,en):return en if loc.LANG=="en" else ca
def defaults():
    return dict(conquest={},legend_awakened=[],lab_genes={},hive_jobs={"harvest":2,"study":1,"guard":1},hive_active=False,chronicles=[],legend_levels={},legend_paths={},gene_research={},hive_rooms={},conquest_claimed=[],chronicle_read=[])
def migrate(sv,catalog,cap):
    raw=sv.get("conquest",{})
    sv["conquest"]={k:max(0,min(3,v)) for k,v in raw.items() if k in LAND and isinstance(v,int) and v>0} if isinstance(raw,dict) else {}
    own=sv.get("owned",{})
    raw=sv.get("legend_awakened",[])
    sv["legend_awakened"]=list(dict.fromkeys(k for k in raw if isinstance(k,str) and k in LEGENDS and k in own and k in catalog)) if isinstance(raw,list) else []
    sv["legend_levels"]=_levels(sv.get("legend_levels",{}),sv["legend_awakened"],LEGEND_MAX)
    raw=sv.get("legend_paths",{})
    sv["legend_paths"]={k:v for k,v in raw.items() if k in sv["legend_awakened"] and legend_level(sv,k)>=2 and v in (0,1)} if isinstance(raw,dict) else {}
    sv["gene_research"]=_levels(sv.get("gene_research",{}),MUTATIONS,GENE_MAX)
    sv["hive_rooms"]=_levels(sv.get("hive_rooms",{}),JOBS,ROOM_MAX)
    raw=sv.get("lab_genes",{})
    sv["lab_genes"]={k:v for k,v in raw.items() if k in own and isinstance(v,str) and v in MUTATIONS} if isinstance(raw,dict) else {}
    raw=sv.get("hive_jobs",{})
    cap_workers=workers(sv)
    jobs={k:max(0,min(cap_workers,raw.get(k,0))) for k in JOBS if isinstance(raw,dict) and isinstance(raw.get(k,0),int)}
    if len(jobs)!=3 or sum(jobs.values())!=cap_workers:
        jobs=defaults()["hive_jobs"];jobs["harvest"]+=cap_workers-4
    sv["hive_jobs"]=jobs
    raw=sv.get("chronicles",[])
    sv["chronicles"]=list(dict.fromkeys(k for k in raw if isinstance(k,str) and k in LAND)) if isinstance(raw,list) else []
    for field in ("conquest_claimed","chronicle_read"):
        raw=sv.get(field,[]);sv[field]=list(dict.fromkeys(k for k in raw if isinstance(k,str) and k in LAND)) if isinstance(raw,list) else []
    sv["deck"]=fit_deck(sv,sv.get("deck",[]),cap)
def weight(sv,key):return 2 if key in sv.get("legend_awakened",[]) else 1
def deck_used(sv,deck=None):return sum(weight(sv,k) for k in (sv.get("deck",[]) if deck is None else deck))
def fit_deck(sv,deck,cap):
    out=[]
    for k in deck:
        if k not in out and k in sv.get("owned",{}) and deck_used(sv,out)+weight(sv,k)<=cap:out.append(k)
    return out
def awaken(sv,key,max_lv,cap):
    if key not in LEGENDS or key in sv.get("legend_awakened",[]) or sv["owned"].get(key,0)<max_lv or sv["pollen"]<40 or sv["frag"]<60:return False
    if key in sv["deck"] and deck_used(sv)+1>cap:return False
    sv["pollen"]-=40;sv["frag"]-=60;sv.setdefault("legend_awakened",[]).append(key)
    sv.setdefault("legend_levels",{})[key]=1
    return True
def gene(sv,key,gene):
    if key not in sv["owned"] or gene not in MUTATIONS or sv["owned"][key]<5 or sv["frag"]<12 or sv.get("lab_genes",{}).get(key)==gene:return False
    sv["frag"]-=12;sv.setdefault("lab_genes",{})[key]=gene
    return True
def enhance(sv,d,legend=True):
    k=d["key"];gene=sv.get("lab_genes",{}).get(k)
    lv=gene_level(sv,gene)
    if gene=="shell":d["hp"]*=1+.15+.05*(lv-1)
    elif gene=="swift":d["speed"]*=1+.15+.05*(lv-1)
    elif gene=="nectar":d["lab_nectar"]=.012+.006*(lv-1)
    elif gene=="focus":d["range"]+=8+4*(lv-1)
    elif gene=="fury":d["atkcd"]*=1-(.08+.04*(lv-1))
    elif gene=="resin":d["lab_resist"]=.08+.04*(lv-1)
    if legend and k in sv.get("legend_awakened",[]):
        lv=legend_level(sv,k);path=sv.get("legend_paths",{}).get(k,-1)
        d["legend_power"]=k;d["legend_level"]=lv;d["legend_path"]=path
        d["hp"]*=1.25+.08*(lv-1);d["atk"]*=1.15+.05*(lv-1);d["scale"]=max(1.15,d.get("scale") or 1.0);d["cd"]*=1.35
        if k=="giant" and path==0:d["legend_resist"]=.12
        if k=="killer" and path==1:d["speed"]*=1.20;d["atkcd"]*=.88
    return d
def after_attack(g,u,t):
    if u.side!=0:return
    if u.d.get("lab_nectar"):u.hp=min(u.max,u.hp+u.max*u.d["lab_nectar"])
    k=u.d.get("legend_power")
    if not k:return
    u.legend_hits=getattr(u,"legend_hits",0)+1
    if u.legend_hits%3:return
    lv=u.d.get("legend_level",1);path=u.d.get("legend_path",-1)
    if k=="giant":
        g.splash(u,t.x,150 if path==1 else 100,.7+.12*(lv-1),exclude=t)
        if path==0:u.hp=min(u.max,u.hp+u.max*.035)
        g.spawn_fx("fx_ring_big",t.x,u.y+4,fps=14)
    elif k=="killer":
        if t.hp>0:g.hurt(u,t,u.d["atk"]*(.65+.15*(lv-1)+(.35 if path==0 else 0)))
        g.spawn_fx("fx_slash_g",t.x,u.y-u.d["hover"],fps=14)
    elif k=="queen":
        for ally in g.cats:
            if abs(ally.x-u.x)<(230 if path==1 else 160):ally.hp=min(ally.max,ally.hp+ally.max*(.07+.025*(lv-1)))
        if path==0:g.cat_base.hp=min(g.cat_base.max,g.cat_base.hp+g.cat_base.max*.012)
        g.spawn_fx("fx_royal",u.x,u.y-u.d["hover"]-20,fps=11)
def unlocked(sv,k):
    if k not in LAND:return False
    return all(sv.get("conquest",{}).get(p,0)>0 for p in LAND[k][2])
def make_stage(sv,key,stages):
    row=LAND[key];i=row[1];rank=sv.get("conquest",{}).get(key,0)
    s=dict(stages[i]);s["boss"]=False;s["finale"]=False
    s["conquest"]=key;s["name"]=L(row[4],row[5])
    s["base_hp"]=int(s["base_hp"]*(1+.18*rank))
    s["mult"]*=1+.12*rank;s["amult"]=s.get("amult",1.)*(1+.10*rank)
    if rank:
        s["defense"]=90+30*(rank-1)
        if key in ("mine","grove","volcano","sanctuary"):
            s["hunt_goal"]=18+6*rank
            s["defense"]=180+30*rank
        s["defense_pool"]=tuple(dict.fromkeys(e[0] for e in s["spawns"])) or ("ant","spider")
        s["base_hp"]=10**9
        s["spawns"]=[];s["events"]=[]
    return i,s
def conquest_win(sv,key):
    ranks=sv.setdefault("conquest",{});old=ranks.get(key,0)
    ranks[key]=min(3,old+1)
    if old==0 and key not in sv.setdefault("chronicles",[]):sv["chronicles"].append(key)
    return (400*(old+1),2*(old+1)) if old<3 else (120,1)
def claim_territory(sv,key):
    if key not in LAND or sv.get("conquest",{}).get(key,0)<3 or key in sv.get("conquest_claimed",[]):return False
    sv.setdefault("conquest_claimed",[]).append(key)
    sv["frag"]+=24;sv["pollen"]+=8
    return True

def bonuses(sv):
    out=defaultdict(float)
    for k,rank in sv.get("conquest",{}).items():
        if k in LAND:out[LAND[k][6]]+=LAND[k][7]*rank
    if sv.get("hive_active"):
        out["income"]+=sv.get("hive_jobs",{}).get("harvest",0)*.01*room_level(sv,"harvest")
        out["base_hp"]+=sv.get("hive_jobs",{}).get("guard",0)*.015*room_level(sv,"guard")
    return dict(out)
def job_move(sv,job):
    return transfer_worker(sv,job,JOBS[(JOBS.index(job)+1)%3]) if job in JOBS else False
def research_reward(sv,kills,win):
    # Materials come from completed battles, never from an unattended timer.
    if not win:return 0
    gain=min(4,int(kills)//35)*sv["hive_jobs"]["study"]*room_level(sv,"study")
    sv["frag"]+=gain
    return gain
def draw_conquest(g,n):
    import pygame
    screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];W=n["W"];font=n["FONT"];small=n["FONT_S"];gold=n["C_GOLD"];fg=n["C_TXT"]
    g.chrome(L("Conquesta — mapa de territoris","Conquest — territory map"),theme="stages")
    ranks=g.sv.get("conquest",{})
    txt(L("Territoris: ","Territories: ")+str(len(ranks))+"/9   ·   "+L("Control: ","Control: ")+str(sum(ranks.values()))+"/27",W//2,60,font,gold,center=True)
    for k,_,parents,(x,y),*rest in TERRITORIES:
        for p in parents:
            px,py=LAND[p][3]
            pygame.draw.line(screen,(173,147,78) if unlocked(g.sv,k) else (92,83,67),(px,py),(x,y),4)
    for k,i,parents,(x,y),ca,en,effect,bonus in TERRITORIES:
        rank=ranks.get(k,0);ok=unlocked(g.sv,k)
        r=pygame.Rect(x-89,y-47,178,94)
        g.card(r,hl=rank>0)
        pygame.draw.rect(screen,(166,190,103) if rank else (205,169,86) if ok else (95,92,82),r,2,border_radius=8)
        tf(L(ca,en),x,y-33,164,(font,small),gold if ok else fg,center=True)
        for j in range(3):pygame.draw.rect(screen,(203,178,92) if j<rank else (65,58,45),(x-25+18*j,y-12,14,5),border_radius=2)
        claim=rank==3 and k not in g.sv.get("conquest_claimed",[])
        txt(L("Tresor disponible","Treasure available") if claim else (L("Control","Control")+" "+str(rank)+"/3" if rank else L("Disponible","Available") if ok else L("Bloquejat","Locked")),x,y+3,small,fg,center=True)
        lab=L("Reclama","Claim") if claim else L("Conquerir","Capture") if rank==0 else L("Caça","Hunt") if k in ("mine","grove","volcano","sanctuary") else L("Defensar","Defend")
        g.ui_button(pygame.Rect(x-76,y+17,152,25),lab,lambda k=k,claim=claim:g.claim_territory(k) if claim else g.launch_conquest(k),ok,small)
    txt(L("Captura · Defensa cronometrada · Caça d'enemics · Tresors de control III","Capture · Timed defence · Enemy hunt · Control III treasures"),W//2,456,small,gold,center=True)
    txt(L("Selecciona un territori per iniciar la missió.","Select a territory to start its mission."),W//2,477,small,fg,center=True)
def draw_hive(g,n):
    import pygame
    screen=n["screen"];txt=n["txt"];fit=n["fit"];anim=n["anim_img"];img=n["IMG"];W=n["W"];gold=n["C_GOLD"];fg=n["C_TXT"];small=n["FONT_S"];font=n["FONT"]
    g.chrome(L("Rusc viu","Living hive"),theme="hive")
    roles=(("harvest","honey","Recollida","Harvest","Ingressos +1% per abella","+1% battle income per worker"),
           ("study","mason","Recerca","Research","Fragments en guanyar combats","Fragments after battle victories"),
           ("guard","guard","Vigilància","Guard","Vida del rusc +1,5% per abella","+1.5% hive health per worker"))
    for i,(job,key,ca,en,desc,descen) in enumerate(roles):
        r=pygame.Rect(24+i*326,76,306,354);g.card(r)
        txt(L(ca,en),r.centerx,r.y+25,font,gold,center=True)
        pygame.draw.rect(screen,(44,35,23),(r.x+12,r.y+64,r.w-24,172),border_radius=12)
        for j in range(g.sv["hive_jobs"][job]):
            x=r.x+40+((g.anim*(35+j*6)+j*69)%(r.w-80));y=r.y+100+j*29+math.sin(g.anim*3+j)*8
            f=fit(anim(img["ally_"+key],g.anim+j,12),64,46);screen.blit(f,f.get_rect(center=(x,y)))
        txt(str(g.sv["hive_jobs"][job])+"/4",r.centerx,r.y+258,font,gold,center=True)
        n["txt_fit"](L(desc,descen),r.centerx,r.y+288,r.w-20,(small,),fg,center=True)
        g.ui_button(pygame.Rect(r.x+20,r.bottom-42,r.w-40,30),L("Mou una al següent grup","Move one to next group"),lambda job=job:g.move_worker(job),g.sv["hive_jobs"][job]>0,small)
    txt(L("Mou una obrera per activar els avantatges. No cal deixar el joc obert.","Move a worker to activate bonuses. No need to leave the game open."),W//2,460,small,fg,center=True)
def draw_lab(g,n):
    import pygame
    screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"];fg=n["C_TXT"];W=n["W"]
    g.chrome(L("Laboratori d'ambre","Amber laboratory"),theme="upgrade")
    keys=list(g.sv["owned"])
    if not keys:return
    i=getattr(g,"lab_index",0)%len(keys);key=keys[i]
    txt(L("Fragments disponibles: ","Available shards: ")+str(g.sv["frag"]),W//2,66,font,gold,center=True)
    g.ui_button(pygame.Rect(35,90,54,34),"<",lambda:setattr(g,"lab_index",i-1),len(keys)>1,font)
    g.ui_button(pygame.Rect(280,90,54,34),">",lambda:setattr(g,"lab_index",i+1),len(keys)>1,font)
    tf(n["BEE_BY_KEY"][key]["name"],184,105,182,(small,),fg,center=True)
    f=n["fit"](n["anim_img"](n["IMG"]["ally_"+key],g.anim,10),200,152);screen.blit(f,f.get_rect(center=(184,230)))
    txt("Nv "+str(g.sv["owned"][key]),184,332,font,gold,center=True)
    for j,(k,(ca,en,desc,descen)) in enumerate(MUTATIONS.items()):
        r=pygame.Rect(355,99+j*100,W-380,88);g.card(r,hl=g.sv.get("lab_genes",{}).get(key)==k)
        txt(L(ca,en),r.x+14,r.y+12,font,gold)
        txt(L(desc,descen),r.x+14,r.y+43,small,fg)
        active=g.sv.get("lab_genes",{}).get(key)==k
        g.ui_button(pygame.Rect(r.right-155,r.y+26,140,38),L("Actiu","Active") if active else L("Aplicar · 12","Apply · 12"),lambda k=k:g.apply_gene(key,k),not active and g.sv["owned"][key]>=5 and g.sv["frag"]>=12,small)
    txt(L("Nivell 5 requerit. Un gen actiu per abella.","Requires level 5. One active gene per bee."),W//2,430,small,fg,center=True)
def draw_legends(g,n):
    import pygame
    txt=n["txt"];tf=n["txt_fit"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"];fg=n["C_TXT"];screen=n["screen"]
    g.chrome(L("Ascensions llegendàries","Legendary ascensions"),theme="upgrade")
    for i,(key,(ca,en,desc,descen,col)) in enumerate(LEGENDS.items()):
        if key not in n["BEE_BY_KEY"]:continue
        r=pygame.Rect(18+i*329,74,313,380);g.card(r,"legend",hl=key in g.sv.get("legend_awakened",[]))
        tf(L(ca,en),r.centerx,r.y+26,r.w-18,(font,small),gold,center=True)
        f=n["fit"](n["anim_img"](n["IMG"]["ally_"+key],g.anim,9),250,162)
        pygame.draw.ellipse(screen,col,(r.x+30,r.y+100,r.w-60,114),2);screen.blit(f,f.get_rect(center=(r.centerx,r.y+151)))
        tf(L(desc,descen),r.centerx,r.y+247,r.w-18,(small,),fg,center=True)
        txt(L("Ocupa dues places","Uses two deck slots"),r.centerx,r.y+274,small,fg,center=True)
        ready=g.sv["owned"].get(key,0)>=n["MAX_LV"] and g.sv["pollen"]>=40 and g.sv["frag"]>=60 and (key not in g.sv["deck"] or deck_used(g.sv)<g.deck_size)
        active=key in g.sv.get("legend_awakened",[])
        txt(L("Nivell màxim · 40 pol · 60 fragments","Max level · 40 pollen · 60 shards"),r.centerx,r.bottom-65,small,fg,center=True)
        g.ui_button(pygame.Rect(r.x+20,r.bottom-46,r.w-40,34),L("Despertada","Awakened") if active else L("Despertar","Awaken"),lambda k=key:g.awaken_legend(k),ready and not active,small)
def chronicle_lines(key):
    texts={
    "meadow":("Flor: Hem recuperat el primer prat. Ara les rutes tornen a obrir-se.","Flor: We reclaimed the first meadow. The routes are opening again."),
    "coast":("Flor: Les abelles exploradores han trobat cristalls entre les onades.","Flor: Our scouts found crystals between the waves."),
    "mine":("Flor: A la mina hi havia restes d'un rusc antic. Investigarem els seus fragments.","Flor: The mine held remains of an ancient hive. We will study its fragments."),
    "frost":("Flor: El fred amaga un secret. Algú va plantar les llavors abans de la guerra.","Flor: The frost hides a secret. Someone planted seeds before the war."),
    "forest":("Flor: Les arrels han tornat a créixer. La llavor negra ja no sembla sola.","Flor: The roots are growing again. The black seed no longer seems alone."),
    "citadel":("Melissa: La nostra força és la unió dels territoris. Protegim allò que hem reconstruït.","Melissa: Our strength is the unity of the territories. Protect what we have rebuilt."),
    }
    return [L(*texts[key])]
def draw_chronicles(g,n):
    import pygame
    txt=n["txt"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"];fg=n["C_TXT"]
    g.chrome(L("Cròniques del Gran Rusc","Chronicles of the Great Hive"),theme="hive")
    for i,(key,*_) in enumerate(TERRITORIES):
        row=LAND[key];r=pygame.Rect(20+(i%2)*480,70+(i//2)*127,460,110);g.card(r)
        txt(L(row[4],row[5]),r.x+14,r.y+10,font,gold)
        ok=key in g.sv.get("chronicles",[])
        txt(L("Capítol recuperat","Chapter recovered") if ok else L("Conquista el territori","Capture the territory"),r.x+14,r.y+38,small,fg)
        g.ui_button(pygame.Rect(r.x+14,r.bottom-37,r.w-28,28),L("Llegir","Read"),lambda k=key:g.start_dialogue(chronicle_lines(k),lambda:g.go("chronicles")),ok,small)
