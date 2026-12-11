"""Pilot evolutions: persistent branch choices, shared stats and combat effects.

No new currency. Neutral legacy evolutions keep their original power.
"""
BRANCHES={
 "guard":{
  "bastio":dict(name="Bastió",role="Defensa",hp=1.18,atk=.72,speed=.86,cd=1.10,
    color=(142,181,228),shape="shield",skill="Cuirassa: redueix un 12% el dany directe rebut.",
    limit="Menys atac, moviment i freqüència de desplegament."),
  "ariet":dict(name="Ariet",role="Ofensiva",hp=.82,atk=1.55,atkcd=.90,
    color=(242,144,101),shape="horn",skill="Escomesa: atordeix 0,35 s cada 4 s com a màxim.",
    limit="Menys vida: necessita una primera línia estable."),
  "sentinella":dict(name="Sentinella",role="Protecció",hp=.96,atk=.80,
    color=(135,218,156),shape="crest",skill="Guàrdia: aliades a 95 px reben un 15% menys de dany directe.",
    limit="Menys atac. L'aura no s'acumula ni protegeix la pròpia Sentinella."),
 },
 "mason":{
  "artillera":dict(name="Artillera",role="Dany a distància",hp=.86,atk=1.18,range=1.12,atkcd=1.12,
    color=(232,175,112),shape="cannon",skill="Impacte de fang: 35% de dany als enemics a 42 px.",
    limit="Menys vida, atac més lent i alentiment d'1,2 s."),
  "terrissera":dict(name="Terrissera",role="Control",hp=1.04,atk=.78,
    color=(126,194,228),shape="orb",skill="Fang dens: alenteix 3 s l'objectiu i fins a 3 enemics propers.",
    limit="Menys dany. Radi de l'efecte: 55 px."),
 },
 "nurse":{
  "sanadora":dict(name="Sanadora",role="Curació",hp=.88,atk=.80,
    color=(139,232,174),shape="cross",skill="Cura un 14% de vida a les 3 aliades més ferides cada 2 s.",
    limit="Menys vida i atac. Radi 175 px; cura un màxim de 3 aliades."),
  "protectora":dict(name="Protectora",role="Suport defensiu",hp=1.12,atk=.75,cd=1.10,
    color=(240,205,127),shape="ward",skill="Cada 3 s cura un 6% i protegeix fins a 3 aliades durant 2,3 s.",
    limit="Escut del 25% contra dany directe; no s'acumula. Radi 145 px."),
 }
}
from evolution_catalog import EXTRA_BRANCHES
BRANCHES.update(EXTRA_BRANCHES)
import empire_bees
BRANCHES.update(empire_bees.branches())
SWITCH_MEL=350
def active(sv,key):
    if not sv.get("evo",{}).get(key):return None
    b=sv.get("branches",{})
    bid=b.get(key) if isinstance(b,dict) else None
    return bid if bid in BRANCHES.get(key,{}) else None
def migrate(sv,max_lv=15):
    old=sv.get("branches",{})
    if not isinstance(old,dict):old={}
    sv["branches"]={k:v for k,v in old.items()
                    if isinstance(v,str) and v in BRANCHES.get(k,{})
                    and sv.get("owned",{}).get(k,0)>=max_lv and sv.get("evo",{}).get(k)}
def price(sv,key,evo_mel,evo_pollen):
    if not sv.get("evo",{}).get(key):return evo_mel,evo_pollen
    if not active(sv,key):return 0,0
    return SWITCH_MEL,0
def can_choose(sv,key,bid,max_lv,evo_mel,evo_pollen):
    if bid not in BRANCHES.get(key,{}):return False,"Branca desconeguda."
    if sv.get("owned",{}).get(key,0)<max_lv:return False,f"Cal arribar al nivell {max_lv}."
    if active(sv,key)==bid:return False,"Ja és l'especialització activa."
    mel,pol=price(sv,key,evo_mel,evo_pollen)
    if sv["mel"]<mel or sv["pollen"]<pol:return False,"No tens prou mel o pol·len."
    return True,""
def choose(sv,key,bid,max_lv,evo_mel,evo_pollen):
    ok,msg=can_choose(sv,key,bid,max_lv,evo_mel,evo_pollen)
    if not ok:return False,msg
    mel,pol=price(sv,key,evo_mel,evo_pollen)
    sv["mel"]-=mel;sv["pollen"]-=pol
    sv.setdefault("evo",{})[key]=True
    sv.setdefault("branches",{})[key]=bid
    return True,BRANCHES[key][bid]["name"]+" activa!"
def apply_branch(d,bid):
    spec=BRANCHES.get(d["key"],{}).get(bid)
    if spec:
        for field in ("hp","atk","speed","cd","atkcd","range"):
            if field in spec:d[field]*=spec[field]
        d["branch"]=bid
    return d
def permanent(base,lv,sv,mutations,evo_mult,preview=None):
    """Single permanent-stat source for the workshop, collection and combat."""
    d=dict(base);key=d["key"]
    d["evo"]=bool(sv.get("evo",{}).get(key) or preview)
    m=(1+.15*(lv-1))*(evo_mult if d["evo"] else 1.)
    mutation=sv.get("mut",{}).get(key)
    mu=mutations.get(mutation,{})
    if mu:d["mutation"]=mutation
    d["hp"]*=m*mu.get("hp",1.)
    d["atk"]*=m*mu.get("atk",1.)
    d["speed"]*=mu.get("speed",1.)
    d["cd"]*=mu.get("cd",1.)
    return apply_branch(d,preview if preview else active(sv,key))
