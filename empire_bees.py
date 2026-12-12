"""Forgotten Empire bee species: catalog, native animated art and bounded abilities."""
import math
import pygame
# key, CA, EN, rarity, role, cost, cooldown, hp, attack, range, speed, interval, radius, hover, skill, description CA, EN, palette
ROWS=(
("resin","Abella de Resina","Resin bee","common","Tanc",100,4,520,8,21,48,1.3,23,22,"barrier","Protegeix dues aliades amb resina cada 6 s.","Shields two allies with resin every 6 s.",(184,103,34)),
("scout","Abella Exploradora","Scout bee","common","Control",60,3,100,10,26,125,.85,15,28,"mark","Marca un enemic: rep un 12% més de dany durant 4 s.","Marks an enemy: takes 12% more damage for 4 s.",(223,177,70)),
("emerald","Abella Esmeralda","Emerald bee","rare","Tirador",390,10,220,48,205,58,1.8,20,28,"pierce","Cristall que impacta fins a tres enemics.","Crystal that hits up to three enemies.",(38,171,117)),
("shadow","Abella Ombra","Shadow bee","rare","Atacant",240,7,180,48,24,110,.9,19,29,"dodge","Esquiva un atac directe cada 5 s.","Dodges one direct hit every 5 s.",(83,64,126)),
("alchemist","Abella Alquimista","Alchemist bee","rare","Suport",280,9,230,9,22,55,1.2,20,25,"buff","Augmenta l'atac de dues aliades un 18% durant 5 s.","Boosts two allies' attack by 18% for 5 s.",(201,119,63)),
("magnetic","Abella Magnètica","Magnetic bee","rare","Control",360,10,300,26,160,50,2.,23,26,"pull","Atrau fins a tres enemics propers i els alenteix.","Pulls up to three nearby enemies together and slows them.",(70,140,204)),
("bastion","Abella Bastió","Bastion bee","rare","Tanc",430,13,1450,20,25,36,1.4,29,22,"protect","Les dues aliades més properes darrere seu reben un 20% menys de dany.","The two closest allies behind it take 20% less damage.",(111,118,123)),
("empress","Abella Emperadriu","Empress bee","legend","Suport",620,22,1250,43,30,48,1.5,31,29,"summon","Invoca fins a dues obreres temporals cada 12 s.","Summons up to two temporary workers every 12 s.",(219,162,43)),
("obsidian","Abella d'Obsidiana","Obsidian bee","legend","Tanc",650,22,2200,48,30,36,1.5,33,24,"charge","Acumula dany rebut i allibera una ona d'energia.","Stores incoming damage and releases an energy wave.",(71,61,83)),
("celestial","Abella Celestial","Celestial bee","legend","Tirador",650,20,600,62,220,48,1.6,28,34,"beam","Raig que guanya un 20% de potència per impacte al mateix objectiu, fins al 80%.","Beam gains 20% power per hit on the same target, up to 80%.",(73,157,212)),
)
DATA={r[0]:r for r in ROWS}
STYLES={"barrier":"Escut de resina","mark":"Marca exploradora","pierce":"Cristall perforant","dodge":"Esquiva","buff":"Mel potenciadora","pull":"Atracció magnètica","protect":"Protecció de bastió","summon":"Invocació imperial","charge":"Ona d'obsidiana","beam":"Raig celestial"}
EN_STYLES=dict(zip(STYLES,("Resin shield","Scout mark","Piercing crystal","Dodge","Empowering honey","Magnetic pull","Bastion protection","Imperial summon","Obsidian wave","Celestial beam")))
def install(B,units,by_key,roles,styles):
    for k,ca,en,rar,role,cost,cd,hp,atk,rng,speed,interval,r,hover,skill,desc,_,color in ROWS:
        d=B(k,ca,rar,cost,cd,hp,atk,rng,speed,interval,3,r,hover,desc,skill)
        d.update(role=role,tank=role=="Tanc",air=role=="Tirador" or skill=="pull",
                 ranged=skill in ("pierce","pull","beam"),empire=True)
        if d["ranged"]:d["proj"]="proj_orb"
        units.append(d);by_key[k]=d;roles[k]=role;styles[skill]=STYLES[skill]
