"""BattleAnts-only enemy artwork. No shared bee sprites are modified or used.

Six distinct movement poses, a strike and a recovery pose; all artwork is
rendered to transparent, cached pixel surfaces in an independent namespace.
"""
import math
import os
import pygame
from functools import lru_cache

# Optional standalone approved resource bundle. Keep all resources independent
# from the original bee faction, including during development.
try:
    import ant_enemy_approved as approved
except ModuleNotFoundError as e:
    if e.name!="ant_enemy_approved":raise
    approved=None

def has_approved(key):return approved is not None and key in approved.ASSETS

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

# Art direction: sculpted burgundy chitin, antique gold, luminous mineral
# accents and broad curved silhouettes. Shapes are painted at native resolution.
def curved(s,c,points,width=1):
    # Catmull-Rom interpolation; pixel-quantized smooth curves.
    p=[points[0]]+list(points)+[points[-1]];out=[]
    for j in range(1,len(p)-2):
        a,b,d,e=p[j-1:j+3]
        for k in range(8):
            t=k/8;t2=t*t;t3=t2*t
            out.append(tuple(.5*((2*b[z])+(-a[z]+d[z])*t+(2*a[z]-5*b[z]+4*d[z]-e[z])*t2+(-a[z]+3*b[z]-3*d[z]+e[z])*t3) for z in (0,1)))
    out.append(points[-1]);line(s,c,out,width)
def carapace(s,x,y,rx,ry,c,angle=0,edge=None):
    oval(s,x,y,rx,ry,c,angle)
    # Layered glossy rim and highlights follow the curvature, not a flat sticker.
    pts=[(x-rx*.82,y-ry*.37),(x-rx*.48,y-ry*.82),(x+rx*.02,y-ry*.93),(x+rx*.53,y-ry*.68)]
    curved(s,tone(c,1.48),pts,2)
    curved(s,tone(c,.57),[(x-rx*.79,y+ry*.36),(x-rx*.28,y+ry*.83),(x+rx*.38,y+ry*.74),(x+rx*.80,y+ry*.22)],2)
    if edge:
        curved(s,tone(edge,.52),[(x-rx*.95,y+ry*.12),(x-rx*.76,y-ry*.55),(x-rx*.15,y-ry*.98),(x+rx*.52,y-ry*.72),(x+rx*.96,y-ry*.05)],4)
        curved(s,edge,[(x-rx*.95,y+ry*.09),(x-rx*.76,y-ry*.58),(x-rx*.15,y-ry*.98),(x+rx*.52,y-ry*.75),(x+rx*.96,y-ry*.07)],2)
        curved(s,tone(edge,1.30),[(x-rx*.73,y-ry*.60),(x-rx*.15,y-ry*.98),(x+rx*.45,y-ry*.79)],1)
    for k in range(7):
        dx=((k*19)%31)/31-.5;dy=((k*13)%23)/23-.5
        s.set_at((round(x+rx*dx),round(y+ry*dy)),tone(c,1.15 if k%3==0 else .86))
def gem(s,x,y,w,h,c):
    pts=[(x,y-h),(x+w,y-h*.33),(x+w*.74,y+h*.54),(x,y+h),(x-w*.77,y+h*.48),(x-w,y-h*.34)]
    polygon(s,INK,pts);polygon(s,tone(c,.65),pts[1:]);polygon(s,tone(c,1.25),[pts[0],pts[1],(x,y),pts[-1]])
    polygon(s,tone(c,.84),[pts[1],pts[2],pts[3],(x,y)])
    polygon(s,tone(c,.47),[pts[3],pts[4],pts[5],(x,y)])
    line(s,tone(c,1.55),[pts[-1],pts[0],pts[1]],1)
    line(s,tone(c,1.10),[pts[0],(x,y),pts[3]],1)
    s.set_at((round(x-w*.25),round(y-h*.42)),tone(c,1.65))
