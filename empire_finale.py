"""Campaign III–IV data and original layered pixel scenery for Formicaria."""
import math,random
import pygame
import ant_environment
# HP, fortress HP, initial provisions, reward, crystals, spawns, objective
ROWS={
42:(3100,2200,200,440,9,(("corrupt_worker",4,7),("corrupt_runner",18,16),("corrupt_guard",35,24)),"rescue",12),
43:(3500,3600,240,530,10,(("corrupt_guard",5,15),("corrupt_shooter",18,16),("corrupt_runner",30,19)),"siege",3),
44:(3800,2900,260,630,11,(("corrupt_shooter",5,13),("corrupt_mystic",20,22),("corrupt_guard",34,18)),"nodes",3),
45:(4300,2700,270,900,15,(("corrupt_guard",8,22),("corrupt_mystic",30,26)),"boss",3),
46:(4600,3200,280,760,12,(("root_worker",5,10),("root_sentinel",26,22),("root_wisp",40,19)),"alliance",0),
47:(4900,3700,280,850,14,(("root_worker",5,8),("root_wisp",15,15),("root_sentinel",35,23)),"roots",0),
48:(5200,4400,300,970,16,(("root_sentinel",5,18),("root_wisp",20,14),("root_worker",28,13)),"nodes",3),
49:(5600,1,300,1150,18,(("root_worker",4,7),("root_wisp",15,12),("root_sentinel",30,18)),"defend",150),
50:(6200,3500,300,1800,30,(("root_wisp",12,24),("root_sentinel",42,32)),"boss",5),
51:(6500,5300,320,1350,20,(("amber_sentry",9,18),("root_worker",16,13),("root_wisp",35,24)),"nodes",4),
52:(6900,1,330,1600,25,(("amber_sentry",6,22),("cave_mender",19,28),("root_worker",32,14)),"defend",175),
53:(7300,4500,350,2400,40,(("amber_sentry",13,25),("cave_mender",32,32),("root_wisp",43,28)),"boss",3),
54:(7800,5800,360,2800,45,(("amber_sentry",8,22),("cave_mender",26,34),("root_sentinel",40,28)),"roots",0),
55:(8300,5500,380,3600,55,(("amber_sentry",12,27),("root_wisp",28,30),("cave_mender",46,42)),"boss",4),
}
NAMES={
42:("La rebel·lió de les obreres","The workers' rebellion"),
43:("Les muralles del Gran Rusc","The Great Hive walls"),
44:("Les cambres de la reina","The queen's chambers"),
45:("La Reina Corrompuda","The corrupted queen"),
46:("L'arrel de la corrupció","The root of corruption"),
47:("El bosc impossible","The impossible forest"),
48:("El temple de l'ambre negre","The black amber temple"),
49:("L'última resistència","The last stand"),
50:("El Cor de l'Origen","The heart of origin"),
51:("Les galeries oblidades","The forgotten galleries"),
52:("El refugi de cristall","The crystal refuge"),
53:("El Guardià del Segell","The Seal Guardian"),
54:("Les arrels del silenci","The roots of silence"),
55:("El Nucli Etern","The Eternal Core"),
}
def missions():
    return {lv:dict(hp=hp,enemy_hp=ehp,food=food,reward=reward,crystals=crystals,
                    spawns=spawns,objective=objective,goal=goal,name=NAMES[lv])
            for lv,(hp,ehp,food,reward,crystals,spawns,objective,goal) in ROWS.items()}