def available(sv,b):
    return not b.get("empire") or sv.get("progress",0)>=30 or b["key"] in sv.get("owned",{})

def frames(key,mutation=None,evolved=False,branch=None):
    """Eight distinct native frames; no dependency on Pillow or external atlas."""
    r=DATA[key];base=r[-1];skill=r[14];size=(100,76) if r[3]!="legend" else (124,92)
    W,H=size
    def shade(c,f):return tuple(max(0,min(255,int(v*f))) for v in c)
    out=[]
    for i in range(8):
        s=pygame.Surface(size,pygame.SRCALPHA)
        sx=W/100;sy=H/76
        x=48+(4 if i==6 else 8 if i==7 else 0);y=44
        def pt(a,b):return (int(a*sx),int(b*sy))
        def ellipse(c,a,b,w,h,width=0):pygame.draw.ellipse(s,c,pygame.Rect(int(a*sx),int(b*sy),int(w*sx),int(h*sy)),width)
        def poly(c,points,width=0):pygame.draw.polygon(s,c,[pt(a,b) for a,b in points],width)
        def line(c,points,width=1):pygame.draw.lines(s,c,False,[pt(a,b) for a,b in points],max(1,int(width*sx)))
        dark=(32,26,31);light=shade(base,1.45);edge=shade(base,.57)
        flap=math.sin(i*math.tau/6)*8 if i<6 else -4
        for sign in (-1,1):
            wing=pygame.Surface(size,pygame.SRCALPHA)
            points=[pt(x-4,y-6),pt(x-31,y-32+flap+sign*3),pt(x-15,y-37+flap),pt(x+5,y-23+flap)]
            pygame.draw.polygon(wing,(*light,145 if sign<0 else 205),points)
            pygame.draw.lines(wing,(*edge,200),True,points,1)
            pygame.draw.line(wing,(232,247,255,170),points[0],points[2],1)
            s.blit(wing,(0,0))
        for j in range(3):
            off=math.sin(i*math.tau/6+j*2)*4
            line(dark,[(x-10+j*9,y+8),(x-12+j*10,y+17),(x-18+j*10+off,y+24)],2)
        poly(dark,[(x-22,y-1),(x-34,y+3),(x-21,y+7)])
        ellipse(dark,x-25,y-15,37,29)
        ellipse(base,x-23,y-13,33,25)
        for j in range(2):
            xx=x-14+j*11
            poly(edge,[(xx,y-11),(xx+5,y-8),(xx+7,y+9),(xx+1,y+11)])
        ellipse(light,x-19,y-11,13,4)
        ellipse(dark,x-5,y-13,23,25);ellipse(base,x-3,y-11,19,21)
        ellipse(dark,x+10,y-13,22,24);ellipse(shade(base,.8),x+12,y-11,18,20)
        ellipse((246,242,210) if skill not in ("shadow","obsidian") else (213,143,249),x+24,y-6,5,7)
        line(dark,[(x+18,y-10),(x+18,y-19),(x+24,y-23)],2)
        line(dark,[(x+23,y-11),(x+28,y-20),(x+32,y-20)],2)
        if skill in ("barrier","protect","charge"):
            poly(dark,[(x-20,y-12),(x-10,y-19),(x+4,y-13),(x+1,y+9),(x-11,y+15)])
            poly(light,[(x-18,y-11),(x-10,y-16),(x+1,y-11),(x-2,y+7),(x-11,y+12)])
            line(edge,[(x-10,y-15),(x-10,y+11)],2)
        if skill in ("pierce","pull","beam","charge"):
            for j in range(3):
                cx=x-17+j*11;cy=y-13-(j%2)*4
                poly(light,[(cx-4,cy),(cx,cy-9),(cx+5,cy),(cx,cy+4)])
            if i>=6:poly(light,[(x+31,y-5),(x+39,y),(x+31,y+5)])
        if skill in ("buff","mark"):
            ellipse(light,x-16,y+4,11,12);ellipse((255,235,165),x-14,y+6,5,5)
        if skill=="dodge":
            line(light,[(x-20,y-8),(x-9,y-11),(x-2,y-8)],2)
        if skill=="summon" or evolved:
            poly((249,210,99),[(x+12,y-13),(x+9,y-22),(x+16,y-18),(x+21,y-25),(x+26,y-18),(x+32,y-22),(x+30,y-13)])
        if branch:
            accent=(245,188,78) if branch=="empire_power" else (121,224,210)
            if branch=="empire_power":
                poly(accent,[(x-24,y-5),(x-34,y-13),(x-22,y-15),(x-16,y-7)])
                line(accent,[(x+6,y-6),(x+18,y-8),(x+29,y-4)],2)
            else:
                poly(accent,[(x-17,y-13),(x-8,y-18),(x+2,y-13),(x-2,y+5),(x-10,y+12)],2)
                ellipse(accent,x+4,y-12,9,8,2)
        if mutation:
            col={"fer":(235,90,66),"cui":(102,188,225),"vel":(152,238,140)}.get(mutation,light)
            line(col,[(x-19,y+10),(x-8,y+13),(x+4,y+9)],3)
        out.append(s)
    return out

