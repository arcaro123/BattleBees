"""Bake updated original sound pack and export listening samples."""
import sys,os,pickle,zlib,wave,array,math
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
out=B.build_audio()
for group,items in out.items():
    for key,raw in items.items():
        samples=array.array("h");samples.frombytes(raw)
        assert len(samples)>100 and max(abs(x) for x in samples)<=30000
        assert max(abs(x) for x in samples)>100
root=Path(__file__).resolve().parents[1]
with (root/"assets/sounds.bin").open("wb") as f:
    pickle.dump({k:{n:zlib.compress(v,3) for n,v in group.items()} for k,group in out.items()},f,protocol=4)
preview=Path("/tmp/battlebees-audio");preview.mkdir(exist_ok=True)
for group,items in out.items():
    for key,raw in items.items():
        if key.startswith(("boss_","bee_")) or key in ("titan_slam","colossus_charge","silk_cast","mantis_slash","relic_unlock"):
            with wave.open(str(preview/(key+".wav")),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(B.SR);f.writeframes(raw)
assert len({out["music"][k] for k in ("boss_titan","boss_obsidian","boss_silk","boss_storm","boss_fury")})==5
print("Original audio pack and unique boss tracks baked; WAV previews ready.")
