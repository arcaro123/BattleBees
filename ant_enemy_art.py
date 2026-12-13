"""BattleAnts-only enemy artwork. No shared bee sprites are modified or used.

Six distinct movement poses, a strike and a recovery pose; all artwork is
rendered to transparent, cached pixel surfaces in an independent namespace.
"""
import math
import pygame
from functools import lru_cache

# body, shell, accent, silhouette, relative width, relative height
DESIGNS={
 "corrupt_worker":((119,73,53),(193,139,68),(195,103,238),"bee",1.,1.),
 "corrupt_runner":((125,59,61),(202,95,58),(248,155,205),"runner",.94,.88),
 "corrupt_guard":((91,61,73),(142,109,161),(238,175,102),"guard",1.17,1.05),
 "corrupt_shooter":((89,71,104),(169,116,169),(221,161,246),"shooter",1.,1.),
 "corrupt_mystic":((61,49,92),(123,86,174),(196,151,255),"mystic",1.03,1.05),
 "root_worker":((86,63,48),(153,109,61),(136,201,105),"root",1.04,1.),
 "root_sentinel":((63,76,57),(113,142,85),(181,228,124),"sentinel",1.25,1.18),
 "root_wisp":((51,92,91),(76,158,146),(166,245,210),"wisp",.88,.96),
 "amber_sentry":((106,65,41),(174,115,43),(250,203,104),"amber",1.18,1.08),
 "cave_mender":((64,87,104),(129,173,165),(207,249,211),"mender",.95,1.),
 "corrupt_queen":((75,40,88),(157,81,138),(249,187,94),"queen",1.42,1.3),
 "origin":((49,32,78),(125,69,166),(236,133,250),"origin",1.48,1.4),
 "seal_guardian":((63,72,86),(147,139,111),(247,217,137),"seal",1.40,1.3),
 "eternal_core":((62,38,77),(158,83,124),(255,201,135),"eternal",1.52,1.4),
}
INK=(31,22,32)
def tone(c,k):return tuple(max(0,min(255,round(v*k))) for v in c)
def mix(a,b,q):return tuple(round(x+(y-x)*q) for x,y in zip(a,b))
def polygon(s,c,pts):
    pygame.draw.polygon(s,c,[(round(x),round(y)) for x,y in pts])
def line(s,c,pts,w=1):
    pygame.draw.lines(s,c,False,[(round(x),round(y)) for x,y in pts],w)
def oval(s,x,y,rx,ry,c,angle=0.):
    # Quantized curved chitin shading, warm rim and cool shadow.
    ca,sa=math.cos(angle),math.sin(angle);rad=math.ceil(max(rx,ry)*1.12)
    for yy in range(max(0,int(y-rad)),min(s.get_height(),int(y+rad+1))):
        for xx in range(max(0,int(x-rad)),min(s.get_width(),int(x+rad+1))):
            dx,dy=xx-x,yy-y
            u=(dx*ca+dy*sa)/rx;v=(-dx*sa+dy*ca)/ry;q=u*u+v*v
            if q>1.10:continue
            if q>.95:s.set_at((xx,yy),INK);continue
            z=math.sqrt(max(0,1-q))
            light=max(0,-.36*u-.57*v+.73*z)
            spec=max(0,-.30*u-.48*v+.82*z)**18
            k=round((.37+.79*light+.28*spec)*9)/9
            s.set_at((xx,yy),tone(c,k))
def joint(s,pts,c,w=3):
    line(s,INK,pts,w+2);line(s,tone(c,.87),pts,w)
    line(s,tone(c,1.32),[(x,y-1) for x,y in pts],1)
def shard(s,x,y,w,h,c,lean=0):
    pts=[(x-w,y),(x-w+2,y-h*.65),(x+lean,y-h),(x+w,y-h*.50),(x+w-2,y+2),(x,y+5)]
    polygon(s,INK,pts);polygon(s,tone(c,.70),pts[1:]);polygon(s,tone(c,1.17),[pts[1],pts[2],pts[3],(x,y-2)])
    line(s,tone(c,1.58),pts[1:3]);line(s,tone(c,.45),[(x+lean,y-h),(x,y-2),pts[4]])
def wing(s,x,y,phase,far,c):
    # Articulated wings change shape and angle, not just sprite position.
    flap=math.sin(phase+(math.pi if far else 0))
    h=23+int(10*flap);w=35-int(6*flap)
    pts=[(x,y),(x+5,y-h+5),(x+w-6,y-h),(x+w,y-h+8),(x+w-8,y-h*.45),(x+10,y+3)]
    polygon(s,INK,pts);polygon(s,mix(c,(220,224,234),.46 if far else .65),pts[1:]+[(x+2,y)])
    polygon(s,mix(c,(250,246,227),.83),[pts[1],pts[2],pts[3],(x+10,y-4)])
    line(s,tone(c,.75),[(x+2,y),(x+15,y-h*.55),pts[2]])
    line(s,tone(c,.72),[(x+15,y-h*.55),pts[4]])
    line(s,tone(c,1.45),[pts[1],pts[2],pts[3]])
