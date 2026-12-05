"""Full evolved bee artwork, drawn at 3x before fitting the native animation frame.

Reuses the original anatomical drawing engine (not the finished sprites).
Every branch changes body geometry, segment pigments, wings and material.
No post-render symbols, sticker equipment or opaque polygons pasted on sprites.
"""
import math
from evolution import BRANCHES

def mix(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(a[:3],b[:3]))
def shade(c,k):
    return tuple(max(0,min(255,round(v*k))) for v in c[:3])
# Shape families represent actual materials, not loose equipment.
ARMOR={"shield","ward","crest","armor","hammer","horn","crown"}
CRYSTAL={"crystal","orb","sun","halo"}
WING={"wing","leaf","bolt"}
TOOLS={"cannon","resonator","drill"}
FANG={"blade","fang"}
SUPPORT={"pouch","cross"}

def shell(n,accent,shape,base):
    """The thorax itself is rendered as a curved, articulated shell.
    Segment seams follow the curved surface and keep the original silhouette.
    """
    def draw(c,x,y,rx,ry,frame):
        pts=n["ell_pts"](x,y,rx,ry,0,64)
        color=mix(base,accent,.7)
        ramp=n["make_ramp"](color)
        rim=n["OLC"](ramp,.65)
        if shape in ARMOR:
            count=3;depth=.13;shine=.20
        elif shape in CRYSTAL:
            count=3;depth=.19;shine=.30
        elif shape in TOOLS:
            count=2;depth=.17;shine=.25
        elif shape in WING:
            count=2;depth=.10;shine=.16
        elif shape in SUPPORT:
            count=2;depth=.09;shine=.13
        else:
            count=2;depth=.12;shine=.18
        light=n["LIGHT"]
        def pixel(xx,yy,px,py):
            u=(xx-x)/rx;v=(yy-y)/ry
            z=math.sqrt(max(0,1-u*u-v*v))
            lam=u*light[0]+v*light[1]+z*light[2]
            # Curved transverse seams along the shell's natural contour.
            segment=(u+.13*(v+.1)**2+1)*count*.5
            edge=segment-math.floor(segment)
            bevel=min(edge,1-edge)
            tone=.25+.68*max(0,lam)-.18*(u*u+v*v)**3
            if bevel<.045:tone-=depth+.17
            elif bevel<.105:tone+=shine
            if shape in CRYSTAL:
                # Broad facets are cut into the same thorax surface.
                facet=math.floor((u+.32*v)*3)+math.floor((v-.12*u)*2)
                tone+=(.055 if facet%2 else -.045)
                if z>.65 and lam>.84:tone+=.12
            if shape in SUPPORT:
                tone+=(n["h2"](px,py,11)-.5)*.10
            return n["pick"](ramp,tone,px,py,.08)
        c.paint(pts,pixel,rim)
    return draw

