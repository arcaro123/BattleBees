"""The Great Hive: persistent construction, capped production and visible rooms."""
import math,time,os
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
_ART={}
def art():
    if _ART:return _ART
    directory=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","great_hive")
    path=os.path.join(directory,"rooms.png")
    if not os.path.isfile(path):return _ART
    atlas=pygame.image.load(path).convert_alpha()
    assert atlas.get_size()==(864,896)
    _ART["rooms"]={(key,lv):atlas.subsurface((lv*144,i*112,144,112)).copy() for i,key in enumerate(ROOMS) for lv in range(6)}
    _ART["exteriors"]=[pygame.image.load(os.path.join(directory,f"exterior-{i}.png")).convert() for i in range(5)]
    return _ART

def exterior_tier(sv):
    return min(4,sum(data(sv)["rooms"].values())//8)

def room_effect(key,lv):
    values={"royal":4,"nursery":2.5,"lab":3,"embassy":2.5,"fortress":2.5}
    if key=="honey":return str(125*lv)+" mel/h",str(125*lv)+" honey/h"
    if key=="amber":return f"{.125*lv:.3f}".rstrip("0").rstrip(".")+" ambre/h",f"{.125*lv:.3f}".rstrip("0").rstrip(".")+" amber/h"
    if key in values:
        v=values[key]*lv
        sign="−" if key in ("nursery","fortress") else "+"
        label=sign+f"{v:g}%"
        return label,label
    return "",""

def draw(g,n):
    screen=n["screen"];F=n["FONT"];S=n["FONT_S"];M=n["FONT_M"];B=n["FONT_B"]
    txt=n["txt"];tf=n["txt_fit"];sv=g.sv
    L=lambda ca,en:en if sv["opts"].get("language")=="en" else ca
    g.chrome(L("El Gran Rusc","The Great Hive"),theme="base",back_to="base")
    if not unlocked(sv):
        txt(L("Disponible després del nivell 30","Available after level 30"),540,245,M,n["C_GOLD"],center=True);return
    accrue(sv);d=data(sv);sel=getattr(g,"great_hive_selected","royal")
    if sel not in ROOMS:sel="royal"
    # Original UI frames and baked wax-texture cutaway / exterior assets.
    panel=pygame.Rect(18,60,650,418);g.card(panel)
    built=sum(d["rooms"].values());assets=art()
    mode=getattr(g,"great_hive_view","interior")
    txt(L("El Gran Rusc","The Great Hive")+" · "+str(built)+"/40",34,76,M,n["C_GOLD"])
    for i,(key,ca,en) in enumerate((("interior","Interior","Interior"),("exterior","Exterior","Exterior"))):
        g.ui_button(pygame.Rect(408+i*121,68,116,32),L(ca,en),lambda key=key:setattr(g,"great_hive_view",key),True,S,"primary" if mode==key else "normal")
    if mode=="exterior" and assets:
        tier=exterior_tier(sv)
        screen.blit(assets["exteriors"][tier],(33,112))
        names=(("Rusc inicial","Initial hive"),("Colònia ampliada","Expanded colony"),("Fortalesa","Fortress"),("Ciutadella","Citadel"),("Gran Rusc imperial","Imperial Great Hive"))
        txt(L(*names[tier]),panel.centerx,445,S,n["C_GOLD"],center=True)
        if tier<4:txt(L("Següent ampliació","Next expansion")+f": {built}/{(tier+1)*8}",panel.centerx,463,S,n["C_TXT"],center=True)
    else:
        for i,(k,r) in enumerate(ROOMS.items()):
            row=i//4;col=i%4;x=98+col*155;y=170+row*173;lv=d["rooms"][k]
            if assets:
                im=assets["rooms"][k,lv]
                screen.blit(im,im.get_rect(center=(x,y)))
            else:
                radius=65;pts=[(x+round(radius*math.cos(j*math.pi/3)),y+round(radius*.77*math.sin(j*math.pi/3))) for j in range(6)]
                pygame.draw.polygon(screen,(87,58,33) if lv else (54,44,37),pts)
                pygame.draw.polygon(screen,r[-1] if lv else (115,88,60),pts,2)
            # Keep the selection outline around the artwork, away from the labels.
            # The entire chamber (including its text) remains clickable.
            hit=pygame.Rect(x-73,y-59,146,160)
            selected=k==sel
            if selected:pygame.draw.rect(screen,(222,175,79),(x-73,y-59,146,112),2,border_radius=4)
            labels=n["wrap_text"](L(*r[:2]),S,136)
            for j,line in enumerate(labels):
                txt(line,x,y+59+j*15,S,n["C_GOLD"] if selected else n["C_TXT"],center=True)
            txt((L("Per construir","Unbuilt") if not lv else L("Nivell","Level")+f" {lv}/5"),x,y+89,S,n["C_GOLD"],center=True)
            g.btn(hit,lambda k=k:setattr(g,"great_hive_selected",k))
        txt(L("Selecciona una cambra per construir-la o ampliar-la.","Select a chamber to build or expand it."),panel.centerx,453,S,n["C_TXT"],center=True)
    r=ROOMS[sel];lv=d["rooms"][sel];mc,ac=price(sv,sel)
    info=pygame.Rect(684,60,378,418);g.card(info)
    tf(L(*r[:2]),info.centerx,91,340,(M,F),n["C_GOLD"],center=True)
    tf(L(*r[2:4]),info.centerx,125,350,(F,S),n["C_TXT"],center=True)
    txt(L("Nivell","Level")+f" {lv}/5",info.centerx,165,M,n["C_TXT"],center=True)
    if sel!="trophy":
        ca,en=room_effect(sel,lv)
        na,ne=room_effect(sel,min(5,lv+1))
        if ca:
            label=L(ca,en) if lv==5 else L(ca,en)+" → "+L(na,ne)
            tf(label,info.centerx,198,350,(F,S),n["C_GOLD"],center=True)
    if sel=="trophy":
        txt(L("Caps superats","Bosses defeated")+f": {sum(sv['progress']>=i for i in (24,30,35,40))}/4",info.centerx,198,S,n["C_GOLD"],center=True)
    cost=f"{mc} "+L("mel","honey")+f" · {ac} "+L("ambre","amber")
    tf(L("Cambra completada","Chamber complete") if lv==MAX_LEVEL else cost,info.centerx,235,350,(F,S),n["C_GOLD"],center=True)
    ok=lv<MAX_LEVEL and sv["mel"]>=mc and sv["pollen"]>=ac and (sel!="embassy" or sv["progress"]>=40)
    label=L("Nivell màxim","Max level") if lv==MAX_LEVEL else L("Desbloqueig al nivell 40","Unlocks at level 40") if sel=="embassy" and sv["progress"]<40 else L("Construeix","Build") if lv==0 else L("Amplia","Expand")
    g.ui_button(pygame.Rect(704,260,338,44),label,lambda:upgrade(g,sel),ok,F,"primary")
    h,a=rate(sv)
    txt(L("Producció per hora","Hourly production"),info.centerx,315,S,n["C_TXT"],center=True)
    tf(f"{h} "+L("mel","honey")+f" · {a:.3f}".rstrip("0").rstrip(".")+" "+L("ambre","amber"),info.centerx,337,350,(F,S),n["C_GOLD"],center=True)
    tf(L("Acumulat","Stored")+f": {int(d['stored_mel'])} "+L("mel","honey")+f" · {int(d['stored_amber'])} "+L("ambre","amber"),info.centerx,365,350,(S,),n["C_GOLD"],center=True)
    g.ui_button(pygame.Rect(704,388,338,48),L("Recull la producció","Collect production"),lambda:claim(g),int(d["stored_mel"])+int(d["stored_amber"])>0,F)
