"""Hand-authored procedural pixel-art tiles for the Formicaria cross-section.
All surfaces are cached; textures and silhouettes use fixed deterministic seeds.
"""
import random, math
import pygame
import ant_civilization as C
CW,CH=47,37
_CACHE={}
def shade(c,v):return tuple(max(0,min(255,int(a+v))) for a in c[:3])
def rect(s,c,x,y,w,h):pygame.draw.rect(s,c,(int(x),int(y),int(w),int(h)))
def line(s,c,a,b,w=1):pygame.draw.line(s,c,a,b,w)
def poly(s,c,pts):pygame.draw.polygon(s,c,pts)
def ellipse(s,c,x,y,w,h):pygame.draw.ellipse(s,c,(x,y,w,h))
def stone(s,x,y,w,h,base):
    pts=[(x,y+h//3),(x+w//4,y),(x+w*3//4,y+1),(x+w,y+h//3),(x+w-2,y+h-2),(x+w//4,y+h),(x,y+h*2//3)]
    poly(s,shade(base,-36),pts)
    poly(s,base,[(x+1,y+h//3),(x+w//4,y+1),(x+w*3//4,y+2),(x+w-1,y+h//3),(x+w-3,y+h-3),(x+w//4+1,y+h-1)])
    line(s,shade(base,30),(x+w//4+1,y+2),(x+w*3//4-1,y+3))
    line(s,shade(base,-20),(x+w//2,y+h//3),(x+w*3//4,y+h-2))
def tree(s,x,base,scale,seed):
    r=random.Random(seed);h=int(47*scale);w=int(40*scale)
    trunk=(77,65,46);leaf=(70,105,68)
    rect(s,trunk,x-2,base-h//2,5,h//2);rect(s,(124,100,65),x-1,base-h//2,1,h//2)
    for i in range(14):
        px=x+r.randint(-w//2,w//2);py=base-h+r.randint(-5,h//2)
        ww=r.randint(max(4,w//4),max(8,w//2));hh=r.randint(7,15)
        ellipse(s,shade(leaf,r.randint(-11,24)),px-ww//2,py,ww,hh)
    for i in range(16):
        px=x+r.randint(-w//2,w//2);py=base-h+r.randint(0,h//2)
        rect(s,(126,148,83),px,py,2,1)
def background():
    key="landscape"
    if key in _CACHE:return _CACHE[key]
    w,h=C.W*CW,C.H*CH;s=pygame.Surface((w,h));r=random.Random(741)
    ground=3*CH-8
    for y in range(h):
        if y<ground:
            q=y/ground;col=(int(100+85*q),int(154+48*q),int(170+21*q))
        else:
            q=(y-ground)/(h-ground);base=(117-46*q,82-31*q,51-22*q);col=tuple(int(v) for v in base)
        line(s,col,(0,y),(w,y))
    ellipse(s,(235,218,156),625,8,36,36);ellipse(s,(251,231,173),629,11,30,30)
    for j in range(7):
        x=j*129-27
        poly(s,(137,170,155),[(x,ground),(x+50,36+j%3*7),(x+113,ground)])
        poly(s,(119,151,134),[(x+50,36+j%3*7),(x+80,ground),(x+113,ground)])
    for j in range(8):
        x=j*104-25
        poly(s,(97,134,103),[(x,ground),(x+55,58+j%2*9),(x+117,ground)])
    for j in range(5):
        x=22+j*157;y=10+j%2*12
        for dx,dy,ww in ((0,6,40),(11,0,45),(35,8,34)):
            ellipse(s,(194,216,214),x+dx,y+dy,ww,13)
            ellipse(s,(225,236,227),x+dx,y+dy,ww,8)
    for j,x in enumerate((26,95,160,262,469,568,720)):
        tree(s,x,ground-1,.60+(j%3)*.10,60+j)
    # Grassy bank, earth strata, mineral flecks and small roots.
    rect(s,(78,106,56),0,ground-4,w,6)
    for x in range(0,w,3):
        hh=r.randint(2,8);line(s,r.choice(((99,132,61),(153,169,81),(69,102,57))),(x,ground),(x+r.choice((-2,0,2)),ground-hh),2)
    for y in range(ground+10,h,23):
        pts=[(x,y+int(3*math.sin(x/39+y))) for x in range(0,w+8,8)]
        pygame.draw.lines(s,(98-int((y-ground)/13),67-int((y-ground)/18),43),False,pts,2)
    for i in range(5100):
        x=r.randrange(w);y=r.randrange(ground+2,h);c=s.get_at((x,y))
        rect(s,shade(c,r.choice((-13,-9,7,10,16))),x,y,r.choice((1,2,3)),r.choice((1,2)))
    for i in range(24):
        x=r.randrange(4,w-10);y=r.randrange(ground+5,h-10)
        stone(s,x,y,r.randint(5,10),r.randint(3,6),(117,105,85))
    for j,x in enumerate((26,95,160,262,469,568,720)):
        points=[(x,ground),(x+3,ground+10),(x-6,ground+22),(x+1,ground+31+j%3*7)]
        pygame.draw.lines(s,(77,54,38),False,points,2);line(s,(77,54,38),points[2],(x-18,ground+32),1)
    _CACHE[key]=s;return s
def rock_tile(x,y):
    key=("rock",x,y)
    if key in _CACHE:return _CACHE[key]
    s=pygame.Surface((CW,CH),pygame.SRCALPHA);r=random.Random(977+x*71+y*151)
    for i in range(4):
        px=3+(i%2)*18+r.randint(0,3);py=4+(i//2)*14+r.randint(0,2)
        stone(s,px,py,r.randint(14,20),r.randint(12,15),r.choice(((130,128,112),(115,113,102),(144,137,118))))
    _CACHE[key]=s;return s
def cavity(s,r,connections,kind):
    # Connected earthen chambers, not outlined icon slots.
    cx,cy=r.center;x,y=r.topleft
    wall=(76,49,32);rim=(168,112,62);inside=(49,37,29)
    for dx,dy in connections:
        end=(cx+dx*(CW//2+2),cy+dy*(CH//2+2))
        line(s,wall,(cx,cy),end,18);line(s,rim,(cx,cy),end,15);line(s,inside,(cx,cy),end,10)
    if kind=="tunnel":
        ellipse(s,wall,cx-10,cy-9,20,18);ellipse(s,inside,cx-7,cy-6,14,12)
        return
    pygame.draw.rect(s,wall,r.inflate(-2,-2),border_radius=11)
    pygame.draw.rect(s,rim,r.inflate(-4,-4),border_radius=10)
    pygame.draw.rect(s,inside,r.inflate(-8,-8),border_radius=9)
    line(s,(121,84,47),(x+8,y+CH-8),(x+CW-8,y+CH-8),2)
    for dx,dy in connections:
        end=(cx+dx*(CW//2+2),cy+dy*(CH//2+2))
        start=(cx+dx*14,cy+dy*10)
        line(s,inside,start,end,9)
    for dx in (-15,15):
        rect(s,(97,65,39),cx+dx,cy-10,3,20)
        rect(s,(172,118,67),cx+dx,cy-9,1,18)
    line(s,(134,88,48),(cx-12,cy-12),(cx+12,cy-12),2)
def crate(s,x,y,w=10,h=9):
    rect(s,(52,36,25),x,y,w,h);rect(s,(148,104,57),x+1,y+1,w-2,h-2)
    line(s,(203,151,77),(x+1,y+1),(x+w-2,y+1));line(s,(92,60,35),(x+2,y+h-3),(x+w-3,y+2))
def lamp(s,x,y,c):
    rect(s,(91,65,39),x,y-3,1,4);ellipse(s,shade(c,-65),x-4,y,9,7);ellipse(s,c,x-2,y+1,5,4);rect(s,shade(c,36),x,y+1,1,2)
def mushroom(s,x,y,c):
    rect(s,(198,174,124),x-1,y,3,8);ellipse(s,shade(c,-35),x-6,y-5,13,7);ellipse(s,c,x-5,y-6,11,6);rect(s,shade(c,36),x-3,y-5,2,1)
def crystal(s,x,y,c):
    poly(s,shade(c,-35),[(x-5,y),(x-3,y-10),(x+2,y-14),(x+6,y-6),(x+5,y+2)])
    poly(s,c,[(x-3,y),(x-2,y-9),(x+2,y-12),(x+3,y+1)])
    line(s,shade(c,50),(x-1,y-8),(x+1,y-11))
def building(kind,surface):
    key=("building",kind,surface)
    if key in _CACHE:return _CACHE[key]
    s=pygame.Surface((CW,CH),pygame.SRCALPHA);x,y=CW//2,CH//2
    if kind=="tunnel":return s
    if kind=="entrance":
        poly(s,(78,49,31),[(2,31),(6,20),(14,13),(24,9),(35,14),(42,23),(45,32)])
        poly(s,(156,104,59),[(3,29),(9,20),(16,14),(24,11),(34,16),(40,24),(44,30)])
        for a,b in ((10,23),(16,17),(33,20),(36,25)):stone(s,a,b,5,4,(120,105,86))
        ellipse(s,(43,30,24),15,21,19,12)
        line(s,(203,147,78),(13,19),(23,15),2)
    elif surface:
        if kind in ("farm","garden"):
            ellipse(s,(58,66,34),3,21,41,12)
            for dx in (9,23,36):mushroom(s,dx,20,(127,169,92) if kind=="garden" else (196,165,104))
            for a in (5,17,30,41):rect(s,(118,151,77),a,28,2,4)
        elif kind=="quarry":
            ellipse(s,(80,69,55),2,23,43,11)
            for xx,yy,ww,hh in ((4,20,15,12),(15,12,16,15),(29,21,13,10),(28,8,11,11)):
                stone(s,xx,yy,ww,hh,(133,132,118))
            rect(s,(116,83,48),4,31,37,2);crate(s,29,25,12,8)
        elif kind=="residence":
            for dx in (1,23):
                rect(s,(65,44,31),dx+3,17,19,16);rect(s,(165,118,73),dx+4,18,17,14)
                poly(s,(64,78,64),[(dx,18),(dx+12,5),(dx+24,18)])
                poly(s,(111,141,100),[(dx+2,16),(dx+12,8),(dx+22,16)])
                rect(s,(53,39,29),dx+10,24,6,8);rect(s,(243,199,112),dx+5,21,4,4)
        elif kind in ("lab","genetics"):
            col=(102,188,190) if kind=="lab" else (188,116,181)
            rect(s,(75,61,51),4,26,39,7);rect(s,(126,109,91),6,27,35,5)
            ellipse(s,(50,68,66),7,5,33,27);ellipse(s,shade(col,-40),9,7,29,24)
            ellipse(s,col,12,9,23,19);line(s,shade(col,35),(15,11),(22,9),2)
            crystal(s,23,28,col);rect(s,(66,51,41),20,26,8,7)
        elif kind=="nursery":
            poly(s,(91,65,41),[(2,31),(6,15),(15,5),(30,5),(42,17),(45,31)])
            poly(s,(186,146,91),[(4,29),(9,16),(17,7),(28,7),(39,18),(43,30)])
            ellipse(s,(65,47,32),12,16,23,16)
            for xx in (16,23,30):ellipse(s,(234,218,168),xx-3,20,7,11)
        elif kind=="watch":
            rect(s,(64,51,43),11,9,25,24);rect(s,(135,126,101),13,10,21,22)
            for a in (13,22,31):rect(s,(170,157,120),a,5,5,7)
            for a in (14,24,32):line(s,(93,86,72),(a,16),(a+2,16),2)
            rect(s,(43,43,38),20,20,7,12);rect(s,(213,176,91),22,21,2,5)
            line(s,(104,77,47),(35,7),(35,1));poly(s,(176,121,67),[(35,1),(45,4),(35,6)])
        elif kind=="embassy":
            rect(s,(112,86,55),4,30,39,3)
            for dx in (8,21,34):
                rect(s,(177,155,113),dx,12,5,18);rect(s,(232,210,157),dx,13,1,16)
            poly(s,(86,60,38),[(2,12),(23,1),(45,12)])
            poly(s,(189,146,69),[(5,10),(23,3),(42,10)])
            rect(s,(227,192,109),20,5,6,4)
        else:
            rect(s,(67,45,32),5,14,37,19);rect(s,(143,105,66),7,15,33,16)
            for yy in (19,24,29):line(s,(100,70,42),(7,yy),(39,yy))
            poly(s,(53,54,43),[(1,15),(12,4),(34,4),(46,15)])
            poly(s,(109,111,76),[(4,13),(13,6),(33,6),(43,13)])
            for xx in (12,21,30):line(s,(78,79,56),(xx,7),(xx+4,13))
            rect(s,(51,40,30),20,22,8,10)
            if kind=="store":
                crate(s,5,25,11,8);crate(s,31,25,10,8)
            elif kind=="workshop":
                rect(s,(101,99,88),32,0,6,13);rect(s,(168,166,145),33,1,3,9)
                rect(s,(218,137,65),11,22,6,6)
            elif kind=="school":
                rect(s,(199,179,103),11,21,5,5);rect(s,(199,179,103),31,21,5,5)
            else:rect(s,(180,165,120),11,21,6,6)
    else:
        lamp(s,10,10,(236,181,92));lamp(s,36,10,(236,181,92))
        if kind=="farm":
            for dx,dy,c in ((12,20,(177,183,101)),(23,16,(199,156,96)),(34,21,(135,165,89))):mushroom(s,dx,dy,c)
        elif kind=="nursery":
            ellipse(s,(111,83,49),7,21,33,9)
            for dx,dy in ((12,18),(22,15),(32,19)):
                ellipse(s,(127,108,76),dx-4,dy-5,9,14);ellipse(s,(232,214,170),dx-3,dy-4,7,11);rect(s,(252,237,196),dx-1,dy-3,2,4)
        elif kind=="store":
            crate(s,8,18,12,11);crate(s,21,20,16,10);crate(s,15,11,13,9)
        elif kind=="workshop":
            rect(s,(130,91,47),9,22,28,3);rect(s,(108,73,43),12,25,3,5);rect(s,(108,73,43),31,25,3,5)
            poly(s,(137,147,143),[(13,21),(18,15),(30,15),(34,19),(27,21)])
            rect(s,(186,128,66),26,9,3,8);rect(s,(157,163,151),23,9,9,3)
        elif kind in ("lab","genetics"):
            col=(116,210,200) if kind=="lab" else (205,139,203)
            rect(s,(120,88,48),8,25,32,3)
            for dx in (15,31):crystal(s,dx,24,col)
            if kind=="genetics":
                for j in range(5):
                    a=20+int(math.sin(j*1.6)*5);b=26-int(math.sin(j*1.6)*5)
                    line(s,(232,196,216),(a,10+j*3),(b,10+j*3))
        elif kind=="watch":
            poly(s,(111,130,130),[(10,15),(20,13),(20,24),(15,29),(10,24)])
            poly(s,(167,183,171),[(12,16),(18,15),(18,23),(15,26),(12,23)])
            for xx in (27,32,37):line(s,(172,137,83),(xx,12),(xx,28),2)
        elif kind in ("archive","school"):
            for xx in (9,22):rect(s,(115,76,41),xx,12,13,16)
            for xx in (11,15,24,28):rect(s,(181,158,103),xx,14,3,10)
            line(s,(225,185,104),(9,26),(35,26),2)
            if kind=="school":rect(s,(122,166,140),17,8,15,6)
        elif kind=="core":
            rect(s,(113,76,43),9,27,29,3);rect(s,(181,135,63),15,13,18,15)
            poly(s,(242,191,86),[(13,13),(13,7),(18,11),(23,5),(28,11),(33,7),(33,13)])
            rect(s,(108,71,41),19,17,10,9);rect(s,(244,211,119),22,17,3,3)
    _CACHE[key]=s;return s
