"""Native pixel-art management view for the civilization simulation."""
import math, random
import pygame
import ant_civilization as C
import empire_world

GOLD=(230,192,116);TEXT=(240,231,211);MUTED=(166,174,160)
PANEL=(31,38,38);EDGE=(82,97,82);GREEN=(127,196,141)
X,Y,CW,CH=12,96,47,37
CACHE={}
ROLE_NAMES={"gather":("Recol·lectores","Gatherers"),"builder":("Constructores","Builders"),"scholar":("Erudites","Scholars"),"guard":("Guardianes","Guards")}
EVENTS={"birth":("Nova formiga","New ant"),"win":("Colònia protegida","Colony protected"),"loss":("Retirada temporal","Temporary setback"),"hatch":("Nova híbrida","New hybrid"),"tier":("Nova era","New era"),"contact":("Contacte establert","Contact established"),"peace":("Pau reconeguda","Peace recognized"),"repair":("Refugi restaurat","Shelter restored"),"build":("Construcció acabada","Construction complete")}
COLORS={"farm":(113,169,112),"store":(190,150,83),"nursery":(214,183,130),"workshop":(155,132,110),"watch":(115,155,167),"lab":(126,185,194),"archive":(172,145,192),"garden":(126,184,100),"genetics":(197,134,178),"school":(195,180,118),"embassy":(225,192,112),"core":(215,166,83),"entrance":(177,130,86),"tunnel":(156,109,71)}
def L(g,ca,en):return en if g.sv["opts"].get("language")=="en" else ca
def open_mode(g,E):
    p=E.profile(g)
    if p["progress"]<5:return False
    if not isinstance(p.get("civilization"),dict):p["civilization"]=C.defaults();g.save()
    g.civil_tab="build";g.civil_page=0;g.civil_selected="farm";g.civil_notice=0.;g.civil_save=0.;g.civil_paused=False;g._go("ant_civilization")
    return True
def tick(g,dt,E):
    p=E.profile(g)
    d=p.get("civilization")
    if p["progress"]<5 or not isinstance(d,dict):return
    if g.state!="ant_civilization":return
    if not getattr(g,"civil_paused",False):
        before=(d["wins"],d["raids"],d["ending"],d["population"],d["integrity"])
        # Small fixed-sized steps; no offline time or background catchup.
        C.step(d,min(.25,dt)*getattr(g,"civil_speed",1))
        g.civil_save=getattr(g,"civil_save",0)+dt
        if before!=(d["wins"],d["raids"],d["ending"],d["population"],d["integrity"]) or g.civil_save>=8:
            g.save();g.civil_save=0.
def close(g):
    g.save();g._go("ant_base")
def bg(tier):
    if tier in CACHE:return CACHE[tier]
    s=pygame.Surface((CW*C.W,CH*C.H));r=random.Random(741)
    for y in range(CH*C.H):
        if y<CH*2:
            q=y/(CH*2);col=(int(100+56*q),int(147+33*q),int(155+17*q))
        elif y<CH*3:col=(81,105,66) if y<CH*2+10 else (84,61,44)
        else:
            q=(y-CH*3)/(CH*6);col=(int(78-39*q),int(57-26*q),int(43-14*q))
        pygame.draw.line(s,col,(0,y),(s.get_width(),y))
    for j in range(7):
        x=j*121-15;pygame.draw.polygon(s,(115,148,133),[(x,CH*2),(x+50,20+j%3*9),(x+117,CH*2)])
        pygame.draw.polygon(s,(87,119,98),[(x-24,CH*2),(x+30,42+j%3*6),(x+89,CH*2)])
    for j in range(5):
        x=30+j*165;y=14+j%2*13
        for dx,dy,w in ((0,6,36),(9,0,45),(34,8,31)):
            pygame.draw.rect(s,(206,222,210),(x+dx,y+dy,w,8),border_radius=3)
    for j in range(1900):
        x=r.randrange(s.get_width());y=r.randrange(CH*2,s.get_height());v=r.choice((-12,9,16))
        col=s.get_at((x,y));pygame.draw.rect(s,tuple(max(0,min(255,col[i]+v)) for i in range(3)),(x,y,r.choice((2,3,5)),2))
    for j in range(35):
        x=r.randrange(8,s.get_width()-8);y=r.randrange(CH*3+5,s.get_height()-5)
        pygame.draw.ellipse(s,(66,54,46),(x,y,9,5));pygame.draw.line(s,(114,91,67),(x+2,y),(x+6,y),1))
    for x in range(0,s.get_width(),7):
        pygame.draw.line(s,(128,151,87),(x,CH*2+2),(x+r.randrange(-2,3),CH*2-r.randrange(3,10)),2)
    for y in range(3,C.H):
        if y>4+tier:
            pygame.draw.rect(s,(25,29,30),(0,y*CH,s.get_width(),CH))
            for x in range(0,s.get_width(),12):pygame.draw.line(s,(36,40,39),(x,y*CH),(x+14,y*CH+CH),1)
    CACHE[tier]=s;return s
