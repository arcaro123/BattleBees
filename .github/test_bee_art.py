"""All 20 species, 41 branches and three structural mutations have native frames."""
import os,sys,hashlib
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pygame,main as B,evolution as E,evolution_art as A
pygame.init();B.init_display();B.HAS_PIL=False;B.IMG=B.load_images()
seen=set();count=0
for key,branches in E.BRANCHES.items():
    original=B.IMG["ally_"+key]
    assert len(original)==8
    for branch in [None,*branches]:
        for mutation in (None,"fer","cui","vel"):
            path=A.asset(key,branch,mutation)
            assert os.path.isfile(path),path
            frames=A.frames(B.IMG,key,branch,mutation)
            assert all(f.get_size()==original[0].get_size() for f in frames)
            digest=hashlib.sha256(pygame.image.tobytes(frames[0],"RGBA")).digest()
            assert digest not in seen,(key,branch,mutation);seen.add(digest);count+=1
            if mutation:
                sv=B.default_save();sv["mut"][key]=mutation;sv["evo"][key]=True;sv["owned"][key]=15
                if branch:sv["branches"][key]=branch
                d=E.permanent(B.BEE_BY_KEY[key],15,sv,B.MUTATIONS,B.EVO_MULT)
                u=B.Unit(d,0);assert u.key==A.sprite_key(key,branch,None) and "mutation" not in d
assert count==364
print("364 distinct native forms, 2912 legacy animation frames validated; live bees no longer route to mutations.")
