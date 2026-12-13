"""BattleAnts-exclusive layered pixel landscapes. Native 540x270 -> 1080x540.
No BattleBees textures or runtime files are replaced.
"""
import math,random
from PIL import Image,ImageDraw,ImageFilter,ImageChops

W,H,F=540,270,194
# sky/deep rock, middle rock, terrain, light, accent, scene
THEMES={
 41:((77,122,151),(78,121,94),(104,91,55),(241,204,120),(193,177,89),"meadow"),
 42:((108,115,126),(119,103,64),(108,73,43),(246,177,83),(207,123,66),"hive"),
 43:((50,39,48),(113,77,48),(91,65,41),(226,168,75),(177,115,61),"walls"),
 44:((55,34,48),(123,77,55),(99,64,49),(246,185,91),(196,114,117),"chambers"),
 45:((31,22,44),(87,49,78),(73,47,63),(230,122,207),(236,179,93),"throne"),
 46:((24,25,43),(65,56,85),(58,48,66),(169,116,227),(147,93,159),"roots"),
 47:((24,48,49),(54,99,70),(55,78,59),(136,218,156),(99,198,177),"forest"),
 48:((26,24,39),(80,65,77),(65,58,66),(227,160,79),(155,111,205),"amber"),
 49:((29,36,53),(71,78,97),(66,66,79),(170,199,238),(116,151,192),"ruin"),
 50:((24,16,42),(79,42,99),(70,44,77),(223,108,235),(159,111,217),"heart"),
 51:((39,31,34),(102,78,60),(92,68,48),(230,172,90),(143,186,172),"mine"),
 52:((19,36,65),(45,69,105),(55,68,91),(107,214,245),(183,112,239),"crystal"),
 53:((31,38,51),(81,87,99),(75,76,80),(237,203,127),(142,192,209),"seal"),
 54:((23,38,41),(53,76,63),(55,73,59),(153,218,132),(111,178,160),"silent"),
 55:((24,23,49),(76,51,102),(66,58,88),(255,202,132),(210,132,235),"eternal"),
}
def mix(a,b,q):return tuple(round(x+(y-x)*q) for x,y in zip(a,b))
def tone(c,k):return tuple(max(0,min(255,round(x*k))) for x in c)
def pts(p):return [(round(x),round(y)) for x,y in p]
def poly(d,p,c):d.polygon(pts(p),fill=c)
def line(d,p,c,w=1):d.line(pts(p),fill=c,width=w)
def curve(p):
    p=[p[0]]+list(p)+[p[-1]];out=[]
    for j in range(1,len(p)-2):
        a,b,c,e=p[j-1:j+3]
        for k in range(6):
            t=k/6
            out.append(tuple(.5*(2*b[z]+(-a[z]+c[z])*t+(2*a[z]-5*b[z]+4*c[z]-e[z])*t*t+(-a[z]+3*b[z]-3*c[z]+e[z])*t*t*t) for z in (0,1)))
    return out+[p[-1]]

