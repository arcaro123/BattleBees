"""Controlled matched comparisons; metrics exclude overkill and the infinite dummy base."""
import os,sys,random,json,time
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B,evolution as E
B.IMG=B.HeadlessImg()
OUT=Path("/tmp/battlebees-evolution-preview");OUT.mkdir(exist_ok=True)
def simulate(key,bid,scenario,seed,roster=None,duration_override=None):
    random.seed(seed)
    g=B.Game(headless=True)
    # Reserve the first slot and money for the studied species, instead of
    # flooding the field with cheap bees and never deploying the subject.
    deck=list(dict.fromkeys([key,*(roster or ["bumble","honey","nurse","light","arctic"])]))[:4]
    g.sv["owned"]={k:15 for k in deck};g.sv["deck"]=deck
    g.sv["evo"]={k:True for k in deck};g.sv["branches"]={key:bid} if bid else {}
    g.sv["hive"]={u["id"]:5 for u in B.HIVE_UPG};g.sv["cannon"]=4
    if scenario=="campaign":g.start(15)
    else:g.start(-1,g.survival_stage())
    g.shielded=False
    target_cost=g.deck[0]["cost"]
    # Deterministic bot uses only ordinary player actions. No free money or units.
    damage=0.;enemy_damage=0.;healed=0.;prevented=0.;deployments=0;spent=0;active_seconds=0.
    original_hurt=g.hurt;original_protect=E.protect
    original_trigger=E.trigger;original_nurse=E.nurse_tick
    def hurt(u,t,amt):
        nonlocal damage,enemy_damage
        before=max(0.,t.hp)
        original_hurt(u,t,amt)
        if u.side==0 and u.d["key"]==key:
            delta=max(0.,before-max(0.,t.hp))
            if not isinstance(t,B.Base):enemy_damage+=delta
            if scenario=="campaign" or not isinstance(t,B.Base):damage+=delta
    def protect(game,u,t,amt):
        nonlocal prevented
        result=original_protect(game,u,t,amt)
        if amt>result:
            # Protection in this test team comes only from the studied branch.
            prevented+=max(0.,min(max(0.,t.hp),amt)-min(max(0.,t.hp),result))
        return result
    def measure(fn,game,u,*args):
        nonlocal healed
        before=sum(a.hp for a in game.cats if a.hp>0)
        ret=fn(game,u,*args)
        if u.d.get("key")==key:
            healed+=max(0.,sum(a.hp for a in game.cats if a.hp>0)-before)
        return ret
    g.hurt=hurt;E.protect=protect
    E.trigger=lambda game,u,*args:measure(original_trigger,game,u,*args)
    E.nurse_tick=lambda game,u,*args:measure(original_nurse,game,u,*args)
    duration=duration_override if duration_override is not None else (300 if scenario=="campaign" else 600)
    try:
        for i in range(round(duration/B.STEP)):
            if g.state!="play":break
            if i%12==0:
                if g.surv_prompt:g.surv_continue()
                # Early economy investment makes every species affordable.
                if (g.wallet<5 or g.max_money<target_cost) and g.wallet<B.WALLET_MAX:
                    g.upgrade_wallet()
                else:
                    if g.cds[0]<=0 and g.money>=target_cost:
                        money=g.money;g.spawn_bee(0)
                        if g.money<money:deployments+=1;spent+=target_cost
                    # Keep at least one slot for the selected bee, and reserve its cost.
                    for j in range(1,len(g.deck)):
                        if len(g.cats)>=min(18,g.bee_cap()-2):break
                        if g.money>=target_cost+g.deck[j]["cost"]:g.spawn_bee(j)
                    if g.abil_cd[0]<=0 and len(g.cats)<8 and deployments>0:g.use_swarm()
                if g.cannon>=g.cannon_time and len(g.enemies)>=4:g.fire_cannon()
                if g.abil_cd[1]<=0 and (g.cat_base.hp<g.cat_base.max*.9 or any(u.hp<u.max*.65 for u in g.cats)):
                    g.use_heal()
            active_seconds+=B.STEP*sum(1 for u in g.cats if u.hp>0 and u.d.get("key")==key)
            g.update(B.STEP)
    finally:
        E.protect=original_protect;E.trigger=original_trigger;E.nurse_tick=original_nurse
    assert deployments>0,(key,bid,scenario,"subject never deployed")
    r=dict(bee=key,branch=bid or "classic",scenario=scenario,seed=seed,seconds=round(g.time,2),state=g.state,
           hive_hp=round(g.cat_base.hp,2),kills=(g.result or {}).get("kills",g.kills),
           deployments=deployments,spent=spent,damage=round(damage,2),enemy_damage=round(enemy_damage,2),
           healing=round(healed,2),mitigation=round(prevented,2),damage_per_cost=round(damage/max(1,spent),3),
           roster=deck,active_seconds=round(active_seconds,2),
           healing_per_bee_minute=round(60*healed/max(1.,active_seconds),3),
           mitigation_per_bee_minute=round(60*prevented/max(1.,active_seconds),3),
           healing_per_cost=round(healed/max(1,spent),3))
    print(json.dumps(r,ensure_ascii=False),flush=True)
    return r