def protect(g,u,target,amount):
    if getattr(u,"side",None)!=1 or getattr(target,"side",None)!=0:return amount
    # Only the strongest protection applies; no stacking.
    spec = specialization(target)
    reduction=.12 if target.d.get("branch")=="bastio" else 0.
    if spec.get("effect")=="resist":reduction=max(reduction,spec["value"])
    if getattr(target,"branch_shield",0)>0:reduction=max(reduction,.25)
    if reduction<.15 and any(a is not target and a.hp>0 and a.d.get("branch")=="sentinella" and abs(a.x-target.x)<=95 for a in g.cats):
        reduction=.15
    return amount*(1.-reduction)
def specialization(u):
    return BRANCHES.get(u.d.get("key"),{}).get(u.d.get("branch"),{})

def modify_damage(u,t,amount):
    if u.side!=0 or getattr(t,"side",None)!=1:return amount
    spec=specialization(u);kind=spec.get("effect")
    if kind=="air" and t.d.get("hover",0)>=30:return amount*(1+spec["value"])
    if kind=="finish" and 0<t.hp<t.max*.35 and u.branch_t<=0:
        u.branch_t=spec["cooldown"]
        return amount*(1+spec["value"])
    return amount

def after_attack(g,u,t,unit):
    if u.side!=0 or u.d.get("ranged"):return
    if unit and t.hp>0 and u.d.get("branch")=="ariet" and u.branch_t<=0:
        t.stun_t=max(t.stun_t,.35);u.branch_t=4.
    trigger(g,u,t,unit)

def after_projectile(g,u,t,unit):
    if u.side==0:trigger(g,u,t,unit)

def trigger(g,u,t,unit):
    spec=specialization(u);kind=spec.get("effect")
    if not kind or kind in ("air","finish","resist") or u.hp<=0 or u.branch_t>0:return
    v=spec["value"]
    if kind in ("heal","shield"):
        allies=sorted((a for a in g.cats if a is not u and a.hp>0 and abs(a.x-u.x)<=100 and (kind=="shield" or a.hp<a.max)),key=lambda a:a.hp/a.max)
        if not allies:return
        for a in allies[:3 if u.d["key"]=="queen" else 1]:
            if kind=="heal":a.hp=min(a.max,a.hp+a.max*v)
            else:a.branch_shield=max(a.branch_shield,v)
            g.spawn_fx("fx_heal",a.x,a.y-a.d["hover"]-40)
    elif kind=="selfheal":
        if u.hp>=u.max:return
        u.hp=min(u.max,u.hp+u.max*v)
        g.spawn_fx("fx_heal",u.x,u.y-u.d["hover"]-40)
    else:
        if not unit:return
        nearby=sorted((a for a in g.foes_of(u) if a.hp>0 and abs(a.x-t.x)<=65),key=lambda a:abs(a.x-t.x))
        if kind=="splash":
            others=[a for a in nearby if a is not t and abs(a.x-t.x)<=55][:2]
            if not others:return
            for a in others:g.hurt(u,a,u.d["atk"]*v)
        elif kind in ("stunarea","slowarea"):
            if not nearby:return
            field="stun_t" if kind=="stunarea" else "slow_t"
            for a in nearby[:3]:setattr(a,field,max(getattr(a,field),v))
        elif kind in ("stun","slow"):
            if t.hp<=0:return
            field="stun_t" if kind=="stun" else "slow_t"
            setattr(t,field,max(getattr(t,field),v))
        elif kind=="venom":
            if t.hp<=0:return
            t.poison_t=max(t.poison_t,4.)
            t.poison_dps=max(t.poison_dps,u.d["atk"]*(.3+v))
            t.pfx_name="fx_poison"
        else:return
    u.branch_t=spec["cooldown"]
def mud_impact(g,u,t):
    b=u.d.get("branch") if u.side==0 else None
    if b=="artillera":
        t.slow_t=max(t.slow_t,1.2)
        g.splash(u,t.x,42,.35,exclude=t)
    elif b=="terrissera":
        t.slow_t=max(t.slow_t,3.)
        near=sorted((f for f in g.foes_of(u) if f is not t and f.hp>0 and abs(f.x-t.x)<=55),key=lambda f:abs(f.x-t.x))
        for f in near[:3]:f.slow_t=max(f.slow_t,3.)
    else:
        t.slow_t=2.5
def nurse_tick(g,u,dt):
    u.heal_t-=dt
    if u.heal_t>0:return False
    b=u.d.get("branch")
    interval,radius,fraction,limit=(2.,150,.10,None)
    if b=="sanadora":interval,radius,fraction,limit=2.,175,.14,3
    elif b=="protectora":interval,radius,fraction,limit=3.,145,.06,3
    u.heal_t=interval
    allies=[a for a in g.cats if a is not u and a.hp>0 and abs(a.x-u.x)<=radius and (a.hp<a.max or b=="protectora")]
    if limit is not None:allies=sorted(allies,key=lambda a:a.hp/a.max)[:limit]
    for a in allies:
        a.hp=min(a.max,a.hp+a.max*fraction)
        if b=="protectora":a.branch_shield=max(a.branch_shield,2.3)
        g.spawn_fx("fx_heal",a.x,a.y-a.d["hover"]-40)
    return bool(allies)