def plate(s,x,y,w,h,c):
    pts=[(x-w,y+2),(x-w+4,y-h),(x+2,y-h-3),(x+w,y-h*.4),(x+w-2,y+4),(x+1,y+h),(x-w+3,y+h-2)]
    polygon(s,INK,pts);polygon(s,tone(c,.67),pts[1:]);polygon(s,tone(c,1.02),[pts[1],pts[2],pts[3],(x+1,y+1),(x-w+2,y)])
    line(s,tone(c,1.52),pts[1:4],2);line(s,tone(c,.40),pts[4:],2)

def insect(key,i,phase):
    body,shell,accent,kind,sx,sy=DESIGNS[key]
    s=pygame.Surface((176,108),pygame.SRCALPHA)
    t=i*math.tau/6 if i<6 else (i-8)*math.tau/4 if 8<=i<=11 else (i-12)*math.pi/2 if i>=12 else math.pi/2 if i==6 else math.pi
    strike=i==6;recover=i==7;idle=8<=i<=11;hit=i>=12
    bee=kind in ("bee","runner","guard","shooter","mystic","queen")
    floating=kind in ("shooter","mystic","wisp","mender")
    x=85+(6 if strike else -3 if recover else -4 if hit else 0)
    y=61+round(math.sin(t*2))-(7 if floating else 0)+(3 if hit else 0)
    if kind=="runner":y+=4
    a=26 if kind=="queen" else 23 if kind in ("guard","sentinel","amber") else 15 if kind=="runner" else 19
    h=15 if kind=="queen" else 14 if kind in ("guard","sentinel","amber") else 10 if kind=="runner" else 11
    # Paint facing right initially, flip once at the end for enemies.
    ax=x-a-11;hx=x+23+(4 if strike else 0)
    if bee:
        wing(s,x-5,y-10,t,True,shell)
    # Six separate legs and a genuine alternating tripod cycle.
    def legs(far):
        for j in range(3):
            swing=math.sin(t+j*math.pi+(math.pi if far else 0))*(.20 if idle else .35 if hit else 1.)
            root=(x-10+j*10,y+4)
            knee=(root[0]+(-17,0,17)[j]+round(4*swing),y+11)
            fx=x+(-31,0,29)[j]+round(8*swing)+(4 if far else -3)
            fy=94-(6 if far else 0)-max(0,round(swing*7))-(6 if floating else 0)
            if floating:knee=(knee[0]-5,y+13);fx-=8
            joint(s,[root,knee,(fx-3,fy-7),(fx,fy),(fx+3,fy)],tone(body,.66 if far else 1.13),3 if far else 4)
    legs(True)
    joint(s,[(ax+a-2,y+3),(x-8,y+2)],body,6)
    oval(s,ax,y,a,round(a*.73),body,-.2)
    if bee:
        # Broad curved abdominal bands follow the shell, not a global recolor.
        for k in (-.43,.17):
            xx=ax+round(a*k);hh=round(a*.51)
            pts=[(xx-4,y-hh),(xx+4,y-hh+1),(xx+8,y-2),(xx+5,y+hh),(xx-2,y+hh+2),(xx+1,y)]
            polygon(s,tone(shell,.77),pts)
            line(s,tone(shell,1.36),pts[:3],2)
        polygon(s,INK,[(ax-a+2,y+2),(ax-a-12,y+7),(ax-a+3,y+10)])
        polygon(s,tone(shell,1.1),[(ax-a+1,y+3),(ax-a-9,y+7),(ax-a+2,y+8)])
    else:
        for j in range(3):
            xx=ax-a//2+j*a//2
            line(s,tone(shell,.65),[(xx-4,y-11),(xx+3,y-5),(xx-2,y+3),(xx+4,y+11)],2)
    oval(s,x,y-2,12 if kind!="sentinel" else 15,12,body,-.26)
    oval(s,hx,y-7+(2 if hit else -2 if strike else 0),h,round(h*.85),body,.23+(.24 if hit else -.15 if strike else 0))
    legs(False)
    # Two distinct antennae and small readable eye.
    for j in range(2):
        dy=round(math.sin(t+j)*3);xx=hx-4+j*7
        joint(s,[(xx,y-15),(xx+4,y-26+dy),(xx+15,y-30+dy),(xx+20,y-25+dy)],shell,2)
    oval(s,hx+4,y-11,4,4,(43,29,47),0)
    line(s,accent,[(hx+3,y-12),(hx+6,y-13)],2)
    if not floating:
        for j in (-1,1):
            yy=y-4+j*3
            pts=[(hx+h-2,yy-2),(hx+h+8+(4 if strike else 0),yy+j*4),(hx+h+4,yy+j*8),(hx+h,yy+j*3)]
            polygon(s,INK,pts);line(s,tone(shell,1.4),pts[:2],2)
    if bee:wing(s,x-8,y-13,t,False,shell)
    if kind in ("guard","sentinel","amber","queen"):
        for j in range(3):
            xx=ax-a//2+j*a//2
            plate(s,xx,y-8,8,7,shell)
        plate(s,x,y-10,12,7,shell)
        plate(s,hx-3,y-16,9,5,shell)
    if kind in ("sentinel","amber"):
        for j in range(2):
            shard(s,ax-11+j*16,y-12,7,12+j*4,accent)
    elif kind=="root":
        for j in range(2):
            xx=ax-8+j*12
            polygon(s,tone(accent,.68),[(xx,y-7),(xx-11,y-26),(xx+7,y-23),(xx+7,y-12)])
            line(s,tone(accent,1.17),[(xx,y-8),(xx-5,y-22)])
    elif kind in ("shooter","mystic"):
        shard(s,ax,y-7,9,19,accent)
        if kind=="mystic":
            for j in range(2):shard(s,ax-13+j*23,y-8,5,11,accent)
    elif kind=="mender":
        oval(s,ax,y-4,14,9,shell,-.15)
        line(s,accent,[(ax-5,y-4),(ax+5,y-4)],2);line(s,accent,[(ax,y-9),(ax,y+1)],2)
        for j in range(2):shard(s,x-10+j*11,y-10,4,11,accent)
    elif kind=="queen":
        pts=[(hx-10,y-17),(hx-12,y-31),(hx-4,y-26),(hx,y-39),(hx+5,y-26),(hx+12,y-32),(hx+10,y-17)]
        polygon(s,INK,pts);line(s,tone(accent,1.26),pts,3);shard(s,hx,y-21,4,8,(223,120,240))
    if kind in ("bee","runner","guard","shooter","mystic","queen"):
        # Corruption is visible in the shell rather than replacing every color.
        line(s,accent,[(ax-8,y-5),(ax-2,y),(ax-5,y+5),(ax+3,y+8)])
    return s