def membrane(s,x,y,t,far,c,long=False):
    # Two tapered translucent wings with segmented veins and a flexing tip.
    flap=math.sin(t+(math.pi if far else 0))
    h=(28 if long else 23)+10*flap;w=(43 if long else 35)-6*flap
    pts=[(x,y),(x-w*.20,y-h*.58),(x-w*.63,y-h),(x-w,y-h*.82),(x-w*.92,y-h*.43),(x-w*.43,y+1),(x,y+3)]
    p=pygame.Surface(s.get_size(),pygame.SRCALPHA)
    polygon(p,(*tone(c,.42),225),pts)
    inside=[(x-1,y-1),(x-w*.23,y-h*.55),(x-w*.64,y-h+2),(x-w+2,y-h*.79),(x-w*.86,y-h*.43),(x-w*.40,y-1)]
    polygon(p,(*mix(c,(238,228,215),.68),155 if far else 205),inside)
    polygon(p,(*mix(c,(255,245,224),.82),115 if far else 170),[inside[1],inside[2],inside[3],(x-w*.52,y-h*.42)])
    vein=(*mix(c,(105,77,104),.48),210)
    curved(p,vein,[(x,y),(x-w*.39,y-h*.38),(x-w*.74,y-h*.72),(x-w*.90,y-h*.79)],1)
    for j in (.33,.59):
        curved(p,vein,[(x-w*j,y-h*j*.70),(x-w*j-.5,y-h*.79),(x-w*j-6,y-h*.89)],1)
    line(p,(*mix(c,(255,251,230),.80),210),inside[1:4],1)
    s.blit(p,(0,0))
def sculpted_leg(s,root,knee,ankle,foot,c,far=False,armored=False):
    pts=[root,knee,ankle,foot]
    for j in range(3):
        a,b=pts[j:j+2]
        w=(5 if armored else 4) if j==0 else 3 if j==1 else 2
        if far:w=max(1,w-1)
        line(s,INK,[a,b],w+3);line(s,tone(c,.73),[a,b],w+1)
        line(s,tone(c,1.30),[(a[0],a[1]-1),(b[0],b[1]-1)],1)
    oval(s,round(knee[0]),round(knee[1]),3 if armored else 2,3 if armored else 2,c,-.4)
    if armored:line(s,tone(c,1.56),[(knee[0]-2,knee[1]-2),(knee[0]+2,knee[1]-2)],1)
def pose(i):
    return i*math.tau/6 if i<6 else (i-8)*math.tau/4 if 8<=i<=11 else (i-12)*math.pi/2 if i>=12 else math.pi/2 if i==6 else math.pi

