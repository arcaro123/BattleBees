"""B5: sequential survival guardians, distinct mechanics, no wall-clock timers."""
import math

ORDER=("amber","obsidian","void","forest","dragon")
SPECS={
 "amber":dict(id="eternal_guardian",name="Tità de l'Ambre",minute=30,phases=3),
 "obsidian":dict(id="obsidian_guardian",name="Colós d'Obsidiana",minute=40,phases=3,source="rhino",
                 color=(144,151,192),hp=1.18,atk=1.05,speed=51,hover=0,range=48,cd=1.40,
                 telegraph="ENVESTIDA",radius=155,windup=1.15,interval=6.0),
 "void":dict(id="void_guardian",name="Devoradora del Buit",minute=50,phases=3,source="moth",
             color=(197,112,238),hp=1.22,atk=1.08,speed=67,hover=66,range=115,cd=1.35,
             telegraph="ESPECTRES DEL BUIT",radius=210,windup=1.35,interval=7.0),
 "forest":dict(id="forest_guardian",name="Cor del Bosc Mort",minute=60,phases=3,source="mantis_king",
               color=(141,202,91),hp=1.32,atk=1.10,speed=42,hover=0,range=80,cd=1.55,
               telegraph="ARRELS VIVES",radius=230,windup=1.50,interval=7.0),
 "dragon":dict(id="dragon_guardian",name="Drac de l'Eternitat",minute=70,phases=4,source="bat",
               color=(241,127,61),hp=1.50,atk=1.13,speed=60,hover=0,range=100,cd=1.20,
               telegraph="ALÈ DE L'ETERNITAT",radius=250,windup=1.55,interval=6.0),
}
IDS={r["id"]:k for k,r in SPECS.items()}
def next_key(defeated):
    return ORDER[max(0,int(defeated))%len(ORDER)]

def boss_power(tier):
    """Fixed, cumulative ladder; never resets on the second cycle."""
    tier=max(0,int(tier))
    hp=(1.,1.45,2.05,2.85,3.8)
    atk=(1.,1.28,1.62,2.02,2.50)
    if tier<5:return hp[tier],atk[tier]
    n=tier-4
    return hp[-1]+.95*n+.12*n*n,atk[-1]+.48*n+.045*n*n

def solid_front(u):
    return u.d.get("id") in ("rhino","obsidian_guardian")

def blocked_advance(u,foes,dest):
    """Swept contact: rhino/colossus and opponents cannot cross while moving forward."""
    if (dest-u.x)*u.dir<=0:return dest
    solid=solid_front(u)
    for f in foes:
        if f.hp<=0 or not (solid or solid_front(f)):continue
        ahead=(f.x-u.x)*u.dir
        if ahead<0:continue
        # Preserve a small gap between the collision bodies; allow existing overlaps to separate.
        gap=max(0.,ahead-u.r-f.r)
        if (dest-u.x)*u.dir>gap:dest=u.x+u.dir*gap
    return dest

def definitions():
    out={}
    for k in ORDER[1:]:
        s=SPECS[k]
        out[s["id"]]=dict(name=s["name"],sprite=s["source"],scale=1.,hp=40000,atk=180,
                          range=s["range"],speed=s["speed"],atkcd=s["cd"],kb=3,r=58,
                          reward=1100+ORDER.index(k)*150,hover=s["hover"],ranged=False,style="bite")
    return out

def initialize(boss,key):
    s=SPECS[key];boss.guardian_key=key
    boss.guardian_phase=1
    boss.guardian_exposed=0.
    boss.guardian_veil=0.
    boss.guardian_special=0
    boss.guardian_charge=None
    boss.guardian_lowest=1.
    boss.guardian_summons=[]
    if key!="amber":
        boss.d.update(speed=s["speed"],range=s["range"],hover=s["hover"],atkcd=s["cd"])

def damage_factor(boss,attacker=None):
    k=getattr(boss,"guardian_key",None)
    if k=="obsidian":
        return 1.35 if boss.guardian_exposed>0 else .42
    if k=="void":
        if boss.guardian_veil>0:return .15
        if attacker is not None and not attacker.d.get("air"):return .55
    if k=="forest":
        return 1.45 if boss.guardian_exposed>0 else .80
    return 1.

def summon_behind(g,b,n,eid,index):
    """Spawn on the enemy-hive side, just beyond the guardian collision body."""
    g.spawn_enemy(eid)
    u=g.enemies[-1]
    u.x=min(n["ENEMY_BASE_X"],b.x+b.r+u.r+8+index*12)
    return u

