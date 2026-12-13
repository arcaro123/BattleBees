"""Native ant artwork based on the original BattleBees ant rig."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
from empire_world_visual import fit
import ant_roster

SPECS={
"worker":((130,75,37),(168,106,65),1.0),
"guard":((82,63,45),(135,97,62),1.30),
"scout":((165,91,32),(215,145,67),.90),
"fire":((144,48,29),(214,88,45),1.04),
"acid":((77,111,43),(129,156,73),1.04),
"shield":((67,81,92),(123,139,145),1.40),
"medic":((136,116,79),(195,167,122),1.0),
"royal":((143,90,35),(215,159,68),1.50),
}
SPECS.update(ant_roster.art())
# Independent anatomical proportions: abdomen, head, thorax, leg length.
SHAPES={
 "worker":(18,12,10,17),"guard":(23,16,14,18),"scout":(15,10,8,21),
 "fire":(20,12,10,17),"acid":(24,12,10,17),"shield":(25,15,14,15),
 "medic":(19,11,10,18),"royal":(24,15,13,20),"harvester":(24,11,10,16),
 "carpenter":(23,15,13,17),"weaver":(21,11,9,21),"trapjaw":(17,15,10,20),
 "leafcutter":(19,13,11,18),"fungus":(24,11,11,15),"legionary":(21,14,12,20),
 "crystal":(23,13,11,19),"obsidian":(27,17,14,16),"queen":(29,15,13,18),
 "mason":(24,15,13,15),"amber":(24,11,9,18),"hunter":(18,13,9,22),
}
def sprite(key,index):
    import math
    body,head,_=SPECS[key];a,h,t,leg=SHAPES[key]
    # Slightly foreshortened side view, low abdomen and narrow articulated waist.
    im=Image.new("RGBA",(152,96));d=ImageDraw.Draw(im)
    dark=(25,18,22,255)
    def shade(c,f):return tuple(max(0,min(255,round(v*f))) for v in c[:3])+(255,)
    def poly(pts,c):d.polygon(pts,fill=c)
    def line(pts,c,w=1):d.line(pts,fill=c,width=w)
    def ellipse(x,y,rx,ry,c):d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=c)
    def shell(x,y,rx,ry,c,form="thorax"):
        # Hand-shaped angular chitin volumes, textured with small highlight clusters.
        shapes={
          "abdomen":[(-1,-.12),(-.85,-.65),(-.36,-.96),(.22,-.91),(.72,-.61),(1,-.12),(.85,.55),(.39,.92),(-.32,1),(-.83,.56)],
          "thorax":[(-1,-.19),(-.65,-.79),(-.12,-1),(.48,-.85),(1,-.32),(.91,.42),(.38,.86),(-.44,.85),(-.91,.39)],
          "head":[(-1,-.2),(-.65,-.82),(-.03,-1),(.60,-.78),(1,-.25),(.86,.43),(.52,.92),(-.23,.86),(-.76,.49)],
        }
        def pts(coords,scale=1,dx=0,dy=0):
            return [(round(x+u*rx*scale+dx),round(y+v*ry*scale+dy)) for u,v in coords]
        outline=shapes[form]
        poly(pts(outline,1.08),dark);poly(pts(outline),shade(c,.54))
        poly(pts(outline,.87,-1,-1),shade(c,.84))
        poly(pts([(-.85,-.27),(-.57,-.72),(-.05,-.88),(.53,-.63),(.76,-.22),(.25,.11),(-.34,.13)]),shade(c,1.10))
        poly(pts([(-.70,-.32),(-.44,-.68),(-.08,-.78),(.22,-.70),(-.15,-.48)]),shade(c,1.38))
        line(pts([(-.60,-.65),(-.28,-.85),(.08,-.82)]),shade(c,1.62))
        poly(pts([(-.83,.40),(-.30,.72),(.39,.72),(.82,.36),(.44,.90),(-.35,.96)]),shade(c,.40))
        # Fine dithering and irregular chitin streaks, no smooth cartoon highlights.
        for j in range(10):
            xx=x+round(rx*((j*37%83)/52-.78));yy=y+round(ry*((j*19%59)/42-.62))
            if ((xx-x)/max(1,rx))**2+((yy-y)/max(1,ry))**2<.52:
                d.point((xx,yy),fill=shade(c,.73 if j%3 else 1.24))
        if form=="abdomen":
            for j in (-.43,.05,.48):
                line(pts([(j-.10,-.78),(j+.08,-.42),(j+.15,.04),(j+.07,.56),(j-.12,.82)]),shade(c,.43))
                line(pts([(j+.02,-.70),(j+.19,-.32),(j+.21,.06)]),shade(c,1.17))
    attack=index==6;recover=index==7;phase=index*math.tau/6 if index<6 else 0
    bob=round(math.sin(phase*2)) if index<6 else (2 if attack else -2)
    cy=50+bob;tx=69+(4 if attack else -2 if recover else 0)
    hx=tx+t+11+(5 if attack else 0);ax=tx-t-a+3
    # True six-legged gait: far feet splay in the opposite direction, near
    # feet form angular, outward-reaching silhouettes. All planted feet align.
    def legs(far):
        for j in range(3):
            start=(tx-9+j*9,cy+3-(2 if far else 0))
            swing=math.sin(phase+j*math.pi+(math.pi if far else 0))
            spread=(-29,0,29)[j]
            footx=tx+spread+round(7*swing)+(5 if attack and j==2 else 0)+(5 if far else -3)
            footy=82-(6 if far else 0)-max(0,round(swing*6))
            knee=(start[0]+(-20,1,18)[j],cy+leg//2+(0 if far else 2))
            ankle=(footx-(4 if j==2 else -3),footy-9)
            pts=[start,knee,ankle,(footx,footy),(footx+4,footy)]
            line(pts,dark,5 if not far else 4)
            line(pts,shade(body,.48 if far else .77),3)
            line([start,knee],shade(head,.78 if far else 1.25),2)
            line([knee,ankle],shade(body,.65 if far else 1.05),1)
            ellipse(knee[0],knee[1],2,2,shade(body,.85 if far else 1.35))
    legs(True)
    # Thin petiole and distinct, non-spherical anatomical sections.
    line([(ax+a-2,cy+1),(tx-10,cy+2)],dark,9)
    line([(ax+a-2,cy),(tx-10,cy+1)],shade(body,.9),5)
    shell(tx-t-4,cy+2,5,4,body)
    shell(ax,cy+2,a,round(a*.58),body,"abdomen")
    shell(tx,cy-1,t,round(t*.84),body)
    shell(hx,cy-4,h,round(h*.80),head,"head")
    legs(False)
    # Curved, hooked mandibles. Compact dark eyes rather than a round white eye.
    for sign in (-1,1):
        yy=cy+sign*3
        reach=10 if key not in ("trapjaw","hunter","guard") else 17
        pts=[(hx+h-3,yy-3),(hx+h+reach-4,yy-3+sign*4),(hx+h+reach,yy+sign*6),(hx+h+reach-4,yy+sign*9),(hx+h+reach-7,yy+sign*4),(hx+h-2,yy+3)]
        poly(pts,dark);line(pts[:3],shade(head,1.45),2);line(pts[3:5],shade(head,.78))
    for j in range(2):
        x=hx-4+j*9;dy=round(math.sin(phase+j)*2)
        pts=[(x,cy-12),(x+3,cy-24+dy),(x+14,cy-31+dy),(x+23,cy-29+dy),(x+29,cy-23+dy)]
        line(pts,dark,3);line(pts,shade(head,1.12),1)
    eye={"acid":(143,205,83),"crystal":(100,207,230),"obsidian":(176,115,223),"queen":(232,176,77),"scout":(91,175,195),"hunter":(96,196,180)}.get(key,(118,65,41))
    poly([(hx+2,cy-10),(hx+8,cy-12),(hx+11,cy-9),(hx+8,cy-5),(hx+3,cy-6)],dark)
    line([(hx+5,cy-9),(hx+9,cy-10)],eye+(255,),2)
    d.point((hx+7,cy-10),fill=shade(eye,1.5))
    # Role-specific silhouettes rather than palette swaps.
    def plate(x,y,w,hh,c):
        # Curved overlapping exoskeleton plates, not flat rectangular armor.
        pts=[(x-w,y+2),(x-w+3,y-hh+1),(x-3,y-hh-3),(x+w-4,y-hh),(x+w,y-2),(x+w-3,y+hh-3),(x+2,y+hh),(x-w+5,y+hh-2)]
        poly(pts,dark);poly([(xx+(1 if xx<x else -1),yy+(1 if yy<y else -1)) for xx,yy in pts],shade(c,.70))
        poly([(x-w+4,y-hh+2),(x-2,y-hh-1),(x+w-5,y-hh+1),(x+w-4,y-2),(x-4,y+1),(x-w+4,y-1)],shade(c,1.13))
        line(pts[1:4],shade(c,1.48),1);line(pts[4:7],shade(c,.45),2)
        for j in range(2):
            xx=x-w//2+j*w//2
            line([(xx-2,y-hh+3),(xx+2,y-2),(xx+1,y+hh-3)],shade(c,.48))
            d.point((xx-1,y-hh+4),fill=shade(c,1.48))
    if key in ("guard","shield","obsidian","mason","legionary","royal","queen","carpenter"):
        metal={"guard":(110,115,117),"shield":(93,126,139),"obsidian":(76,60,101),"mason":(154,125,94),"legionary":(174,100,61),"royal":(157,112,49),"queen":(182,130,54),"carpenter":(133,89,52)}[key]
        plate(ax,cy-6,a-3,8,metal);plate(tx,cy-8,t-1,7,metal)
        if key in ("guard","shield","obsidian","mason"):plate(hx-3,cy-13,h-4,4,metal)
        if key in ("royal","queen"):
            pts=[(hx-10,cy-16),(hx-12,cy-27),(hx-4,cy-22),(hx,cy-34),(hx+5,cy-22),(hx+12,cy-28),(hx+10,cy-15)]
            poly(pts,dark);line(pts,shade(metal,1.45),3);ellipse(hx,cy-22,3,4,(174,73,125,255))
        if key in ("shield","obsidian","mason"):
            for j in range(3):
                x=ax-a//2+j*a//2;poly([(x-5,cy-12),(x,cy-24-j%2*4),(x+5,cy-12)],shade(metal,1.25));line([(x-5,cy-12),(x,cy-24-j%2*4)],shade(metal,1.6))
        if key=="carpenter":
            # Broad wooden load-bearing harness, not a generic armor recolor.
            line([(ax-10,cy-10),(ax+10,cy+8)],(78,47,29,255),5)
            line([(ax-11,cy-11),(ax+9,cy+7)],(210,160,91,255),2)
    if key in ("acid","fire","amber","crystal","fungus","harvester","medic","weaver","leafcutter","scout","hunter"):
        if key in ("acid","amber","fire"):
            col={"acid":(132,191,65),"amber":(231,162,53),"fire":(234,97,46)}[key]
            for j in range(3):
                x=ax-a//2+j*a//2;ellipse(x,cy-8-j%2*4,7,8,dark);ellipse(x,cy-9-j%2*4,5,6,shade(col,1.0));ellipse(x-2,cy-12-j%2*4,2,2,shade(col,1.5))
        elif key=="crystal":
            for j in range(3):
                x=ax-a//2+j*a//2;yy=cy-8;pts=[(x-6,yy),(x-3,yy-13-j%2*4),(x+3,yy-18-j%2*4),(x+7,yy-7),(x+4,yy+3)]
                poly(pts,dark);poly(pts[1:],(88,163,187,255));line(pts[1:3],(191,245,249,255),2)
        elif key=="leafcutter":
            pts=[(ax-12,cy-9),(ax-19,cy-29),(ax+9,cy-34),(ax+17,cy-21),(ax+8,cy-10)]
            poly(pts,dark);poly([(x+1,y+1) for x,y in pts],(87,135,58,255));line([(ax-10,cy-10),(ax+7,cy-31)],(183,204,107,255),2)
        elif key=="fungus":
            for j in range(3):
                x=ax-10+j*10;line([(x,cy-7),(x,cy-18-j%2*3)],(221,196,147,255),3);ellipse(x,cy-19-j%2*3,6,4,(156,177,99,255));line([(x-3,cy-21-j%2*3),(x+1,cy-22-j%2*3)],(218,228,154,255),1)
        elif key in ("harvester","medic"):
            plate(ax,cy-7,a-4,8,(175,130,68) if key=="harvester" else (160,151,119))
            if key=="medic":
                line([(ax-5,cy-7),(ax+5,cy-7)],(245,233,193,255),2);line([(ax,cy-12),(ax,cy-2)],(245,233,193,255),2)
            else:
                for j in range(3):ellipse(ax-8+j*7,cy-14-j%2*2,4,4,(230,187,79,255))
        elif key=="weaver":
            for j in range(3):line([(ax-10,cy-11+j*4),(ax+12,cy-4+j*3)],(224,211,187,255),2)
        else:
            col=(116,78,174,255) if key=="scout" else (72,144,141,255)
            poly([(tx-4,cy-10),(tx-13,cy-7),(ax-16,cy-12+round(3*math.sin(phase))),(ax-9,cy-3),(tx-3,cy+1)],dark)
            poly([(tx-5,cy-9),(tx-13,cy-6),(ax-14,cy-10+round(3*math.sin(phase))),(ax-8,cy-2),(tx-4,cy)],col)
    return im

def frames(n,key):
    out=[sprite(key,i) for i in range(8)]
    boxes=[im.getbbox() for im in out];box=(min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
    out=[im.crop(box) for im in out]
    size={"scout":(94,66),"worker":(100,70),"guard":(122,83),"shield":(132,88),"royal":(142,95),"queen":(148,100),"obsidian":(145,96),"carpenter":(118,81),"legionary":(122,83)}.get(key,(112,76))
    return [fit(f,size) for f in out]
def variant(frames,mode):
    if mode=="base":return frames
    color={"evo":(224,175,85),"armor":(118,166,180),"force":(210,107,79),"agility":(158,191,111)}[mode]
    out=[]
    for im in frames:
        alpha=im.getchannel("A")
        rgb=Image.blend(im.convert("RGB"),ImageOps.colorize(ImageOps.grayscale(im),(20,16,15),color),.28 if mode=="evo" else .45)
        rgb.putalpha(alpha);box=alpha.getbbox()
        if box:
            x,y,r,b=box;w=r-x;h=b-y;overlay=Image.new("RGBA",im.size);d=ImageDraw.Draw(overlay)
            # Faceted chitin plates along the upper abdomen and thorax.
            for j in range(3 if mode=="armor" else 2):
                cx=int(x+w*(.23+.16*j));cy=int(y+h*.35);rad=max(2,int(h*.10))
                d.polygon([(cx-rad,cy),(cx,cy-rad),(cx+rad,cy),(cx,cy+rad)],fill=tuple(max(0,v-65) for v in color)+(255,))
                d.line([(cx-rad,cy),(cx,cy-rad),(cx+rad,cy)],fill=color+(255,),width=1)
            overlay.putalpha(Image.frombytes("L",im.size,bytes(min(a,b) for a,b in zip(overlay.getchannel("A").tobytes(),alpha.tobytes()))))
            rgb.alpha_composite(overlay)
        out.append(rgb)
    return out
def bake(n,root):
    out=root/"assets/ant_visuals";out.mkdir(parents=True,exist_ok=True)
    prev={k:n[k] for k in ("F","PIX","DITH","RAMP_N")}
    try:
        n.update(F=1.,PIX=1,DITH=.2,RAMP_N=9)
        for key in SPECS:
            fr=frames(n,key)
            for mode in ("base","evo","armor","force","agility"):
                fs=variant(fr,mode);w,h=fs[0].size
                atlas=Image.new("RGBA",(w*8,h))
                for i,f in enumerate(fs):atlas.paste(f,(i*w,0))
                atlas.save(out/(key+"__"+mode+".png"),optimize=True)
    finally:n.update(prev)
    assert len(list(out.glob("*.png")))==len(SPECS)*5
    print(f"Baked {len(SPECS)*5} ant forms and {len(SPECS)*40} native animation frames.",flush=True)
