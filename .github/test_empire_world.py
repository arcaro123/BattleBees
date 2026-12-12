"""Validate native map artwork, imperial species and campaign-specific mechanics."""
import os,sys,hashlib
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame, main as B, empire_expansion as E, empire_world as W
pygame.init();B.init_display();B.make_fonts(False);B.HAS_PIL=False;B.IMG=B.load_images()
g=B.Game(headless=True);g.sv["progress"]=40
out=Path("/tmp/battlebees-empire");out.mkdir(exist_ok=True)
hashes=set()
assert len(list((Path(W.ART_DIR)).glob("*.png")))==28
for num in range(31,41):
    bg=B.IMG[f"bg_empire_{num}_sky"]
    assert bg.get_size()==(1080,540)
    expected=pygame.image.load(str(Path(W.ART_DIR)/f"map-{num}.png")).convert()
    assert pygame.image.tobytes(bg,"RGB")==pygame.image.tobytes(expected,"RGB")
    hashes.add(hashlib.sha256(pygame.image.tobytes(bg,"RGB")).digest())
    g.start(num-1)
    assert not g.night_allowed()
    g.time=46
    g.update_level(B.STEP)
    for k in B.stage_enemy_ids(g.stage)[:3]:
        if k not in ("empire_depth","empire_queen"):g.spawn_enemy(k)
    for j,u in enumerate(g.enemies):u.x=690+j*65
    for j,k in enumerate(g.deck):g.cats.append(B.Unit(dict(k),0));g.cats[-1].x=240+j*72
    g.draw()
    pygame.image.save(B.screen,str(out/f"map-{num}-battle.png"))
assert len(hashes)==10
for key in E.ENEMY_PLAN:
    assert B.ENEMIES[key]["sprite"]==key
    fr=B.IMG["enemy_"+key]
    native=W.enemy_frames(key)
    assert pygame.image.tobytes(fr[0],"RGBA")==pygame.image.tobytes(pygame.transform.flip(native[0],True,False),"RGBA")
    assert len(fr)==8 and len({hashlib.sha256(pygame.image.tobytes(s,"RGBA")).digest() for s in fr})>=4
for k in E.ANTS:assert len(W.menu_ant(k))==8
# Distinct level mechanics remain bounded and only apply to the designated map.
g.start(31);g.spawn_enemy("empire_burrower");u=g.enemies[-1]
assert u.x<B.ENEMY_BASE_X and u.stun_t>=.6
g.start(32);g.spawn_enemy("empire_spore");u=g.enemies[-1];g.time=1
assert E.damage_modifier(g,u,100)==65
g.time=4;assert E.damage_modifier(g,u,100)==100
g.start(35);g.spawn_enemy("empire_guard");assert E.damage_modifier(g,g.enemies[-1],100)==80
g.start(36);g.empire_mechanic_t=0;E.tick_level(g,.01,vars(B));assert len(g.enemies)==3
g.start(37);g.spawn_enemy("empire_sentinel");u=g.enemies[-1];g.empire_mechanic_t=0;E.tick_level(g,.01,vars(B))
assert E.damage_modifier(g,u,100)==70
g.start(38);assert g.stage["hunt_goal"]==45
g.spawn_bee(0) if g.money>=B.BEE_BY_KEY[g.deck[0]["key"]]["cost"] else None
# The new faction research and quest economy must not touch the bee resources.
g._go("base");assert E.enter(g)
bee=(g.sv["mel"],g.sv["pollen"],dict(g.sv["owned"]))
p=E.profile(g);assert E.claim(g,"arrival") and not E.claim(g,"arrival")
assert p["food"]==780 and p["crystals"]==4
assert E.research(g,"armor") and p["research"]["armor"]==1 and p["crystals"]==0
assert not E.research(g,"armor") and (g.sv["mel"],g.sv["pollen"],g.sv["owned"])==bee
for state in E.STATES:
    g._go(state);g.draw();pygame.image.save(B.screen,str(out/("imperial-"+state+".png")))
pygame.quit()
print("Ten distinct native maps, eight enemy species, eight ant units, campaign mechanics and isolated quest/research economy verified.")
