"""Native ant artwork based on the original BattleBees ant rig."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
from empire_world_visual import fit
import ant_roster

SPECS={
"worker":((130,75,37),(168,106,65),1.0),
"guard":((82,63,45),(135,97,62),1.30),
"scout":((165,91,32),(215,145,67),.90),
"fire":((144,48,29),(214,88,45),1.04),
"acid":((77,111,43),(129,156,73),1.04),
"shield":((67,81,92),(123,139,145),1.40),
"medic":((136,116,79),(195,167,122),1.0),
"royal":((143,90,35),(215,159,68),1.50),
}
SPECS.update(ant_roster.art())
def frames(n,key):
    from ant_approved_rig import frames as approved_frames
    return approved_frames(key)
def variant(frames,mode):
    if mode=="base":return frames
    color={"evo":(224,175,85),"armor":(118,166,180),"force":(210,107,79),"agility":(158,191,111)}[mode]
    out=[]
    for im in frames:
        alpha=im.getchannel("A")
        rgb=Image.blend(im.convert("RGB"),ImageOps.colorize(ImageOps.grayscale(im),(20,16,15),color),.28 if mode=="evo" else .45)
        rgb.putalpha(alpha);box=alpha.getbbox()
        if box:
            x,y,r,b=box;w=r-x;h=b-y;overlay=Image.new("RGBA",im.size);d=ImageDraw.Draw(overlay)
            # Faceted chitin plates along the upper abdomen and thorax.
            for j in range(3 if mode=="armor" else 2):
                cx=int(x+w*(.23+.16*j));cy=int(y+h*.35);rad=max(2,int(h*.10))
                d.polygon([(cx-rad,cy),(cx,cy-rad),(cx+rad,cy),(cx,cy+rad)],fill=tuple(max(0,v-65) for v in color)+(255,))
                d.line([(cx-rad,cy),(cx,cy-rad),(cx+rad,cy)],fill=color+(255,),width=1)
            overlay.putalpha(Image.frombytes("L",im.size,bytes(min(a,b) for a,b in zip(overlay.getchannel("A").tobytes(),alpha.tobytes()))))
            rgb.alpha_composite(overlay)
        out.append(rgb)
    return out
def bake(n,root):
    out=root/"assets/ant_visuals";out.mkdir(parents=True,exist_ok=True)
    prev={k:n[k] for k in ("F","PIX","DITH","RAMP_N")}
    try:
        n.update(F=1.,PIX=1,DITH=.2,RAMP_N=9)
        for key in SPECS:
            fr=frames(n,key)
            for mode in ("base","evo","armor","force","agility"):
                fs=variant(fr,mode);w,h=fs[0].size
                atlas=Image.new("RGBA",(w*8,h))
                for i,f in enumerate(fs):atlas.paste(f,(i*w,0))
                atlas.save(out/(key+"__"+mode+".png"),optimize=True)
    finally:n.update(prev)
    assert len(list(out.glob("*.png")))==len(SPECS)*5
    print(f"Baked {len(SPECS)*5} ant forms and {len(SPECS)*40} native animation frames.",flush=True)
