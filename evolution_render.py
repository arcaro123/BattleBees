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


def detailed_eye(n):
    def draw(c,cx,cy,rx,ry,ang=0.0,tint=(235,230,215),base=(30,25,30)):
        # Larger specular clusters remain readable after native-size reduction.
        ramp=n["make_ramp"](mix(base,(37,49,60),.52))
        ca,sa=math.cos(ang),math.sin(ang)
        def pixel(x,y,px,py):
            dx,dy=x-cx,y-cy
            u,v=(dx*ca+dy*sa)/rx,(-dx*sa+dy*ca)/ry
            r=u*u+v*v
            if r>1:return None
            if ((u+.32)/.23)**2+((v+.38)/.18)**2<1:
                return (222,237,245,255)
            if ((u+.02)/.10)**2+((v+.53)/.10)**2<1:
                return (154,187,209,255)
            tone=.14+.46*math.sqrt(max(0,1-r))+.15*max(0,-v)
            tone+=.055*math.sin(24*u)*math.sin(22*v)
            return n["pick"](ramp,tone,px,py,.08)
        c.paint(n["ell_pts"](cx,cy,rx,ry,ang),pixel,(14,14,20,255))
    return draw

def detailed_canvas(n):
    Base=n["Canvas"]
    class AnatomyCanvas(Base):
        def line(self,pts,col,wpx=1):
            # Keep articulated legs and antennae visible at the original scale.
            if len(pts) in (3,4):
                width=max(2,round(self.k*(1.55 if len(pts)==4 else .95)),wpx)
                P=self.P(pts)
                self.d.line(P,fill=(20,17,17,255),width=width+2,joint="curve")
                self.d.line(P,fill=tuple(col),width=width,joint="curve")
                if len(pts)==4:
                    light=tuple(min(255,v+55) for v in col[:3])+(255,)
                    self.d.line(P[:3],fill=light,width=max(1,width//3),joint="curve")
                return
            super().line(pts,col,max(wpx,round(self.k*.65)))
    return AnatomyCanvas

def detailed_wings(n,shape):
    def draw(c,px,py,frame,L,Wd,fill,edge,angs=None,blur=0):
        angs=angs or n["WING_ANGS"]
        t=n["wt"](frame)
        for idx in (1,0):
            a=angs[2][idx]+(angs[0][idx]-angs[2][idx])*t
            l=L*(.77 if idx else 1);w=Wd*(.80 if idx else 1)
            if shape in WING:w*=1.13
            if shape in ARMOR:w*=.92
            p=n["lens"](px,py,a,l,w)
            layer=c.layer();d=n["ImageDraw"].Draw(layer)
            # Pale edge and branching veins, drawn at master resolution.
            membrane=(*mix(fill,(179,192,201),.26),min(220,fill[3]+30))
            d.polygon(c.P(p),fill=membrane)
            border=(*mix(edge,(213,225,225),.62),225)
            d.line(c.P(p+[p[0]]),fill=border,width=max(2,round(c.k*.72)),joint="curve")
            r=math.radians(a);dx,dy=math.cos(r),-math.sin(r);nx,ny=-dy,dx
            def pt(f,s=0):
                return (px+dx*l*f+nx*w*s,py+dy*l*f+ny*w*s)
            vein=(*mix(edge,(220,233,238),.58),180)
            d.line(c.P([pt(0),pt(.40,.02),pt(.73,-.03),pt(.93)]),fill=vein,width=max(1,round(c.k*.50)))
            for f in (.30,.49,.66):
                for sign in (-1,1):
                    d.line(c.P([pt(f),pt(f+.09,sign*.15),pt(f+.18,sign*.24)]),fill=vein,width=max(1,round(c.k*.42)))
            c.comp(layer)
    return draw


def shell(n,accent,shape,base):
    """Sculpt the thorax itself: jointed carapace, mineral facets or soft collar.
    All plates share one filled body silhouette; no floating icons.
    """
    def draw(c,x,y,rx,ry,frame):
        heavy=shape in ARMOR
        crystal=shape in CRYSTAL
        tool=shape in TOOLS
        swift=shape in WING or shape in FANG
        soft=shape in SUPPORT
        # The profile is asymmetrical, with a pronounced rear shoulder and
        # a narrower anterior collar that joins the head.
        points=[]
        for i in range(80):
            a=2*math.pi*i/80
            u,v=math.cos(a),math.sin(a)
            if heavy:
                u=math.copysign(abs(u)**.78,u)
                v=math.copysign(abs(v)**.84,v)
            f=1+.09*max(0,-u)-.12*max(0,u)
            if crystal and v<-.35:
                # Small, connected mineral ridges, not detached crystals.
                f+=.20*max(0,math.cos(4*a))*(-v)
            if swift:f+=.10*max(0,-u)
            points.append((x+rx*u*f,y+ry*v*f))
        ramp=n["make_ramp"](mix(base,accent,.65))
        trim=n["make_ramp"](shade(accent,.48))
        shine=n["make_ramp"](mix(accent,(241,240,226),.40))
        collar=n["make_ramp"](mix(base,accent,.48))
        light=n["LIGHT"]
        def pixel(xx,yy,px,py):
            u=(xx-x)/rx;v=(yy-y)/ry
            z=math.sqrt(max(0,1-min(1,u*u+v*v)))
            lam=u*light[0]+v*light[1]+z*light[2]
            tone=.25+.68*max(0,lam)-.18*min(1,u*u+v*v)**3
            # Soft anterior collar connects shell and head organically.
            if u>.60+.05*v:
                grain=(n["h2"](px,py,31)-.5)*.24
                return n["pick"](collar,tone+grain,px,py,.12)
            if heavy:
                # Broad overlapping armor plates, thicker at the shoulder.
                # Curved transverse seam and diagonal lower articulation.
                seam=min(abs(u+.38+.25*v*v),abs(u-.19+.18*v+.12*v*v))
                seam=min(seam,abs(v-.42+.20*u)*1.15 if u<.12 else 10)
                if seam<.065:return n["pick"](trim,tone-.20,px,py,.06)
                if seam<.145:return n["pick"](shine,tone+.04,px,py,.06)
                tone+=.055*math.sin(5*u-2*v)
            elif crystal:
                # Faceted crystalline exoskeleton with a three-panel geometry.
                seam=min(abs(u+.34+.30*v),abs(u-.20-.28*v),abs(v+.12+.45*u))
                facet=math.floor((u+.3*v+2)*2.8)+math.floor((v-.2*u+2)*2.5)
                tone+=(.13 if facet%2 else -.10)
                if seam<.055:return n["pick"](trim,tone-.12,px,py,.06)
                if seam<.12:return n["pick"](shine,tone+.10,px,py,.06)
            elif tool:
                # An inset, concentric energy chamber rather than a pasted orb.
                d=math.hypot((u+.09)*1.36,(v+.05)*1.13)
                if d<.50:
                    return n["pick"](shine,.58+.40*max(0,1-d)+.10*max(0,-v),px,py,.04)
                if d<.61:return n["pick"](trim,.35+.35*max(0,lam),px,py,.04)
                if d<.72:return n["pick"](ramp,tone+.23,px,py,.06)
                if abs(u+.57+.16*v)<.06:return n["pick"](trim,tone-.14,px,py,.06)
            elif swift:
                seam=min(abs(u+.28+.43*v),abs(v-.31+.50*u))
                if seam<.055:return n["pick"](trim,tone-.10,px,py,.08)
                if seam<.10:tone+=.16
                tone+=.045*math.cos(8*v)
            else:
                tone+=(n["h2"](px,py,11)-.5)*(.24 if soft else .12)
                if abs(u+.24+.24*v*v)<.06:tone-=.16
            return n["pick"](ramp,tone,px,py,.08)
        c.paint(points,pixel,(22,20,22,255))
    return draw


# Each species keeps its natural colour pattern, but gets its own recognizable
# proportions and a small set of large, readable silhouette cues.
SPECIES = {
 "honey":(1.00,1.00,1.06,1.00,"natural",(225,173,63)),
 "leafcutter":(.91,.97,.94,1.07,"leaf",(104,150,62)),
 "bumble":(1.13,1.07,.91,1.11,"fur",(231,185,69)),
 "stingless":(.84,.90,.91,.89,"natural",(118,98,76)),
 "guard":(1.12,1.13,.91,1.03,"armor",(180,140,68)),
 "carpenter":(1.09,1.04,1.04,1.00,"fang",(101,111,171)),
 "sweat":(.79,.90,1.10,.88,"wing",(96,190,144)),
 "mason":(1.05,1.02,.92,1.00,"cannon",(175,113,67)),
 "orchid":(.92,.99,1.15,.88,"crystal",(83,190,164)),
 "cuckoo":(1.06,1.01,1.01,.96,"fang",(187,72,61)),
 "bluebanded":(.96,.97,1.02,1.16,"resonator",(113,167,210)),
 "miner":(1.00,1.07,.94,.98,"drill",(179,124,77)),
 "woolcarder":(1.03,1.11,1.01,1.03,"horn",(220,184,76)),
 "arctic":(1.12,1.08,.94,1.12,"crystal",(168,216,240)),
 "nurse":(1.04,1.04,1.02,1.04,"pouch",(161,190,115)),
 "killer":(.94,1.03,1.12,.93,"blade",(187,117,53)),
 "giant":(1.10,1.10,1.00,1.04,"fang",(120,103,114)),
 "himalayan":(1.09,1.05,1.08,1.07,"armor",(208,140,57)),
 "light":(.88,.96,1.13,1.10,"halo",(244,219,140)),
 "queen":(1.04,1.07,1.05,1.12,"crown",(223,183,71)),
}

def attach(n,sp,shape,accent):
    # Sculpt broad, attached forms in the same anatomical coordinate space.
    # No detached symbols, text or glow rectangles.
    previous=sp.get("extra")
    tx,ty,rx,ry=sp["thx"]; hx,hy,hrx,hry=sp["head"]
    def poly(c,points,col):
        n["pp"](c,points,col,seed=23)
    def extra(c,frame):
        if previous:previous(c,frame)
        if shape in ("natural","fur","wing","leaf","halo","cross"):return
        a=accent; dark=shade(a,.46); bright=mix(a,(246,226,181),.32)
        if shape in ("armor","shield","ward","crest","hammer"):
            poly(c,[(tx-rx*.82,ty-ry*.25),(tx-rx*.63,ty-ry*.96),(tx+rx*.39,ty-ry*1.03),(tx+rx*.79,ty-ry*.25),(tx+rx*.28,ty+ry*.80),(tx-rx*.54,ty+ry*.65)],dark)
            poly(c,[(tx-rx*.68,ty-ry*.24),(tx-rx*.51,ty-ry*.78),(tx+rx*.30,ty-ry*.82),(tx+rx*.60,ty-ry*.24),(tx+rx*.24,ty+ry*.59),(tx-rx*.43,ty+ry*.45)],a)
            c.line([(tx-rx*.48,ty-ry*.67),(tx+rx*.26,ty-ry*.70),(tx+rx*.50,ty-ry*.22)],bright,max(1,round(c.k*.65)))
            if shape=="crest":
                poly(c,[(tx-rx*.80,ty-ry*.60),(tx-rx*.75,ty-ry*1.65),(tx-rx*.12,ty-ry*.90)],a)
        elif shape in ("horn","blade","fang"):
            poly(c,[(hx-hrx*.65,hy-hry*.58),(hx-hrx*.22,hy-hry*1.38),(hx+hrx*.54,hy-hry*.88),(hx+hrx*1.45,hy-hry*.23),(hx+hrx*.28,hy-hry*.18)],dark)
            poly(c,[(hx-hrx*.12,hy-hry*.86),(hx+hrx*.47,hy-hry*.75),(hx+hrx*1.25,hy-hry*.25),(hx+hrx*.15,hy-hry*.38)],a)
            poly(c,[(hx+hrx*.10,hy+hry*.59),(hx+hrx*1.60,hy+hry*.88),(hx+hrx*.62,hy+hry*.18)],a)
        elif shape in ("crystal","orb","sun","bolt"):
            for i,(dx,mul) in enumerate(((-.70,.92),(-.12,1.48),(.47,.80))):
                x=tx+rx*dx;y=ty-ry*.70;h=ry*mul
                poly(c,[(x-rx*.25,y),(x-rx*.15,y-h*.72),(x+rx*.12,y-h),(x+rx*.37,y-h*.28),(x+rx*.24,y+ry*.16)],a)
                poly(c,[(x-rx*.15,y-h*.72),(x+rx*.12,y-h),(x+rx*.09,y-h*.12)],bright)
        elif shape in ("cannon","resonator","drill"):
            n["ep"](c,tx-rx*.25,ty+ry*.25,rx*.74,ry*.68,a,gloss=True,seed=14)
            n["ep"](c,tx-rx*.36,ty+ry*.22,rx*.48,ry*.46,dark,gloss=True,seed=15)
            if shape=="drill":
                poly(c,[(tx-rx*.83,ty+ry*.05),(tx-rx*1.55,ty+ry*.45),(tx-rx*.85,ty+ry*.75)],a)
            else:
                n["ep"](c,tx-rx*.40,ty+ry*.18,rx*.25,ry*.24,bright,gloss=True,seed=16)
        elif shape=="pouch":
            n["ep"](c,tx-rx*.32,ty+ry*.66,rx*.61,ry*.47,a,fur=.5,seed=15)
            n["ep"](c,tx-rx*.48,ty+ry*.40,rx*.28,ry*.20,bright,fur=.3,seed=19)
        elif shape=="crown":
            poly(c,[(hx-hrx*.8,hy-hry*.55),(hx-hrx*.85,hy-hry*1.65),(hx-hrx*.2,hy-hry*1.13),(hx+hrx*.16,hy-hry*1.90),(hx+hrx*.55,hy-hry*1.12),(hx+hrx*.90,hy-hry*1.65),(hx+hrx*.65,hy-hry*.48)],a)
    sp["extra"]=extra

def species(n,key):
    sp=dict(n["BEES"][key])
    aw,tw,wl,ww,shape,accent=SPECIES[key]
    x0,x1,y,w=sp["abd"];tx,ty,rx,ry=sp["thx"]
    sp.update(abd=(x0,x1,y,w*aw),thx=(tx,ty,rx*tw,ry*tw),
        wing_len=sp.get("wing_len",32)*wl,wing_w=sp.get("wing_w",10)*ww,
        leg_w=max(1,sp.get("leg_w",1)),grooves=8.5,
        fur_thx=max(.6,sp.get("fur_thx",.55)))
    if shape=="armor":sp["evolved_shell"]=shell(n,accent,shape,sp["thx_col"])
    if shape=="fur":sp.update(fuzz_thx=1,tufts_abd=1,fur_abd=.85,fur_thx=.9)
    # Existing leaf, clay, halo, crown and mandibles remain in base art.
    if shape not in ("leaf","halo","crown","natural","fur","wing") and key not in ("mason","giant"):
        attach(n,sp,shape,accent)
    return sp

def mutated(n,sp,mutation):
    if not mutation:return sp
    x0,x1,y,w=sp["abd"];tx,ty,rx,ry=sp["thx"]
    accent=sp["abd_col"]
    if mutation=="fer":
        sp.update(abd=(x0-1,x1,y,w*.95),n_tail=1.35,tilt=-.19)
        attach(n,sp,"fang",mix(accent,(205,108,58),.48))
    elif mutation=="cui":
        sp.update(abd=(x0,x1,y,w*1.12),thx=(tx,ty,rx*1.09,ry*1.10))
        col=mix(accent,(139,151,171),.60)
        sp["evolved_shell"]=shell(n,col,"armor",sp["thx_col"])
        attach(n,sp,"shield",col)
    elif mutation=="vel":
        sp.update(abd=(x0-1,x1,y,w*.83),thx=(tx,ty,rx*.91,ry*.92),
                  wing_len=sp.get("wing_len",32)*1.24,wing_w=sp.get("wing_w",10)*.83,
                  n_tail=1.35,tilt=-.22)
    return sp


def profile(n,key,bid,mutation=None):
    src=species(n,key)
    if not bid:
        return mutated(n,dict(src),mutation)
    spec=BRANCHES[key][bid]
    sp=dict(src)
    shape=spec["shape"];accent=tuple(spec["color"])
    x0,x1,cy,hw=src["abd"]
    tx,ty,rx,ry=src["thx"]
    hx,hy,hrx,hry=src["head"]
    # Preserve the species' characteristic proportions and markings.
    # Evolution changes the anatomy rather than decorating a low-res image.
    if shape in ARMOR:
        hw*=1.12;rx*=1.20;ry*=1.13
        sp.update(n_tail=2.05,n_head=2.65,peak=.58,fur_abd=.13,gloss=True,grooves=8.5,stinger=src.get("stinger",True))
        blend=.42
    elif shape in WING:
        hw*=.87;x0-=1;rx*=.92;ry*=.93
        sp.update(n_tail=1.5,peak=.64,tilt=-.10,wing_len=src.get("wing_len",32)*1.10,wing_w=src.get("wing_w",10)*1.12,gloss=True,grooves=8)
        blend=.49
    elif shape in CRYSTAL:
        hw*=1.02;rx*=1.12;ry*=1.09
        sp.update(gloss=True,fur_abd=.08,grooves=9.5,n_tail=1.85)
        blend=.72
    elif shape in TOOLS:
        hw*=1.08;rx*=1.18;ry*=1.08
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
    sp["eye_col"]=(43,42,49)
    bands=src.get("bands",[])
    if bands:
        sp["bands"]=[(bx,bw,mix(bc,shade(accent,.42) if max(bc)<105 else accent,.30 if max(bc)<105 else .58)) for bx,bw,bc in bands]
    else:
        L=x1-x0
        sp["bands"]=[(x0+L*f,L*.065,shade(accent,.45)) for f in (.30,.54,.77)]
    sp["thx_col"]=mix(src["thx_col"],accent,.65)
    sp["fuzz_thx"]=shape in SUPPORT
    sp["tufts_abd"]=bool(src.get("tufts_abd")) and shape in SUPPORT
    sp["evolved_shell"]=shell(n,accent,shape,src["thx_col"])
    # Remove the old external accessories from evolved forms. The redesign
    # expresses the ability through material, body and wings instead.
    for field in ("tail","ol"):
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
    # Retain recognizable species anatomy and add a real branch silhouette.
    attach(n,sp,shape,accent)
    return mutated(n,sp,mutation)

def render(n,key,bid,native_size,mutation=None):
    """Return original-size animated frames plus the master high-res first frame."""
    Image=n["Image"];keys=("F","PIX","DITH","RAMP_N","Canvas","eye","wings");old={k:n[k] for k in keys}
    try:
        n.update(F=3.0,PIX=1,DITH=.13,RAMP_N=11)
        sp=profile(n,key,bid,mutation)
        n.update(Canvas=detailed_canvas(n),eye=detailed_eye(n),wings=detailed_wings(n,BRANCHES[key][bid]["shape"] if bid else "natural"))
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
        n.update(old)