def tick(g,u,dt,n):
    for field in ("empire_mark","empire_buff","empire_dodge","empire_skill_cd","empire_resin_visual"):
        setattr(u,field,max(0.,getattr(u,field,0.)-dt))
    if u.side!=0 or u.hp<=0:return
    if hasattr(u,"empire_life"):
        u.empire_life-=dt
        if u.empire_life<=0:u.hp=0;return
    skill=u.d.get("style")
    if skill not in ("barrier","buff","summon","charge") or u.empire_skill_cd>0:return
    near=sorted((a for a in g.cats if a is not u and a.hp>0 and abs(a.x-u.x)<=145),key=lambda a:(a.hp/a.max,abs(a.x-u.x)))
    if skill=="barrier" and near:
        for a in near[:2]:
            a.branch_shield=max(a.branch_shield,3.)
            a.empire_resin_visual=3.
            g.spawn_fx("fx_empire_resin",a.x,a.y-a.d["hover"]-22)
        u.empire_skill_cd=6.
    elif skill=="buff" and near:
        for a in near[:2]:
            a.empire_buff=5.
            g.spawn_fx("fx_empire_alchemy",a.x,a.y-a.d["hover"]-22)
        u.empire_skill_cd=8.
    elif skill=="summon" and len(g.cats)<g.bee_cap():
        count=min(2-sum(getattr(a,"empire_parent",None) is u and a.hp>0 for a in g.cats),g.bee_cap()-len(g.cats))
        for i in range(max(0,count)):
            d=dict(n["BEE_BY_KEY"]["honey"]);d["hp"]=u.max*.09;d["atk"]=u.d["atk"]*.45
            a=n["Unit"](d,0);a.x=max(n["CAT_BASE_X"]+50,u.x-u.r-a.r-6-i*12);a.empire_life=10.;a.empire_parent=u
            g.cats.append(a)
            g.spawn_fx("fx_empire_imperial",*g.tpos(a))
        u.empire_skill_cd=12.
    elif skill=="charge" and getattr(u,"empire_charge",0)>=u.max*.15:
        for a in sorted((a for a in g.enemies if a.hp>0 and abs(a.x-u.x)<=135),key=lambda a:abs(a.x-u.x))[:5]:
            g.hurt(u,a,min(u.d["atk"]*2.8,u.empire_charge*.4))
        g.spawn_fx("fx_empire_obsidian",u.x,n["GROUND"]+8,fps=13)
        u.empire_charge=0.;u.empire_skill_cd=5.

