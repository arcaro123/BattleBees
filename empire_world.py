"""Native pixel-art assets for Formicaria and the first ten expansion maps.
All scenery is generated once at load time; no external art dependency.
"""
import math,random,os
import pygame
import ant_roster
ANT_COLORS={
"worker":(164,99,51),"guard":(123,91,67),"scout":(211,144,65),"fire":(195,68,35),
"acid":(115,155,64),"shield":(105,125,147),"medic":(184,158,121),"royal":(188,129,50),
"empire_burrower":(127,76,108),"empire_spore":(77,166,171),"empire_guard":(143,102,72),
"empire_runner":(208,131,64),"empire_acid":(110,157,70),"empire_sentinel":(96,128,160),
"empire_depth":(92,88,133),"empire_queen":(195,145,54)}
ANT_COLORS.update({k:v[0][-1] for k,v in ant_roster.NEW.items()})
def mix(a,b,f):return tuple(int(x+(y-x)*f) for x,y in zip(a,b))
def shade(c,f):return tuple(max(0,min(255,int(x*f))) for x in c)
def ant_frames(key):
    col=ANT_COLORS[key];large=key in ("empire_depth","empire_queen","royal");spore=key=="empire_spore"
    size=(120,88) if large else (84,60)
    out=[]
    for i in range(8):
        s=pygame.Surface((60,44) if large else (42,30),pygame.SRCALPHA)
        w,h=s.get_size();cx=w//2;cy=h*3//5
        a=1.35 if large else 1.;pose=0 if i<6 else 2 if i==6 else 4
        def p(x,y):return (int(cx+x*a),int(cy+y*a))
        def poly(c,points):pygame.draw.polygon(s,c,[p(x,y) for x,y in points])
        def line(c,points,width=1):pygame.draw.lines(s,c,False,[p(x,y) for x,y in points],max(1,round(width*a)))
        def ell(c,x,y,ww,hh):pygame.draw.ellipse(s,c,pygame.Rect(*p(x,y),max(1,int(ww*a)),max(1,int(hh*a))))
        dark=(25,22,28);mid=shade(col,.65);lit=shade(col,1.35)
        # Three pairs of legs move in alternate tripod patterns.
        for j in range(3):
            off=round(math.sin(i*math.tau/6+j*math.pi)*3) if i<6 else 0
            x=-7+j*7
            line(dark,[(x,0),(x-3,6),(x-7+off,9)],2)
            line(mid,[(x,0),(x+3,4),(x+6-off,8)],1)
        if spore:
            flap=math.sin(i*math.tau/6)*3
            for sign in (-1,1):
                poly(dark,[(-3,-4),(-15,-13+flap),(-2,-15+flap),(10,-7)])
                poly(lit,[(-3,-5),(-13,-12+flap),(-2,-13+flap),(7,-7)])
        ell(dark,-19,-10,21,17);ell(col,-17,-9,18,14);ell(lit,-15,-8,8,3)
        for t in (0,1):line(mid,[(-11+t*5,-8),(-9+t*5,4)],1)
        ell(dark,-4,-7,14,13);ell(mid,-3,-6,12,11);ell(col,-2,-6,10,6)
        ell(dark,6+pose,-9,14,15);ell(col,7+pose,-8,12,13)
        ell((240,218,122) if not spore else (184,255,242),15+pose,-5,3,3)
        line(dark,[(12+pose,-8),(14+pose,-13),(19+pose,-15)],1)
        line(dark,[(15+pose,-8),(20+pose,-12),(22+pose,-11)],1)
        line(lit,[(17+pose,0),(21+pose,3),(18+pose,5)],1)
        if key in ("guard","shield","empire_guard","empire_sentinel","empire_depth"):
            poly(dark,[(-6,-10),(3,-12),(10,-7),(8,5),(2,9),(-7,4)])
            poly(lit,[(-5,-9),(3,-11),(8,-6),(6,4),(2,7),(-6,3)])
            line(mid,[(2,-10),(2,6)],2)
        if key in ("acid","empire_acid","medic"):
            ell((32,36,32),-16,-11,11,12);ell(lit,-15,-10,9,10)
            ell((220,245,190),-13,-8,4,4)
        if key in ("empire_burrower","empire_depth","empire_sentinel"):
            for j in range(3):
                x=-14+j*6
                poly(lit,[(x-3,-7),(x,-15-j%2*3),(x+4,-8),(x,-5)])
        if key in ("royal","empire_queen"):
            poly((249,211,97),[(7,-9),(5,-16),(10,-13),(13,-19),(17,-13),(21,-16),(19,-9)])
            line((255,235,151),[(7,-9),(19,-9)],1)
            for x in (-12,-5):ell(lit,x,-8,4,4)
        if key in ("scout","empire_runner","fire"):
            line(lit,[(-17,-5),(-12,-7),(-7,-5)],2)
        out.append(pygame.transform.scale(s,size))
    return out

