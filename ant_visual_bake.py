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
    body,head,scale=SPECS[key];pp=n["pp"];ep=n["ep"];out=[]
    for i in range(6):
        im=n["ant"](i,body,head,scale)
        c=n["Canvas"](100,80,scale)
        if key in ("guard","shield","royal"):
            color={"guard":(140,113,80),"shield":(129,147,153),"royal":(202,155,69)}[key]
            pp(c,[(38,37),(45,30),(60,34),(65,44),(56,52),(41,47)],color,fur=.25,seed=5)
            c.line([(45,35),(52,33),(59,38)],tuple(min(255,v+48) for v in color),1)
        if key=="acid":
            ep(c,21,44,10,7,(125,158,66),gloss=True,seed=8)
            c.line([(16,40),(22,38),(28,40)],(190,220,112),1)
        if key=="medic":
            ep(c,24,44,8,7,(153,128,100),gloss=True,seed=8)
            c.line([(20,44),(28,44)],(231,219,182),2);c.line([(24,40),(24,48)],(231,219,182),2)
        if key=="fire":
            pp(c,[(12,45),(23,33),(29,44),(37,37),(34,50),(20,53)],(229,115,49),fur=.25,seed=9)
        if key=="scout":
            pp(c,[(34,43),(48,38),(54,42),(43,49)],(215,166,83),fur=.2,seed=4)
        if key=="harvester":
            ep(c,21,43,9,7,(177,151,82),gloss=True,seed=8)
            c.line([(15,41),(21,38),(27,41)],(230,201,125),1)
        if key=="carpenter":
            pp(c,[(9,39),(23,33),(35,40),(31,51),(18,53)],(103,69,44),fur=.45,seed=19)
            c.line([(12,41),(24,38),(30,43)],(177,130,78),1)
        if key=="weaver":
            for j in range(3):c.line([(14,37+j*4),(32,44+j*3)],(218,197,164),1)
        if key=="trapjaw":
            pp(c,[(77,37),(91,34),(88,44),(78,45)],(164,114,64),fur=.25,seed=12)
        if key=="leafcutter":
            pp(c,[(12,38),(28,20),(46,23),(34,39),(23,46)],(96,135,61),fur=.2,seed=10)
            c.line([(15,37),(36,24)],(178,190,101),1)
        if key=="fungus":
            for j in range(3):
                ep(c,17+j*7,35-j%2*4,5,4,(181,188,119),gloss=True,seed=j+2)
        if key=="legionary":
            pp(c,[(39,38),(48,26),(61,28),(64,44),(52,50)],(160,79,49),fur=.3,seed=4)
            c.line([(47,29),(53,44)],(231,177,89),2)
        if key in ("crystal","obsidian"):
            color=(108,187,190) if key=="crystal" else (145,111,179)
            for j in range(3):
                x=13+j*9
                pp(c,[(x-5,39),(x,24+j%2*3),(x+6,37),(x+1,44)],color,fur=.1,seed=j+5)
        if key in ("royal","queen"):
            pp(c,[(63,35),(62,25),(68,30),(74,20),(79,29),(85,25),(85,35)],(217,172,67),fur=.15,seed=7)
            ep(c,74,28,2.4,2.4,(186,81,73),gloss=True,seed=3)
        if key=="mason":
            pp(c,[(9,39),(19,30),(32,34),(37,44),(28,51),(14,49)],(126,100,77),fur=.35,seed=12)
            c.line([(13,40),(22,34),(31,39)],(190,157,113),2)
        if key=="amber":
            for j in range(3):
                ep(c,17+j*7,40-j%2*4,5,6,(225,157,52),gloss=True,seed=j+11)
        if key=="hunter":
            pp(c,[(72,39),(92,32),(88,43),(76,46)],(102,160,155),fur=.18,seed=6)
            c.line([(12,40),(25,35),(35,40)],(142,196,185),2)
        im.alpha_composite(c.result());out.append(n["pad"](n["hard"](im),12))
    out.extend([n["lean"](out[0],-5),n["lean"](out[0],8)])
    out=n["crop_union"](out)
    size={"scout":(72,52),"worker":(80,56),"guard":(100,72),"shield":(110,80),"royal":(120,88),"queen":(124,92),"obsidian":(118,86),"carpenter":(96,72),"legionary":(100,74)}.get(key,(84,60))
    return [fit(f,size) for f in out]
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