def insect(key,i,phase):
    body,shell,accent,kind,sx,sy=DESIGNS[key]
    s=pygame.Surface((176,108),pygame.SRCALPHA)
    t=pose(i);strike=i==6;recover=i==7;idle=8<=i<=11;hit=i>=12
    bee=kind in ("bee","runner","guard","shooter","mystic","queen")
    armored=kind in ("guard","sentinel","amber","queen")
    flying=kind in ("shooter","mystic")
    # Compact bees have a broad thorax and rounded abdomen, unlike the long
    # waist and angular body of the terrestrial root creatures.
    x=85+(6 if strike else -3 if recover else -4 if hit else 0)
    y=(66 if bee else 65)-(12 if flying else 0)+round(math.sin(t*2))+(3 if hit else 0)
    a=29 if kind=="queen" else 26 if armored else 21 if kind=="runner" else 25 if bee else 23
    ar=20 if kind=="queen" else 16 if bee else 15
    h=15 if armored else 12
    ax=x-a-5 if bee else x-a-12;hx=x+19 if bee else x+25
    if strike:hx+=5
    gold=(206,151,82)
    if bee:
        membrane(s,x-2,y-9,t,True,shell,kind=="queen")
        membrane(s,x+2,y-11,t+.5,True,shell,kind=="queen")
    def legs(far):
        for j in range(3):
            swing=math.sin(t+j*math.pi+(math.pi if far else 0))*(.16 if idle else .35 if hit else 1)
            root=(x-10+j*10,y+3)
            knee=(root[0]+(-20,0,18)[j]+round(4*swing),y+9)
            fx=x+(-31,-1,30)[j]+round(8*swing)+(4 if far else -3)
            fy=96-(6 if far else 0)-max(0,round(swing*7))
            if flying:
                fy=y+23+round(3*swing);fx-=10;knee=(knee[0]-3,y+10)
            sculpted_leg(s,root,knee,(fx-3,fy-7),(fx+2,fy),tone(shell,.57 if far else .96),far,armored)
    legs(True)
    if not bee:joint(s,[(ax+a-3,y+2),(x-10,y+2)],body,6)
    carapace(s,ax,y-2,a,ar,body,-.17)
    if bee:
        # Curved amber bands and a tapered abdomen; the violet glow is a
        # secondary detail rather than obscuring the recognizable bee colors.
        for j in (-.43,.22):
            xx=ax+round(a*j);rr=ar-2
            pts=[(xx-5,y-rr),(xx+4,y-rr),(xx+9,y-5),(xx+10,y+2),(xx+6,y+rr-3),(xx-3,y+rr),(xx+1,y+1),(xx,y-6)]
            polygon(s,tone(shell,.88),pts)
            curved(s,tone(shell,1.48),pts[:4],2)
            curved(s,tone(shell,.54),pts[3:6],2)
        pts=[(ax-a+1,y-3),(ax-a-14,y+3),(ax-a+1,y+7)]
        polygon(s,INK,pts);polygon(s,tone(gold,.85),[(ax-a,y-1),(ax-a-10,y+3),(ax-a,y+5)])
    else:
        for j in (-.42,.23):
            xx=ax+round(a*j);curved(s,tone(body,.51),[(xx-4,y-ar+2),(xx+4,y-4),(xx+5,y+5),(xx-1,y+ar-4)],2)
            curved(s,tone(shell,1.23),[(xx-2,y-ar+2),(xx+5,y-4),(xx+6,y+4)],1)
    carapace(s,x,y-3,16 if bee else 13,15 if bee else 13,body,-.2)
    carapace(s,hx,y-8+(2 if hit else 0),h,12,body,.18)
    legs(False)
    if bee:membrane(s,x+2,y-12,t,False,shell,kind=="queen")
    # Swept, segmented antennae.
    for j in range(2):
        dy=round(math.sin(t+j)*3);xx=hx-4+j*9
        pts=[(xx,y-17),(xx+1,y-27+dy),(xx+9,y-35+dy),(xx+19,y-34+dy),(xx+25,y-29+dy)]
        curved(s,INK,pts,4);curved(s,tone(body,1.35),pts,2)
        for k in (1,3):s.set_at((pts[k][0],pts[k][1]-1),tone(shell,1.48))
    # Angular brow and bright amethyst eye, proportionate to the head.
    ex=hx+5;ey=y-11
    polygon(s,INK,[(ex-5,ey-4),(ex+6,ey-2),(ex+4,ey+4),(ex-2,ey+3)])
    polygon(s,tone(accent,.70),[(ex-2,ey-2),(ex+4,ey-1),(ex+2,ey+2)])
    line(s,tone(accent,1.45),[(ex-2,ey-2),(ex+2,ey-1)],2)
    for j in (-1,1):
        yy=y-4+j*3;reach=12 if armored else 8
        pts=[(hx+h-2,yy-3),(hx+h+reach-2,yy+j*2),(hx+h+reach,yy+j*5),(hx+h+reach-5,yy+j*9),(hx+h+reach-6,yy+j*4),(hx+h-1,yy+3)]
        polygon(s,INK,pts);polygon(s,tone(gold,.95),pts[:3]+[pts[-1]])
        line(s,tone(gold,1.4),pts[:3],1)
    if armored:
        # Large swept plates with curved brass edges; one continuous shell
        # silhouette instead of separate polygon blocks.
        carapace(s,ax-6,y-9,a-4,ar-4,shell,-.27,gold)
        carapace(s,x-2,y-11,13,9,shell,-.23,gold)
        carapace(s,hx-3,y-17,h-2,5,shell,-.14,gold)
        curved(s,tone(gold,1.4),[(ax-9,y-ar-2),(ax-3,y-10),(ax+3,y-2)],2)
    if kind=="sentinel":
        # Root sentinel: broad mossy carapace and asymmetric bark fins.
        for j in range(3):
            xx=ax-15+j*13;yy=y-14
            pts=[(xx-6,yy),(xx-8,yy-16-j%2*4),(xx+1,yy-23),(xx+8,yy-10),(xx+6,yy)]
            polygon(s,INK,pts);polygon(s,tone(shell,1.08),pts[1:]);line(s,tone(accent,1.20),pts[1:3],2)
    elif kind=="amber":
        gem(s,ax-7,y-10,10,14,accent);gem(s,ax+7,y-9,6,9,accent)
    elif kind=="root":
        for j in range(2):
            xx=ax-9+j*14;yy=y-12
            pts=[(xx,yy+4),(xx-15,yy-12),(xx-10,yy-24),(xx+6,yy-17),(xx+8,yy-7)]
            polygon(s,INK,pts);polygon(s,(90,132,65),pts[1:]);curved(s,(171,197,100),[pts[0],(xx-4,yy-7),pts[2]],2)
    elif kind in ("shooter","mystic"):
        gem(s,ax-6,y-11,10,17,accent)
        if kind=="mystic":
            gem(s,ax+8,y-9,6,12,accent);gem(s,x-4,y-15,5,8,accent)
    elif kind=="mender":
        carapace(s,ax,y-7,17,10,(134,161,146),-.16,gold)
        line(s,(236,248,203),[(ax-5,y-7),(ax+5,y-7)],3);line(s,(236,248,203),[(ax,y-12),(ax,y-2)],3)
        gem(s,x,y-14,6,9,accent)
    elif kind=="queen":
        pts=[(hx-12,y-19),(hx-15,y-32),(hx-5,y-27),(hx,y-43),(hx+5,y-27),(hx+14,y-34),(hx+11,y-19)]
        polygon(s,INK,pts);polygon(s,tone(gold,.75),pts[1:]);line(s,tone(gold,1.48),pts,3);gem(s,hx,y-29,5,8,(231,126,240))
    if bee:
        xx=ax-7;yy=y+3
        curved(s,tone(accent,.50),[(xx-12,yy-2),(xx-3,yy-3),(xx+2,yy+3),(xx-2,yy+8),(xx+8,yy+12)],3)
        curved(s,accent,[(xx-12,yy-2),(xx-3,yy-3),(xx+2,yy+3),(xx-2,yy+8),(xx+8,yy+12)],1)
    return s