# Assets baked from the original artwork, no Pillow required in the browser.
ART_DIR=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","empire_visuals")
def enemy_frames(key):
    path=os.path.join(ART_DIR,key+".png")
    if not os.path.isfile(path):return ant_frames(key)
    atlas=pygame.image.load(path).convert_alpha()
    w,h=atlas.get_size()
    assert w%8==0,(key,w,h)
    return [atlas.subsurface((i*(w//8),0,w//8,h)).copy() for i in range(8)]

MENU_ART={}
def menu_ant(key,evolved=False,mutation=None):
    mode=mutation if evolved and mutation in ("armor","force","agility") else "evo" if evolved else "base"
    cache=(key,mode)
    if cache not in MENU_ART:
        path=os.path.join(os.path.dirname(ART_DIR),"ant_visuals",key+"__"+mode+".png")
        if os.path.isfile(path):
            atlas=pygame.image.load(path).convert_alpha();w,h=atlas.get_size()
            MENU_ART[cache]=[atlas.subsurface((i*(w//8),0,w//8,h)).copy() for i in range(8)]
        else:MENU_ART[cache]=ant_frames(key)
    return MENU_ART[cache]

PALETTES=(
((24,18,31),(80,43,91),(145,66,167)),  # root
((24,24,29),(89,73,62),(210,155,77)), # tunnel
((15,34,41),(46,92,103),(92,233,218)),# crystals
((15,35,53),(41,86,111),(94,189,220)),# lake
((24,24,41),(63,62,98),(154,146,238)),# guardian
((34,24,28),(100,70,53),(224,157,79)),# gate
((35,26,27),(108,73,52),(235,177,89)),# city
((26,23,34),(92,61,72),(219,115,137)),# factory
((29,27,34),(86,69,67),(212,181,115)),# archive
((29,22,31),(109,71,61),(248,195,102)),# throne
)
def scenery(level):
    """Four aligned layers at 1080×540, with original geometry for each level."""
    i=level-31;dark,stone,light=PALETTES[i];rng=random.Random(3107+i)
    W,H=540,270;floor=196
    sky=pygame.Surface((W,H));mid=pygame.Surface((W,H),pygame.SRCALPHA)
    ground=pygame.Surface((W,H),pygame.SRCALPHA);fg=pygame.Surface((W,H),pygame.SRCALPHA)
    for y in range(H):
        f=min(.45,y/500)
        pygame.draw.line(sky,mix(dark,stone,f),(0,y),(W,y))
    # Broad cavern roof and distant silhouettes, depth kept behind battle units.
    for layer in range(2):
        col=mix(dark,stone,.27+layer*.22)
        pts=[(0,0)]
        for x in range(0,W+36,36):
            y=(34+layer*7)+rng.randint(-18,20)
            pts.extend(((x,y),(x+12,y+rng.randint(10,25))))
        pts.extend(((W,0),(0,0)));pygame.draw.polygon(mid,col,pts)
    for j in range(8):
        x=j*80+rng.randrange(-15,15);y=145+rng.randrange(-24,14)
        pygame.draw.polygon(mid,mix(dark,stone,.24),[(x-20,floor),(x+2,y-45),(x+23,y),(x+38,floor)])
    def crystal(x,y,h,c):
        pygame.draw.polygon(mid,shade(c,.42),[(x-7,y),(x-5,y-h+8),(x+1,y-h),(x+7,y-h+8),(x+9,y)])
        pygame.draw.polygon(mid,c,[(x-4,y),(x-3,y-h+8),(x+1,y-h),(x+2,y)])
        pygame.draw.line(mid,shade(c,1.2),(x+1,y-h),(x+2,y-3),1)
    def arch(x,y,w,h,ornate=False):
        col=mix(dark,stone,.75)
        pygame.draw.rect(mid,shade(col,.6),(x,y+20,w,h-20))
        pygame.draw.rect(mid,col,(x+4,y+12,w-8,h-12))
        pygame.draw.rect(mid,dark,(x+w//4,y+24,w//2,h-24))
        pygame.draw.arc(mid,col,(x+w//4-2,y+7,w//2+4,37),0,math.pi,4)
        pygame.draw.line(mid,light,(x+4,y+13),(x+w-5,y+13),2)
        for xx in (x+5,x+w-8):
            pygame.draw.line(mid,shade(stone,1.2),(xx,y+17),(xx,y+h),2)
        if ornate:
            pygame.draw.polygon(mid,light,[(x+w//2,y-5),(x+w//2+5,y+3),(x+w//2,y+12),(x+w//2-5,y+3)])
    if i==0:
        for j in range(12):
            x=rng.randrange(W);end=rng.randrange(W)
            path=[(x,0),(x+20,50),(end,125),(end+18,185)]
            pygame.draw.lines(mid,(70,40,77),False,path,5)
            pygame.draw.lines(mid,light,False,path,1)
        for x in (100,360,470):crystal(x,184,30,light)
    elif i==1:
        for x in range(20,W,98):
            pygame.draw.line(mid,shade(stone,.6),(x,58),(x,188),8)
            pygame.draw.line(mid,stone,(x+2,58),(x+2,188),3)
            pygame.draw.line(mid,stone,(x,58),(x+45,43),5)
        for x in range(0,W,30):pygame.draw.line(mid,shade(stone,.65),(x,182),(x+26,185),2)
    elif i==2:
        for x in range(8,W,26):
            h=rng.randint(16,65);crystal(x,183,h,mix(stone,light,rng.random()*.7+.25))
    elif i==3:
        pygame.draw.rect(mid,mix(dark,light,.25),(0,142,W,54))
        for j in range(42):
            x=rng.randrange(W);y=rng.randrange(145,195)
            pygame.draw.line(mid,mix(dark,light,.42),(x,y),(x+rng.randint(8,40),y),1)
        for x in range(42,W,85):crystal(x,141,rng.randrange(15,35),light)
        pygame.draw.rect(mid,stone,(0,187,W,7))
    elif i==4:
        arch(205,55,130,137,True)
        for x in (45,120,420,495):crystal(x,191,65,light)
        pygame.draw.circle(mid,light,(270,91),16,2)
    elif i in (5,6):
        for j,x in enumerate(range(8,W,67)):
            h=65+(j*29)%65;arch(x,191-h,59,h,i==5)
            if i==6:
                pygame.draw.rect(mid,shade(stone,.75),(x+10,191-h-12,38,12))
                pygame.draw.rect(mid,light,(x+25,191-h+25,9,5))
        pygame.draw.line(mid,shade(stone,.7),(0,180),(W,180),4)
    elif i==7:
        for x in range(12,W,90):
            pygame.draw.rect(mid,shade(stone,.6),(x,96,60,95))
            pygame.draw.rect(mid,stone,(x+5,101,50,73))
            pygame.draw.circle(mid,light,(x+30,128),15,3)
            pygame.draw.circle(mid,dark,(x+30,128),9)
            pygame.draw.lines(mid,light,False,[(x+30,101),(x+30,75),(x+85,75)],3)
            pygame.draw.line(mid,shade(stone,1.3),(x+7,163),(x+52,163),3)
    elif i==8:
        for x in range(12,W,86):
            pygame.draw.rect(mid,stone,(x,75,72,110))
            pygame.draw.rect(mid,dark,(x+4,79,64,102))
            for y in range(83,176,19):
                pygame.draw.line(mid,stone,(x+4,y+14),(x+68,y+14),2)
                for xx in range(x+7,x+66,9):
                    pygame.draw.rect(mid,mix(stone,light,rng.random()*.7),(xx,y+rng.randint(0,3),5,12))
        arch(234,45,72,146,True)
    else:
        arch(195,34,150,157,True)
        for x in (45,130,410,495):
            arch(x,69,44,124,True)
        for y in (70,100,130,160):
            pygame.draw.line(mid,shade(light,.65),(215,y),(325,y),2)
        pygame.draw.polygon(mid,light,[(258,52),(270,35),(282,52),(278,67),(262,67)])
    # Keep the ground readable and aligned with existing world collision coordinates.
    pygame.draw.rect(ground,shade(stone,.47),(0,floor,W,H-floor))
    pygame.draw.rect(ground,stone,(0,floor,W,5))
    pygame.draw.line(ground,shade(light,.7),(0,floor),(W,floor),1)
    for j in range(180):
        x=rng.randrange(W);y=rng.randrange(floor+6,226);w=rng.randrange(2,9)
        pygame.draw.line(ground,mix(stone,dark,rng.random()),(x,y),(x+w,y),1)
    for x in range(0,W,65):
        pygame.draw.polygon(fg,mix(dark,stone,.35),[(x,0),(x+11,16+rng.randrange(15)),(x+22,0)])
    # Static scenery is composited once: ~2.3 MB per map, not four full-size layers.
    sky.blit(mid,(0,0));sky.blit(ground,(0,0));sky.blit(fg,(0,0))
    blank=pygame.Surface((1,1),pygame.SRCALPHA)
    return (pygame.transform.scale(sky,(1080,540)).convert(),blank,blank,blank)

def fortress(level):
    i=level-31;dark,stone,light=PALETTES[i]
    s=pygame.Surface((78,96),pygame.SRCALPHA)
    # Distinct doorway silhouette, crystal core, and structural elements.
    pygame.draw.polygon(s,dark,[(4,94),(4,36),(17,18),(26,18),(39,3),(52,18),(62,18),(74,36),(74,94)])
    pygame.draw.polygon(s,stone,[(8,92),(8,38),(20,22),(28,22),(39,10),(50,22),(60,22),(70,38),(70,92)])
    for x in (10,59):
        pygame.draw.rect(s,shade(stone,.6),(x,35,10,55))
        pygame.draw.line(s,light,(x+2,38),(x+2,88),1)
    pygame.draw.rect(s,dark,(25,55,28,37))
    pygame.draw.arc(s,light,(24,37,30,38),0,math.pi,2)
    pygame.draw.polygon(s,light,[(32,31),(39,19),(46,31),(39,44)])
    pygame.draw.polygon(s,shade(light,.65),[(39,19),(46,31),(39,44)])
    if i<5:
        for x in (2,69):
            pygame.draw.polygon(s,light,[(x,92),(x+4,65),(x+8,92)])
    else:
        for y in (26,49,71):pygame.draw.line(s,shade(light,.75),(12,y),(66,y),1)
    pygame.draw.rect(s,shade(stone,.6),(1,92,76,4))
    return pygame.transform.scale(s,(156,192))

def install(images):
    for level in range(31,41):
        name="bg_empire_"+str(level)
        map_path=os.path.join(ART_DIR,f"map-{level}.png")
        base_path=os.path.join(ART_DIR,f"base-{level}.png")
        if os.path.isfile(map_path) and os.path.isfile(base_path):
            blank=pygame.Surface((1,1),pygame.SRCALPHA)
            layers=(pygame.image.load(map_path).convert(),blank,blank,blank)
            base=pygame.image.load(base_path).convert_alpha()
        else:
            layers=scenery(level);base=fortress(level)
        for suffix,layer in zip(("_sky","_mid","_ground","_fg"),layers):images[name+suffix]=layer
        images["base_empire_"+str(level)]=base