def render(lv):
    deep,rock,soil,light,accent,scene=THEMES[lv];r=random.Random(92077+lv)
    im=Image.new("RGB",(W,H));d=ImageDraw.Draw(im)
    exterior=scene in ("meadow","hive")
    def glow(x,y,rx,ry,c,strength=.65):
        # Localized atmosphere, not flat full-screen tint.
        a=Image.new("L",(W,H));ad=ImageDraw.Draw(a)
        ad.ellipse((x-rx,y-ry,x+rx,y+ry),fill=round(255*strength))
        a=a.filter(ImageFilter.GaussianBlur(max(2,round(min(rx,ry)*.48))))
        im.paste(c,(0,0,W,H),a)
    def stone(p,c,detail=1):
        p=pts(p);poly(d,p,tone(c,.56))
        cx=sum(x for x,y in p)/len(p);cy=sum(y for x,y in p)/len(p)
        inner=[(cx+(x-cx)*.90,cy+(y-cy)*.87-1) for x,y in p];poly(d,inner,c)
        if len(p)>3:
            poly(d,[p[0],p[1],(cx,cy),p[-1]],tone(c,1.14))
            poly(d,[p[len(p)//2],p[-2],p[-1],(cx,cy)],tone(c,.81))
        line(d,p[:3],tone(c,1.28))
        if detail:
            mask=Image.new("1",(W,H));md=ImageDraw.Draw(mask);md.polygon(p,fill=1)
            lo=max(0,min(x for x,y in p));hi=min(W-1,max(x for x,y in p));top=max(0,min(y for x,y in p));bottom=min(H-1,max(y for x,y in p))
            if lo<=hi and top<=bottom:
                for _ in range(min(55,max(2,(hi-lo)*(bottom-top)//100))):
                    x=r.randint(lo,hi);y=r.randint(top,bottom)
                    if mask.getpixel((x,y)):
                        d.point((x,y),fill=tone(c,r.choice((.78,.88,1.13,1.25))))
    def boulder(x,y,w,h,c):
        stone([(x-w,y),(x-w*.88,y-h*.47),(x-w*.49,y-h*.87),(x+w*.15,y-h),(x+w*.73,y-h*.64),(x+w,y-h*.17),(x+w*.76,y)],c)
    def crystals(x,y,h,c,scale=1):
        for j in (-1,1,0):
            hh=h*(1 if j==0 else r.uniform(.37,.65));w=max(3,hh*.17)*scale;xx=x+j*h*.26
            p=[(xx-w,y),(xx-w*.89,y-hh*.73),(xx,y-hh),(xx+w,y-hh*.70),(xx+w*.86,y)]
            poly(d,p,tone(c,.37));poly(d,[p[0],p[1],p[2],(xx+1,y)],tone(c,.73))
            poly(d,[p[2],p[3],p[4],(xx+1,y)],tone(c,.52))
            poly(d,[(xx-w*.89,y-hh*.73),p[2],(xx+1,y-hh*.46)],tone(c,1.28))
            line(d,[p[1],p[2],p[3]],tone(c,1.42));line(d,[p[2],(xx+1,y-2)],tone(c,1.10))
            for k in range(3):
                yy=y-r.uniform(.12,.60)*hh;d.point((round(xx-w*.42),round(yy)),fill=tone(c,1.5))
    def root(p,w,c):
        p=curve(p);N=len(p)
        for j in range(N-1):
            q=1-j/N;ww=max(1,round(w*(.12+.88*q)))
            line(d,p[j:j+2],tone(c,.40),ww+3);line(d,p[j:j+2],c,ww)
            line(d,[(x-ww*.23,y-1) for x,y in p[j:j+2]],tone(c,1.30),max(1,ww//4))
            if j%5==0 and ww>4:line(d,[(p[j][0]+2,p[j][1]-2),(p[j][0]+ww*.33,p[j][1]+3)],tone(c,.76))
    def mushrooms(x,y,sc,c):
        for j in range(r.randint(2,5)):
            xx=x+r.randint(-10,10);hh=max(3,round(r.randint(5,13)*sc));ww=max(2,hh//2)
            line(d,[(xx,y),(xx-1,y-hh)],mix(soil,c,.45),max(1,round(sc)))
            d.ellipse((xx-ww,y-hh-ww,xx+ww,y-hh+1),fill=tone(c,.58))
            d.pieslice((xx-ww,y-hh-ww,xx+ww,y-hh+1),180,360,fill=tone(c,1.12))
            d.point((xx-1,y-hh-ww+1),fill=tone(c,1.4))
    def arch(x,y,w,h,c,trim,ornate=False):
        # Deep masonry portal with radial voussoirs and dark recessed opening.
        bottom=y+h;spring=y+w*.47;cx=x+w/2;rad=w/2
        outer=[(x,bottom),(x,spring)]+[(cx+math.cos(a)*rad,spring+math.sin(a)*rad) for a in [math.pi+j*math.pi/16 for j in range(17)]]+[(x+w,bottom)]
        poly(d,outer,tone(c,.5))
        ir=rad*.70
        opening=[(cx-ir,bottom),(cx-ir,spring)]+[(cx+math.cos(a)*ir,spring+math.sin(a)*ir) for a in [math.pi+j*math.pi/16 for j in range(17)]]+[(cx+ir,bottom)]
        poly(d,opening,tone(deep,.56))
        for j in range(12):
            a=math.pi+j*math.pi/12+.018;b=math.pi+(j+1)*math.pi/12-.018
            stone([(cx+math.cos(a)*rad,spring+math.sin(a)*rad),(cx+math.cos(b)*rad,spring+math.sin(b)*rad),(cx+math.cos(b)*ir,spring+math.sin(b)*ir),(cx+math.cos(a)*ir,spring+math.sin(a)*ir)],tone(c,r.uniform(.79,1.14)),0)
        for side in (-1,1):
            xx=cx+side*(rad+ir)/2;ww=rad-ir
            for yy in range(round(spring),round(bottom),13):
                stone([(xx-ww/2,yy),(xx+ww/2,yy),(xx+ww/2,min(bottom,yy+12)),(xx-ww/2,min(bottom,yy+12))],tone(c,r.uniform(.78,1.14)),0)
            line(d,[(cx+side*ir,spring),(cx+side*ir,bottom)],tone(trim,.66),2)
        if ornate:
            d.ellipse((cx-6,y-3,cx+6,y+9),fill=tone(trim,.37));crystals(cx,y+10,12,trim)
    def pillar(x,y,h,c,trim):
        w=19
        stone([(x-w,y),(x-w,y-7),(x+w,y-7),(x+w,y)],tone(c,.9))
        stone([(x-11,y-7),(x-11,y-h+10),(x+11,y-h+10),(x+11,y-7)],c)
        for j in (-6,0,6):line(d,[(x+j,y-h+12),(x+j,y-9)],tone(c,.56 if j==6 else 1.18),2)
        for yy in (y-7,y-h+6):
            stone([(x-17,yy),(x-17,yy-7),(x+17,yy-7),(x+17,yy)],tone(c,1.13))
        line(d,[(x-14,y-h+1),(x+14,y-h+1)],tone(trim,.77),2)
    def honey(x,y,rad,c):
        p=[(x+math.cos(j*math.tau/6)*rad,y+math.sin(j*math.tau/6)*rad) for j in range(6)]
        poly(d,p,tone(c,.54));line(d,p+[p[0]],tone(c,1.14),2)
        poly(d,[(x+(xx-x)*.76,y+(yy-y)*.76) for xx,yy in p],tone(c,.71))
        line(d,p[3:6],tone(c,1.48))
    for y in range(H):
        d.line((0,y,W,y),fill=mix(deep,rock,.45*(y/H)))
    if exterior:
        glow(365,57,116,75,light,.65)
        # Multiple landscape bands and natural distant hills.
        d.ellipse((368,18,402,52),fill=tone(light,1.07))
        for j in range(9):
            x=r.randrange(-30,W);y=r.randrange(30,90)
            c=mix(deep,(230,226,209),.46)
            for k in range(3):d.ellipse((x+k*12,y-r.randrange(5,13),x+k*12+37,y+9),fill=c)
        for i in range(3):
            ridge=[(x,round(116+i*15+13*math.sin(x/(52-i*6)+lv+i)+r.randrange(-4,5))) for x in range(-10,W+20,12)]
            poly(d,ridge+[(W,F),(0,F)],mix(deep,rock,.43+i*.25))
        for x in range(-15,W+20,38):
            y=r.randrange(111,157);line(d,[(x,y+38),(x+3,y)],tone(rock,.57),3)
            for j in range(3):
                d.ellipse((x-14+j*6,y-9+j%2*4,x+14+j*6,y+12),fill=tone(rock,.76+j*.09))
        if scene=="hive":
            for y in range(89,179,21):
                for x in range(302,490,25):
                    honey(x+(y//21%2)*12,y,14,mix(soil,light,.48))
            for x in (318,470):root([(x,67),(x-12,112),(x+8,177)],7,soil)
        else:
            for x in (44,220,425):boulder(x,182,30,22,mix(soil,rock,.36))
    else:
        # A luminous distant passage visible through staggered irregular rock layers.
        glow(270,119,150,95,mix(deep,light,.5),.72)
        glow(99 if lv%2 else 438,133,78,80,accent,.25)
        for layer in range(3):
            c=mix(deep,rock,.25+layer*.22)
            for j in range(10):
                x=j*63-18+r.randint(-22,22);yy=r.randrange(20,105)+layer*13
                p=[(x-60,F-11),(x-56,yy+39),(x-44,yy+18),(x-34,yy-7),(x-18,yy-14),(x-8,yy-34),(x+8,yy-40),(x+25,yy-19),(x+32,yy-13),(x+42,yy+13),(x+55,yy+27),(x+65,F-11)]
                if layer==0 or (j+lv+layer)%3!=0:
                    stone(p,tone(c,r.uniform(.84,1.12)),1)
            if layer<2:glow(270,142,100-layer*15,55,light,.13)
        # Recessed irregular cave apertures, with narrow shafts of ambient light.
        for x,y,h in ((109,85,87),(301,55,118),(456,100,70)):
            if (lv+x)%4==0:continue
            p=[(x-25,y+h),(x-26,y+24),(x-15,y+5),(x+5,y),(x+20,y+19),(x+29,y+h)]
            poly(d,p,mix(deep,light,.18));poly(d,[(x-7,y+6),(x+9,y+10),(x+33,y+h),(x-26,y+h)],mix(deep,light,.24))
            line(d,p[1:5],mix(rock,light,.24),2)
        # Layered floor-side cliffs, leaving the central fight lane clear.
        for x in range(-12,W+32,44):
            boulder(x,190,r.randint(24,46),r.randint(16,54),tone(rock,r.uniform(.65,.94)))
            if scene in ("forest","crystal","roots","silent","mine"):
                for j in range(3):
                    xx=x+r.randint(-18,20);boulder(xx,189-r.randint(8,26),r.randint(5,13),r.randint(5,14),tone(rock,r.uniform(.74,1.13)))
        if scene in ("walls","chambers","throne"):
            for y in range(39,184,22):
                for x in range(-5,W,27):
                    if scene=="walls" or x<155 or x>385:
                        honey(x+(y//22%2)*13,y,15,tone(rock,.83))
            if scene=="walls":
                for x in (28,195,365):arch(x,57,142,131,rock,light,True)
            elif scene=="chambers":
                for x in (35,198,361):arch(x,44,145,145,rock,light,True)
                for x in (157,383):pillar(x,189,140,rock,light)
            else:
                arch(170,24,200,165,rock,accent,True)
                for x in (90,450):pillar(x,189,155,rock,light);crystals(x+25,185,42,accent)
                poly(d,[(228,157),(235,102),(249,113),(270,81),(291,113),(305,102),(312,157)],tone(accent,.52))
                line(d,[(235,102),(249,113),(270,81),(291,113),(305,102)],light,3)
        elif scene in ("amber","ruin","seal","heart","eternal"):
            if scene=="ruin":
                for x in (60,175,365,480):
                    pillar(x,188,r.randint(70,126),rock,accent);boulder(x+23,190,20,19,rock)
                arch(211,77,118,111,tone(rock,.83),accent)
            else:
                arch(161,23,218,165,rock,light,True)
                for x in (63,476):pillar(x,188,142,rock,light)
                for x in (130,409):arch(x-43,78,86,110,tone(rock,.74),accent)
            if scene in ("heart","seal","eternal"):
                cx,cy=270,102
                for rr in (44,39,31):
                    d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),outline=tone(light,.58+rr/150),width=1)
                for j in range(10):
                    a=j*math.tau/10;xx=cx+math.cos(a)*40;yy=cy+math.sin(a)*40
                    line(d,[(cx+math.cos(a)*34,cy+math.sin(a)*34),(xx,yy)],light,2)
                if scene=="seal":
                    d.ellipse((251,83,289,121),fill=tone(rock,.6),outline=light,width=2)
                    poly(d,[(270,87),(283,102),(270,117),(257,102)],tone(light,.85))
                else:crystals(cx,136,68,light,1.1)
            if scene=="amber":
                for x in (82,194,350,455):crystals(x,184,r.randint(22,39),light)
        elif scene=="mine":
            for x in (75,215,365,495):
                pillar(x,190,128,tone(soil,.85),light)
                line(d,[(x-25,74),(x+24,74)],tone(soil,.55),7)
            for x in (80,270,420):
                crystals(x,185,r.randint(14,32),light)
                stone([(x+20,176),(x+44,176),(x+41,187),(x+23,187)],tone(soil,.9))
        # Natural organic roots and moss, different silhouettes per biome.
        if scene in ("roots","forest","silent","crystal","heart","mine"):
            for j,x in enumerate((18,118,239,372,500)):
                yy=r.randrange(72,113);end=x+r.randint(-55,55)
                p=[(x-25,0),(x+17,24),(x+35,yy*.62),(end,yy),(end+r.randint(-13,13),yy+r.randrange(26,64))]
                rc=mix(soil,(99,62,49),.42);root(p,r.randint(13,22),rc)
                root([p[2],(p[2][0]-25,p[2][1]+15),(p[2][0]-41,p[2][1]+39)],5,rc)
                if scene in ("forest","silent","crystal"):
                    for k in range(7):
                        xx=round(p[1][0]+r.randint(-15,16));y=round(p[1][1]+r.randint(-4,13))
                        d.ellipse((xx-4,y-2,xx+3,y+1),fill=tone(light,.48))
                        if k%2==0:line(d,[(xx,y),(xx-2,y+r.randint(5,16))],tone(light,.43))
        if scene in ("forest","silent"):
            for x in (37,124,205,340,422,503):
                mushrooms(x,185,1.5,light);mushrooms(x+13,181,.8,accent)
        else:
            for x in (32,124,218,330,424,512):
                c=light if (x+lv)%3 else accent
                yy=186-r.randint(0,22) if scene=="crystal" else 186
                crystals(x,yy,r.randint(20,48) if scene=="crystal" else r.randint(14,34),c)
                if scene=="crystal":
                    mushrooms(x+18,185,.75,light)
                    crystals(x+17,yy-40,r.randint(8,19),tone(c,.62))
        # Ceiling silhouettes are irregular rock slabs, not evenly spaced triangles.
        for x in range(-12,W+25,36):
            h=r.randint(18,43)
            stone([(x-22,-7),(x+22,-8),(x+25,h*.25),(x+9,h*.72),(x+2,h),(x-6,h*.51),(x-17,h*.45)],tone(rock,r.uniform(.36,.58)),0)
        for j in range(70):
            x=r.randrange(12,W-12);y=r.randrange(28,186)
            if r.random()<.30:d.point((x,y),fill=mix(rock,light,.35))
    # One uninterrupted combat plane at the engine's exact floor anchor.
    # Perspective-lit stone/earth tiles extend to the bottom, with small cracks.
    poly(d,[(0,F-2),(W,F-2),(W,H),(0,H)],tone(soil,.56))
    rows=(F-2,F+7,F+19,F+36,F+59,H+5)
    for j in range(len(rows)-1):
        y0,y1=rows[j:j+2];x=-r.randint(10,45)
        while x<W:
            ww=r.randint(21,51)+j*5
            c=tone(soil,r.uniform(.69,1.19)*(1-.065*j))
            p=[(x,y0),(x+ww-2,y0+r.randint(-1,1)),(x+ww+3,y1-2),(x-3,y1-2)]
            stone(p,c,1);x+=ww
    line(d,[(0,F-1),(W,F-1)],tone(soil,1.17),2)
    for _ in range(330):
        x=r.randrange(W);y=r.randrange(F+2,H)
        c=tone(soil,r.uniform(.55,1.4));line(d,[(x,y),(x+r.randrange(1,5),y)],c)
    for x in (26,172,355,510):
        if exterior:
            for k in range(13):
                xx=x+r.randrange(-15,15);yy=F-3
                line(d,[(xx,yy),(xx+r.randint(-4,4),yy-r.randint(3,10))],tone(rock,r.uniform(.8,1.45)))
        else:
            # Small foreground chips are below feet, never obstacles or floating objects.
            boulder(x,H-2,r.randrange(9,20),r.randrange(7,15),tone(soil,.68))
    # Texture pass uses correlated noise at multiple scales, preserving the
    # hand-shaped forms and palette while breaking up large flat polygons.
    # No blur of the final pixel grid.
    def noise_grid(w,h):
        a=Image.new("L",(w,h));a.putdata([r.randrange(256) for _ in range(w*h)])
        return a.resize((W,H),Image.Resampling.BILINEAR)
    broad=noise_grid(15,9).load();medium=noise_grid(58,30).load();fine=noise_grid(160,84).load()
    px=im.load()
    for y in range(H):
        for x in range(W):
            rr,gg,bb=px[x,y]
            v=max(rr,gg,bb)
            if v<13:continue
            # Preserve the highlights of crystals, gold ornaments and sky.
            mult=1.0 if v<120 else .55
            if exterior and y<95:mult*=.30
            q=((broad[x,y]-128)*.10+(medium[x,y]-128)*.13+(fine[x,y]-128)*.09+r.randrange(-3,4))*mult
            # Wide shafts illuminate the depth without concealing the units.
            if not exterior:
                q+=7*math.exp(-((x-(265+35*math.sin(y*.021+lv)))/110)**2)*max(0,1-y/215)
                q-=8*(abs(x-270)/270)**2
            # Quantized small clusters read as stone grain at 2x.
            q=round(q/2)*2
            px[x,y]=(max(0,min(255,round(rr+q))),max(0,min(255,round(gg+q))),max(0,min(255,round(bb+q*.95))))
    return im.resize((1080,540),Image.Resampling.NEAREST)
