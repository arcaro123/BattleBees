"""Bake story scenery and enemies using BattleBees' original artwork and tools."""
import math,random,zlib
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
from evolution_render import source

ENEMIES={
    "empire_burrower":("termite",(139,91,117),.42),
    "empire_spore":("moth",(79,171,170),.57),
    "empire_guard":("ant",(142,104,72),.28),
    "empire_runner":("fireant",(211,133,64),.25),
    "empire_acid":("ant",(116,155,66),.65),
    "empire_sentinel":("stag",(116,154,187),.57),
    "empire_depth":("rhino",(111,105,159),.57),
    "empire_queen":("ant",(219,170,77),.43),
}
# Original landscape family, original fortress, lighting tint, tint strength.
MAPS={
    31:("cave","base_cursed",(111,66,119),.30),
    32:("mine","base_mine",(169,124,80),.18),
    33:("cave","base_crystal",(75,171,180),.38),
    34:("cave","base_crystal",(71,126,161),.45),
    35:("cave","base_obelisk",(115,102,171),.29),
    36:("mine","base_anthill",(174,120,67),.23),
    37:("lair","base_tower",(180,128,73),.16),
    38:("mine","base_mine",(158,98,94),.25),
    39:("lair","base_ruins",(173,145,103),.20),
    40:("lair","base_obelisk",(199,142,76),.22),
}
def unpack(v):
    mode,size,raw=v
    return Image.frombytes(mode,size,zlib.decompress(raw)).convert("RGBA")
def tint(im,color,weight):
    gray=ImageOps.grayscale(im)
    rgb=Image.blend(im.convert("RGB"),ImageOps.colorize(gray,(15,12,16),color),weight)
    rgb=rgb.convert("RGBA");rgb.putalpha(im.getchannel("A"))
    return rgb
def fit(im,size):
    ratio=min(size[0]/im.width,size[1]/im.height)
    im=im.resize((max(1,round(im.width*ratio)),max(1,round(im.height*ratio))),Image.Resampling.NEAREST)
    out=Image.new("RGBA",size);out.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2))
    return out