def draw_building(s,r,kind):
    c=COLORS[kind];x,y=r.center
    if kind=="tunnel":return
    if r.y==Y+2*CH and kind!="entrance":
        if kind in ("farm","garden"):
            pygame.draw.ellipse(s,(53,63,38),(x-20,y+4,40,12))
            for dx in (-13,0,13):
                pygame.draw.line(s,(163,128,82),(x+dx,y+9),(x+dx,y-9),3)
                pygame.draw.ellipse(s,c,(x+dx-7,y-12,14,9))
                pygame.draw.line(s,(188,209,132),(x+dx-4,y-8),(x+dx+2,y-9),1)
        elif kind=="watch":
            pygame.draw.rect(s,(49,63,61),(x-12,y-11,24,27))
            pygame.draw.rect(s,c,(x-11,y-10,22,25),1)
            for dx in (-11,-1,9):pygame.draw.rect(s,c,(x+dx-2,y-16,6,6))
            pygame.draw.rect(s,(29,35,34),(x-3,y-5,6,11))
        elif kind=="embassy":
            pygame.draw.polygon(s,(67,53,35),[(x-22,y-5),(x,y-18),(x+22,y-5)])
            pygame.draw.line(s,GOLD,(x-21,y-5),(x+21,y-5),2)
            for dx in (-12,0,12):pygame.draw.rect(s,c,(x+dx-2,y-3,5,17))
            pygame.draw.rect(s,(94,70,43),(x-20,y+14,40,3))
        else:
            pygame.draw.rect(s,(79,59,44),(x-17,y-5,34,18))
            pygame.draw.rect(s,c,(x-15,y-4,30,15),1)
            pygame.draw.polygon(s,(43,47,37),[(x-21,y-4),(x,y-16),(x+21,y-4)])
            pygame.draw.line(s,c,(x-20,y-5),(x,y-15),2)
            for dx in (-9,6):pygame.draw.rect(s,c,(x+dx,y+1,7,10))
            if kind=="workshop":pygame.draw.rect(s,(94,89,72),(x+10,y-18,6,12))
        return
    if kind=="entrance":
        pygame.draw.ellipse(s,(135,94,58),(x-18,y-10,36,24))
        pygame.draw.ellipse(s,(39,28,25),(x-10,y-4,20,16));return
    pygame.draw.rect(s,(32,30,27),r.inflate(-8,-8),border_radius=7)
    pygame.draw.rect(s,c,r.inflate(-10,-10),1,border_radius=7)
    if kind in ("farm","garden"):
        for dx,dy in ((-9,3),(4,-4),(10,5)):
            pygame.draw.line(s,(180,157,111),(x+dx,y+dy),(x+dx,y+dy+7),2)
            pygame.draw.ellipse(s,c,(x+dx-5,y+dy-5,10,6))
    elif kind=="nursery":
        for dx in (-9,0,9):pygame.draw.ellipse(s,c,(x+dx-3,y-7,7,13))
    elif kind in ("lab","genetics"):
        for dx in (-7,6):
            pygame.draw.polygon(s,c,[(x+dx,y-10),(x+dx+5,y-1),(x+dx,y+9),(x+dx-5,y-1)])
            pygame.draw.line(s,(224,231,216),(x+dx,y-6),(x+dx,y+4),1)
    elif kind=="watch":
        pygame.draw.polygon(s,c,[(x-10,y-8),(x+10,y-8),(x+8,y+5),(x,y+11),(x-8,y+5)],2)
        pygame.draw.line(s,c,(x,y-6),(x,y+7),2)
    elif kind=="core":
        pygame.draw.polygon(s,c,[(x-12,y+6),(x-12,y-8),(x-5,y-2),(x,y-11),(x+5,y-2),(x+12,y-8),(x+12,y+6)])
    elif kind=="embassy":
        pygame.draw.polygon(s,c,[(x-13,y-5),(x,y-13),(x+13,y-5)])
        for dx in (-9,0,9):pygame.draw.rect(s,c,(x+dx-2,y-4,4,13))
    else:
        for dx in (-9,2):pygame.draw.rect(s,c,(x+dx,y-7,9,14),border_radius=2)
        pygame.draw.line(s,(236,220,174),(x-9,y),(x+11,y),1)
