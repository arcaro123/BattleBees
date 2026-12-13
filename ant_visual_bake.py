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
    import math, random
    body,head,_=SPECS[key];a,h,t,leg=SHAPES[key]
    im=Image.new("RGBA",(132,90));d=ImageDraw.Draw(im)
    dark=(28,20,23,255)
    def shade(c,f):return tuple(max(0,min(255,round(v*f))) for v in c)+(255,)
    def poly(pts,c):d.polygon(pts,fill=c)
    def line(pts,c,w=1):d.line(pts,fill=c,width=w)
    def ellipse(x,y,rx,ry,c):d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=c)
    def shell(x,y,rx,ry,c):
        ellipse(x,y,rx+1,ry+1,dark);ellipse(x,y,rx,ry,shade(c,.52))
        ellipse(x-1,y-2,rx-2,ry-3,shade(c,.91))
        ellipse(x-3,y-4,max(2,rx-5),max(2,ry-6),shade(c,1.10))
        line([(x-rx+5,y-ry+5),(x-2,y-ry+2),(x+rx-5,y-ry+5)],shade(c,1.43),2)
        line([(x-rx+4,y+ry-3),(x+rx-4,y+ry-2)],shade(c,.39),2)
    attack=index==6;recover=index==7;phase=index*math.tau/6 if index<6 else 0
    bob=round(math.sin(phase*2)) if index<6 else (2 if attack else -1)
    cy=48+bob;tx=62+(3 if attack else -1 if recover else 0)
    hx=tx+t+12+(4 if attack else 0);ax=tx-t-a+5
    # Far-side articulated legs, then near legs, with fixed ground and tripod gait.
    def legs(far):
        for j in range(3):
            start=(tx-9+j*9,cy+4)
            swing=math.sin(phase+j*math.pi+(math.pi if far else 0))
            footx=tx-23+j*20+round(7*swing)+(5 if attack and j==2 else 0)
            footy=78-(5 if far else 0)-max(0,round(swing*5))
            knee=(start[0]+(-11+j*10),cy+leg//2+(0 if far else 2))
            pts=[start,knee,(footx,footy-5),(footx+3,footy)]
            line(pts,dark,5 if not far else 4);line(pts,shade(body,.65 if far else 1.0),3)
            line([start,knee],shade(head,.83 if far else 1.2),1)
            ellipse(knee[0],knee[1],2,2,shade(body,1.2 if not far else .75))
    legs(True)
    # Narrow petiole and three separate body segments.
    shell(tx-t-4,cy+2,7,5,body)
    shell(ax,cy-2,a,round(a*.58),body)
    for k in range(2):
        xx=ax-a//2+k*a//2
        line([(xx,cy-a//2+2),(xx+4,cy-2),(xx+2,cy+a//2-3)],shade(body,.66),1)
    shell(tx,cy,t,round(t*.83),body)
    shell(hx,cy-3,h,round(h*.80),head)
    legs(False)
    # Mandibles and two segmented antennae.
    for sign in (-1,1):
        yy=cy+sign*3
        reach=8 if key not in ("trapjaw","hunter","guard") else 13
        pts=[(hx+h-2,yy-3),(min(130,hx+h+reach),yy+sign*4),(min(129,hx+h+reach-3),yy+sign*7),(hx+h-1,yy+4)]
        poly(pts,dark);line(pts[:3],shade(head,1.35),2)
    for j in range(2):
        x=hx-4+j*9;dy=round(math.sin(phase+j)*2)
        pts=[(x,cy-11),(x+5,cy-23+dy),(x+15,cy-26+dy),(x+22,cy-19+dy)]
        line(pts,dark,3);line(pts,shade(head,1.30),1)
    ellipse(hx+h//2,cy-6,4,4,dark)
    eye={"acid":(190,246,111),"crystal":(132,232,248),"obsidian":(214,157,249),"queen":(250,211,113),"scout":(124,211,229),"hunter":(127,232,217)}.get(key,(243,208,158))
    ellipse(hx+h//2+1,cy-7,2,2,eye+(255,));d.point((hx+h//2+1,cy-8),fill=(255,250,231,255))
    # Role-specific silhouettes rather than palette swaps.
    def plate(x,y,w,hh,c):
        pts=[(x-w,y+3),(x-w+4,y-hh),(x+w-5,y-hh-2),(x+w,y+1),(x+w-4,y+hh),(x-w+3,y+hh-2)]
        poly(pts,dark);poly([(xx+(1 if xx<x else -1),yy+(1 if yy<y else -1)) for xx,yy in pts],shade(c,.9))
        line(pts[:3],shade(c,1.55),2);line([pts[3],pts[4],pts[5]],shade(c,.52),2)
    if key in ("guard","shield","obsidian","mason","legionary","royal","queen","carpenter"):
        metal={"guard":(138,143,145),"shield":(99,151,167),"obsidian":(95,75,126),"mason":(154,125,94),"legionary":(174,100,61),"royal":(196,149,63),"queen":(214,161,65),"carpenter":(133,89,52)}[key]
        plate(ax,cy-9,a-3,8,metal);plate(tx,cy-8,t-1,7,metal)
        if key in ("guard","shield","obsidian","mason"):plate(hx-2,cy-11,h-2,6,metal)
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