def enemy_frames(n,key):
    src,col,weight=ENEMIES[key]
    # Four Formicaria variants use the original ant anatomy and animation rig.
    ant_specs={
        "empire_guard":((106,75,47),(148,109,66),1.35),
        "empire_runner":((179,90,42),(205,138,69),1.08),
        "empire_acid":((94,125,48),(139,167,76),1.15),
        "empire_queen":((147,99,36),(216,170,83),1.55),
    }
    if key in ant_specs:
        frames=[]
        for i in range(8):
            body,head,scale=ant_specs[key]
            im=n["ant"](i if i<6 else 0,body,head,scale)
            c=n["Canvas"](100,80,scale)
            pp=n["pp"];ep=n["ep"]
            # Small textured role-specific gear, attached to thorax or abdomen.
            if key=="empire_guard":
                pp(c,[(39,38),(46,31),(59,34),(65,45),(55,53),(41,47)],(133,115,87),fur=.3,seed=5)
                c.line([(45,35),(53,34),(58,39)],(206,171,103),1)
            elif key=="empire_runner":
                pp(c,[(34,43),(48,38),(54,42),(43,49)],(215,166,83),fur=.2,seed=4)
            elif key=="empire_acid":
                ep(c,22,44,10,7,(125,158,66),gloss=True,seed=8)
                c.line([(15,40),(20,38),(27,39)],(197,215,119),1)
            else:
                pp(c,[(63,35),(62,25),(68,30),(74,20),(79,29),(85,25),(85,35)],(217,172,67),fur=.15,seed=7)
                ep(c,74,28,2.4,2.4,(186,81,73),gloss=True,seed=3)
                pp(c,[(12,45),(24,38),(35,46),(26,54)],(162,68,43),fur=.3,seed=9)
            im.alpha_composite(c.result())
            frames.append(n["pad"](n["hard"](im),12))
        frames[6]=n["lean"](frames[0],-5);frames[7]=n["lean"](frames[0],8)
        frames=n["crop_union"](frames)
    else:
        frames=[tint(unpack(v),col,weight) for v in source()["enemy_"+src]]
        # Preserve the original termite, moth, stag beetle and rhinoceros beetle
        # silhouettes, wings, joint movement and both attack poses.
        frames=[f.copy() for f in frames]
        for i,im in enumerate(frames):
            if key not in ("empire_sentinel","empire_depth"):continue
            box=im.getchannel("A").getbbox()
            if not box:continue
            x0,y0,x1,y1=box;w=x1-x0;h=y1-y0
            c=Image.new("RGBA",im.size);d=ImageDraw.Draw(c)
            for j in range(3):
                x=int(x0+w*(.23+.14*j));y=int(y0+h*.31);r=max(2,int(h*.11))
                # Faceted crystal outgrowths: muted shadows, single light edge.
                d.polygon([(x-r,y+r),(x-r//2,y-r),(x+1,y-2*r),(x+r,y),(x+r,y+r)],fill=(45,43,69,255))
                d.polygon([(x-r//2,y-r),(x+1,y-2*r),(x+1,y+r),(x-r,y+r)],fill=col+(255,))
                d.line([(x+1,y-2*r),(x+r,y),(x+r,y+r)],fill=(174,167,210,255),width=1)
            im.alpha_composite(c)
    size=(120,88) if key in ("empire_depth","empire_queen") else (84,60)
    return [fit(f,size) for f in frames]

def scenery(n,level):
    family,_,color,weight=MAPS[level];original=source();rng=random.Random(3100+level)
    # Start with the actual game's textured sky / rock wall, not geometric mockups.
    def layer(suffix):
        return tint(unpack(original["bg_"+family+"_"+suffix]),color,weight)
    canvas=Image.new("RGBA",(1080,540),(36,28,27,255))
    def add(im):
        canvas.alpha_composite(im.resize((1080,440),Image.Resampling.NEAREST))
    add(layer("sky"))
    # Detailed narrative scenery drawn by the same textured polygon/stone renderer.
    C=n["Canvas"];pp=n["pp"];ep=n["ep"];crystal=n["crystal"];glow=n["glow"]
    back=C(1000,440);front=C(1000,440)
    def rock(c,pts,base,seed=1):pp(c,pts,base,fur=.48,seed=seed)
    def arch(c,x,y,w,h,ornate=False):
        stone=(128,101,72);dark=(40,30,31);gold=(169,127,64)
        pts=[(x,y+h),(x,y+40),(x+w*.15,y+12),(x+w*.5,y),(x+w*.85,y+12),(x+w,y+40),(x+w,y+h)]
        rock(c,pts,stone,int(x))
        pp(c,[(x+w*.20,y+h),(x+w*.20,y+48),(x+w*.5,y+22),(x+w*.8,y+48),(x+w*.8,y+h)],dark,ol=False)
        for k in range(1,5):
            yy=y+40+k*(h-40)/5
            c.line([(x+2,yy),(x+w*.19,yy)],(67,50,37),1)
            c.line([(x+w*.81,yy),(x+w-2,yy)],(67,50,37),1)
        if ornate:
            crystal(c,x+w*.5,y+18,18,8,0,gold,int(x))
            c.line([(x+10,y+42),(x+w*.5,y+7),(x+w-10,y+42)],(176,143,88),2)
    if level==31:
        for i in range(11):
            x=rng.randint(0,1000);end=max(0,min(1000,x+rng.randint(-130,130)))
            points=[(x,0),(x+30,70),(end-28,150),(end,230)]
            back.line(points,(41,24,39),8);back.line(points,(103,60,101),3)
            for dx in (-15,16):back.line([points[2],(end+dx,195)],(87,48,81),2)
        glow(back,540,160,(65,44,24),(122,61,144),(12,23,39))
        ep(back,540,165,14,22,(55,35,67),gloss=True,seed=12)
        back.line([(535,152),(543,163),(536,177)],(178,95,172),1)
    elif level==32:
        for x in (185,465,790):
            arch(back,x-65,90,130,280)
            glow(back,x,120,(44,28,15),(247,177,76),(12,25,40))
            ep(back,x,120,6,9,(216,169,72),gloss=True,seed=x)
        for x in (315,690):rock(front,[(x-28,379),(x-22,355),(x+25,355),(x+34,379)],(108,75,46),x)
    elif level==33:
        for x in (105,325,575,825):
            glow(back,x,210,(94,55,31),(87,193,194),(12,20,36))
            for dx,h,w in ((-24,67,13),(0,102,22),(25,51,13)):
                crystal(back,x+dx,275,h,w,dx/8,(90,179,187),x+dx)
    elif level==34:
        # Underground lake, with bridge kept behind the collision plane.
        rock(back,[(0,265),(1000,265),(1000,382),(0,382)],(44,91,126),34)
        for i in range(80):
            x=rng.randint(0,995);y=rng.randint(270,373)
            back.line([(x,y),(min(1000,x+rng.randint(12,65)),y)],(84,139,166),1)
        for x in (150,425,720,940):
            glow(back,x,244,(42,28,16),(83,160,197),(10,22,40))
            crystal(back,x,267,44,12,0,(85,154,192),x)
        rock(front,[(10,365),(990,365),(1000,377),(0,377)],(120,95,74),24)
        for x in range(30,1000,95):front.line([(x,365),(x,378)],(72,49,39),2)
    elif level==35:
        arch(back,325,45,350,330,True)
        for x in (240,730):
            glow(back,x,210,(62,42,24),(142,113,220),(10,25,40))
            crystal(back,x,285,84,20,0,(139,117,199),x)
        for x in (110,850):n["column"](back,x,367,200,20,False,x)
    elif level in (36,37):
        # The gates become a lived-in city, with distinct towers and dwellings.
        if level==36:
            arch(back,330,64,340,310,True)
            for x in (100,830):arch(back,x,135,150,240,True)
        else:
            for i,x in enumerate((30,200,375,550,735,880)):
                h=138+(i*49)%100;arch(back,x,375-h,108,h,i%2==0)
                for yy in (375-h+62,375-h+101):
                    ep(back,x+54,yy,7,5,(229,168,75),gloss=True,seed=i)
            for x in (140,490,845):
                back.line([(x,245),(x,350)],(87,66,45),3)
                glow(back,x,248,(37,22,12),(243,176,77),(13,23,40))
                ep(back,x,248,5,8,(220,165,70),gloss=True,seed=x)
    elif level==38:
        for i,x in enumerate((95,340,590,835)):
            rock(back,[(x-48,350),(x-48,193),(x+48,193),(x+48,350)],(94,77,65),i)
            ep(back,x,258,37,43,(113,76,81),gloss=True,seed=i)
            ep(back,x,258,23,29,(59,38,53),gloss=True,seed=i+10)
            glow(back,x,258,(39,24,14),(196,91,155),(10,22,40))
            for dx in (-37,37):
                back.line([(x+dx,193),(x+dx,105),(x+dx+95,105)],(109,79,63),7)
                back.line([(x+dx,193),(x+dx,105),(x+dx+95,105)],(165,112,91),2)
    elif level==39:
        for x in (60,245,600,790):
            rock(back,[(x,350),(x,103),(x+140,103),(x+140,350)],(107,83,60),x)
            pp(back,[(x+7,111),(x+133,111),(x+133,341),(x+7,341)],(48,33,27),ol=False)
            for y in range(140,337,43):
                back.line([(x+8,y),(x+132,y)],(158,116,68),3)
                for j in range(8):
                    xx=x+13+j*14;hh=rng.randrange(17,30)
                    rock(back,[(xx,y-2),(xx,y-hh),(xx+9,y-hh),(xx+9,y-2)],rng.choice([(123,74,51),(146,116,66),(82,102,91)]),j+y)
        arch(back,430,48,140,320,True)
    else:
        arch(back,300,35,400,340,True)
        for x in (140,840):
            n["column"](back,x,373,255,28,False,x)
            glow(back,x,119,(58,36,19),(255,179,73),(13,25,40))
            crystal(back,x,143,42,14,0,(229,166,76),x)
        # Crown relief above the queen's throne.
        rock(back,[(457,113),(451,77),(481,97),(500,58),(519,97),(549,77),(543,113)],(197,144,61),40)
        ep(back,500,91,7,10,(156,55,64),gloss=True,seed=40)
        for y in (332,348,364):rock(front,[(370-(y-332),y),(630+(y-332),y),(640+(y-332),y+9),(360-(y-332),y+9)],(125,94,66),y)
    add(n["up"](back.result()))
    add(layer("mid"))
    add(n["up"](front.result()))
    add(layer("ground"));add(layer("fg"))
    return canvas.convert("RGB")

def bake(n,root):
    out=root/"assets/empire_visuals";out.mkdir(parents=True,exist_ok=True)
    preview=Path("/tmp/battlebees-empire");preview.mkdir(exist_ok=True)
    prev={k:n[k] for k in ("F","PIX","DITH","RAMP_N")}
    try:
        n.update(F=1.,PIX=1,DITH=.2,RAMP_N=9)
        for key in ENEMIES:
            fr=enemy_frames(n,key)
            atlas=Image.new("RGBA",(fr[0].width*8,fr[0].height))
            for i,im in enumerate(fr):atlas.paste(im,(i*im.width,0))
            atlas.save(out/(key+".png"),optimize=True)
            atlas.save(preview/(key+"-native.png"))
        n.update(F=.5,PIX=2,DITH=.55,RAMP_N=5)
        for level,(_,base,color,weight) in MAPS.items():
            scenery(n,level).save(out/f"map-{level}.png",optimize=True)
            fit(tint(unpack(source()[base]),color,weight),(156,192)).save(out/f"base-{level}.png",optimize=True)
    finally:n.update(prev)
    assert len(list(out.glob("*.png")))==28
    print("Baked 8 enemy atlases, 10 story backgrounds and 10 textured fortresses.",flush=True)