rows=[]
for key,branches in E.BRANCHES.items():
    for bid in [None,*branches]:
        for scenario in ("campaign","survival"):
            rows.append(simulate(key,bid,scenario,73))
    (OUT/"comparacions-equilibri.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
assert len(rows)==122
print("122 matched simulations, every bee deployed; measured actual damage, healing and mitigation.",flush=True)

# Matched, controlled support checks: all three allies begin equally injured.
# No other source of healing or protection can bias this isolated measurement.
from types import SimpleNamespace
def controlled_support(bid):
    u=SimpleNamespace(d={"key":"nurse","branch":bid,"hover":0},x=100.,hp=1000.,max=1000.,heal_t=0.)
    allies=[SimpleNamespace(d={"key":"honey","hover":0},side=0,x=100.+i*8,y=0.,hp=100.,max=1000.,branch_shield=0.) for i in range(3)]
    g=SimpleNamespace(cats=[u,*allies],spawn_fx=lambda *args:None)
    healed=0.;protected=0.
    for i in range(720):
        before=sum(a.hp for a in allies)
        E.nurse_tick(g,u,1/60)
        healed+=sum(a.hp for a in allies)-before
        for a in allies:
            # Reset each step so both branches see exactly the same deficit.
            a.hp=100.
            if a.branch_shield>0:protected+=1/60
            a.branch_shield=max(0.,a.branch_shield-1/60)
    return dict(branch=bid or "classic",healing=round(healed,2),shield_ally_seconds=round(protected,2))
controlled=[controlled_support(bid) for bid in (None,"sanadora","protectora")]
assert controlled[1]["healing"]>controlled[0]["healing"]>controlled[2]["healing"],controlled
assert controlled[1]["shield_ally_seconds"]==0 and controlled[2]["shield_ally_seconds"]>0,controlled
# Different team compositions and seeds; equal duration and policy for every branch.
support=[]
for label,roster in (("defensiu",["guard","bumble","arctic"]),("ofensiu",["honey","killer","light"])):
    for seed in (73,131):
        for bid in (None,"sanadora","protectora"):
            row=simulate("nurse",bid,"survival",seed,roster=roster,duration_override=480)
            row["team"]=label
            support.append(row)
assert len(support)==12 and all(r["active_seconds"]>0 for r in support)
(OUT/"equilibri-suport.json").write_text(json.dumps({"controlled":controlled,"matches":support},ensure_ascii=False,indent=2),encoding="utf-8")
print("Support: 3 isolated comparisons and 12 matched battles (2 rosters, 2 seeds); measured healing and effective mitigation per active bee-minute.",flush=True)