ENEMIES={
"corrupt_runner":("orchid",180,20,110,18,.9,16),
"corrupt_mystic":("celestial",280,28,44,155,1.8,20),
"root_worker":("resin",210,22,65,21,1.05,19),
"root_sentinel":("obsidian",780,32,33,23,1.5,26),
"root_wisp":("shadow",230,27,83,115,1.5,17),
"corrupt_queen":("queen",4400,48,20,48,1.7,48),
"origin":("obsidian",9400,64,16,68,1.9,62),
"amber_sentry":("guard",510,24,39,24,1.4,25),
"cave_mender":("honey",240,15,37,110,1.6,18),
"seal_guardian":("obsidian",7200,48,20,60,1.7,51),
"eternal_core":("obsidian",9200,54,18,70,1.85,58),
}
BOSSES={45:("corrupt_queen",3,24),50:("origin",5,30),53:("seal_guardian",3,35),55:("eternal_core",4,42)}
PALETTES={
41:((48,69,87),(111,137,86),(211,180,92)),
42:((61,67,81),(105,112,65),(225,170,76)),
43:((49,43,65),(118,78,40),(249,187,78)),
44:((50,31,61),(107,65,66),(217,151,87)),
45:((42,24,58),(112,69,73),(229,152,214)),
46:((25,31,42),(79,56,65),(142,113,216)),
47:((25,54,49),(67,91,67),(116,201,164)),
48:((29,27,43),(83,71,99),(174,123,238)),
49:((34,33,57),(86,72,97),(182,200,244)),
50:((20,16,38),(77,45,91),(226,107,225)),
51:((41,35,28),(107,76,45),(225,170,75)),
52:((23,47,63),(55,91,112),(130,218,228)),
53:((31,37,48),(72,76,89),(217,187,115)),
54:((23,38,33),(61,91,67),(159,219,132)),
55:((24,23,43),(83,58,102),(237,178,132)),
}
_CACHE={}
def scenery(level):
    if level in _CACHE:return _CACHE[level]
    baked=ant_environment.image("map-"+str(level))
    if baked is not None:_CACHE[level]=baked;return baked
    dark,stone,light=PALETTES[level];rng=random.Random(5100+level)
    W,H=540,270;floor=194
    s=pygame.Surface((W,H))
    def shade(c,f):return tuple(max(0,min(255,int(v*f))) for v in c)
    def mix(a,b,f):return tuple(int(x+(y-x)*f) for x,y in zip(a,b))
    for y in range(H):
        pygame.draw.line(s,mix(dark,stone,min(.7,y/270)),(0,y),(W,y))
    def hexagon(x,y,r,c,width=0):
        pygame.draw.polygon(s,c,[(x+round(math.cos(j*math.pi/3)*r),y+round(math.sin(j*math.pi/3)*r)) for j in range(6)],width)
    def crystal(x,y,h):
        pygame.draw.polygon(s,shade(light,.38),[(x-9,y),(x-7,y-h+10),(x,y-h),(x+9,y-h+10),(x+12,y)])
        pygame.draw.polygon(s,light,[(x-4,y),(x-4,y-h+11),(x,y-h),(x+2,y)])
        pygame.draw.line(s,shade(light,1.2),(x,y-h),(x+2,y),1)
    def column(x,y,w,h):
        pygame.draw.rect(s,shade(stone,.55),(x,y,w,h))
        pygame.draw.rect(s,stone,(x+3,y,w-6,h))
        pygame.draw.line(s,shade(light,.65),(x+5,y+5),(x+5,y+h-4),2)
        pygame.draw.rect(s,shade(stone,1.25),(x-4,y,w+8,8))
    # Stage-specific architecture, consistent ground and visual depth.
    if level<=42:
        for j in range(12):
            x=j*49;y=95+rng.randrange(-18,20)
            pygame.draw.polygon(s,shade(stone,.65),[(x-30,floor),(x,y),(x+35,floor)])
        for x in range(30,W,72):
            pygame.draw.rect(s,shade(stone,.58),(x,75,9,119))
            for j in range(4):pygame.draw.circle(s,shade(stone,.85),(x+j*7-10,74+j%2*13),22)
        for j in range(4 if level==41 else 8):
            x=265+j*30-(j%2)*18;y=95+j%3*29
            hexagon(x,y,24,shade(stone,.65));hexagon(x,y,20,shade(light,.65),2)
    elif level<=45:
        for row in range(5):
            for col in range(12):
                x=col*50+(25 if row%2 else 0);y=10+row*40
                hexagon(x,y,29,shade(stone,.65));hexagon(x,y,26,shade(light,.45),2)
                if (row+col)%5==0:hexagon(x,y,15,shade(light,.7))
        for x in range(24,W,105):column(x,45,22,149)
        if level==43:
            pygame.draw.rect(s,shade(stone,.7),(0,115,W,78))
            for x in range(0,W,30):pygame.draw.rect(s,shade(light,.57),(x,109,20,13))
        elif level==44:
            for x in (100,270,440):
                crystal(x,175,72);hexagon(x,110,40,shade(light,.65),2)
        else:
            hexagon(270,105,73,shade(stone,.52));hexagon(270,105,68,light,3)
            for x in (214,326):column(x,55,18,139)
            pygame.draw.polygon(s,light,[(245,100),(242,72),(256,83),(270,65),(284,83),(298,72),(295,100)])
    elif level in (46,47):
        for j in range(16):
            x=rng.randrange(W);end=rng.randrange(W)
            points=[(x,0),(x+12,55),(end,132),(end+18,190)]
            pygame.draw.lines(s,shade(stone,.55),False,points,7 if level==46 else 11)
            pygame.draw.lines(s,shade(light,.52),False,points,2)
        for x in range(32,W,63):crystal(x,185,rng.randrange(18,55))
        if level==47:
            for x in range(15,W,51):
                pygame.draw.ellipse(s,shade(stone,.65),(x-14,55+rng.randrange(30),65,28))
    elif level>=51:
        for x in range(18,W,76):
            column(x,42+(x%3)*7,24,148-(x%3)*7)
            if level==51:hexagon(x+12,101,28,shade(light,.65),2)
            elif level==52:crystal(x+37,186,45+x%60)
            elif level==54:
                pygame.draw.lines(s,shade(light,.65),False,[(x,0),(x+18,57),(x-12,112),(x+30,192)],5)
            elif level==55:
                hexagon(x+12,100,34,shade(light,.6),2);crystal(x+37,186,60+x%50)
            else:pygame.draw.arc(s,light,(x-15,44,86,120),0,math.pi,3)
        for x in (100,270,440):crystal(x,185,46 if level==51 else 74)
        if level in (53,55):
            for r in (35,50,68):hexagon(270,105,r,shade(light,.8),2)
            if level==55:
                for j in range(8):
                    angle=j*math.tau/8
                    pygame.draw.line(s,light,(270,105),(270+int(math.cos(angle)*80),105+int(math.sin(angle)*80)),2)
    else:
        for x in range(25,W,88):column(x,36,23,158)
        for x in (110,270,430):
            hexagon(x,106,43,shade(light,.45),2);crystal(x,174,90 if level==50 else 64)
        if level==50:
            for r in (78,61,45):hexagon(270,104,r,shade(light,.7),2)
            for j in range(6):
                a=j*math.tau/6;end=(270+int(math.cos(a)*90),104+int(math.sin(a)*90))
                pygame.draw.line(s,light,(270,104),end,2)
        elif level==49:
            for x in range(20,W,55):pygame.draw.line(s,shade(light,.7),(x,180),(x+20,180),3)
    pygame.draw.rect(s,shade(stone,.46),(0,floor,W,H-floor))
    pygame.draw.rect(s,stone,(0,floor,W,5))
    for j in range(180):
        x=rng.randrange(W);y=rng.randrange(floor+5,220)
        pygame.draw.line(s,mix(stone,dark,rng.random()),(x,y),(x+rng.randrange(2,9),y))
    _CACHE[level]=pygame.transform.scale(s,(1080,540)).convert()
    return _CACHE[level]

