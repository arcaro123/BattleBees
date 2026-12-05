"""Pixel-art specializations: armour, wings, stingers and equipment built on actual frames.
Generate variants on demand to avoid loading all 41 animated sets at startup.
"""
import pygame
from evolution import BRANCHES,active
def sprite_key(key,bid):
    return "ally_"+key+"__"+bid if bid else "ally_"+key
def decorate(im,spec):
    src=im.copy();box=im.get_bounding_rect()
    if not box.width:return src
    c=tuple(spec["color"]);dark=tuple(max(15,int(v*.28)) for v in c);mid=tuple(int(v*.67) for v in c);light=tuple(min(255,int(v*.65+89)) for v in c)
    # Stronger body palette than the pilot, retain original shading and transparent wings.
    tint=tuple(min(255,round(88+v*.65)) for v in c)
    src.fill((*tint,255),special_flags=pygame.BLEND_RGBA_MULT)
    w,h=src.get_size();x,y=box.centerx,round(box.top+box.height*.65)
    r=max(5,min(16,box.height//5));q=max(4,r//2)
    shape=spec["shape"]
    def poly(pts,color=c,width=0):
        pygame.draw.polygon(src,color,[(int(x+a*r),int(y+b*r)) for a,b in pts],width)
    def line(p1,p2,color=light,width=2):
        pygame.draw.line(src,color,(int(x+p1[0]*r),int(y+p1[1]*r)),(int(x+p2[0]*r),int(y+p2[1]*r)),width)
    # Most equipment changes the visible outline of the abdomen, head or wing.
    if shape in ("shield","ward","crest","armor"):
        for dx in (-.85,.18):
            poly([(dx-1,-.8),(dx+.65,-1.15),(dx+1.05,-.3),(dx+.75,.6),(dx-.4,.95),(dx-1,.2)],dark)
            poly([(dx-.78,-.63),(dx+.52,-.94),(dx+.83,-.25),(dx+.56,.45),(dx-.35,.71),(dx-.8,.13)],mid)
            line((dx-.68,-.58),(dx+.49,-.86))
        poly([(.05,-.85),(1.24,-.64),(1.34,.4),(.45,1.24),(-.38,.42)],dark)
        poly([(.12,-.66),(1.08,-.48),(1.13,.34),(.45,.99),(-.19,.33)],c)
        if shape=="ward":line((.45,-.5),(.45,.65));line((.06,.08),(.93,.08))
        elif shape=="crest":line((.0,.07),(1.0,.07));line((.1,.36),(.9,.36))
        else:line((.08,-.53),(.9,-.38));line((.45,-.5),(.45,.72),mid)
    elif shape in ("wing","leaf","bolt"):
        # Draw angular upper wing plates, not an icon pasted over the body.
        poly([(-.6,-.4),(-2.2,-2.05),(-1.3,-2.5),(.5,-1.05),(.25,-.2)],dark)
        poly([(-.7,-.5),(-1.96,-2.02),(-1.28,-2.27),(.29,-1.0),(.07,-.38)],c)
        line((-1.7,-2.02),(-.1,-.6))
        poly([(-.2,-.25),(.2,-1.6),(1.35,-2.15),(1.12,-.85),(.6,.15)],mid)
        line((.25,-1.38),(1.15,-1.95))
        if shape=="bolt":poly([(-.1,-.85),(.8,-.4),(.12,-.1),(.62,.15),(-.3,1),(-.04,.21),(-.58,.01)],light)
        else:line((-1.36,-1.68),(-1.42,-.97),mid)
    elif shape in ("horn","blade","fang","drill","hammer"):
        # Different head/stinger silhouettes; all original sprite frames are retained.
        if shape=="hammer":
            poly([(-1.4,-.7),(-1.9,-1.18),(-1.45,-1.75),(-.3,-1.6),(.2,-1.03),(-.05,-.55)],dark)
            poly([(-1.35,-.84),(-1.64,-1.17),(-1.34,-1.54),(-.38,-1.4),(-.05,-1.03),(-.21,-.74)],c)
            line((-1.32,-1.46),(-.42,-1.31))
            line((-.72,-.78),(.2,.8),mid,4)
        else:
            tip=2.15 if shape in ("blade","drill") else 1.8
            poly([(.25,-.7),(1.22,-.95),(tip,-.45),(1.5,.15),(.8,.55),(.12,.2)],dark)
            poly([(.44,-.54),(1.16,-.74),(tip-.24,-.44),(1.35,.03),(.79,.34),(.3,.12)],c)
            line((.53,-.42),(tip-.3,-.44))
            if shape=="drill":
                for j in range(3):line((.65+j*.35,-.63),(.9+j*.35,.18),mid)
            if shape=="fang":
                poly([(-.15,.42),(.55,.28),(.42,1.3),(.06,.91)],light)
            if shape=="horn":poly([(.52,-.75),(1.05,-1.82),(1.42,-.8),(.95,-.35)],mid)
    elif shape in ("crystal","sun","halo","crown"):
        if shape=="crown":
            poly([(-1.0,-.8),(-1.1,-1.8),(-.55,-1.4),(0,-2.05),(.55,-1.4),(1.1,-1.8),(1.0,-.8)],dark)
            poly([(-.82,-.94),(-.9,-1.54),(-.45,-1.2),(0,-1.78),(.45,-1.2),(.9,-1.54),(.82,-.94)],c)
            line((-.72,-1.02),(.72,-1.02))
        elif shape=="halo":
            pygame.draw.ellipse(src,dark,(x-r*2,y-r*2,4*r,r),3)
            pygame.draw.ellipse(src,c,(x-r*2+2,y-r*2+2,4*r-4,r-4),2)
        else:
            for dx,dy in ((-1,-.6),(-.15,-1.35),(.8,-.55)):
                poly([(dx-.4,dy+.6),(dx-.58,dy-.15),(dx,dy-.94),(dx+.56,dy-.2),(dx+.4,dy+.6)],dark)
                poly([(dx-.27,dy+.43),(dx-.37,dy-.13),(dx,dy-.71),(dx+.35,dy-.17),(dx+.24,dy+.43)],c)
                line((dx,dy-.67),(dx-.04,dy+.36))
    elif shape in ("cannon","resonator","orb"):
        poly([(-1.3,-.7),(.6,-.82),(1.45,-.4),(1.45,.32),(.6,.68),(-1.3,.52)],dark)
        poly([(-1.08,-.52),(.53,-.63),(1.2,-.3),(1.2,.23),(.53,.48),(-1.08,.32)],mid)
        if shape=="orb":
            pygame.draw.circle(src,c,(x+q,y-q),r)
            pygame.draw.circle(src,light,(x+q-2,y-q-3),q)
        else:
            for dx in (-.65,.1,.76):line((dx,-.58),(dx,.44),c,3)
            line((-1.,-.43),(1.1,-.25))
    else:
        # Medic packs and pollen saddles have side bags, straps and a readable cross or seed.
        for dx in (-.85,.7):
            poly([(dx-.48,-.77),(dx+.43,-.77),(dx+.66,.52),(dx-.6,.52)],dark)
            poly([(dx-.31,-.57),(dx+.25,-.57),(dx+.45,.35),(dx-.4,.35)],c)
        line((-.65,-.55),(.82,.43),mid,3)
        if shape=="cross":
            line((-.3,0),(.3,0),light,3);line((0,-.3),(0,.3),light,3)
        else:pygame.draw.circle(src,light,(x,y),q)
    return src
def ensure(images,key,bid):
    k=sprite_key(key,bid)
    if k not in images:
        images[k]=[decorate(im,BRANCHES[key][bid]) for im in images["ally_"+key]]
    return k
def frames(images,key,bid=None):
    return images[ensure(images,key,bid)] if bid else images["ally_"+key]
def icon(images,save,key):
    bid=active(save,key)
    return frames(images,key,bid)[0] if bid else images["beeicon_"+key]
