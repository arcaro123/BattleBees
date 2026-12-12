"""Original-renderer Great Hive art baker. Runtime assets are ordinary PNG atlases."""
import math,random
from pathlib import Path
from PIL import Image,ImageDraw
ROOMS=("royal","honey","amber","nursery","lab","embassy","trophy","fortress")
ROOM_SIZE=(144,112)
EXTERIOR_SIZE=(620,330)

def room(n,key,lv):
    C=n["Canvas"];pp=n["pp"];ep=n["ep"];ramp=n["make_ramp"]
    c=C(*ROOM_SIZE);rng=random.Random(310+ROOMS.index(key))
    pts=[(5,56),(34,7),(110,7),(139,56),(110,105),(34,105)]
    wood=(112,75,39);wax=(175,119,51);gold=(213,161,67)
    # Wax arch cross section with recessed, textured living space.
    pp(c,pts,wood,fur=.5,seed=10)
    pp(c,[(9,56),(37,12),(107,12),(135,56),(107,100),(37,100)],wax if lv else (104,83,60),fur=.45,seed=13)
    pp(c,[(20,56),(43,23),(101,23),(124,56),(101,87),(43,87)],(69,45,29) if lv else (49,40,32),fur=.6,seed=15)
    for x in range(34,116,22):
        for y in (28,46,64):
            xx=x+(11 if y==46 else 0)
            if xx>112:continue
            hp=[(xx+7*math.cos(j*math.pi/3),y+7*math.sin(j*math.pi/3)) for j in range(6)]
            c.line(hp+[hp[0]],(102,68,35) if lv else (72,58,43),1)
    pp(c,[(25,75),(119,75),(108,91),(37,91)],(124,84,47) if lv else (75,58,42),fur=.5,seed=18)
    c.line([(30,77),(114,77)],(179,127,62) if lv else (101,78,53),1)
    if not lv:
        # Empty chamber under construction: timber supports and closed doorway.
        for x in (43,101):
            pp(c,[(x-3,35),(x+3,35),(x+3,79),(x-3,79)],wood,fur=.4,seed=x)
        c.line([(41,37),(72,22),(103,37)],(137,97,54),2)
        pp(c,[(61,76),(61,48),(72,39),(83,48),(83,76)],(37,29,25))
        return c.result()
    def box(x,y,w,h,base):
        pp(c,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],base,fur=.35,seed=x+y)
        c.line([(x+2,y+2),(x+w-2,y+2)],(205,155,81),1)
    def jar(x,y,color):
        ep(c,x,y,9,12,color,gloss=True,seed=x)
        ep(c,x,y-10,6,2,(139,94,47),seed=x)
        c.line([(x-3,y-11),(x+3,y-11)],(221,174,88),1)
    def gem(x,y,color):
        n["crystal"](c,x,y,18,8,2,color,x)
    if key=="royal":
        box(47,54,50,24,(128,82,40));box(54,34,36,39,(158,102,47))
        pp(c,[(52,38),(53,27),(65,33),(72,20),(79,33),(91,27),(92,38)],gold,fur=.2,seed=8)
        ep(c,72,48,13,16,(140,57,38),gloss=True,seed=44)
        ep(c,72,35,3,4,(238,192,87),gloss=True,seed=10)
    elif key=="honey":
        for i in range(min(5,lv+1)):
            x=42+i*15;y=68-(i%2)*13
            jar(x,y,(205,145,36))
        box(35,77,76,5,(120,78,39))
    elif key=="amber":
        for i in range(lv+1):
            x=37+i*13;y=78-(i%2)*9
            gem(x,y,(213,135,53))
        for x in (47,99):c.line([(x-8,43),(x+8,63)],(173,145,104),2)
    elif key=="nursery":
        for i in range(1+min(4,lv)):
            x=39+i*16
            ep(c,x,72-(i%2)*12,10,7,(156,104,48),seed=x)
            ep(c,x,63-(i%2)*12,5,11,(223,206,165),fur=.1,seed=x,gloss=True)
    elif key=="lab":
        box(39,70,66,8,(116,76,39))
        for x,col in ((48,(119,165,84)),(72,(139,91,166)),(96,(76,147,175))):
            jar(x,59,col);c.line([(x,48),(x,38),(x+8,38)],(162,122,69),2)
        gem(72,38,(152,195,191))
    elif key=="embassy":
        box(38,69,68,9,(133,91,42))
        for x,col in ((45,(153,107,51)),(98,(142,79,59))):
            c.line([(x,32),(x,70)],(163,119,68),2)
            pp(c,[(x,32),(x+(-1 if x>72 else 1)*20,37),(x+(-1 if x>72 else 1)*17,53),(x,48)],col,fur=.25,seed=x)
        ep(c,72,62,11,6,(194,156,79),gloss=True,seed=3)
    elif key=="trophy":
        for i in range(min(4,lv)):
            x=41+i*20
            box(x-6,70,12,8,(126,83,40))
            ep(c,x,60,8,9,(161,130,70),gloss=True,seed=x)
            c.line([(x-6,55),(x-10,49)],(202,160,79),2)
            c.line([(x+6,55),(x+10,49)],(202,160,79),2)
    else:
        for x in (43,100):
            box(x-8,43,16,36,(116,112,105))
            for y in (52,62,72):c.line([(x-7,y),(x+7,y)],(65,62,59),1)
        pp(c,[(57,44),(87,44),(87,64),(72,78),(57,64)],(114,113,102),fur=.35,seed=8)
        pp(c,[(61,48),(83,48),(83,63),(72,73),(61,63)],(185,139,61),fur=.2,seed=9)
    # Real expansion details: stronger ribs, lighting and polished gold edging.
    for i in range(lv):
        x=44+i*14
        ep(c,x,13,3,2,(221,165,68),gloss=True,seed=i)
    if lv>=3:
        for x in (28,116):
            pp(c,[(x-4,56),(x,47),(x+4,56),(x,65)],gold,fur=.1,seed=x)
    if lv==5:
        c.line([(12,56),(38,15),(106,15),(132,56)],(235,188,100),2)
        c.line([(12,56),(38,97),(106,97),(132,56)],(194,143,69),2)
    return c.result()