def threat_sprite(kind,frame,images):
    # Existing game sprites where available; compact pixel silhouettes for the new fauna.
    asset={"beetle":"stag","spider":"spider","frog":"frog"}.get(kind)
    if asset and images.get("enemy_"+asset):
        frames=images["enemy_"+asset];im=frames[frame%len(frames)]
        w,h=im.get_size();ratio=min(82/w,53/h)
        return pygame.transform.scale(im,(max(1,int(w*ratio)),max(1,int(h*ratio))))
    key=("threat",kind,frame%4)
    if key in CACHE:return CACHE[key]
    p=pygame.Surface((48,28),pygame.SRCALPHA)
    dark=(45,41,38);brown=(135,104,75);light=(203,170,113);green=(98,143,98)
    if kind=="bird":
        pygame.draw.ellipse(p,dark,(16,11,22,12));pygame.draw.ellipse(p,brown,(17,11,20,10))
        pygame.draw.polygon(p,light,[(22,17),(5,5+frame%4*3),(17,8),(31,17)])
        pygame.draw.ellipse(p,brown,(31,6,11,10));pygame.draw.polygon(p,light,[(40,9),(47,11),(40,13)]);pygame.draw.rect(p,dark,(37,8,2,2))
    elif kind=="human":
        # Distant observer silhouette, no weapon/equipment depiction.
        pygame.draw.circle(p,(176,151,122),(25,5),4)
        pygame.draw.rect(p,(96,117,127),(20,9,10,10))
        pygame.draw.line(p,dark,(23,18),(20,26),3);pygame.draw.line(p,dark,(27,18),(29,26),3)
        pygame.draw.line(p,(96,117,127),(20,10),(15,17),3);pygame.draw.line(p,(96,117,127),(30,10),(35,15),3)
    elif kind=="turtle":
        pygame.draw.ellipse(p,dark,(8,6,29,18));pygame.draw.ellipse(p,green,(10,7,25,15))
        for x in (15,23,29):pygame.draw.line(p,dark,(x,9),(x-3,20),1)
        pygame.draw.ellipse(p,green,(32,14,12,8));pygame.draw.rect(p,dark,(39,16,2,2))
        for x in (12,29):pygame.draw.rect(p,green,(x,21,5,4))
    elif kind=="lizard":
        pygame.draw.lines(p,green,False,[(0,20),(11,13),(23,16),(34,15),(42,12)],5)
        pygame.draw.ellipse(p,green,(34,9,11,8));pygame.draw.rect(p,dark,(40,11,2,2))
        for x in (16,29):pygame.draw.line(p,green,(x,16),(x-3,23),2)
    else:
        pygame.draw.ellipse(p,dark,(12,10,25,13));pygame.draw.ellipse(p,brown,(13,10,23,11))
        pygame.draw.ellipse(p,brown,(31,8,13,12));pygame.draw.circle(p,light,(33,8),4);pygame.draw.rect(p,dark,(39,12,2,2))
        if kind=="deer":
            for x in (17,30):pygame.draw.line(p,brown,(x,18),(x+frame%2,27),3)
            for x in (34,39):pygame.draw.lines(p,light,False,[(x,9),(x-2,3),(x+2,0)],2)
        else:
            pygame.draw.lines(p,light,False,[(13,17),(5,20),(1,17)],2)
            for x in (18,29):pygame.draw.rect(p,brown,(x,20,5,4))
    CACHE[key]=pygame.transform.scale(p,(86,50));return CACHE[key]

def ant_icon(s,g,a,x,y):
    role=a["role"];k={"gather":"worker","builder":"carpenter","scholar":"medic","guard":"guard"}[role]
    fr=empire_world.menu_ant(k)[int(g.anim*8)%6]
    size=(32,21);cache=("ant",id(fr))
    if cache not in CACHE:CACHE[cache]=(fr,pygame.transform.scale(fr,size))
    im=CACHE[cache][1]
    if "wings" in a.get("traits",[]):
        rise=int(math.sin(g.anim*8)*3);y-=5+rise
        pygame.draw.ellipse(s,(193,221,214),(x-7,y-10,12,8));pygame.draw.ellipse(s,(193,221,214),(x+1,y-9,13,8))
    if "shell" in a.get("traits",[]):pygame.draw.ellipse(s,(163,182,155),(x-8,y-6,16,11),2)
    s.blit(im,im.get_rect(center=(x,y)))