def spirit(key,i,phase):
    body,shell,accent,kind,sx,sy=DESIGNS[key]
    s=pygame.Surface((176,108),pygame.SRCALPHA)
    t=pose(i);strike=i==6;hit=i>=12
    cx,cy=88+(5 if strike else -3 if hit else 0),55+round(2*math.sin(t))
    # Every ancient creature gets a distinct body, not the same radial crystal.
    if kind=="wisp":
        # Wisplike, tapered crystal moth with flowing tendrils.
        for j in range(3):
            dy=j*9-9
            pts=[(cx+7,cy+dy),(cx-8,cy+dy+math.sin(t+j)*4),(cx-26,cy+dy+math.sin(t+j+1)*7),(cx-41,cy+dy+math.sin(t+j+2)*8)]
            curved(s,tone(shell,.55),pts,5);curved(s,accent,pts,2)
        for j in (-1,1):
            yy=cy+j*7;h=19+6*math.sin(t+j)
            pts=[(cx-5,yy),(cx-22,yy+j*h),(cx-34,yy+j*(h-5)),(cx-19,yy+j*3)]
            polygon(s,INK,pts);polygon(s,tone(shell,1.25),pts[1:]);line(s,accent,pts[1:3],1)
        carapace(s,cx,cy,20,13,body,-.15)
        gem(s,cx+8,cy,9,14,accent)
    elif kind=="seal":
        # Monumental stone scarab, bronze seal on its shell and plated legs.
        for j in range(3):
            y=cy+8;xx=cx-22+j*20;sw=math.sin(t+j*math.pi)*6
            sculpted_leg(s,(xx,y),(xx-15+j*12,y+13),(xx-20+j*20+sw,92),(xx-15+j*20+sw,96),shell,False,True)
        carapace(s,cx-15,cy,38,25,(83,79,79),-.05,(192,159,86))
        carapace(s,cx+22,cy-3,21,21,shell,.18,(204,171,101))
        for j in (-1,1):
            pts=[(cx+33,cy+j*7),(cx+56,cy+j*17),(cx+65,cy+j*12),(cx+54,cy+j*2)]
            polygon(s,INK,pts);polygon(s,tone(shell,1.17),pts[1:]);line(s,accent,pts[1:3],2)
        gem(s,cx-15,cy-8,15,19,accent)
        for j in range(3):
            xx=cx-36+j*15;curved(s,tone(accent,.64),[(xx,cy-20),(xx+5,cy-8),(xx+4,cy+12)],2)
    elif kind=="origin":
        # Floating organic heart with articulated roots, ribbed shell and
        # a luminous core. The branches curl individually during the attack.
        for j in range(5):
            angle=(j-2)*.55
            xx=cx+math.sin(angle)*29;yy=cy+14+math.cos(angle)*9
            endx=cx+math.sin(angle)*65+5*math.sin(t+j)
            endy=cy+34+math.cos(angle)*9-7*math.sin(t+j)-(9 if strike else 0)
            pts=[(xx,yy),(xx+math.sin(angle)*13,yy+8),(endx,endy),(endx+4,endy-9)]
            curved(s,INK,pts,10);curved(s,tone(shell,.62),pts,7);curved(s,tone(shell,1.3),pts,2)
        carapace(s,cx,cy-5,32,29,body,.0)
        for j in (-1,1):
            carapace(s,cx+j*19,cy-13,15,20,shell,j*.35,(155,93,181))
        gem(s,cx,cy-5,14+(2 if strike else 0),21+phase,accent)
        for j in (-1,1):curved(s,accent,[(cx+j*21,cy-20),(cx+j*14,cy-9),(cx+j*22,cy+6)],2)
    else:
        # Eternal Core: a regal levitating relic with independent crescent
        # shell segments, faceted central crystal and a gold diadem.
        pulse=math.sin(t)
        for j in range(4):
            a=j*math.tau/4+t*.12
            xx=cx+round(math.cos(a)*(39+phase));yy=cy+round(math.sin(a)*27)
            gem(s,xx,yy,7,10,(247,192,109))
        for sign in (-1,1):
            dx=sign*(26+round(4*pulse)+(5 if strike else 0))
            pts=[(cx+dx-sign*5,cy-30),(cx+dx+sign*17,cy-19),(cx+dx+sign*20,cy+5),(cx+dx+sign*7,cy+28),(cx+dx-sign*6,cy+20),(cx+dx+sign*6,cy),(cx+dx-sign*3,cy-17)]
            polygon(s,INK,pts);polygon(s,tone(shell,.65),pts[1:]);polygon(s,tone(shell,1.15),[pts[0],pts[1],pts[2],pts[-1]])
            curved(s,(211,161,91),pts[:4],3)
        gem(s,cx,cy,23,32+phase,accent)
        gem(s,cx,cy,10,17,(255,228,179))
        pts=[(cx-18,cy-32),(cx-23,cy-44),(cx-7,cy-39),(cx,cy-51),(cx+7,cy-39),(cx+23,cy-44),(cx+18,cy-32)]
        polygon(s,INK,pts);line(s,(238,187,101),pts,3);gem(s,cx,cy-40,4,7,(248,194,249))
    return s
