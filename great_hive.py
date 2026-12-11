"""The Great Hive: persistent construction, capped production and visible rooms."""
import math,time
import pygame
ROOMS={
"royal":("Cambra reial","Royal chamber","Millora la vida del rusc","Improves hive health",18000,8,(222,166,68)),
"honey":("Magatzem de mel","Honey store","Produeix mel amb el temps","Produces honey over time",12000,0,(231,176,49)),
"amber":("Mina d'ambre","Amber mine","Produeix ambre amb el temps","Produces amber over time",20000,12,(208,122,55)),
"nursery":("Incubadora","Nursery","Redueix la recàrrega de desplegament","Reduces deployment cooldown",15000,6,(176,198,103)),
"lab":("Laboratori ancestral","Ancestral lab","Augmenta l'atac de les abelles","Increases bee attack",22000,12,(122,164,203)),
"embassy":("Ambaixada","Embassy","Augmenta els ingressos en combat","Increases battle income",15000,8,(176,124,201)),
"trophy":("Sala dels trofeus","Trophy hall","Mostra els caps de la campanya","Displays campaign bosses",10000,0,(237,209,127)),
"fortress":("Fortalesa","Fortress","Redueix el dany directe al rusc","Reduces direct damage to the hive",24000,14,(154,151,154)),
}
MAX_LEVEL=5
def defaults():
    return dict(rooms={k:0 for k in ROOMS},stored_mel=0.,stored_amber=0.,last=0.)
def normalize(raw):
    d=defaults()
    if not isinstance(raw,dict):return d
    r=raw.get("rooms",{})
    if isinstance(r,dict):
        for k in ROOMS:
            v=r.get(k)
            if isinstance(v,int):d["rooms"][k]=min(MAX_LEVEL,max(0,v))
    for k in ("stored_mel","stored_amber","last"):
        v=raw.get(k)
        if isinstance(v,(int,float)) and math.isfinite(v):d[k]=max(0.,float(v))
    d["stored_mel"]=min(d["stored_mel"],12000.)
    d["stored_amber"]=min(d["stored_amber"],12.)
    return d
def unlocked(sv):return sv.get("progress",0)>=30
def data(sv):return sv["empire"]["great_hive"]
def level(sv,k):
    return data(sv)["rooms"].get(k,0) if unlocked(sv) else 0
def rate(sv):
    return 125*level(sv,"honey"),.125*level(sv,"amber") # hourly
def accrue(sv,now=None):
    if not unlocked(sv):return
    now=time.time() if now is None else now
    d=data(sv)
    if not d["last"]:d["last"]=now;return
    if now<d["last"]:return  # clock rollback cannot generate extra production
    dt=min(24.,(now-d["last"])/3600.)
    h,a=rate(sv)
    d["stored_mel"]=min(12000.,d["stored_mel"]+dt*h)
    d["stored_amber"]=min(12.,d["stored_amber"]+dt*a)
    d["last"]=now
def price(sv,k):
    lv=level(sv,k);r=ROOMS[k]
    return r[4]*(lv+1),r[5]*(lv+1)
def upgrade(g,k,now=None):
    sv=g.sv
    if not unlocked(sv) or k not in ROOMS or level(sv,k)>=MAX_LEVEL:return False
    if k=="embassy" and sv["progress"]<40:return False
    mel,amber=price(sv,k)
    if sv["mel"]<mel or sv["pollen"]<amber:return False
    accrue(sv,now)
    sv["mel"]-=mel;sv["pollen"]-=amber;data(sv)["rooms"][k]+=1
    g.save();return True
def claim(g,now=None):
    if not unlocked(g.sv):return (0,0)
    accrue(g.sv,now);d=data(g.sv);h=int(d["stored_mel"]);a=int(d["stored_amber"])
    d["stored_mel"]-=h;d["stored_amber"]-=a
    g.sv["mel"]+=h;g.sv["pollen"]+=a;g.save();return h,a
def bonus(sv,k):
    return {"hp":.04*level(sv,"royal"),"cd":.025*level(sv,"nursery"),
            "attack":.03*level(sv,"lab"),"income":.025*level(sv,"embassy"),
            "resist":.025*level(sv,"fortress")}.get(k,0.)