def citadel(level):
    key=("citadel",level)
    if key in _CACHE:return _CACHE[key]
    baked=ant_environment.image("base-"+str(level),True)
    if baked is not None:_CACHE[key]=baked;return baked
    _,stone,light=PALETTES[level]
    s=pygame.Surface((100,125),pygame.SRCALPHA)
    if level<=45:
        for row in range(5):
            for col in range(4):
                x=14+col*24+(8 if row%2 else 0);y=20+row*23
                if row==0 and col in (0,3):continue
                pts=[(x+round(math.cos(j*math.pi/3)*15),y+round(math.sin(j*math.pi/3)*15)) for j in range(6)]
                pygame.draw.polygon(s,(73,44,56),pts);pygame.draw.polygon(s,light,pts,2)
        pygame.draw.rect(s,(29,20,36),(38,84,29,37),border_radius=6)
    else:
        pygame.draw.polygon(s,(42,28,54),[(8,121),(17,49),(50,4),(83,49),(92,121)])
        for r in (29,20,11):
            pygame.draw.polygon(s,light,[(50,40-r),(50+r,40),(50,40+r),(50-r,40)],2)
        pygame.draw.rect(s,stone,(12,116,76,8))
    _CACHE[key]=pygame.transform.scale(s,(170,213))
    return _CACHE[key]

def music(level,phase=0):
    if level==45:return "empire_queen_final" if phase>=3 else "empire_queen"
    if level in (53,55):return "empire_origin_final" if phase>=3 else "empire_origin"
    if level==50:return "empire_origin_final" if phase>=4 else "empire_origin"
    return "empire_rebellion" if level<=45 else "empire_alliance"

