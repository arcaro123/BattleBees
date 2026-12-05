"""Bake all 41 redesigned animations and high-resolution contact sheets."""
import os,sys,pickle
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
from evolution import BRANCHES
from evolution_render import render
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
out=root/"assets/evolutions";out.mkdir(parents=True,exist_ok=True)
preview=Path("/tmp/battlebees-evolution-preview");preview.mkdir(exist_ok=True)
with (root/"assets/sprites.bin").open("rb") as f:original=pickle.load(f)["imgs"]
masters=[]
for key,branches in BRANCHES.items():
    size=tuple(original["ally_"+key][0][1])
    for bid,spec in branches.items():
        frames,master=render(vars(B),key,bid,size)
        assert len(frames)==8 and all(f.size==size for f in frames)
        atlas=Image.new("RGBA",(size[0]*len(frames),size[1]))
        for i,fr in enumerate(frames):atlas.paste(fr,(i*size[0],0))
        atlas.save(out/f"{key}__{bid}.png",optimize=True)
        masters.append((key,bid,spec["name"],master,frames[0]))
        print(key,bid,size,master.size,flush=True)
# Large source art next to the exact native sprite; the preview is not a mockup.
font=ImageFont.truetype("DejaVuSans.ttf",18)
small=ImageFont.truetype("DejaVuSans.ttf",13)
for page in range((len(masters)+7)//8):
    sheet=Image.new("RGB",(1120,900),(48,35,26));d=ImageDraw.Draw(sheet)
    for i,(key,bid,name,master,small_frame) in enumerate(masters[page*8:page*8+8]):
        x=10+(i%2)*555;y=10+(i//2)*222
        d.rounded_rectangle((x,y,x+545,y+211),radius=8,fill=(61,43,32),outline=(111,81,48),width=2)
        d.text((x+12,y+8),B.BEE_BY_KEY[key]["name"]+" · "+name,font=font,fill=(247,220,172))
        im=master.copy();im.thumbnail((352,165),Image.Resampling.NEAREST)
        sheet.paste(im,(x+14+(350-im.width)//2,y+35+(165-im.height)//2),im)
        d.text((x+385,y+39),"Mida real",font=small,fill=(205,184,156))
        sheet.paste(small_frame,(x+445-small_frame.width//2,y+122-small_frame.height//2),small_frame)
        d.text((x+385,y+184),f"{small_frame.width} × {small_frame.height} px",font=small,fill=(205,184,156))
    sheet.save(preview/f"redisseny-{page+1}.png",optimize=True)
assert len(list(out.glob("*.png")))==41
print("41 complete redraws, 328 animated frames. Native-size atlases baked.",flush=True)