def _smooth(v):
    v=max(0.,min(1.,v))
    return v*v*(3.-2.*v)

@lru_cache(maxsize=180)
def _articulated_approved(key,i):
    """Animate only appendages of the approved drawing using a local pixel rig.

    The body and its color palette are retained. The upper appendages bend
    from their attachments and lower legs/roots alternate their swing.
    Authored multi-frame art never goes through this fallback.
    """
    src=approved.original(key,0)
    if i in (0,8):return src
    w,h=src.get_size()
    out=src.copy()
    # Inverse mapping preserves the original pixel colors and alpha and
    # avoids gaps from forward scattering. The central shell never moves.
    out.fill((0,0,0,0))
    sp=pygame.PixelArray(src);dp=pygame.PixelArray(out)
    try:
        if i<6:t=i*math.tau/6;strength=1.
        elif i==6:t=math.pi/2;strength=1.30
        elif i==7:t=math.pi*1.35;strength=.85
        elif i<12:t=(i-8)*math.tau/4;strength=.36
        elif i<15:t=(i-12)*math.tau/3+math.pi/3;strength=.65
        else:t=math.pi*1.65;strength=.52
        floating=key in ("origin","root_wisp")
        winged=key in ("corrupt_queen","corrupt_runner","corrupt_shooter","corrupt_mystic")
        planted=key in ("seal_guardian","amber_sentry","cave_mender","root_worker")
        for y in range(h):
            ny=y/max(1,h-1)
            top=_smooth((.48-ny)/.26)
            lower=_smooth((ny-.63)/.32)
            for x in range(w):
                nx=x/max(1,w-1)
                # Independent motion for each leg group; the foot moves
                # farther than the joint. The abdomen remains anchored.
                leg_phase=t+math.floor(nx*6)*math.pi
                dx=lower*strength*4.5*math.sin(leg_phase)
                dy=lower*strength*3.2*max(0.,math.cos(leg_phase))
                # Antennae bend at their tips, not at their base.
                antenna=top*_smooth((.48-nx)/.30)
                dx+=antenna*strength*3.8*math.sin(t+.5)
                dy+=antenna*strength*2.7*math.cos(t+.7)
                if winged:
                    wing=top*_smooth((nx-.43)/.23)
                    # Wing tip folds toward the attachment, changing the
                    # actual shape and inclination of the membrane.
                    dx+=wing*strength*4.0*math.cos(t)
                    dy+=wing*strength*8.0*math.sin(t)
                elif floating:
                    # Root/wisp appendages curl around a fixed crystalline core.
                    side=_smooth(abs(nx-.5)/.43)
                    dx+=lower*side*strength*5.0*math.sin(t+nx*5)
                    dy+=side*top*strength*3.0*math.cos(t+nx*4)
                    dx+=top*strength*2.5*math.sin(t)
                elif planted:
                    leaf=top*_smooth((nx-.42)/.24)
                    dy+=leaf*strength*3.5*math.sin(t+.9)
                sx=round(x-dx*w/176.);sy=round(y-dy*h/108.)
                if 0<=sx<w and 0<=sy<h:dp[x,y]=sp[sx,sy]
    finally:
        del dp;del sp
    return out