def spirit(key,i,phase):
    body,shell,accent,kind,sx,sy=DESIGNS[key]
    s=pygame.Surface((176,108),pygame.SRCALPHA)
    t=i*math.tau/6 if i<6 else (i-8)*math.tau/4 if 8<=i<=11 else (i-12)*math.pi/2 if i>=12 else math.pi/2 if i==6 else math.pi
    cx,cy=88+(5 if i==6 else -3 if i==7 or i>=12 else 0),52+round(2*math.sin(t))
    small=kind=="wisp";rad=14 if small else 24
    # Distinct floating crystal beings: curved tendrils, articulated orbiting plates.
    n=3 if small else 6
    for j in range(n):
        angle=j*math.tau/n+t*.24
        r=rad+10+(8 if i==6 else -4 if i>=12 else 0)
        x=cx+math.cos(angle)*r;y=cy+math.sin(angle)*r*.72
        xx=cx+math.cos(angle+.20*math.sin(t+j))*(r+14);yy=cy+math.sin(angle+.20*math.sin(t+j))*(r+14)*.72
        joint(s,[(cx,cy),(x,y),(xx,yy)],shell,4 if small else 6)
        shard(s,round(xx),round(yy),5 if small else 7,9 if small else 13,accent)
    oval(s,cx,cy,rad+4,rad,body,.18)
    for j in range(3 if small else 5):
        a=j*math.tau/(3 if small else 5)+t*.15
        xx=cx+round(math.cos(a)*(rad-4));yy=cy+round(math.sin(a)*(rad-6))
        plate(s,xx,yy,7 if small else 11,6 if small else 9,shell)
    shard(s,cx,cy+rad//2,rad//2,rad+phase,accent)
    if kind=="seal":
        for j in range(4):
            a=j*math.pi/2
            x=cx+round(math.cos(a)*31);y=cy+round(math.sin(a)*23)
            plate(s,x,y,10,7,(174,145,82))
    if kind=="eternal":
        for j in range(4):
            a=j*math.pi/2+t*.18
            x=cx+round(math.cos(a)*34);y=cy+round(math.sin(a)*25)
            shard(s,x,y,6,12,(252,196,105))
    return s

@lru_cache(maxsize=256)
def frame(key,i,phase=1):
    i=int(i)%15;phase=max(1,min(5,int(phase)))
    body,shell,accent,kind,sx,sy=DESIGNS[key]
    s=spirit(key,i,phase) if kind in ("wisp","origin","seal","eternal") else insect(key,i,phase)
    # Fixed atlas canvas gives consistent scale and foot placement across poses.
    return pygame.transform.flip(s,True,False)

def boss_frame(key,i,phase):
    s=frame(key,i,phase);r=s.get_bounding_rect()
    if not r.width:return s
    # Use one native size for bosses; actual ground anchoring remains in ant_battle.
    out=pygame.Surface((230,150),pygame.SRCALPHA)
    source=pygame.transform.scale(s,(230,141))
    out.blit(source,(0,9))
    return out