def draw(g,n):
    screen=n["screen"];F=n["FONT"];S=n["FONT_S"];M=n["FONT_M"];B=n["FONT_B"]
    txt=n["txt"];tf=n["txt_fit"];sv=g.sv
    L=lambda ca,en:en if sv["opts"].get("language")=="en" else ca
    g.chrome(L("El Gran Rusc","The Great Hive"),theme="base",back_to="base")
    if not unlocked(sv):
        txt(L("Disponible després del nivell 30","Available after level 30"),540,245,M,n["C_GOLD"],center=True);return
    accrue(sv);d=data(sv);sel=getattr(g,"great_hive_selected","royal")
    if sel not in ROOMS:sel="royal"
    # Cutaway, eight connected honeycomb chambers, outer wall expands as rooms grow.
    panel=pygame.Rect(18,60,650,418)
    pygame.draw.rect(screen,(35,27,24),panel,border_radius=10)
    pygame.draw.rect(screen,(150,103,50),panel,2,border_radius=10)
    built=sum(d["rooms"].values())
    txt(L("Ciutadella del Gran Rusc","Great Hive citadel")+" · "+str(built)+"/40",panel.centerx,78,M,n["C_GOLD"],center=True)
    for i,(k,r) in enumerate(ROOMS.items()):
        row=i//4;col=i%4;x=98+col*155+(18 if row else 0);y=204+row*151
        lv=d["rooms"][k];accent=r[-1];radius=68+min(5,lv)
        pts=[(x+round(radius*math.cos(j*math.pi/3)),y+round(radius*math.sin(j*math.pi/3))) for j in range(6)]
        pygame.draw.polygon(screen,(87,58,33) if lv else (54,44,37),pts)
        pygame.draw.polygon(screen,accent if lv else (115,88,60),pts,4 if k==sel else 2)
        pygame.draw.rect(screen,(29,24,24),(x-29,y-29,58,40),border_radius=7)
        # Chamber contents and construction indicators.
        if k in ("honey","amber"):
            for j in range(min(5,lv+1)):
                xx=x-22+j*11
                pygame.draw.polygon(screen,accent,[(xx,y+4),(xx-4,y-8),(xx,y-17),(xx+4,y-8)])
        elif k in ("fortress","royal"):
            pygame.draw.polygon(screen,accent,[(x-24,y+3),(x-24,y-18),(x-12,y-10),(x,y-24),(x+12,y-10),(x+24,y-18),(x+24,y+3)])
        else:
            for j in range(3):pygame.draw.circle(screen,accent,(x-15+j*15,y-9),5+min(3,lv))
        tf(L(*r[:2]),x,y+16,124,(S,),n["C_TXT"],center=True)
        txt(str(lv)+"/5",x,y+34,S,n["C_GOLD"],center=True)
        for j in range(lv):pygame.draw.rect(screen,accent,(x-25+j*10,y+51,8,4))
        g.btn(pygame.Rect(x-65,y-65,130,130),lambda k=k:setattr(g,"great_hive_selected",k))
    r=ROOMS[sel];lv=d["rooms"][sel];mc,ac=price(sv,sel)
    info=pygame.Rect(684,60,378,418);g.card(info)
    tf(L(*r[:2]),info.centerx,91,340,(M,F),n["C_GOLD"],center=True)
    tf(L(*r[2:4]),info.centerx,125,350,(F,S),n["C_TXT"],center=True)
    txt(L("Nivell","Level")+f" {lv}/5",info.centerx,165,M,n["C_TXT"],center=True)
    if sel=="trophy":
        txt(L("Caps superats","Bosses defeated")+f": {sum(sv['progress']>=i for i in (24,30,35,40))}/4",info.centerx,198,S,n["C_GOLD"],center=True)
    cost=f"{mc} "+L("mel","honey")+f" · {ac} "+L("ambre","amber")
    tf(cost,info.centerx,235,350,(F,S),n["C_GOLD"],center=True)
    ok=lv<MAX_LEVEL and sv["mel"]>=mc and sv["pollen"]>=ac and (sel!="embassy" or sv["progress"]>=40)
    label=L("Nivell màxim","Max level") if lv==MAX_LEVEL else L("Desbloqueig al nivell 40","Unlocks at level 40") if sel=="embassy" and sv["progress"]<40 else L("Construeix","Build") if lv==0 else L("Amplia","Expand")
    g.ui_button(pygame.Rect(704,260,338,44),label,lambda:upgrade(g,sel),ok,F,"primary")
    h,a=rate(sv)
    tf(L("Producció per hora","Hourly production")+f": {h} / {a:.2f}",info.centerx,325,350,(S,),n["C_TXT"],center=True)
    tf(L("Acumulat","Stored")+f": {int(d['stored_mel'])} "+L("mel","honey")+f" · {int(d['stored_amber'])} "+L("ambre","amber"),info.centerx,356,350,(S,),n["C_GOLD"],center=True)
    g.ui_button(pygame.Rect(704,388,338,48),L("Recull la producció","Collect production"),lambda:claim(g),int(d["stored_mel"])+int(d["stored_amber"])>0,F)