def special(g,b,n):
    k=b.guardian_key;s=SPECS[k];phase=b.guardian_phase
    near=lambda r:[u for u in g.cats if u.hp>0 and abs(u.x-b.x)<=r]
    if k=="obsidian":
        start=b.x;end=min(start,max(g.cat_base.x+g.cat_base.r+b.r,start-(180+phase*35)))
        b.guardian_charge=(start,end,.60,set())
        b.guardian_exposed=3.0
        g.banner_say("CUIRASSA OBERTA!", "warn")
    elif k=="void":
        b.guardian_veil=1.6
        b.x=min(n["ENEMY_BASE_X"]-80,max(n["CAT_BASE_X"]+180,b.x+90))
        for i in range(min(phase+1,4)):
            u=summon_behind(g,b,n,"ghost_wasp",i)
            u.hp=u.max=max(450,b.max*.017);u.d["atk"]=b.d["atk"]*.27
            u.guardian_echo=True;b.guardian_summons.append(u)
        for u in near(s["radius"]):g.hurt(b,u,b.d["atk"]*.65)
        g.banner_say("CÒPIES ESPECTRALS!", "warn")
    elif k=="forest":
        b.guardian_exposed=3.5
        for u in near(s["radius"]):
            g.hurt(b,u,b.d["atk"]*.75);u.stun_t=max(u.stun_t,1.3+.35*phase)
            g.spawn_fx("fx_ring_big",u.x,n["GROUND"]+8,fps=12)
        for i in range(min(3,phase)):
            u=summon_behind(g,b,n,"beetle",i)
            u.hp=u.max=max(500,b.max*.014);u.d["atk"]=b.d["atk"]*.24
            b.guardian_summons.append(u)
        g.banner_say("NUCLI EXPOSAT!", "warn")
    else:
        # Alternating airborne sweep and ground burst, with more pressure in phase 4.
        air=b.guardian_special%2==0
        b.d["hover"]=78 if air else 0
        radius=s["radius"]+(phase-1)*25
        for u in near(radius):
            g.hurt(b,u,b.d["atk"]*(1.15 if air else 1.5))
            u.slow_t=max(u.slow_t,1.2)
            g.spawn_fx("fx_hit_r",u.x,u.y-u.d["hover"]-20)
        if abs(b.x-g.cat_base.x)<=radius+g.cat_base.r:
            g.hurt(b,g.cat_base,b.d["atk"]*(1.25 if air else 1.6))
        g.banner_say("VOL ÍGNI" if air else "TEMPESTA D'AMBRE", "roar")
    b.guardian_special+=1
    b.lunge_len=.8;b.lunge=.30
    g.puff(b.x,b.y-b.d["hover"]-60,s["color"],35)
    g.add_shake(.45)
    n["sfx"]("impact_"+k)

def tick(g,b,dt,n):
    if b.hp<=0:return
    k=b.guardian_key;s=SPECS[k];phase_count=s["phases"]
    b.guardian_exposed=max(0.,b.guardian_exposed-dt)
    b.guardian_veil=max(0.,b.guardian_veil-dt)
    b.guardian_lowest=min(b.guardian_lowest,b.hp/b.max)
    phase=1+sum(b.guardian_lowest<=v for v in ((.72,.38) if phase_count==3 else (.78,.50,.23)))
    if phase!=b.guardian_phase:
        b.guardian_phase=phase;g.surv_guardian_phase=phase
        b.d["atk"]=int(b.d["base_atk"]*(1+.19*(phase-1)))
        b.d["speed"]=s["speed"]*(1+.16*(phase-1))
        b.d["atkcd"]=s["cd"]*(1-.12*(phase-1))
        g.puff(b.x,b.y-b.d["hover"]-80,s["color"],45);g.add_shake(.35)
        g.banner_say(f"FASE {phase}: {s['name'].upper()}", "roar")
    if k=="forest" and b.guardian_exposed<=0:
        b.hp=min(b.max,b.hp+b.max*(.0018+.0004*phase)*dt)
    b.guardian_summons=[u for u in b.guardian_summons if u.hp>0 and u in g.enemies]
    # Keep summoned support bounded even if the player stalls.
    if len(b.guardian_summons)>8:
        for u in b.guardian_summons[:-8]:u.hp=0
    if b.guardian_charge:
        start,end,left,hit=b.guardian_charge
        left=max(0.,left-dt);old=b.x
        dest=start+(end-start)*(1-left/.60)
        b.x=blocked_advance(b,g.cats,dest)
        blocked=abs(b.x-dest)>1e-6
        # Only the first live contact absorbs the impact. A surviving front
        # line always ends the charge; even a lethal hit cannot resume it.
        contacts=sorted((u for u in g.cats if u.hp>0 and u not in hit
                         and b.x-u.r-b.r-8<=u.x<=old
                         and u.x<=b.x+1e-6),key=lambda u:old-u.x-u.r)
        if contacts:
            u=contacts[0];g.hurt(b,u,b.d["atk"]*1.55);hit.add(u)
            blocked=True
        if left<=0 or blocked:
            b.guardian_charge=None
        else:b.guardian_charge=(start,end,left,hit)
        return
    if g.surv_guardian_windup>0:
        g.surv_guardian_windup=max(0.,g.surv_guardian_windup-dt)
        if g.surv_guardian_windup<=0:
            special(g,b,n);g.surv_guardian_timer=max(2.4,s["interval"]-.75*(phase-1))
    else:
        g.surv_guardian_timer-=dt
        if g.surv_guardian_timer<=0 and b.lunge<=0:
            g.surv_guardian_windup=s["windup"]
            g.banner_say(s["telegraph"],"warn")
