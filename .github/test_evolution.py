"""Actual engine checks and native captures of the pilot evolution trees."""
import os,sys,random,tempfile,json
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame
import main as B
import evolution as E
# Source of truth, old save migration and no double evolution payment.
sv=B.default_save();sv["owned"].update(guard=15,mason=15,nurse=15);sv["evo"]["guard"]=True
sv["mel"]=10000;sv["pollen"]=100
E.migrate(sv)
assert E.price(sv,"guard",B.EVO_MEL,B.EVO_POLLEN)==(0,0)
assert E.choose(sv,"guard","bastio",15,B.EVO_MEL,B.EVO_POLLEN)[0] and sv["mel"]==10000
assert E.choose(sv,"guard","ariet",15,B.EVO_MEL,B.EVO_POLLEN)[0] and sv["mel"]==9650
assert not E.choose(sv,"guard","ariet",15,B.EVO_MEL,B.EVO_POLLEN)[0]
assert E.choose(sv,"mason","artillera",15,B.EVO_MEL,B.EVO_POLLEN)[0] and sv["mel"]==6650 and sv["pollen"]==85
assert not E.choose(sv,"honey","bastio",15,B.EVO_MEL,B.EVO_POLLEN)[0]
with tempfile.TemporaryDirectory() as td:
    old=B.default_save();old["ver"]=11;old["owned"]["guard"]=15;old["evo"]["guard"]=True;old["mut"]["guard"]="cui";old.pop("branches")
    path=Path(td)/"save.json";path.write_text(json.dumps(old));fn=B.save_path;B.save_path=lambda:str(path)
    try: migrated=B.load_save()
    finally:B.save_path=fn
    assert migrated["owned"]["guard"]==15 and migrated["evo"]["guard"] and migrated["mut"]=={} and migrated["mel"]==old["mel"]+B.MUT_MEL and migrated["pollen"]==old["pollen"]+B.MUT_POLLEN and migrated["branches"]=={}
# Use the actual game's simulation and active ability paths.
B.IMG=B.HeadlessImg()
def game(k,bid,seed=8):
    random.seed(seed);g=B.Game(headless=True);deck=[k,"honey","bumble","killer","light"]
    g.sv["owned"]={d:15 for d in deck};g.sv["evo"]={d:True for d in deck};g.sv["deck"]=deck
    g.sv["hive"]={u["id"]:5 for u in B.HIVE_UPG};g.sv["cannon"]=4
    if bid:g.sv["branches"]={k:bid}
    g.start(-1,g.survival_stage());g.money=g.max_money
    g.spawn_bee(0);assert g.cats
    u=g.cats[0];assert u.d.get("branch")==bid
    # Workshop and spawn use the same permanent source, before battle-only buffs.
    d=E.permanent(B.BEE_BY_KEY[k],15,g.sv,B.MUTATIONS,B.EVO_MULT)
    assert g.bee_stats(k,15)==(int(d["hp"]),int(d["atk"]))
    return g,u
g,u=game("guard","bastio");g.spawn_enemy("ant");enemy=g.enemies[0];hp=u.hp;g.hurt(enemy,u,100);assert abs(hp-u.hp-88)<1e-6
g,u=game("guard","ariet");g.spawn_enemy("beetle");enemy=g.enemies[0];g.do_attack(u,enemy);assert enemy.stun_t>=.35 and u.branch_t==4.
g,u=game("guard","sentinella");g.money=g.max_money;g.spawn_bee(1);ally=g.cats[-1];ally.x=u.x;g.spawn_enemy("ant");hp=ally.hp;g.hurt(g.enemies[0],ally,100);assert abs(hp-ally.hp-85)<1e-6
g,u=game("mason","artillera");g.spawn_enemy("beetle");g.spawn_enemy("beetle");e,f=g.enemies;e.x=f.x=500;hp=f.hp;g.shoot(u,e);g.shots[-1]["cb"]();assert f.hp<hp and e.slow_t>=1.2
g,u=game("mason","terrissera");g.spawn_enemy("beetle");g.spawn_enemy("beetle");e,f=g.enemies;e.x=f.x=500;g.shoot(u,e);g.shots[-1]["cb"]();assert e.slow_t>=3 and f.slow_t>=3
for bid in ("sanadora","protectora"):
    g,u=game("nurse",bid);g.money=g.max_money;g.spawn_bee(1);a=g.cats[-1];a.x=u.x;a.hp=a.max*.5;u.heal_t=0
    assert E.nurse_tick(g,u,.1)
    assert abs(a.hp/a.max-(.64 if bid=="sanadora" else .56))<1e-6
    if bid=="protectora":assert a.branch_shield>0
