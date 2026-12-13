"""Native textured campaign environments and living anthill assets."""
from pathlib import Path
import math,random
from PIL import Image,ImageDraw
from evolution_render import source
from empire_world_visual import unpack,tint,fit

MAPS={
41:("meadow","base_anthill",(154,130,81),.14),
42:("meadow","base_hive",(159,120,67),.23),
43:("cave","base_tower",(172,108,76),.22),
44:("lair","base_obelisk",(157,91,105),.24),
45:("lair","base_cursed",(183,94,166),.32),
46:("cave","base_crystal",(131,91,167),.35),
47:("swamp","base_swamp",(83,142,111),.31),
48:("ruins","base_obelisk",(144,101,198),.36),
49:("cave","base_crystal",(139,143,214),.34),
50:("lair","base_cursed",(173,75,185),.48),
51:("cave","base_obelisk",(189,143,80),.36),
52:("cave","base_crystal",(86,162,183),.42),
53:("ruins","base_tower",(156,148,120),.35),
54:("cave","base_swamp",(91,157,99),.38),
55:("lair","base_cursed",(173,117,185),.42),
}
ROOMS=("fungus","mine","armory","training")
def map_art(n,lv):
    family,base,col,weight=MAPS[lv];orig=source();rng=random.Random(9200+lv)
    canvas=Image.new("RGBA",(1080,540),(36,28,27,255))
    def add(im):canvas.alpha_composite(im.resize((1080,440),Image.Resampling.NEAREST))
    def layer(suffix):
        key="bg_"+family+"_"+suffix
        if key in orig:add(tint(unpack(orig[key]),col,weight))
    layer("sky");layer("mid")
    C=n["Canvas"];pp=n["pp"];ep=n["ep"];crystal=n["crystal"]
    c=C(1000,440)
    def arch(x,y,w,h,ornate=False):
        pts=[(x,y+h),(x,y+40),(x+w*.15,y+12),(x+w*.5,y),(x+w*.85,y+12),(x+w,y+40),(x+w,y+h)]
        pp(c,pts,(119,86,62),fur=.45,seed=int(x))
        pp(c,[(x+w*.2,y+h),(x+w*.2,y+49),(x+w*.5,y+22),(x+w*.8,y+49),(x+w*.8,y+h)],(42,27,35),ol=False)
        for k in range(1,6):
            yy=y+40+k*(h-40)/6
            c.line([(x+2,yy),(x+w*.19,yy)],(67,50,37),1)
            c.line([(x+w*.81,yy),(x+w-2,yy)],(67,50,37),1)
        if ornate:crystal(c,x+w*.5,y+18,18,8,0,col,int(x))
    if lv<=42:
        for i,x in enumerate((180,460,765)):
            h=65+i*20;ep(c,x,335,54,h,(138,101,49),fur=.45,seed=i,rim=.15)
            ep(c,x,355,12,17,(60,35,23),seed=i)
            c.line([(x-26,305),(x+18,300)],(194,145,67),2)
        if lv==42:
            for x in (100,360,660,890):c.line([(x,230),(x,320)],(102,74,45),5);ep(c,x,226,6,9,(224,152,69),gloss=True,seed=x)
    elif lv<=45:
        if lv==43:
            for x in (40,420,800):arch(x,110,155,230,True)
        elif lv==44:
            for x in (100,700):arch(x,90,200,262,True)
            for x in (235,830):n["column"](c,x,350,185,20,False,x)
        else:
            arch(300,30,400,340,True)
            for x in (140,840):n["column"](c,x,373,255,28,False,x);crystal(c,x,170,58,18,0,(196,88,162),x)
            pp(c,[(455,112),(449,76),(480,94),(500,55),(520,94),(551,76),(545,112)],(182,108,156),fur=.3,seed=8)
    else:
        for i in range(10):
            x=rng.randint(0,1000);end=max(0,min(1000,x+rng.randint(-140,140)))
            points=[(x,0),(x+rng.randint(-45,45),38),(x+rng.randint(-60,60),85),(end+rng.randint(-45,45),140),(end+rng.randint(-28,28),202),(end,270)]
            widths=(15,13,10,7,4,1)
            pp(c,[(xx-w,yy) for (xx,yy),w in zip(points,widths)]+[(xx+w,yy) for (xx,yy),w in reversed(list(zip(points,widths)))],(68,43,51),fur=.5,seed=i+20)
            c.line([(xx-2,yy) for xx,yy in points],tuple(int(v*.65) for v in col),2)
            for j in (2,3,4):
                xx,yy=points[j];dx=rng.choice((-1,1))*rng.randint(15,48)
                c.line([(xx,yy),(xx+dx*.6,yy+22),(xx+dx,yy+48)],(79,48,57),3)
                c.line([(xx,yy),(xx+dx*.6,yy+22),(xx+dx,yy+48)],tuple(int(v*.5) for v in col),1)
        if lv in (48,49,50,53,55):
            arch(365,70,270,290,True)
            for x in (150,830):
                n["column"](c,x,350,200,20,False,x);crystal(c,x,285,65,18,0,col,x)
        else:
            for x in (115,365,635,895):
                crystal(c,x,292,70+rng.randrange(35),20,0,col,x)
        if lv in (50,55):
            ep(c,500,164,35,48,(79,35,100),gloss=True,seed=lv)
            for j in range(3):c.line([(481+j*13,132),(494+j*5,156),(480+j*15,195)],(225,123,218),2)
    add(n["up"](c.result()))
    if lv>=43:
        # Distinct underground cross-section: layered rock, recessed cave mouth,
        # organic ceiling and a continuous solid floor at the combat baseline.
        overlay=Image.new("RGBA",(540,270),(0,0,0,0));d=ImageDraw.Draw(overlay)
        basec=tuple(int(v*.28) for v in col);rim=tuple(int(v*.48) for v in col)
        ceiling=[(0,0),(540,0),(540,33)]
        ceiling.extend((x,18+rng.randrange(5,25)+int(6*math.sin(x/35))) for x in range(540,-1,-12))
        ceiling.append((0,0));d.polygon(ceiling,fill=basec+(255,))
        for x in range(4,540,37):
            h=rng.randrange(10,31);d.polygon([(x-8,20),(x+9,20),(x+2,20+h)],fill=rim+(255,))
        for i in range(240):
            x=rng.randrange(540);y=rng.randrange(0,23)
            d.line((x,y,x+rng.randrange(1,5),y),fill=rim+(255,))
        # Side walls frame the scene without covering the army lanes.
        for x in (0,540):
            inward=1 if x==0 else -1
            d.polygon([(x,0),(x+inward*24,0),(x+inward*13,60),(x+inward*25,113),(x+inward*12,194),(x,194)],fill=basec+(255,))
        floor=194
        d.rectangle((0,floor,540,270),fill=basec+(255,))
        d.rectangle((0,floor,540,floor+3),fill=rim+(255,))
        for y in range(floor+12,270,13):
            pts=[(x,y+int(2*math.sin(x/24+y))) for x in range(0,550,9)]
            d.line(pts,fill=rim+(255,),width=1)
        for i in range(340):
            x=rng.randrange(540);y=rng.randrange(floor+5,270)
            d.line((x,y,x+rng.randrange(1,5),y),fill=tuple(min(255,v+rng.randrange(7,22)) for v in basec)+(255,))
        for i in range(25):
            x=rng.randrange(10,530);y=rng.randrange(floor+13,250);w=rng.randrange(3,10)
            d.polygon([(x-w,y),(x-w//2,y-3),(x+w//2,y-3),(x+w,y),(x+w//2,y+2),(x-w//2,y+2)],fill=rim+(255,))
        canvas.alpha_composite(overlay.resize((1080,540),Image.Resampling.NEAREST))
    else:
        layer("ground");layer("fg")
    basekey=base if base in orig else "base_anthill"
    return canvas.convert("RGB"),fit(tint(unpack(orig[basekey]),col,.3),(170,213))

def chamber(n,key,lv):
    C=n["Canvas"];pp=n["pp"];ep=n["ep"];c=C(192,134)
    stone=(112,81,57);light=(169,126,78);dark=(43,30,25)
    outline=[(4,120),(4,54),(26,16),(70,5),(132,5),(169,23),(188,55),(188,120)]
    pp(c,outline,stone,fur=.5,seed=1)
    pp(c,[(11,116),(11,58),(32,24),(73,13),(129,13),(163,31),(181,59),(181,116)],light,fur=.5,seed=3)
    pp(c,[(21,112),(21,60),(39,34),(74,22),(126,22),(156,40),(171,62),(171,112)],dark,fur=.45,seed=4)
    pp(c,[(20,102),(172,102),(166,122),(26,122)],(111,77,49),fur=.5,seed=7)
    for x in (34,158):
        c.line([(x,55),(x,104)],(136,95,58),5)
        c.line([(x-2,54),(x+2,54)],(201,154,91),2)
    if lv:
        for i in range(min(lv+1,6)):
            x=44+i*20;y=90-(i%2)*14
            if key=="fungus":
                c.line([(x,y),(x,y-13)],(187,167,119),3)
                ep(c,x,y-14,10,5,(179,156,90),gloss=True,seed=x)
                ep(c,x-3,y-17,3,2,(224,200,136),seed=x)
            elif key=="mine":n["crystal"](c,x,y+8,25+i%2*8,9,0,(92,172,168),x)
            elif key=="armory":
                pp(c,[(x-7,y-14),(x+7,y-14),(x+7,y),(x,y+6),(x-7,y)],(117,134,144),fur=.25,seed=x)
                c.line([(x,y-10),(x,y+2)],(192,192,164),2)
            else:
                c.line([(x,y-21),(x,y+8)],(171,120,62),3)
                ep(c,x,y-19,7,9,(142,85,55),gloss=True,seed=x)
    else:
        c.line([(50,102),(50,45),(95,31),(142,45),(142,102)],(135,99,59),3)
        pp(c,[(75,102),(75,64),(115,64),(115,102)],(63,45,34),fur=.45,seed=9)
    for i in range(lv):
        x=55+i*20;ep(c,x,15,3,2,(213,176,100),gloss=True,seed=i)
    if lv>=3:c.line([(12,59),(33,25),(74,13),(129,13),(163,31),(180,59)],(212,159,87),2)
    return c.result()
def exterior(n,tier):
    orig=source();size=(840,330)
    canvas=Image.new("RGBA",size,(26,20,20,255))
    for suffix in ("sky","mid","ground"):
        key="bg_mine_"+suffix
        if key in orig:canvas.alpha_composite(unpack(orig[key]).resize(size,Image.Resampling.NEAREST))
    C=n["Canvas"];pp=n["pp"];ep=n["ep"];c=C(*size)
    centers=[(420,277,100,150)]
    if tier>=1:centers.extend(((248,280,72,105),(592,280,72,105)))
    if tier>=2:centers.extend(((110,285,60,78),(730,285,60,78)))
    if tier>=3:centers.extend(((320,224,49,136),(520,224,49,136)))
    if tier>=4:centers.append((420,172,55,127))
    for i,(x,y,w,h) in enumerate(centers):
        pp(c,[(x-w,y),(x-w*.72,y-h*.7),(x,y-h),(x+w*.72,y-h*.7),(x+w,y)],(142,96,59),fur=.65,seed=80+i)
        pp(c,[(x-17,y),(x-17,y-24),(x,y-42),(x+17,y-24),(x+17,y)],(43,29,25),fur=.25,seed=i)
        c.line([(x-17,y-24),(x,y-42),(x+17,y-24)],(219,167,91),2)
        if tier:
            for yy in (y-65,y-88):
                if yy>y-h:ep(c,x,yy,7,9,(215,153,75),gloss=True,seed=i)
    canvas.alpha_composite(c.result());return canvas.convert("RGB")
def egg_art(n,kind,cracks):
    C=n["Canvas"];ep=n["ep"];c=C(160,190)
    color={"soil":(171,132,90),"crystal":(86,166,162),"royal":(218,173,73)}[kind]
    ep(c,80,97,52,71,color,gloss=True,fur=.5,seed=12,rim=.18)
    rng=random.Random(44)
    for i in range(50):
        x=rng.randrange(39,122);y=rng.randrange(42,158)
        if ((x-80)/47)**2+((y-97)/65)**2<1:
            v=rng.choice((.70,.82,1.08,1.22));col=tuple(max(0,min(255,int(a*v))) for a in color)
            ep(c,x,y,1+rng.randrange(3),1+rng.randrange(2),col,seed=i,ol=False)
    if kind=="crystal":
        for x,y in ((48,108),(99,64),(92,136)):n["crystal"](c,x,y,11,5,0,(148,215,201),x)
    elif kind=="royal":
        c.line([(49,95),(62,76),(80,85),(98,76),(111,95),(100,111),(60,111),(49,95)],(240,209,127),2)
    patterns=(((80,33),(73,58),(87,75),(76,100)),((35,106),(56,102),(76,100),(99,119),(127,114)),((76,100),(66,125),(83,139),(76,164)))
    for pts in patterns[:cracks]:
        c.line(list(pts),(47,35,27),3)
        c.line([(x+2,y) for x,y in pts],tuple(min(255,v+48) for v in color),1)
    return c.result()
def bake(n,root):
    out=root/"assets/ant_environment";out.mkdir(parents=True,exist_ok=True)
    prev={k:n[k] for k in ("F","PIX","DITH","RAMP_N")}
    try:
        n.update(F=.5,PIX=2,DITH=.55,RAMP_N=5)
        for lv in MAPS:
            im,base=map_art(n,lv);im.save(out/f"map-{lv}.png",optimize=True);base.save(out/f"base-{lv}.png",optimize=True)
        n.update(F=1.,PIX=1,DITH=.2,RAMP_N=9)
        atlas=Image.new("RGBA",(192*6,134*4))
        for i,k in enumerate(ROOMS):
            for lv in range(6):atlas.paste(chamber(n,k,lv),(lv*192,i*134))
        atlas.save(out/"rooms.png",optimize=True)
        for tier in range(5):exterior(n,tier).save(out/f"exterior-{tier}.png",optimize=True)
        for kind in ("soil","crystal","royal"):
            for cracks in range(4):egg_art(n,kind,cracks).save(out/f"egg-{kind}-{cracks}.png",optimize=True)
    finally:n.update(prev)
    print("Baked fifteen original-texture ant campaign maps, 24 chamber states, five anthill exteriors.")
