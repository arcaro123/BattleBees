"""Bake and validate the original adaptive sound pack before the web build."""
import os,sys,pickle,zlib,wave,array
from pathlib import Path
from types import SimpleNamespace
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import pygame
import main as B
import survival_bosses as S
out=B.build_audio()
for group in out.values():
    for key,raw in group.items():
        samples=array.array("h");samples.frombytes(raw)
        assert len(samples)>100 and 100<max(abs(x) for x in samples)<=30000,key
tracks=[]
g=SimpleNamespace(state="play",stage={"survival":True,"bg":"bg_meadow"},time=1800,surv_guardian=None,surv_guardian_phase=1)
assert B.music_for_game(g)=="epic"
for key in S.ORDER:
    g.surv_guardian=SimpleNamespace(hp=1,guardian_key=key)
    g.surv_guardian_phase=1
    normal=B.music_for_game(g)
    g.surv_guardian_phase=S.SPECS[key]["phases"]
    final=B.music_for_game(g)
    assert normal=="guardian_"+key and final==normal+"_final"
    assert out["music"][normal]!=out["music"][final]
    tracks.extend([out["music"][normal],out["music"][final]])
    assert "enter_"+key in out["sfx"] and "impact_"+key in out["sfx"]
assert len(set(tracks))==10
assert B.relic_sound(["wax","crown"])=="relic_mythic"
assert B.relic_sound([])=="levelup"
g.state="win";assert B.music_for_game(g)=="victory"
g.state="lose";assert B.music_for_game(g)=="defeat"
g.state="base";assert B.music_for_game(g)=="hive"
pygame.init()
B.audio_init(out)
assert B.AUDIO["ok"]
B.AUDIO["opts"]=B.default_opts()
B.music_play("guardian_amber")
assert B.AUDIO["cur"]=="guardian_amber"
B.music_play("guardian_amber_final")
assert B.AUDIO["cur"]=="guardian_amber_final"
B.AUDIO["opts"]["music"]=False;B.apply_audio()
assert not any(c.get_busy() for c in B.AUDIO["channels"])
# Regression: re-enable while the same theme is requested, retain independent volumes.
B.music_play("guardian_amber_final")
assert B.AUDIO["cur"] is None
B.AUDIO["opts"]["music"]=True
B.AUDIO["opts"]["music_volume"]=.3
B.AUDIO["opts"]["sfx_volume"]=.8
B.apply_audio()
B.music_play("guardian_amber_final")
assert B.AUDIO["cur"]=="guardian_amber_final"
assert B.AUDIO["chan"].get_busy()
assert abs(B.AUDIO["music"]["guardian_amber_final"].get_volume()-.3*.55)<.03
assert B.AUDIO["opts"]["sfx_volume"]==.8
B.IMG=B.HeadlessImg()
# Same boss scheduling and final theme across all four simulation speeds.
for speed in (1,2,3,4):
    game=B.Game(headless=True)
    game.start(-1,game.survival_stage())
    game.set_battle_speed(speed)
    game.time=1799
    game.surv15_done=game.surv20_done=True
    acc=0.
    for _ in range(60):
        acc,_=B.advance_battle(game,1/30,acc)
    assert game.surv_guardian is not None,(speed,game.time)
    assert B.music_for_game(game)=="guardian_amber"
    game.surv_guardian.hp=game.surv_guardian.max*.2
    acc,_=B.advance_battle(game,1/30,acc)
    assert B.music_for_game(game)=="guardian_amber_final",speed
    game.surv_guardian.hp=0
    acc,_=B.advance_battle(game,1/30,acc)
    assert B.music_for_game(game)=="epic" and game.sv["relics"] and "amber" in game.sv["relic_bosses"],speed
    assert game.surv_guardians==1
pygame.quit()
(root/"assets").mkdir(exist_ok=True)
with (root/"assets/sounds.bin").open("wb") as f:
    pickle.dump({k:{n:zlib.compress(v,6) for n,v in group.items()} for k,group in out.items()},f,protocol=4)
preview=Path("/tmp/battlebees-audio");preview.mkdir(exist_ok=True)
for group,items in out.items():
    for key,raw in items.items():
        if key.startswith(("guardian_","enter_","impact_","bee_","relic_")) or key in ("hive","victory","defeat"):
            with wave.open(str(preview/(key+".wav")),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(B.SR);f.writeframes(raw)
print("Audio validated:",len(out["music"]),"tracks,",len(out["sfx"]),"effects;",(root/"assets/sounds.bin").stat().st_size,"packed bytes")
