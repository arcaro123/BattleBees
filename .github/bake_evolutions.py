"""Bake all 41 redesigned animations and high-resolution contact sheets."""
import os,sys,pickle
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
from evolution import BRANCHES
from evolution_render import render
from empire_bee_visual import render_bases,variant
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
from titan_bake import bake_titan
bake_titan(root)
out=root/"assets/evolutions";out.mkdir(parents=True,exist_ok=True)
preview=Path("/tmp/battlebees-evolution-preview");preview.mkdir(exist_ok=True)
with (root/"assets/sprites.bin").open("rb") as f:original=pickle.load(f)["imgs"]
masters=[]
for old in out.glob("*.png"):old.unlink()
for key,branches in BRANCHES.items():
    native=render_bases(vars(B),key) if key in B.empire_bees.DATA else None
    size=native[0].size if native else tuple(original["ally_"+key][0][1])
    for bid,spec in [(None,{"name":"Original"}),*branches.items()]:
        for mutation in (None,"fer","cui","vel"):
            if native:
                frames=variant(native,bid,mutation);master=frames[0].copy()
            else:frames,master=render(vars(B),key,bid,size,mutation)
            assert len(frames)==8 and all(f.size==size for f in frames)
            atlas=Image.new("RGBA",(size[0]*len(frames),size[1]))
            for i,fr in enumerate(frames):atlas.paste(fr,(i*size[0],0))
            stem=key+"__"+(bid or "base")+("__"+mutation if mutation else "")
            atlas.save(out/(stem+".png"),optimize=True)
            name=spec["name"]+(" · "+B.MUTATIONS[mutation]["name"] if mutation else "")
            masters.append((key,bid,name,master,frames[0]))
            large=preview/"individuals";large.mkdir(exist_ok=True)
            master.save(large/(stem+".png"),optimize=True)
            print(stem,size,master.size,flush=True)
# Large source art next to the exact native sprite; the preview is not a mockup.
font=ImageFont.truetype("DejaVuSans.ttf",18)
small=ImageFont.truetype("DejaVuSans.ttf",13)
for page in range((len(masters)+7)//8):
    sheet=Image.new("RGB",(1120,900),(48,35,26));d=ImageDraw.Draw(sheet)
    for i,(key,bid,name,master,small_frame) in enumerate(masters[page*8:page*8+8]):
        x=10+(i%2)*555;y=10+(i//2)*222
        d.rounded_rectangle((x,y,x+545,y+211),radius=8,fill=(61,43,32),outline=(111,81,48),width=2)
        d.text((x+12,y+8),B.BEE_BY_KEY[key]["name"]+" · "+name,font=font,fill=(247,220,172))
        im=master.copy();im.thumbnail((352,165),Image.Resampling.LANCZOS)
        sheet.paste(im,(x+14+(350-im.width)//2,y+35+(165-im.height)//2),im)
        d.text((x+385,y+39),"Mida real",font=small,fill=(205,184,156))
        sheet.paste(small_frame,(x+445-small_frame.width//2,y+122-small_frame.height//2),small_frame)
        d.text((x+385,y+184),f"{small_frame.width} × {small_frame.height} px",font=small,fill=(205,184,156))
    sheet.save(preview/f"redisseny-{page+1}.png",optimize=True)
assert len(list(out.glob("*.png")))==364
print("364 complete forms, 2912 animated frames. Native-size atlases baked.",flush=True)

from empire_world_visual import bake as bake_empire_world
bake_empire_world(vars(B),root)

from great_hive_visual import bake as bake_great_hive
bake_great_hive(vars(B),root)

from ant_visual_bake import bake as bake_ant_visuals
bake_ant_visuals(vars(B),root)

from ant_environment_bake import bake as bake_ant_environment
bake_ant_environment(vars(B),root)

from ant_menu_bake import bake as bake_ant_menus
bake_ant_menus(root)