@lru_cache(maxsize=14)
def _atlas(key):
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","ant_enemies",key+".png")
    if not os.path.isfile(path):return None
    try:
        sheet=pygame.image.load(path)
        if pygame.display.get_surface() is not None:sheet=sheet.convert_alpha()
    except (OSError,pygame.error):return None
    w,h=sheet.get_size()
    if w%16 or w<16:return None
    return tuple(sheet.subsurface((j*w//16,0,w//16,h)).copy() for j in range(16))

@lru_cache(maxsize=14)
def _portrait_source(key):
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","ant_portraits",key+".png")
    try:
        # Filesystem PNG only: no BytesIO, base64, or PixelArray in either menu.
        src=pygame.image.load(path)
        if pygame.display.get_surface() is not None:src=src.convert_alpha()
        return src
    except Exception as exc:
        print("BattleAnts portrait unavailable:",key,type(exc).__name__,flush=True)
        src=pygame.Surface((48,36),pygame.SRCALPHA)
        pygame.draw.ellipse(src,(154,107,74),(4,6,40,25),2)
        pygame.draw.line(src,(214,176,112),(16,18),(32,18),2)
        return src

@lru_cache(maxsize=84)
def portrait(key,w,h):
    """Stable thumbnail; never generate animation frames in a menu."""
    # The source was already cropped at build time. Avoid the SDL alpha
    # bounding-rectangle routine and rescaling entirely for known menu sizes.
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","ant_portraits",key+"-"+str(w)+"x"+str(h)+".png")
    try:
        if os.path.isfile(path):return pygame.image.load(path)
    except Exception:pass
    src=_portrait_source(key)
    ratio=min(w/src.get_width(),h/src.get_height())
    return pygame.transform.scale(src,(max(1,int(src.get_width()*ratio)),max(1,int(src.get_height()*ratio))))

@lru_cache(maxsize=256)
def frame(key,i,phase=1):
    frames=_atlas(key)
    if frames:return frames[int(i)%16]
    if __import__("sys").platform=="emscripten":return _portrait_source(key)
    if has_approved(key):
        if len(approved.ASSETS[key])>1:return approved.frame(key,i)
        return _articulated_approved(key,int(i)%16)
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
