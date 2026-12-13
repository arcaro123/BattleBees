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
# Art direction: warm, jewel-toned fantasy insects, readable at battle scale.
PALETTES={
 "worker":((137,72,48),(190,108,66),(246,179,105)),
 "guard":((107,51,43),(155,71,51),(172,190,195)),
 "scout":((79,61,105),(120,87,145),(132,223,218)),
 "fire":((139,46,36),(191,63,38),(255,169,63)),
 "acid":((63,97,48),(104,146,64),(198,241,99)),
 "shield":((53,86,111),(85,128,154),(157,215,223)),
 "medic":((124,103,75),(181,148,101),(242,224,166)),
 "royal":((100,55,61),(153,76,77),(238,191,85)),
 "harvester":((136,85,41),(181,120,56),(244,207,110)),
 "carpenter":((108,66,43),(164,98,57),(202,145,78)),
 "weaver":((116,70,90),(160,100,121),(229,216,190)),
 "trapjaw":((125,61,36),(198,101,43),(245,173,85)),
 "leafcutter":((110,83,44),(167,115,56),(159,205,98)),
 "fungus":((81,108,78),(125,148,91),(213,215,131)),
 "legionary":((112,48,48),(171,69,57),(227,174,94)),
 "crystal":((45,83,115),(69,138,169),(133,233,248)),
 "obsidian":((55,40,75),(86,62,116),(177,137,231)),
 "queen":((90,41,95),(145,66,142),(249,202,99)),
 "mason":((114,94,77),(154,122,93),(204,182,144)),
 "amber":((133,76,39),(184,108,43),(255,199,82)),
 "hunter":((40,75,78),(65,119,124),(151,228,198)),
}
def sprite(key,index):
    import math
    body,head,accent=PALETTES[key];a,h,t,leg=SHAPES[key]
    im=Image.new("RGBA",(176,108));d=ImageDraw.Draw(im)
    ink=(32,23,31,255)
    def tone(c,k):return tuple(max(0,min(255,round(v*k))) for v in c[:3])+(255,)
    def poly(pts,c):d.polygon(pts,fill=c)
    def line(pts,c,w=1):d.line(pts,fill=c,width=w)
    def oval(x,y,rx,ry,c,angle=0,shine=.30,shape=0):
        # Quantized lighting on an organic volume, with a warm top edge and cool shadow.
        ca=math.cos(angle);sa=math.sin(angle);radius=int(max(rx,ry))+3
        px=im.load()
        for yy in range(max(0,y-radius),min(im.height,y+radius+1)):
            for xx in range(max(0,x-radius),min(im.width,x+radius+1)):
                u=((xx-x)*ca+(yy-y)*sa)/rx;v=(-(xx-x)*sa+(yy-y)*ca)/ry
                q=u*u+v*v
                if q>1.10:continue
                if q> .94:px[xx,yy]=ink;continue
                z=math.sqrt(max(0,1-q))
                light=max(0,-.42*u-.54*v+.72*z)
                spec=max(0,-.28*u-.45*v+.85*z)**22
                value=.37+.79*light+shine*spec
                value=round(value*10)/10
                rgb=tuple(max(0,min(255,round(c[i]*value+(7 if i==2 and value<.7 else 0)+spec*13))) for i in range(3))
                px[xx,yy]=rgb+(255,)
    def limb(pts,col,width):
        for j in range(len(pts)-1):
            p,q=pts[j:j+2];w=max(1,width-j)
            line([p,q],ink,w+2);line([p,q],tone(col,.81),w)
            line([(p[0],p[1]-1),(q[0],q[1]-1)],tone(col,1.22),1)
    def jewel(x,y,w,h,col):
        pts=[(x-w,y),(x-w+2,y-h+3),(x+1,y-h),(x+w,y-2),(x+w-3,y+3),(x-2,y+5)]
        poly(pts,ink)
        poly(pts[1:5],tone(col,.69))
        poly([pts[1],pts[2],pts[3],(x,y-3)],tone(col,1.22))
        line([pts[1],pts[2]],tone(col,1.65),1)
    attack=index==6;recover=index==7
    phase=index*math.tau/6 if index<6 else 0.
    bounce=round(math.sin(phase*2)) if index<6 else (2 if attack else -1)
    # A compact forward-leaning silhouette: low rear, proud head, visible waist.
    cy=61+bounce;tx=83+(5 if attack else -2 if recover else 0)
    ax=tx-t-a-2;hx=tx+t+h-2+(5 if attack else 0)
    hy=cy-8;ay=cy+1
    if key in ("queen","royal"):ay-=5
    def legs(far):
        for j in range(3):
            swing=math.sin(phase+j*math.pi+(math.pi if far else 0))
            root=(tx-10+j*10,cy+3-(3 if far else 0))
            knee=(root[0]+(-20,0,19)[j]+round(4*swing),cy+leg//2+(0 if far else 3))
            fx=tx+(-34,-2,32)[j]+round(swing*7)+(5 if far else -3)+(5 if attack and j==2 else 0)
            fy=96-(7 if far else 0)-max(0,round(swing*6))
            foot=(fx,fy);ankle=(fx+(-5,3,-4)[j],fy-9)
            col=tone(body,.70 if far else 1.06)
            limb([root,knee,ankle,foot,(fx+4,fy)],col,4 if key not in ("scout","hunter") else 3)
    legs(True)
    # Petiole and exoskeleton; all sections have independent volume.
    limb([(ax+a-3,ay+3),(tx-t,cy+3)],body,6)
    oval(tx-t-4,cy+3,6,5,body)
    oval(ax,ay,a,round(a*.70),body,-.12)
    oval(tx,cy-2,t,round(t*.95),body,-.28)
    oval(hx,hy,h,round(h*.88),head,.28)
    # Highlighted abdominal sutures follow the curved surface.
    for j in (-.38,.22):
        x=ax+round(a*j);rr=round(a*.54)
        pts=[(x-3,ay-rr),(x+2,ay-rr//2),(x+4,ay),(x+2,ay+rr//2),(x-2,ay+rr)]
        line(pts,tone(body,.54));line([(xx+1,yy-1) for xx,yy in pts[:3]],tone(body,1.32))
    legs(False)
    # Sculpted curved jaws, clearly connected to the face.
    reach=17 if key in ("guard","trapjaw","hunter","obsidian") else 11
    jawx=hx+h-3
    for side in (-1,1):
        yy=hy+4+side*3
        pts=[(jawx,yy-3),(jawx+reach-5,yy+side*4-2),(jawx+reach,yy+side*7),(jawx+reach-4,yy+side*9),(jawx+reach-7,yy+side*4),(jawx-2,yy+3)]
        poly(pts,ink);poly(pts[:3]+[pts[-1]],tone(head,.85));line(pts[:3],tone(head,1.43),2)
    for j in range(2):
        x=hx-4+j*9;dy=round(math.sin(phase+j)*3)
        pts=[(x,hy-8),(x+4,hy-20+dy),(x+14,hy-26+dy),(x+23,hy-22+dy),(x+27,hy-15+dy)]
        limb(pts,head,3 if j==0 else 2)
    # Distinct but restrained eyes, dark with a jewel-like highlight.
    ex=hx+round(h*.39);ey=hy-4
    oval(ex,ey,4 if h<14 else 5,4, (45,30,39),.28,.6)
    line([(ex-1,ey-1),(ex+2,ey-2)],tone(accent,1.12),2)
    d.point((ex,ey-2),fill=(255,238,202,255))
    # Each role has a single signature silhouette, with integrated decoration.
    if key in ("guard","shield","obsidian","mason","legionary","royal","queen","carpenter"):
        metal={"guard":(115,132,142),"shield":(96,148,168),"obsidian":(91,70,129),"mason":(163,143,119),"legionary":(172,106,65),"royal":(196,148,63),"queen":(220,162,63),"carpenter":(146,98,55)}[key]
        # Overlapping organic armor lobes, shaded rather than flat blocks.
        for j in range(3):
            xx=ax-round(a*.54)+j*round(a*.48);yy=ay-round(a*.38)-j%2
            oval(xx,yy,max(5,round(a*.39)),max(4,round(a*.36)),metal,-.32,.48)
            line([(xx-3,yy-3),(xx,yy-5)],tone(metal,1.58))
        oval(tx-1,cy-9,max(5,t-2),7,metal,-.3,.5)
        if key in ("guard","shield","obsidian","mason"):
            oval(hx-4,hy-9,max(5,h-4),5,metal,-.18,.5)
        if key in ("shield","obsidian","mason"):
            for j in range(2):
                xx=ax-a//3+j*a//2;yy=ay-a//2
                jewel(xx,yy,7,12+j*3,metal)
        if key in ("queen","royal"):
            # A sweeping gold diadem and small central gemstone.
            pts=[(hx-9,hy-9),(hx-12,hy-23),(hx-4,hy-18),(hx,hy-30),(hx+5,hy-18),(hx+13,hy-25),(hx+10,hy-9)]
            poly(pts,ink);line(pts,tone(metal,1.48),3)
            jewel(hx,hy-14,4,7,(177,83,150))
            line([(ax-a+5,ay-1),(ax-2,ay+a//2),(ax+a-5,ay+1)],tone(metal,1.30),2)
        elif key=="carpenter":
            limb([(ax-10,ay-12),(ax+9,ay+8)],(185,126,69),5)
            oval(ax-3,ay-11,7,5,(111,143,142),-.45)
    elif key in ("acid","fire","amber"):
        # One luminous abdominal gland in the shell, not balls stacked on top.
        col={"acid":(130,192,60),"fire":(231,104,42),"amber":(241,172,54)}[key]
        oval(ax-3,ay-5,round(a*.76),round(a*.47),col,-.16,.65)
        for j in (-1,1):
            line([(ax+j*7-3,ay-12),(ax+j*7+1,ay-3),(ax+j*7,ay+3)],tone(col,.62),2)
        line([(ax-12,ay-9),(ax-6,ay-13),(ax+1,ay-12)],tone(col,1.5),2)
    elif key=="crystal":
        for j in range(3):
            jewel(ax-a//2+j*a//2,ay-a//3,6,12+(j==1)*7,accent)
    elif key=="leafcutter":
        # Leaf held forward above the body, with softly stepped serrations.
        pts=[(hx-5,hy-7),(hx-18,hy-15),(hx-28,hy-27),(hx-24,hy-31),(hx-37,hy-43),(hx-20,hy-43),(hx-14,hy-39),(hx-4,hy-40),(hx+1,hy-32),(hx+8,hy-29),(hx+3,hy-18)]
        poly(pts,ink);poly(pts[1:-1],(82,137,65,255));line([(hx-5,hy-9),(hx-15,hy-26),(hx-30,hy-40)],(180,216,107,255),2)
        for j in range(3):line([(hx-13-j*5,hy-25-j*5),(hx-24-j*4,hy-22-j*5)],(134,177,81,255),1)
    elif key in ("harvester","medic"):
        oval(ax,ay-6,round(a*.72),round(a*.43),(151,112,65) if key=="harvester" else (170,155,112),-.12)
        if key=="harvester":
            for j in range(4):oval(ax-10+j*6,ay-15-j%2*4,4,4,(224,180,69),0,.45)
        else:
            line([(ax-5,ay-6),(ax+5,ay-6)],(246,233,192,255),2);line([(ax,ay-11),(ax,ay-1)],(246,233,192,255),2)
    elif key=="fungus":
        for j in range(3):
            xx=ax-12+j*10;yy=ay-16-j%2*5
            line([(xx,ay-4),(xx,yy)],(198,180,135,255),3)
            oval(xx,yy,7,4,(171,188,109),0,.4)
    elif key=="weaver":
        for j in range(3):line([(ax-12,ay-9+j*5),(ax-2,ay-12+j*5),(ax+10,ay-6+j*5)],tone(accent,.90),2)
    elif key in ("scout","hunter"):
        # Elegant band of colored chitin, rather than a dangling cape.
        oval(tx-2,cy-8,t-1,6,(103,72,153) if key=="scout" else (55,136,127),-.27)
        line([(ax-10,ay-6),(ax-3,ay-11),(ax+8,ay-9)],tone(accent,.85),2)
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