def profile(n,key,bid):
    src=n["BEES"][key];spec=BRANCHES[key][bid]
    sp=dict(src)
    shape=spec["shape"];accent=tuple(spec["color"])
    x0,x1,cy,hw=src["abd"]
    tx,ty,rx,ry=src["thx"]
    hx,hy,hrx,hry=src["head"]
    # Preserve the species' characteristic proportions and markings.
    # Evolution changes the anatomy rather than decorating a low-res image.
    if shape in ARMOR:
        hw*=1.09;rx*=1.13;ry*=1.08
        sp.update(n_tail=2.05,n_head=2.65,peak=.58,fur_abd=.13,gloss=True,grooves=8.5,stinger=src.get("stinger",True))
        blend=.42
    elif shape in WING:
        hw*=.87;x0-=1;rx*=.92;ry*=.93
        sp.update(n_tail=1.5,peak=.64,tilt=-.10,wing_len=src.get("wing_len",32)*1.10,wing_w=src.get("wing_w",10)*1.12,gloss=True,grooves=8)
        blend=.49
    elif shape in CRYSTAL:
        hw*=1.01;rx*=1.04;ry*=1.04
        sp.update(gloss=True,fur_abd=.08,grooves=9.5,n_tail=1.85)
        blend=.72
    elif shape in TOOLS:
        hw*=1.08;rx*=1.10;ry*=1.02
        sp.update(gloss=True,grooves=7,n_tail=2.1,peak=.55)
        blend=.64
    elif shape in FANG:
        hw*=.91;x0-=1;rx*=.97
        sp.update(n_tail=1.45,peak=.66,tilt=-.16,gloss=True,grooves=9)
        blend=.50
    else:
        hw*=1.05;rx*=1.04;ry*=1.07
        sp.update(fur_abd=.35,grooves=9,n_tail=2.0)
        blend=.46
    # Wider shell remains behind the original black compound eye and legs.
    sp["abd"]=(x0,x1,cy,hw)
    sp["thx"]=(tx,ty,rx,ry)
    sp["head"]=(hx,hy,hrx*1.03,hry*1.02)
    sp["abd_col"]=mix(src["abd_col"],accent,blend)
    sp["head_col"]=mix(src["head_col"],(39,35,42),.50)
    sp["eye_col"]=(31,27,36)
    bands=src.get("bands",[])
    if bands:
        sp["bands"]=[(bx,bw,mix(bc,shade(accent,.42) if max(bc)<105 else accent,.30 if max(bc)<105 else .58)) for bx,bw,bc in bands]
    else:
        L=x1-x0
        sp["bands"]=[(x0+L*f,L*.065,shade(accent,.45)) for f in (.30,.54,.77)]
    sp["thx_col"]=mix(src["thx_col"],accent,.65)
    sp["fuzz_thx"]=False
    sp["tufts_abd"]=False
    sp["evolved_shell"]=shell(n,accent,shape,src["thx_col"])
    # Remove the old external accessories from evolved forms. The redesign
    # expresses the ability through material, body and wings instead.
    for field in ("extra","tail","pollen","ol"):
        sp.pop(field,None)
    wing=src.get("wing_fill",(212,226,238,96))
    fill=mix(wing,accent,.32)
    sp["wing_fill"]=(*fill, min(160,max(108,wing[3]+12)))
    sp["wing_edge"]=(*mix(src.get("wing_edge",(96,112,134)),accent,.46),225)
    # Contrasting, integrated wing pigmentation makes the branches readable.
    if shape in CRYSTAL:sp["wing_len"]=src.get("wing_len",32)*1.05
    if shape=="crown":
        sp["head_col"]=mix(src["head_col"],accent,.22)
        sp["thx"]=(tx,ty,rx*1.04,ry*1.06)
    return sp

def render(n,key,bid,native_size):
    """Return original-size animated frames plus the master high-res first frame."""
    Image=n["Image"];old=tuple(n[k] for k in ("F","PIX","DITH","RAMP_N"))
    try:
        n.update(F=3.0,PIX=1,DITH=.13,RAMP_N=11)
        sp=profile(n,key,bid)
        raw=[n["pad"](n["hard"](n["bee"](sp,i)),18) for i in range(n["NF"]+2)]
        master=n["crop_union"](raw)
        # Uniform scaling, a shared crop for all poses, and the same ground anchor.
        w,h=native_size;mw,mh=master[0].size
        scale=min(w/mw,h/mh)
        nw,nh=max(1,round(mw*scale)),max(1,round(mh*scale))
        frames=[]
        for im in master:
            small=im.resize((nw,nh),Image.Resampling.LANCZOS)
            small.putalpha(small.getchannel("A").point(lambda a:0 if a<32 else a))
            frame=Image.new("RGBA",(w,h),(0,0,0,0))
            frame.alpha_composite(small,((w-nw)//2,h-nh))
            frames.append(frame)
        return frames,master[0]
    finally:
        n.update(zip(("F","PIX","DITH","RAMP_N"),old))