def exterior(n,tier):
    C=n["Canvas"];pp=n["pp"];ep=n["ep"]
    c=C(*EXTERIOR_SIZE);rng=random.Random(122)
    n["vgrad_dither"](c,0,290,(83,99,104),(169,141,83))
    n["fill_rect"](c,290,330,(95,84,43))
    for j in range(12):
        x=j*59;y=208-rng.randrange(35,87)
        pp(c,[(x-49,286),(x,y),(x+47,286)],(87,104,69),ol=False,fur=.3,seed=j)
    for x in (23,585):
        pp(c,[(x-15,295),(x-6,5),(x+21,0),(x+18,295)],(103,75,43),fur=.65,seed=x)
        c.line([(x,30),(x+3,275)],(58,48,29),3)
    # Original skep silhouette grows into a connected wax citadel.
    centers=[(310,278,75+10*tier,154+12*tier)]
    if tier>=1:centers.extend(((192,283,48,105),(428,283,48,105)))
    if tier>=2:centers.extend(((105,287,36,85),(515,287,36,85)))
    if tier>=3:centers.extend(((232,235,37,156),(388,235,37,156)))
    if tier>=4:centers.extend(((310,170,42,128),))
    for idx,(x,bottom,w,h) in enumerate(centers):
        for j in range(9,-1,-1):
            q=j/10;rx=w*math.sqrt(max(.08,1-q*q*.95));y=bottom-j*h/10
            ep(c,x,y,rx,h/13,(193-7*(j%2),143-7*(j%2),65),fur=.52,seed=idx*20+j,rim=.15)
        door=[(x-13,bottom),(x-13,bottom-19),(x-7,bottom-29),(x+7,bottom-29),(x+13,bottom-19),(x+13,bottom)]
        pp(c,door,(47,31,21),fur=.2,seed=idx)
        c.line([(x-12,bottom-19),(x-7,bottom-28),(x+7,bottom-28),(x+12,bottom-19)],(231,177,76),2)
        if tier>=2:
            for yy in (bottom-47,bottom-71):
                ep(c,x,yy,7,9,(113,69,31),seed=idx)
                ep(c,x,yy,4,6,(229,170,68),gloss=True,seed=idx)
    # Connections and fortified access platforms.
    if tier:
        for x0,x1,y in ((191,310,241),(310,429,241)):
            pp(c,[(x0,y),(x1,y),(x1,y+13),(x0,y+13)],(149,100,44),fur=.55,seed=x0)
            c.line([(x0,y),(x1,y)],(216,166,78),2)
    if tier>=2:
        for x in (75,545):
            pp(c,[(x-11,296),(x-11,221),(x+11,221),(x+11,296)],(127,91,53),fur=.55,seed=x)
            pp(c,[(x-16,224),(x,200),(x+16,224)],(184,134,59),fur=.4,seed=x)
    if tier>=4:
        pp(c,[(287,58),(282,30),(300,42),(310,18),(320,42),(338,30),(333,58)],(220,169,66),fur=.15,seed=44)
        ep(c,310,44,5,8,(169,66,48),gloss=True,seed=4)
    for i in range(55):
        x=rng.randrange(620);y=rng.randrange(292,329)
        ep(c,x,y,rng.randrange(2,7),2,(111,99,53),fur=.3,seed=i,ol=False)
    return c.result().convert("RGB")

def bake(n,root):
    out=root/"assets/great_hive";out.mkdir(parents=True,exist_ok=True)
    prev={k:n[k] for k in ("F","PIX","DITH","RAMP_N")}
    try:
        n.update(F=1.,PIX=1,DITH=.2,RAMP_N=9)
        atlas=Image.new("RGBA",(ROOM_SIZE[0]*6,ROOM_SIZE[1]*8))
        for i,key in enumerate(ROOMS):
            for lv in range(6):atlas.paste(room(n,key,lv),(lv*ROOM_SIZE[0],i*ROOM_SIZE[1]))
        atlas.save(out/"rooms.png",optimize=True)
        for tier in range(5):exterior(n,tier).save(out/f"exterior-{tier}.png",optimize=True)
    finally:n.update(prev)
    print("Great Hive: 48 textured chamber states and 5 exterior tiers baked.",flush=True)
