"""Persistent expansion systems. No real-time timers or external services."""
from collections import defaultdict
import math
import localization as loc
import legend_art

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
 "shell":("Cuirassa de cera","Wax armour","+20/30/40% vida","+20/30/40% health"),
 "swift":("Ales lleugeres","Light wings","+15/25/35% velocitat","+15/25/35% speed"),
 "nectar":("Nèctar vital","Vital nectar","Cura 1,5/2,5/3,5% PV per atac","Heal 1.5/2.5/3.5% HP per attack"),
}
MUTATIONS.update({
 "focus":("Ull compost","Compound eye","+12/20/28 abast","+12/20/28 range"),
 "fury":("Fibra elàstica","Elastic fibre","−10/18/26% interval d’atac","−10/18/26% attack interval"),
 "resin":("Resina protectora","Protective resin","−10/18/26% dany rebut","−10/18/26% damage received"),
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
# Mythic forms are never in capsule pools. Each requires a distinct permanent feat.
MYTHIC_TRIALS={
 "giant":("amber","mine",3,80,120,"Derrota el Tità de l'Ambre","Defeat the Amber Titan"),
 "killer":("void","volcano",3,100,150,"Derrota la Devoradora del Buit","Defeat the Void Devourer"),
 "queen":("dragon","sanctuary",3,120,180,"Derrota el Drac de l'Eternitat","Defeat the Eternity Dragon"),
}
def mythic_requirements(sv,key,max_lv,cap):
    boss,land,rank,pol,frag,ca,en=MYTHIC_TRIALS[key]
    chapter,goal={"giant":(24,52),"killer":(28,64),"queen":(30,72)}[key]
    stars=sum(sv.get("stars",{}).get(str(i),0) for i in range(chapter))
    trial=boss in sv.get("relic_bosses",[]) or (sv.get("progress",0)>=chapter and stars>=goal)
    return [
        (sv.get("owned",{}).get(key,0)>=max_lv,L("Abella original al nivell màxim","Original bee at max level")),
        (trial,L(f"{goal} estrelles fins a Nv {chapter} o cap de supervivència",f"{goal} stars by Lv {chapter} or survival boss")),
        (sv.get("conquest",{}).get(land,0)>=rank,L(LAND[land][4],LAND[land][5])+" · "+L("control III","control III")),
        (sv.get("pollen",0)>=pol and sv.get("frag",0)>=frag,str(pol)+L(" pol · "," pollen · ")+str(frag)+L(" fragments"," shards")),
        (key not in sv.get("deck",[]) or deck_used(sv)+1<=cap,L("Una plaça extra lliure a l'equip","One extra free deck slot")),
    ]
def can_awaken(sv,key,max_lv,cap):
    return key in MYTHIC_TRIALS and key not in sv.get("legend_awakened",[]) and all(ok for ok,_ in mythic_requirements(sv,key,max_lv,cap))
def awaken(sv,key,max_lv,cap):
    if not can_awaken(sv,key,max_lv,cap):return False
    _,_,_,pol,frag,_,_=MYTHIC_TRIALS[key]
    sv["pollen"]-=pol;sv["frag"]-=frag
    sv.setdefault("legend_awakened",[]).append(key)
    sv.setdefault("legend_levels",{})[key]=1
    return True
def mythic_name(sv,key,normal):
    return L(*LEGENDS[key][:2]) if key in sv.get("legend_awakened",[]) else normal
def rarity(sv,key,normal):
    return "mythic" if key in sv.get("legend_awakened",[]) else normal
def gene(sv,key,gene):
    if key not in sv["owned"] or gene not in MUTATIONS or sv["owned"][key]<5 or sv["frag"]<12 or sv.get("lab_genes",{}).get(key)==gene:return False
    sv["frag"]-=12;sv.setdefault("lab_genes",{})[key]=gene
    return True
def enhance(sv,d,legend=True):
    k=d["key"];gene=sv.get("lab_genes",{}).get(k)
    lv=gene_level(sv,gene)
    if gene=="shell":d["hp"]*=1+.20+.10*(lv-1)
    elif gene=="swift":d["speed"]*=1+.15+.10*(lv-1)
    elif gene=="nectar":d["lab_nectar"]=.015+.01*(lv-1)
    elif gene=="focus":d["range"]+=12+8*(lv-1)
    elif gene=="fury":d["atkcd"]*=1-(.10+.08*(lv-1))
    elif gene=="resin":d["lab_resist"]=.10+.08*(lv-1)
    if legend and k in sv.get("legend_awakened",[]):
        lv=legend_level(sv,k);path=sv.get("legend_paths",{}).get(k,-1)
        d["legend_power"]=k;d["legend_level"]=lv;d["legend_path"]=path
        d["hp"]*=1.40+.12*(lv-1);d["atk"]*=1.25+.10*(lv-1);d["scale"]=max(1.15,d.get("scale") or 1.0);d["cd"]*=1.22
        if k=="giant" and path==0:d["legend_resist"]=.12
        if k=="killer" and path==1:d["speed"]*=1.20;d["atkcd"]*=.88
    return d
def royal_targets(g,u,radius):
    """Select at most two living wounded allies by lowest remaining HP fraction."""
    return sorted((a for a in g.allies_of(u)
                   if a is not u and 0<a.hp<a.max and abs(a.x-u.x)<radius),
                  key=lambda a:a.hp/a.max)[:2]

def royal_radius(u):
    if u.d.get("legend_power")=="queen" and (getattr(u,"legend_hits",0)+1)%3==0:
        return 230 if u.d.get("legend_path")==1 else 160
    return 130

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
        # Reuse the same two targets as the normal royal pulse, not a second selection.
        for ally in getattr(u,"royal_heal_targets",()):
            if ally.hp>0:
                ally.hp=min(ally.max,ally.hp+ally.max*(.07+.025*(lv-1)))
        u.royal_heal_targets=()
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
    screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];fit=n["fit"];anim=n["anim_img"];img=n["IMG"];W=n["W"];gold=n["C_GOLD"];fg=n["C_TXT"];small=n["FONT_S"];font=n["FONT"]
    g.chrome(L("Rusc viu — cambres de treball","Living hive — workshops"),theme="hive")
    roles=(("harvest","honey","Recollida","Harvest","Ingressos en batalla","Battle income"),
           ("study","mason","Recerca","Research","Fragments per victòria","Shards per victory"),
           ("guard","guard","Vigilància","Guard","Vida del rusc","Hive health"))
    txt(L("Obreres disponibles: ","Workers: ")+str(workers(g.sv)),W//2,60,font,gold,center=True)
    for i,(job,key,ca,en,desc,descen) in enumerate(roles):
        r=pygame.Rect(24+i*340,85,320,371);g.card(r)
        lv=room_level(g.sv,job);count=g.sv["hive_jobs"][job]
        txt(L(ca,en)+" · "+str(lv)+"/3",r.centerx,r.y+23,font,gold,center=True)
        pygame.draw.rect(screen,(44,35,23),(r.x+12,r.y+52,r.w-24,154),border_radius=12)
        # Each department gets its own equipment; workers traverse a fixed loop.
        for j in range(5):
            cx=r.x+32+j*55;cy=r.y+166
            if job=="harvest":
                pygame.draw.polygon(screen,(166,116,43),[(cx+16*math.cos(k*math.pi/3),cy+16*math.sin(k*math.pi/3)) for k in range(6)],3)
                pygame.draw.circle(screen,(231,177,64),(cx,cy),5)
            elif job=="study":
                pygame.draw.rect(screen,(111,105,143),(cx-9,cy-16,18,28),border_radius=3);pygame.draw.line(screen,(200,193,237),(cx-5,cy-8),(cx+5,cy-8),2)
            else:
                pygame.draw.rect(screen,(118,91,56),(cx-13,cy-12,26,24),2,border_radius=4)
        for j in range(count):
            x=r.x+36+((g.anim*(30+j%3*8)+j*61)%(r.w-72));y=r.y+89+(j%3)*24+math.sin(g.anim*3+j)*5
            f=fit(anim(img["ally_"+key],g.anim+j,12),58,42);screen.blit(f,f.get_rect(center=(x,y)))
        value=("+%.1f%%"%(count*lv*(1.5 if job=="guard" else 1.0))) if job!="study" else "×"+str(count*lv)
        txt(str(count)+" · "+L(desc,descen)+" "+value,r.centerx,r.y+224,small,gold,center=True)
        for j,target in enumerate(k for k in JOBS if k!=job):
            names={"harvest":L("Recollida","Harvest"),"study":L("Recerca","Research"),"guard":L("Vigilància","Guard")}
            g.ui_button(pygame.Rect(r.x+12+j*150,r.y+248,146,30),"→ "+names[target],lambda job=job,target=target:g.transfer_worker(job,target),count>0,small)
        mel,frag=room_cost(g.sv,job)
        tf(L("Millora: ","Upgrade: ")+str(mel)+L(" mel · "," honey · ")+str(frag)+L(" fragments"," shards"),r.centerx,r.y+302,r.w-16,(small,),fg,center=True)
        g.ui_button(pygame.Rect(r.x+16,r.bottom-42,r.w-32,32),L("Millorar cambra","Upgrade room") if lv<ROOM_MAX else L("MÀXIM","MAX"),lambda job=job:g.upgrade_room(job),lv<ROOM_MAX and g.sv["mel"]>=mel and g.sv["frag"]>=frag,small)
    txt(L("Cada ampliació incorpora una obrera. Assigna-les lliurement.","Every upgrade adds one worker. Assign them freely."),W//2,475,small,fg,center=True)

def draw_lab(g,n):
    import pygame
    screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"];fg=n["C_TXT"];W=n["W"]
    g.chrome(L("Laboratori d'ambre — genètica","Amber laboratory — genetics"),theme="upgrade")
    keys=[b["key"] for b in g.owned_bees()]
    if not keys:return
    i=getattr(g,"lab_index",0)%len(keys);key=keys[i]
    txt(L("Fragments disponibles: ","Available shards: ")+str(g.sv["frag"]),W//2,61,font,gold,center=True)
    tf(mythic_name(g.sv,key,n["BEE_BY_KEY"][key]["name"]),171,104,300,(font,small),gold,center=True)
    f=n["fit"](n["anim_img"](n["IMG"]["ally_"+key],g.anim,10),200,152);screen.blit(f,f.get_rect(center=(171,219)))
    txt("Nv "+str(g.sv["owned"][key]),171,310,font,gold,center=True)
    active_gene=g.sv.get("lab_genes",{}).get(key)
    txt(L("Gen actiu","Active gene"),171,343,small,fg,center=True)
    txt(L(*MUTATIONS[active_gene][:2]) if active_gene else L("Cap","None"),171,365,small,gold,center=True)
    for j,(k,(ca,en,desc,descen)) in enumerate(MUTATIONS.items()):
        r=pygame.Rect(332+(j%2)*360,84+(j//2)*125,348,115);active=active_gene==k;g.card(r,hl=active)
        lv=gene_level(g.sv,k);cost=research_cost(g.sv,k)
        tf(L(ca,en)+" · "+str(lv)+"/3",r.x+12,r.y+9,r.w-24,(font,small),gold)
        tf(L(desc,descen),r.x+12,r.y+37,r.w-24,(small,),fg)
        g.ui_button(pygame.Rect(r.x+10,r.bottom-43,158,32),L("Actiu","Active") if active else L("Aplicar · 12","Apply · 12"),lambda k=k:g.apply_gene(key,k),not active and g.sv["owned"][key]>=5 and g.sv["frag"]>=12,small)
        g.ui_button(pygame.Rect(r.x+180,r.bottom-43,158,32),L("Investiga · ","Research · ")+str(cost) if lv<GENE_MAX else L("MÀXIM","MAX"),lambda k=k:g.research_gene(k),lv<GENE_MAX and g.sv["frag"]>=cost,small)
    txt(L("Un gen actiu per abella; investigar millora totes les abelles que l'utilitzen.","One active gene per bee; research improves all bees using it."),W//2,469,small,fg,center=True)

def draw_legends(g,n):
    import pygame
    txt=n["txt"];tf=n["txt_fit"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"];fg=n["C_TXT"];screen=n["screen"]
    g.chrome(L("Abelles mítiques — ascensió i mestratge","Mythic bees — ascension and mastery"),theme="upgrade")
    for i,(key,(ca,en,desc,descen,col)) in enumerate(LEGENDS.items()):
        if key not in n["BEE_BY_KEY"]:continue
        r=pygame.Rect(18+i*348,72,336,400);active=key in g.sv.get("legend_awakened",[]);g.card(r,"mythic",hl=active)
        tf(L(ca,en),r.centerx,r.y+24,r.w-18,(font,small),gold,center=True)
        raw=n["anim_img"](n["IMG"]["ally_"+key],g.anim,9)
        f=n["fit"](legend_art.frame(raw,key,g.sv.get("legend_paths",{}).get(key,-1)),220,126)
        pygame.draw.ellipse(screen,col,(r.x+50,r.y+83,r.w-100,93),2);screen.blit(f,f.get_rect(center=(r.centerx,r.y+112)))
        lv=legend_level(g.sv,key);p=g.sv.get("legend_paths",{}).get(key,-1)
        tf(L(desc,descen),r.centerx,r.y+188,r.w-18,(small,),fg,center=True)
        txt(L("Mítica · 2 places · Nv ","Mythic · 2 slots · Lv ")+str(lv)+"/3",r.centerx,r.y+213,small,gold,center=True)
        if active:
            for j,(pc,pe,dc,de) in enumerate(LEGEND_PATHS[key]):
                yy=r.y+239+j*46
                g.ui_button(pygame.Rect(r.x+10,yy,126,37),L(pc,pe),lambda j=j,key=key:g.choose_legend_path(key,j),lv>=2 and p!=j,small,"primary" if p==j else "normal")
                for q,line in enumerate(n["wrap_text"](L(dc,de),small,r.w-150)[:2]):
                    txt(line,r.x+143,yy+3+q*15,small,fg)
            pol,frag=legend_cost(g.sv,key)
            g.ui_button(pygame.Rect(r.x+16,r.bottom-42,r.w-32,32),L("Mestratge · ","Mastery · ")+str(pol)+"/"+str(frag) if lv<LEGEND_MAX else L("MÀXIM","MAX"),lambda key=key:g.train_legend(key),lv<LEGEND_MAX and g.sv["pollen"]>=pol and g.sv["frag"]>=frag,small)
        else:
            for j,(ok,label) in enumerate(mythic_requirements(g.sv,key,n["MAX_LV"],g.deck_size)):
                yy=r.y+235+j*22
                pygame.draw.circle(screen,(119,208,132) if ok else (140,88,87),(r.x+17,yy+7),4)
                tf(label,r.x+29,yy,r.w-40,(small,),fg if ok else (195,163,148))
            ready=can_awaken(g.sv,key,n["MAX_LV"],g.deck_size)
            g.ui_button(pygame.Rect(r.x+16,r.bottom-42,r.w-32,32),L("Ascendir a mítica","Ascend to mythic"),lambda key=key:g.awaken_legend(key),ready,small)
# The original introduction remains unchanged. These chapters tell the reconstruction story.
CHAPTERS={
 "meadow":(("Flor","El retorn al prat","Return to the meadow"),[
 ("Flor","Hem recuperat el primer prat, però els camins continuen tallats.","We reclaimed the first meadow, but the roads are still blocked."),
 ("Melissa","Reconstruïm abans de continuar. Necessitem exploradores, no només guerreres.","Rebuild before moving on. We need scouts, not just warriors."),
 ("Flor","Enviaré un grup a la costa i un altre a les mines. Cada territori ens ajudarà a recuperar el rusc.","I'll send one group to the coast and another to the mines. Each territory will help restore the hive.")]),
 "coast":(("Flor","El missatge de la marea","Message of the tide"),[
 ("Flor","Les exploradores han trobat cristalls entre les onades. Tots tenen el mateix símbol.","The scouts found crystals between the waves. They all bear the same symbol."),
 ("Melissa","És el segell dels antics guardians. El corrent ve de la vall del nord.","It is the seal of the ancient guardians. The current comes from the northern valley."),
 ("Flor","Seguirem la pista. Si obrim la ruta gelada, descobrirem d'on provenen.","We'll follow the trail. Opening the frozen route will reveal their origin.")]),
 "mine":(("Melissa","El secret de l'ambre","The amber secret"),[
 ("Flor","A la mina hi havia restes d'un rusc antic i cristalls que reaccionaven a la llum.","The mine held remnants of an ancient hive and crystals that reacted to light."),
 ("Melissa","Els nostres avantpassats estudiaven aquests fragments. No eren simples ornaments.","Our ancestors studied these shards. They were not mere ornaments."),
 ("Flor","Portem-ne al laboratori. Potser ens ajudaran a adaptar les abelles als nous territoris.","Bring them to the lab. They may help our bees adapt to the new territories.")]),
 "grove":(("Flor","El jardí silenciós","The silent garden"),[
 ("Flor","Aquí no hi ha flors noves, però sota la terra encara hi ha vida.","There are no new flowers here, but life remains beneath the soil."),
 ("Melissa","Protegeix les arrels. El jardí és una reserva de nèctar per als ruscs que encara no s'han refet.","Protect the roots. This garden is a nectar reserve for hives still recovering."),
 ("Flor","Quan el jardí sigui segur, les nostres obreres podran tornar-hi sense por.","Once the garden is safe, our workers can return without fear.")]),
 "frost":(("Melissa","La llavor sota el gel","The seed beneath the ice"),[
 ("Flor","El gel amagava una cambra amb les marques dels guardians.","The ice concealed a chamber marked by the guardians."),
 ("Melissa","La llavor negra no va néixer amb la guerra. Va ser amagada molt abans.","The black seed was not born during the war. It was hidden long before."),
 ("Flor","No podem deixar que el seu misteri ens divideixi. Caldrà trobar la resta del mapa.","We must not let its mystery divide us. We need the rest of the map.")]),
 "forest":(("Flor","Les arrels de l'alba","Roots of dawn"),[
 ("Flor","Les arrels del bosc han tornat a créixer. La llavor negra respon a les antigues runes.","The forest roots have grown again. The black seed responds to the ancient runes."),
 ("Melissa","No és una nova reina. És un record del pacte entre els ruscs i els guardians.","It is not a new queen. It is a memory of the pact between hives and guardians."),
 ("Flor","La ciutadella pot conservar l'últim fragment del pacte. Hi anirem juntes.","The citadel may hold the final fragment of the pact. We'll go together.")]),
 "citadel":(("Melissa","La promesa reial","The royal promise"),[
 ("Melissa","La ciutadella conserva els noms de tots els ruscs que van formar el primer eixam.","The citadel preserves the names of all hives that formed the first swarm."),
 ("Flor","Els guardians protegien aquests territoris quan encara no existien les nostres fronteres.","The guardians protected these lands before our borders existed."),
 ("Melissa","Ara ens toca reconstruir el pacte. Falta obrir el pas de cendra i trobar el santuari.","Now we must rebuild the pact. We still need the Ash Pass and the sanctuary.")]),
 "volcano":(("Flor","El pas de cendra","The Ash Pass"),[
 ("Flor","La calor ha esquerdat les antigues portes. Les marques coincideixen amb les de les mines.","Heat cracked the ancient gates. Their markings match those in the mines."),
 ("Melissa","El pas porta al lloc on es reunien els guardians. Mantinguem la ruta segura.","The pass leads to the guardians' meeting place. Keep the route safe."),
 ("Flor","Quan la ciutadella també sigui nostra, podrem obrir el camí al santuari.","Once the citadel is ours too, we can open the path to the sanctuary.")]),
 "sanctuary":(("Melissa","Un nou pacte","A new pact"),[
 ("Flor","Tots els fragments encaixen. El santuari és un mapa de la memòria del Gran Rusc.","All the fragments fit. The sanctuary is a map of the Great Hive's memory."),
 ("Melissa","El poder dels guardians no pertany a una sola reina. Pertany als ruscs que el comparteixen.","The guardians' power belongs not to one queen, but to the hives that share it."),
 ("Flor","No hem arribat al final. Hem construït una nova llar. Mantindrem oberts els camins per a qui vingui després.","We have not reached the end. We have built a new home. We will keep the roads open for those who come after.")]),
}
def chronicle_lines(key):
    return [L(ca,en) for speaker,ca,en in CHAPTERS[key][1]]
def chronicle_speakers(key):
    return [speaker for speaker,ca,en in CHAPTERS[key][1]]
def read_chapter(sv,key):
    if key not in sv.get("chronicles",[]):return False
    if key not in sv.setdefault("chronicle_read",[]):sv["chronicle_read"].append(key)
    return True
def draw_chronicles(g,n):
    import pygame
    txt=n["txt"];tf=n["txt_fit"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"];fg=n["C_TXT"];W=n["W"]
    g.chrome(L("Cròniques del Gran Rusc","Chronicles of the Great Hive"),theme="hive")
    txt(L("Capítols llegits: ","Chapters read: ")+str(len(g.sv.get("chronicle_read",[])))+"/9",W//2,60,small,gold,center=True)
    pg=g.page_ctl("chronicle_page",(len(TERRITORIES)+5)//6)
    for i,(key,*_) in enumerate(TERRITORIES[pg*6:pg*6+6]):
        row=LAND[key];r=pygame.Rect(20+(i%2)*520,83+(i//2)*124,500,110);g.card(r)
        _,ca,en=CHAPTERS[key][0]
        tf(L(ca,en),r.x+14,r.y+10,r.w-28,(font,small),gold)
        ok=key in g.sv.get("chronicles",[])
        txt(L(row[4],row[5]),r.x+14,r.y+38,small,fg)
        read=key in g.sv.get("chronicle_read",[])
        lab=L("Torna a llegir","Read again") if read else L("Llegir el capítol","Read chapter") if ok else L("Conquista el territori","Capture territory")
        g.ui_button(pygame.Rect(r.x+14,r.bottom-37,r.w-28,28),lab,lambda key=key:g.start_chapter(key),ok,small)