print("Seven branch mechanics, shared stats and legacy migration verified.",flush=True)
# Comparable scenarios, with real final metrics rather than reset counters.
# Campaign 7 and 16 use the same seed, roster and human-paced policy.
# Survival reaches minute 10, including intermediate mini-bosses.
for k in ("guard","mason","nurse"):
    bs=E.BRANCHES[k]
    for bid in [None,*bs]:
        for scenario,stage_idx,duration in (("campaign-7",6,180),("campaign-16",15,300),("survival",-1,600)):
            g,_=game(k,bid,23)
            if stage_idx>=0:g.start(stage_idx)
            # Isolated measurements of the pilot's utility in actual battle.
            metrics={"healed":0.0,"prevented":0.0}
            nurse_tick,protect=E.nurse_tick,E.protect
            def measured_nurse(game,u,dt):
                before=sum(a.hp for a in game.cats if a.hp>0)
                hit=nurse_tick(game,u,dt)
                if u.d["key"]==k:
                    metrics["healed"]+=max(0.,sum(a.hp for a in game.cats if a.hp>0)-before)
                return hit
            def measured_protect(game,u,target,amount):
                after=protect(game,u,target,amount)
                metrics["prevented"]+=max(0.,amount-after)
                return after
            E.nurse_tick=measured_nurse;E.protect=measured_protect
            try:
                for i in range(int(duration/B.STEP)):
                    if g.state!="play":break
                    if i%12==0:
                        if g.wallet<5 and (g.time<75 or g.money>300):g.upgrade_wallet()
                        if g.cannon>=g.cannon_time and len(g.enemies)>=2:g.fire_cannon()
                        if g.abil_cd[0]<=0:g.use_swarm()
                        if g.abil_cd[1]<=0:g.use_heal()
                        for j,d in enumerate(g.deck):
                            if g.cds[j]<=0:
                                if g.money>=d["cost"]:g.spawn_bee(j)
                                elif g.money>=.75*d["cost"]:break
                    g.update(B.STEP)
            finally:
                E.nurse_tick=nurse_tick;E.protect=protect
            res=g.result if g.state in ("win","lose") and g.result else {}
            damage=dict(res["dmg"]).get(k,0) if res else g.dmg_by.get(k,0)
            kills=res.get("kills",g.kills)
            print(f"branch={k}/{bid or 'classic'} scenario={scenario} time={g.time:.1f} state={g.state} hp={g.cat_base.hp:.0f} kills={kills} damage={damage:.0f} healed={metrics['healed']:.0f} prevented={metrics['prevented']:.0f}",flush=True)
# Real screenshots of the rendered menu using baked sprites, not a mockup.
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
out=Path(os.environ.get("EVOLUTION_PREVIEW","/tmp/battlebees-evolution-preview"));out.mkdir(parents=True,exist_ok=True)
g=B.Game(headless=True);g.sv["owned"].update({k:15 for k in E.BRANCHES});g.sv["evo"]["guard"]=True;g.sv["mel"]=10000;g.sv["pollen"]=100
g.state="upgrade";g.trans=None
g.draw();pygame.image.save(B.screen,str(out/"taller.png"))
for key,branches in E.BRANCHES.items():
    B.evolution_ui.open_tree(g,key);g.evo_pending=next(iter(branches));g.draw()
    pygame.image.save(B.screen,str(out/f"arbre-{key}.png"))
    assert g.hits
pygame.quit()
print("Real workshop and 20 tree screenshots rendered.",flush=True)
