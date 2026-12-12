"""Small, cached pixel-art ability effects. Cosmetic only; simulation is unchanged."""
import math
import pygame
COLORS={
    "resin":(213,153,51),"mark":(218,175,76),"emerald":(89,191,126),
    "shadow":(137,105,182),"alchemy":(192,147,87),"magnetic":(93,163,208),
    "bastion":(161,170,181),"imperial":(235,190,84),"obsidian":(151,99,188),
    "celestial":(179,210,239),
}
def shade(c,v):return tuple(max(0,min(255,round(x*v))) for x in c)
def build(images):
    # Pre-rendered frames, no per-frame texture generation or global random use.
    for key,col in COLORS.items():
        frames=[]
        size=96 if key=="obsidian" else 48
        for i in range(8):
            s=pygame.Surface((size,size),pygame.SRCALPHA)
            cx=cy=size//2;t=i/7;alpha=round(235*(1-t*.88))
            dark=shade(col,.42);light=shade(col,1.42)
            def rgba(c,a=alpha):return (*c,a)
            def hexpts(r,rot=0):
                return [(round(cx+r*math.cos(j*math.pi/3+rot)),round(cy+r*math.sin(j*math.pi/3+rot))) for j in range(6)]
            if key in ("resin","bastion","imperial"):
                r=round(12+8*t)
                pts=hexpts(r)
                pygame.draw.polygon(s,rgba(col,round(46*(1-t))),pts)
                pygame.draw.lines(s,rgba(dark),True,pts,3)
                pygame.draw.lines(s,rgba(light),True,pts,1)
                for j in range(3):
                    a=j*math.tau/3+math.pi*t
                    x=round(cx+r*math.cos(a));y=round(cy+r*math.sin(a))
                    pygame.draw.rect(s,rgba(light),(x-1,y-1,3,3))
            elif key=="mark":
                r=round(18-6*t)
                for j in range(4):
                    a=j*math.pi/2
                    p=(round(cx+r*math.cos(a)),round(cy+r*math.sin(a)))
                    q=(round(cx+(r-6)*math.cos(a)),round(cy+(r-6)*math.sin(a)))
                    pygame.draw.line(s,rgba(light),p,q,2)
                pygame.draw.circle(s,rgba(col), (cx,cy),r,1)
            elif key=="shadow":
                for j in range(6):
                    a=j*math.tau/6+t*.5;r=5+16*t
                    x=round(cx+r*math.cos(a));y=round(cy+r*math.sin(a))
                    pygame.draw.polygon(s,rgba(dark,alpha//2),[(x-5,y),(x,y-3),(x+6,y),(x,y+3)])
                    pygame.draw.line(s,rgba(light),(x-3,y),(x+3,y),1)
            elif key=="obsidian":
                r=round(9+35*t)
                for rad in (r,max(2,r-5)):
                    pygame.draw.ellipse(s,rgba(dark),(cx-rad,cy-rad//2,rad*2,rad),3)
                    pygame.draw.ellipse(s,rgba(light),(cx-rad,cy-rad//2,rad*2,rad),1)
                for j in range(8):
                    a=j*math.tau/8;r2=r-3
                    x=round(cx+r2*math.cos(a));y=round(cy+r2*.5*math.sin(a))
                    pygame.draw.polygon(s,rgba(col),[(x,y-4),(x+3,y),(x,y+3),(x-3,y)])
            elif key=="magnetic":
                for j in range(3):
                    r=round(7+j*5+4*t)
                    pygame.draw.arc(s,rgba(light),(cx-r,cy-r,r*2,r*2),i*.25+j, i*.25+j+2.6,2)
            else:
                for j in range(7):
                    a=j*math.tau/7+.3;r=3+19*t
                    x=round(cx+r*math.cos(a));y=round(cy+r*math.sin(a))
                    h=max(1,4-int(3*t))
                    pygame.draw.polygon(s,rgba(dark),[(x-h-1,y),(x,y-h-2),(x+h+1,y),(x,y+h+2)])
                    pygame.draw.polygon(s,rgba(light),[(x-h,y),(x,y-h),(x+h,y),(x,y+h)])
            frames.append(s)
        images["fx_empire_"+key]=frames
    for key in ("emerald","magnetic","celestial"):
        col=COLORS[key];s=pygame.Surface((28,16),pygame.SRCALPHA)
        if key=="emerald":
            pygame.draw.polygon(s,(32,64,43),[(1,8),(10,2),(22,3),(27,8),(22,13),(10,14)])
            pygame.draw.polygon(s,col,[(4,8),(11,3),(23,4),(25,8),(23,12),(11,13)])
            pygame.draw.line(s,(210,245,190),(11,4),(22,5),2)
        elif key=="magnetic":
            pygame.draw.ellipse(s,(*shade(col,.45),180),(5,1,16,14))
            pygame.draw.ellipse(s,col,(7,2,12,12),2)
            pygame.draw.line(s,(205,229,245),(1,8),(26,8),2)
        else:
            pygame.draw.polygon(s,(*shade(col,.6),150),[(0,8),(10,3),(27,8),(10,13)])
            pygame.draw.line(s,col,(1,8),(25,8),5)
            pygame.draw.line(s,(251,238,191),(8,8),(25,8),2)
        images["proj_empire_"+key]=s

def status(g,u,n):
    if u.hp<=0:return
    screen=n["screen"];x,y=g.tpos(u)
    # Tiny status icons adjacent to the existing health bar, never full-screen glows.
    x,y=round(x),round(y)-max(20,int(u.r))
    indicators=[]
    if getattr(u,"empire_mark",0)>0:indicators.append("mark")
    if getattr(u,"empire_buff",0)>0:indicators.append("alchemy")
    if getattr(u,"empire_resin_visual",0)>0:indicators.append("resin")
    for j,key in enumerate(indicators):
        col=COLORS[key];xx=x+(j-(len(indicators)-1)/2)*12
        if key=="mark":pygame.draw.polygon(screen,col,[(xx,y-4),(xx+4,y),(xx,y+4),(xx-4,y)],1)
        elif key=="alchemy":
            pygame.draw.line(screen,col,(xx-4,y),(xx+4,y),2);pygame.draw.line(screen,col,(xx,y-4),(xx,y+4),2)
        else:
            pts=[(xx+4*math.cos(k*math.pi/3),y+4*math.sin(k*math.pi/3)) for k in range(6)]
            pygame.draw.lines(screen,col,True,pts,1)