def damage(g,u,t,amount):
    if getattr(u,"side",None)==0:
        if getattr(u,"empire_buff",0)>0:amount*=1.18
        if getattr(t,"empire_mark",0)>0:amount*=1.12
    if getattr(t,"side",None)!=0 or getattr(u,"side",None)!=1:return amount
    if t.d.get("style")=="dodge" and getattr(t,"empire_dodge",0)<=0:
        t.empire_dodge=5.;g.spawn_fx("fx_empire_shadow",t.x,t.y-t.d["hover"]);return 0.
    for a in g.cats:
        if a.hp<=0 or a.d.get("style")!="protect":continue
        targets=sorted((v for v in g.cats if v.hp>0 and v is not a and 0<=a.x-v.x<=140),key=lambda v:a.x-v.x)[:2]
        if t in targets:
            amount*=.8
            if getattr(t,"empire_bastion_flash",-1.)<=g.time:
                g.spawn_fx("fx_empire_bastion",*g.tpos(t));t.empire_bastion_flash=g.time+.4
            break
    if t.d.get("style")=="charge":t.empire_charge=min(t.max*.35,getattr(t,"empire_charge",0.)+amount)
    return amount

def attack(g,u,t,n):
    skill=u.d.get("style")
    if skill not in STYLES:return False
    unit=hasattr(t,"d")
    if skill in ("pierce","beam","pull"):
        # Visual travel and impact use the engine's shot queue.
        def impact():
            if u.hp<=0:return
            if skill=="pierce":
                foes=sorted((a for a in g.foes_of(u) if a is not t and a.hp>0 and 0< (a.x-t.x)*u.dir<=140),key=lambda a:abs(a.x-t.x))[:2]
                g.deal(u,t,1.,"fx_empire_emerald")
                for a in foes:g.deal(u,a,.7,"fx_empire_emerald")
            elif skill=="beam":
                if getattr(u,"empire_beam_target",None) is not t:u.empire_beam_target=t;u.empire_beam_hits=0
                g.deal(u,t,1.+.2*min(4,u.empire_beam_hits),"fx_empire_celestial");u.empire_beam_hits+=1
            else:
                g.deal(u,t,1.,"fx_empire_magnetic")
                if unit:
                    for a in sorted((a for a in g.foes_of(u) if a.hp>0 and abs(a.x-t.x)<=100),key=lambda a:abs(a.x-t.x))[:3]:
                        if a is not t and not getattr(a,"guardian_key",None) and not a.d.get("id","").startswith("empire_"):
                            a.x+=max(-35.,min(35.,t.x-a.x))
                        a.slow_t=max(a.slow_t,2.)
            n["evolution"].after_projectile(g,u,t,unit)
        x,y=g.tpos(t);g.shots.append(dict(x0=u.x,y0=u.y-u.d["hover"]-20,x1=x,y1=y,t=0.,dur=.23,img=n["IMG"]["proj_empire_"+{"pierce":"emerald","pull":"magnetic","beam":"celestial"}[skill]],cb=impact))
    else:
        g.deal(u,t,1.,"fx_hit")
        if skill=="mark" and unit and t.hp>0:
            t.empire_mark=4.;g.spawn_fx("fx_empire_mark",*g.tpos(t))
    return True

# Stat-focused branches retain the species' unique signature ability.
BRANCH_TRANSLATIONS={
    "Impuls ancestral":"Ancestral surge","Custòdia imperial":"Imperial ward",
    "Ofensiva ancestral":"Ancestral offense","Defensa imperial":"Imperial defense",
    "+20% atac i +8% velocitat.":"20% more attack and 8% more speed.",
    "−15% vida i +8% recàrrega.":"15% less health and 8% longer cooldown.",
    "+20% vida i −10% recàrrega.":"20% more health and 10% shorter cooldown.",
    "−15% atac i −5% velocitat.":"15% less attack and 5% less speed.",
}
def branches():
    return {key:{
        "empire_power":dict(name="Impuls ancestral",role="Ofensiva ancestral",hp=.85,atk=1.20,speed=1.08,cd=1.08,
              color=(245,188,78),shape="horn",skill="+20% atac i +8% velocitat.",limit="−15% vida i +8% recàrrega."),
        "empire_ward":dict(name="Custòdia imperial",role="Defensa imperial",hp=1.20,atk=.85,speed=.95,cd=.90,
              color=(121,224,210),shape="shield",skill="+20% vida i −10% recàrrega.",limit="−15% atac i −5% velocitat."),
    } for key in DATA}