_BOSS_ART={}
def boss_frame(key,index,phase,original):
    """Use the same approved boss renderer in all BattleAnts screens."""
    import ant_enemy_art
    if ant_enemy_art.has_approved(key):
        return ant_enemy_art.boss_frame(key,index,phase)
    index%=8;phase=max(1,min(5,phase));cache=(key,index,phase)
    if cache in _BOSS_ART:return _BOSS_ART[cache]
    w,h=(220,155) if key=="corrupt_queen" else (250,185)
    s=pygame.Surface((w//2,h//2),pygame.SRCALPHA)
    cx,cy=s.get_width()//2,s.get_height()//2
    pulse=math.sin(index*math.tau/6)
    col=(205+phase*8,105+phase*12,230)
    dark=(46,23,56);edge=(104,56,132)
    if key=="eternal_core":
        im=pygame.transform.scale(original,(100,72));s.blit(im,im.get_rect(center=(cx,cy)))
        for j in range(8):
            a=j*math.tau/8+index*.08
            x=cx+int(math.cos(a)*(34+phase*2));y=cy+int(math.sin(a)*31)
            pygame.draw.polygon(s,(237,178,132),[(x,y-6),(x+5,y),(x,y+6),(x-5,y)],2)
        pygame.draw.circle(s,(247,222,174),(cx,cy),9+phase*2,3)
    elif key=="seal_guardian":
        im=pygame.transform.scale(original,(100,72));s.blit(im,im.get_rect(center=(cx,cy)))
        for j in range(6):
            angle=j*math.tau/6+index*.06
            x=cx+int(math.cos(angle)*(33+phase*3));y=cy+int(math.sin(angle)*29)
            pygame.draw.polygon(s,(220,185,105),[(x,y-8),(x+6,y),(x,y+8),(x-6,y)],2)
        pygame.draw.circle(s,(235,205,139),(cx,cy),11+phase*2,2)
    elif key=="corrupt_queen":
        im=pygame.transform.scale(original,(95,66))
        s.blit(im,im.get_rect(center=(cx,cy+3)))
        pygame.draw.polygon(s,dark,[(cx-25,cy-17),(cx-24,cy-31),(cx-13,cy-25),(cx,cy-36),(cx+13,cy-25),(cx+24,cy-31),(cx+25,cy-17)])
        pygame.draw.polygon(s,col,[(cx-22,cy-19),(cx-22,cy-28),(cx-12,cy-22),(cx,cy-32),(cx+12,cy-22),(cx+22,cy-28),(cx+22,cy-19)])
        pygame.draw.polygon(s,(250,220,164),[(cx,cy-30),(cx+5,cy-23),(cx,cy-18),(cx-5,cy-23)])
        for j in range(phase):
            x=cx-14+j*14
            pygame.draw.circle(s,col,(x,cy+23),3)
    else:
        # Distinct floating crystalline heart, six animated root arms.
        for j in range(6):
            ang=j*math.tau/6
            r=27+phase*2
            x=cx+int(math.cos(ang)*r);y=cy+int(math.sin(ang)*r*.7)
            x2=cx+int(math.cos(ang+.24*pulse)*(r+23));y2=cy+int(math.sin(ang+.24*pulse)*(r+23)*.73)
            pygame.draw.lines(s,dark,False,[(cx,cy),(x,y),(x2,y2)],8)
            pygame.draw.lines(s,edge,False,[(cx,cy),(x,y),(x2,y2)],5)
            pygame.draw.lines(s,col,False,[(x,y),(x2,y2)],2)
            pygame.draw.polygon(s,col,[(x2,y2-5),(x2+5,y2),(x2,y2+5),(x2-5,y2)])
        r=23+int(pulse*2)
        pts=[(cx+int(math.cos(j*math.pi/3)*r),cy+int(math.sin(j*math.pi/3)*r)) for j in range(6)]
        pygame.draw.polygon(s,dark,pts);pygame.draw.polygon(s,col,pts,3)
        pygame.draw.polygon(s,edge,[(cx,cy-r+5),(cx+r-6,cy),(cx,cy+r-5),(cx-r+6,cy)])
        pygame.draw.polygon(s,(250,218,250),[(cx,cy-12),(cx+10,cy),(cx,cy+12),(cx-10,cy)])
        pygame.draw.circle(s,(255,249,224),(cx,cy),4+phase)
        for j in range(phase):
            ang=j*math.tau/5+index*.1
            pygame.draw.circle(s,col,(cx+int(math.cos(ang)*36),cy+int(math.sin(ang)*29)),3)
    out=pygame.transform.scale(s,(w,h));_BOSS_ART[cache]=out
    return out