def draw(g,n,E):
    p=E.profile(g);d=p.get("civilization")
    if not isinstance(d,dict) or p["progress"]<5:g._go("ant_base");return True
    s=n["screen"];F=n["FONT"];M=n["FONT_M"];S=n["FONT_S"];tf=n["txt_fit"];txt=n["txt"]
    l=lambda ca,en:L(g,ca,en)
    def label(t,x,y,w=270,font=S,color=TEXT):tf(str(t),x,y,w,(font,S),color,shadow=False)
    def panel(r):pygame.draw.rect(s,PANEL,r,border_radius=5);pygame.draw.rect(s,EDGE,r,1,border_radius=5)
    def btn(r,ca,en,fn,ok=True,primary=False):g.ui_button(pygame.Rect(*r),l(ca,en),fn,ok,S,"primary" if primary else "normal")
    def act(fn,*a):
        if fn(d,*a):g.save()
        else:g.say(l("Acció no disponible","Action unavailable"))
    def tab(k):g.civil_tab=k;g.civil_page=0
    def select(k):g.civil_selected=k
    def cell(x,y):
        kind=getattr(g,"civil_selected","farm")
        occupied=d["tiles"].get(C.key(x,y))
        if kind=="remove":act(C.remove,x,y)
        elif occupied and kind=="embassy" and C.can_build(d,x,y,kind):act(C.build,x,y,kind)
        elif occupied:
            if occupied in C.BUILDINGS:g.say(l(*C.BUILDINGS[occupied][-2:]))
            else:g.say(l("Entrada del formiguer","Anthill entrance") if occupied=="entrance" else l("Cambra reial","Royal chamber"))
        else:act(C.build,x,y,kind)
    s.fill((18,24,25));panel(pygame.Rect(8,7,1064,76))
    label(l("FORMICÀRIA  /  L'IMPERI","FORMICARIA  /  THE EMPIRE"),20,15,375,M,GOLD)
    label(l(*C.TECHS[d["tier"]][2:]),20,48,350,F,MUTED)
    f,st,sc=C.rates(d)
    for x,title,val,rate in ((407,l("Aliment","Food"),d["food"],f),(563,l("Materials","Materials"),d["stone"],st),(719,l("Coneixement","Knowledge"),d["science"],sc)):
        label(title,x,14,140,S,MUTED);label(f"{int(val)}  {rate:+.1f}/s",x,40,150,F,GOLD)
    label(l("Població","Population"),881,14,130,S,MUTED);label(f"{d['population']}/{C.capacity(d)}",881,40,140,F,GREEN)
    s.blit(bg(d["tier"]),(X,Y))
    for y in range(C.H):
        for x in range(C.W):
            if y<2:continue
            r=pygame.Rect(X+x*CW,Y+y*CH,CW,CH);kind=d["tiles"].get(C.key(x,y))
            if kind:
                if y>=3:
                    pygame.draw.rect(s,(137,97,64),r.inflate(-2,-3),border_radius=8)
                    pygame.draw.rect(s,(180,130,83),r.inflate(-4,-5),1,border_radius=8)
                    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                        if C.key(x+dx,y+dy) in d["tiles"]:
                            pygame.draw.line(s,(137,97,64),r.center,(r.centerx+dx*CW//2,r.centery+dy*CH//2),10)
                draw_building(s,r,kind)
                if getattr(g,"civil_tab","build")=="build" and getattr(g,"civil_selected","farm")=="embassy" and C.can_build(d,x,y,"embassy"):pygame.draw.rect(s,GOLD,r.inflate(-2,-2),2)
            else:
                pygame.draw.rect(s,(92,108,87) if y<3 else (76,63,51) if y<=4+d["tier"] else (36,40,39),r,1)
                chosen=getattr(g,"civil_selected","farm")
                if getattr(g,"civil_tab","build")=="build" and C.can_build(d,x,y,chosen):pygame.draw.rect(s,(112,150,103),r.inflate(-4,-4),1)
            if getattr(g,"civil_tab","build")=="build":g.btn(r,lambda x=x,y=y:cell(x,y))
    # Ants travel between connected rooms, with a bounded visual population.
    tiles=list(d["tiles"]);count=min(22,d["population"])
    for i in range(count):
        a=d["hybrids"][i] if i<len(d["hybrids"]) else {"role":C.ROLES[i%4],"traits":[]}
        pos=tiles[(i*3)%len(tiles)];x,y=C.coords(pos)
        neighbors=[(x+dx,y+dy) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)) if C.key(x+dx,y+dy) in d["tiles"]]
        nx,ny=neighbors[i%len(neighbors)] if neighbors else (x,y)
        phase=(1+math.sin(g.anim*1.3+i*.7))*.5
        cx=X+int((x+(nx-x)*phase)*CW)+CW//2;cy=Y+int((y+(ny-y)*phase)*CH)+CH//2+8
        ant_icon(s,g,a,cx,cy)
    if d["raid"]:
        a=d["raid"];im=threat_sprite(a["kind"],int(g.anim*5)%4,n["IMG"])
        px=X+CW*C.W-52-int(min(1.,a["elapsed"]/20)*200)
        py=Y+CH*2-5-(8+int(math.sin(g.anim*4)*4) if a["kind"]=="bird" else 0)
        s.blit(im,im.get_rect(midbottom=(px,py)))
    # Live threat card is separate from buildable terrain.
    pygame.draw.rect(s,EDGE,(X-1,Y-1,CW*C.W+2,CH*C.H+2),1)
    panel(pygame.Rect(12,435,752,50))
    raid=d["raid"]
    if raid:
        title=l(*C.ANIMALS[raid["kind"]][:2]);label(l("AMENAÇA","THREAT")+" · "+title,22,441,280,F,(242,172,111))
        bar=pygame.Rect(310,446,220,12);pygame.draw.rect(s,(61,48,45),bar);pygame.draw.rect(s,(206,135,90),(bar.x,bar.y,int(bar.w*raid["hp"]/raid["power"]),bar.h))
        label(f"{max(0,34-raid['elapsed']):.0f}s",540,441,60,F)
    else:
        label(l("Pròxima amenaça","Next threat")+f" · {int(max(0,d['raid_in']))} s",22,441,350,F,GREEN)
    label(l("Integritat","Integrity")+f" {int(d['integrity'])}%",610,441,145,S)
    label(l("Defensa","Defense")+f" {C.defense(d):.0f}",22,464,230,S,MUTED)
    if d["log"]:label(l(*EVENTS[d["log"][-1]]),310,464,280,S,MUTED)
    panel(pygame.Rect(774,96,294,389))
    tabs=(("build","Obres","Build"),("people","Feina","Jobs"),("genes","Gens","Genes"),("era","Eres","Eras"))
    for j,(k,ca,en) in enumerate(tabs):btn((780+j*71,102,69,30),ca,en,lambda k=k:tab(k),True,getattr(g,"civil_tab","build")==k)
    mode=getattr(g,"civil_tab","build");pg=getattr(g,"civil_page",0)
    if mode=="build":
        kinds=list(C.BUILDINGS)+["remove"];pages=(len(kinds)+5)//6;pg=max(0,min(pages-1,pg));g.civil_page=pg
        for i,k in enumerate(kinds[pg*6:pg*6+6]):
            y=143+i*49;active=getattr(g,"civil_selected","farm")==k
            if k=="remove":ca,en="Retira estructura","Remove structure";sub=l("Només si manté la connexió","Only if still connected");ok=True
            else:
                food,stone,tier,layer,_,ca,en=C.BUILDINGS[k];sub=f"{food} A · {stone} M";ok=d["tier"]>=tier
                if k=="embassy" and ok:sub=l("Reforma exterior · ","Surface rebuild · ")+sub
                if not ok:sub=l("Era","Era")+f" {tier+1}"
            btn((785,y,270,28),ca,en,lambda k=k:select(k),ok,active);label(sub,793,y+30,260,S,MUTED)
        btn((785,442,56,31),"<","<",lambda:setattr(g,"civil_page",pg-1),pg>0)
        label(f"{pg+1}/{pages}",895,451,70)
        btn((999,442,56,31),">",">",lambda:setattr(g,"civil_page",pg+1),pg+1<pages)
    elif mode=="people":
        label(l("Distribució del treball","Work allocation"),788,143,270,F,GOLD)
        for i,k in enumerate(C.ROLES):
            y=178+i*52;label(l(*ROLE_NAMES[k]),790,y,165,S)
            label(str(d["roles"][k]),956,y+5,35,F,GOLD)
            btn((922,y+22,48,24),"-","-",lambda k=k:act(C.transfer,k,-1),not d["auto"])
            btn((1004,y+22,48,24),"+","+",lambda k=k:act(C.transfer,k,1),not d["auto"])
        btn((785,397,270,34),l("Automàtic: sí","Auto: on") if d["auto"] else l("Automàtic: no","Auto: off"),l("Automàtic: sí","Auto: on") if d["auto"] else l("Automàtic: no","Auto: off"),lambda:(d.update(auto=not d["auto"]),g.save()),d["tier"]>=1)
        label(l("Híbrides amb rol propi","Hybrids have individual roles"),789,449,267,S,MUTED)
    elif mode=="genes":
        label(l("Mostres úniques","Unique samples")+f" · {len(d['samples'])}",788,143,270,F,GOLD)
        items=d["samples"]+d["hybrids"];pages=max(1,(len(items)+2)//3);pg=max(0,min(pages-1,pg));g.civil_page=pg
        for i,a in enumerate(items[pg*3:pg*3+3]):
            y=175+i*86;source=l(*C.ANIMALS[a["source"]][:2])
            panel(pygame.Rect(784,y-3,273,79))
            if "traits" not in a:
                label(source+f" · #{a['id']}",790,y,160,F)
                btn((960,y,94,30),"Incuba","Hatch",lambda sid=a["id"]:act(C.hatch,sid),d["tier"]>=2 and C.count(d,"genetics")>0)
                for j,t in enumerate(C.ANIMALS[a["source"]][3]):label("· "+l(*C.TRAITS[t][:2]),792,y+25+j*15,250,S,MUTED)
            else:
                ant_icon(s,g,a,800,y+12);label(source+f" · F{a['id']:03}",821,y,230,F)
                for j,t in enumerate(a["traits"]):label("· "+l(*C.TRAITS[t][:2]),792,y+22+j*15,166,S,MUTED)
                btn((957,y+42,95,24),l(*ROLE_NAMES[a["role"]]),l(*ROLE_NAMES[a["role"]]),lambda aid=a["id"],role=a["role"]:act(C.assign_hybrid,aid,C.ROLES[(C.ROLES.index(role)+1)%4]))
        if not items:label(l("Les victòries aporten una mostra.","Victories grant one sample."),790,186,265,S,MUTED)
        btn((785,442,56,31),"<","<",lambda:setattr(g,"civil_page",pg-1),pg>0)
        label(f"{pg+1}/{pages}",895,451,70)
        btn((999,442,56,31),">",">",lambda:setattr(g,"civil_page",pg+1),pg+1<pages)
    else:
        label(l("Evolució de la colònia","Colony evolution"),788,143,270,F,GOLD)
        for i in range(5):
            y=172+i*34;label(("✓ " if i<=d["tier"] else "· ")+l(*C.TECHS[i][2:]),790,y,265,S,GREEN if i<=d["tier"] else MUTED)
        if d["tier"]<4:
            cost,pop,*_=C.TECHS[d["tier"]+1]
            btn((785,347,270,38),"Investiga","Research",lambda:act(C.research),d["science"]>=cost and d["population"]>=pop,True)
            label(f"{cost} "+l("coneixement","knowledge")+f" · {pop} "+l("formigues","ants"),790,390,265,S,MUTED)
        else:
            btn((785,347,270,38),"Estableix contacte","Establish contact",lambda:act(C.contact),not d["ending"] and C.count(d,"embassy")>0 and d["science"]>=70 and d["defended"]>d["trust"],True)
            label(l("Acords","Agreements")+f" {d['trust']}/3",790,392,265,F,GREEN)
        idx=d["milestones"][-1];label(l(*C.MILESTONES[idx][:2]),790,425,265,F,GOLD)
        import ant_battle
        btn((785,449,270,28),"Veure història","Watch story",lambda:ant_battle.begin_replay(g,E))
    btn((12,497,100,35),"Torna","Back",lambda:close(g))
    btn((124,497,110,35),"Repara","Repair",lambda:act(C.repair),d["integrity"]<100 and d["stone"]>=18)
    btn((246,497,108,35),"Reprèn" if getattr(g,"civil_paused",False) else "Pausa","Resume" if getattr(g,"civil_paused",False) else "Pause",lambda:setattr(g,"civil_paused",not getattr(g,"civil_paused",False)))
    btn((366,497,75,35),f"x{getattr(g,'civil_speed',1)}",f"x{getattr(g,'civil_speed',1)}",lambda:setattr(g,"civil_speed",getattr(g,"civil_speed",1)%3+1))
    label(l("Campanya i imperi: progrés independent","Campaign and empire: independent progress"),462,507,595,S,MUTED)
    return True
