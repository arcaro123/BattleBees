"""Validation of every specialization using actual Game/Unit APIs and the engine."""
import os,sys,random,math
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, evolution as E
assert set(E.BRANCHES)==set(B.BEE_BY_KEY)
assert sum(map(len,E.BRANCHES.values()))==41
B.IMG=B.HeadlessImg()
def setup(k,bid):
    random.seed(92)
    g=B.Game(headless=True)
    deck=list(dict.fromkeys([k,"honey","bumble","killer","light","nurse"]))[:5]
    g.sv["owned"]={d:15 for d in deck};g.sv["evo"]={d:True for d in deck};g.sv["deck"]=deck
    if bid:g.sv["branches"]={k:bid}
    g.sv["hive"]={u["id"]:5 for u in B.HIVE_UPG};g.sv["cannon"]=4
    g.start(-1,g.survival_stage());g.wallet=B.WALLET_MAX;g.money=g.max_money
    g.spawn_bee(0);assert g.cats
    u=g.cats[0];assert u.d.get("branch")==bid
    return g,u
for k,branches in E.BRANCHES.items():
    for bid,spec in branches.items():
        g,u=setup(k,bid)
        assert all(u.d[x]>0 for x in ("hp","atk","speed","cd","atkcd","range"))
        sv=B.default_save();sv["owned"][k]=15;sv["evo"][k]=True
        assert E.choose(sv,k,bid,15,B.EVO_MEL,B.EVO_POLLEN)[0]
        E.migrate(sv);assert E.active(sv,k)==bid
        kind=spec.get("effect")
        if kind:
            g.spawn_enemy("beetle");g.spawn_enemy("beetle");e,f=g.enemies
            e.x=f.x=u.x+30
            e.hp=e.max=f.hp=f.max=100000.0
            ally=B.Unit(dict(B.BEE_BY_KEY["honey"]),0);ally.x=u.x;ally.hp=ally.max*.4;g.cats.append(ally)
            u.hp=u.max*.5;eh,fh,ah,uh=e.hp,f.hp,ally.hp,u.hp
            if kind=="resist":
                assert math.isclose(E.protect(g,e,u,100),100*(1-spec["value"]))
            elif kind=="air":
                e.d["hover"]=40;assert E.modify_damage(u,e,100)>100
            elif kind=="finish":
                e.hp=e.max*.2;assert E.modify_damage(u,e,100)>100 and u.branch_t>0
                assert E.modify_damage(u,e,100)==100
            else:
                g.do_attack(u,e)
                if u.d["ranged"]:g.shots[-1]["cb"]()
                assert u.branch_t>0,(k,bid,kind)
                if kind=="splash":assert f.hp<fh
                elif kind=="stunarea":assert f.stun_t>0
                elif kind=="slowarea":assert f.slow_t>0
                elif kind=="stun":assert e.stun_t>0
                elif kind=="slow":assert e.slow_t>0
                elif kind=="selfheal":assert u.hp>uh
                elif kind=="heal":assert ally.hp>ah
                elif kind=="shield":assert ally.branch_shield>0
                elif kind=="venom":assert e.poison_t>=4
        # Run a matched campaign and survival interval using the actual engine.
        for si in (6,-1):
            g,u=setup(k,bid)
            if si>=0:g.start(si)
            else:g.start(-1,g.survival_stage())
            for i in range(int(120/B.STEP)):
                if g.state!="play":break
                if i%12==0:
                    if g.wallet<5:g.upgrade_wallet()
                    if g.cannon>=g.cannon_time and len(g.enemies)>=2:g.fire_cannon()
                    if g.abil_cd[0]<=0:g.use_swarm()
                    if g.abil_cd[1]<=0:g.use_heal()
                    for j in range(len(g.deck)):g.spawn_bee(j)
                g.update(B.STEP)
            res=g.result or {}
            print(f"{k}/{bid} stage={si} time={g.time:.1f} hp={g.cat_base.hp:.0f} kills={res.get('kills',g.kills)} damage={dict(res.get('dmg',[])).get(k,g.dmg_by.get(k,0)):.0f}",flush=True)
# Verify actual frame differences and every tree in the pilot capture test.
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
out=Path("/tmp/battlebees-evolution-preview");out.mkdir(exist_ok=True)
sheet=pygame.Surface((1080,540));sheet.fill((45,36,29))
for page in range(2):
    sheet.fill((45,36,29))
    for i,k in enumerate(list(B.BEE_BY_KEY)[page*10:page*10+10]):
        xx=10+(i%2)*535;yy=8+(i//2)*106
        pygame.draw.rect(sheet,(69,53,35),(xx,yy,525,100))
        sheet.blit(B.FONT_S.render(B.BEE_BY_KEY[k]["name"],True,(255,225,164)),(xx+10,yy+5))
        seen=set()
        original=B.IMG["ally_"+k][0]
        for j,(bid,spec) in enumerate([(None,{"name":"Original"}),*E.BRANCHES[k].items()]):
            frames=B.evolution_art.frames(B.IMG,k,bid)
            raw=pygame.image.tobytes(frames[0],"RGBA")
            assert raw not in seen;seen.add(raw)
            assert len(frames)==len(B.IMG["ally_"+k])
            image=B.fit(frames[0],110,58);cx=xx+64+j*130
            sheet.blit(image,image.get_rect(center=(cx,yy+48)))
            text=B.FONT_S.render(spec["name"],True,(245,231,201))
            sheet.blit(text,text.get_rect(center=(cx,yy+87)))
    pygame.image.save(sheet,str(out/f"evolucions-{page+1}.png"))
pygame.quit()
print("41 specializations: frame variants, save choices and combat scenario checks complete.",flush=True)
