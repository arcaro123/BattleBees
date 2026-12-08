"""Bake animated survival boss sprites, using the original game art as material.

Obsidian and Void are reworked animated insect originals; Forest and Dragon
have bespoke layered silhouettes with separately moving roots, wings and limbs.
This is the first in-engine art pass, not the previously shown reference images.
"""
import math,random,pickle,zlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
ROOT=Path(__file__).resolve().parents[1]
W,H,N=260,210,12
F=2
ROWS=("idle","walk","attack","charge","death")
SOURCES={"obsidian":"rhino","void":"moth"}
COLORS={"obsidian":(121,132,174),"void":(188,95,228),"forest":(145,203,87),"dragon":(242,143,54)}
def original():
    with (ROOT/"assets/sprites.bin").open("rb") as f:return pickle.load(f)["imgs"]
def source_frames(data,key):
    return [ImageOps.mirror(Image.frombytes(m,s,zlib.decompress(z)).convert("RGBA")) for m,s,z in data["enemy_"+key]]
def render(key,row,i,src):
    t=i/(N-1);cycle=math.tau*i/N
    walk=row=="walk";strike=row=="attack";charge=row=="charge"
    swing=math.sin(math.pi*t) if strike else 0
    beat=math.sin(cycle)
    im=Image.new("RGBA",(W*F,H*F));d=ImageDraw.Draw(im)
    col=COLORS[key];dark=(31,24,28);light=tuple(min(255,x+65) for x in col)
    def pt(p):return (round(p[0]*F),round(p[1]*F))
    def poly(pts,c,edge=None):
        d.polygon([pt(p) for p in pts],fill=c)
        if edge:d.line([pt(p) for p in pts+[pts[0]]],fill=edge,width=2*F,joint="curve")
    def ell(x,y,rx,ry,c,edge=None,w=1):
        d.ellipse((round((x-rx)*F),round((y-ry)*F),round((x+rx)*F),round((y+ry)*F)),fill=c,outline=edge,width=w*F)
    def line(pts,c,width):d.line([pt(p) for p in pts],fill=c,width=max(1,int(width*F)),joint="curve")
    def joint(a,b,c,width,edge=dark):
        line([a,b,c],edge,width+5);line([a,b,c],col,width);line([(a[0]-1,a[1]-2),(b[0]-1,b[1]-2),(c[0]-1,c[1]-2)],light,max(1,width//4))
    if key in SOURCES:
        j=(len(src)-2+int(t>.45)) if strike and len(src)>=8 else int(i*len(src)/N)%len(src)
        base=src[j].copy();base=ImageOps.contain(base,(220*F,174*F),Image.Resampling.LANCZOS)
        alpha=base.getchannel("A")
        pigment=ImageOps.colorize(ImageOps.grayscale(base.convert("RGB")),(19,16,24),light)
        base=Image.blend(base.convert("RGB"),pigment,.72).convert("RGBA");base.putalpha(alpha)
        x=130-int(swing*18);y=193 if key=="obsidian" else 191+int(beat*4)
        im.alpha_composite(base,(x*F-base.width//2,y*F-base.height))
        d=ImageDraw.Draw(im)
        if key=="obsidian":
            # Armour seams and glowing fissures follow the thorax in the original frames.
            for j in range(3):
                xx=128+j*24-int(swing*18);yy=108+j*5
                line([(xx-9,yy-18),(xx+4,yy-5),(xx-2,yy+7)],(67,63,94),3)
                if charge or strike:line([(xx-9,yy-18),(xx+4,yy-5),(xx-2,yy+7)],light,1)
        else:
            for j in range(6):
                a=cycle+j*math.tau/6
                ell(130+math.cos(a)*95,105+math.sin(a)*58,2,2,light)
    elif key=="forest":
        # Root legs articulate independently; trunk, branching arms and canopy are layered.
        bob=3*beat if walk else 1.8*beat
        for j in range(5):
            x=102+j*17;phase=cycle+j*1.6
            foot=(x+(j-2)*19+math.sin(phase)*(13 if walk else 3),190-max(0,math.cos(phase))*(12 if walk else 0))
            joint((x,134+bob),(x+(j-2)*12,163+bob),foot,10)
            line([foot,(foot[0]+(j-2)*8,194)],(83,62,36),4)
        # Trunk plates with irregular bark edges and inset mineral heart.
        poly([(92,145),(78,112),(84,64),(108,39),(143,34),(167,63),(179,102),(158,148),(128,160)],(74,54,38),dark)
        for j in range(8):
            x=88+j*10
            line([(x,66+abs(j-3)*4),(x-3,99),(x+6,133)],(118+3*j,87+2*j,51),4)
            line([(x+3,72),(x,104),(x+8,137)],(44,34,28),2)
        for side in (-1,1):
            shoulder=(125+side*35,87+bob)
            elbow=(125+side*(64+12*swing),116-34*swing+bob)
            hand=(125+side*(88+15*swing),157-53*swing+bob)
            joint(shoulder,elbow,hand,13)
            for j in range(3):line([hand,(hand[0]+side*(15+j*3),hand[1]-7+j*8)],(98,72,42),4)
        # Dense canopy with layered leaves, not a single flat polygon.
        rng=random.Random(44)
        for j in range(44):
            a=rng.uniform(0,math.tau);r=rng.uniform(0,1)
            x=126+math.cos(a)*62*r;y=48+math.sin(a)*35*r+bob
            c=(53+rng.randrange(45),80+rng.randrange(62),35+rng.randrange(28))
            ell(x,y,rng.uniform(8,15),rng.uniform(5,11),c,(34,52,29))
        ell(124,100+bob,24,29,(36,48,31),dark,2)
        for j in range(10,0,-1):
            ell(124,100+bob,j*1.8,j*2.15,(45+j*5,110+j*10,48+j*4))
        ell(118,92+bob,5,7,(215,255,158))
    else:
        # Side-profile dragon, segmented tail, hinged wings and moving jaw/feet.
        bob=3*beat if walk else 1.5*beat
        body=(147,125+bob)
        tail=[(163,128+bob),(194,142+bob),(222,132+beat*10),(241,102+beat*15)]
        line(tail,dark,23);line(tail,(92,52,36),17);line(tail,(177,91,46),6)
        for j in range(3):
            x,y=tail[j+1];poly([(x-8,y-5),(x,y-23),(x+8,y-4)],(116,69,42),dark)
        for side in (1,-1):
            root=(149,107+bob);tip=(182+side*18,29+beat*20+side*7-18*swing)
            outer=(239 if side==1 else 206,67+beat*12+side*9)
            poly([root,tip,outer,(217,110+beat*7),(184,96),(164,129)],(77,41,38) if side==1 else (101,47,37),dark)
            for q in (tip,outer,(217,110+beat*7),(184,96)):
                line([root,q],(191,106,65),3)
        ell(*body,50,31,(105,61,40),dark,3)
        for j in range(6):
            ell(109+j*14,123+bob,12,24,(124+j*4,68+j*3,40),dark)
            ell(107+j*14,112+bob,7,9,(176+j*3,101+j*2,53))
        neck=[(111,123+bob),(89,92-15*swing+bob),(62,86-18*swing+bob)]
        line(neck,dark,31);line(neck,(137,75,42),24);line(neck,(188,112,54),8)
        hx=52-int(13*swing);hy=80-int(18*swing)+bob
        poly([(hx-30,hy-8),(hx+8,hy-24),(hx+28,hy-11),(hx+25,hy+11),(hx-28,hy+12)],(130,73,43),dark)
        poly([(hx+6,hy-16),(hx+21,hy-44),(hx+26,hy-13)],(232,174,94),dark)
        poly([(hx-25,hy+11),(hx+22,hy+10),(hx+8,hy+22+13*swing),(hx-25,hy+19+8*swing)],(99,51,33),dark)
        ell(hx-7,hy-6,5,4,(255,213,94));ell(hx-8,hy-6,1,3,(29,20,19))
        for j in range(4):
            x=109+j*19;ph=cycle+j*2
            foot=(x+math.sin(ph)*(13 if walk else 2),190-max(0,math.cos(ph))*(11 if walk else 0))
            joint((x,143+bob),(x-13,163+bob),foot,11)
            for z in range(3):line([foot,(foot[0]-12+z*4,193)],(232,184,110),3)
        if strike:
            for j in range(7):
                x=hx-30-j*7;y=hy+8+math.sin(j+t*8)*5
                ell(x,y,5+j*.7,3+j*.35,(255,156+j*10,45,190))
    if row=="charge":
        a=Image.new("RGBA",im.size);ad=ImageDraw.Draw(a);r=round(37+73*t)
        ad.ellipse(((130-r)*F, (193-11)*F,(130+r)*F,(193+11)*F),outline=(*light,170),width=3*F)
        im=Image.alpha_composite(a,im)
    if row=="death":
        # Dissolve from the outside inward over the actual drawn silhouette.
        pix=im.load();rng=random.Random(103)
        for y in range(im.height):
            for x in range(im.width):
                r,g,b,a=pix[x,y]
                if a and (rng.random()<t*.86 or y>im.height*(1-.18*t)):pix[x,y]=(r,g,b,int(a*(1-t)))
    return im.resize((W,H),Image.Resampling.LANCZOS)
def bake():
    data=original();out=ROOT/"assets";preview=Path("/tmp/battlebees-new-bosses");preview.mkdir(exist_ok=True)
    for k in COLORS:
        src=source_frames(data,SOURCES[k]) if k in SOURCES else []
        atlas=Image.new("RGBA",(W*N,H*len(ROWS)))
        for j,row in enumerate(ROWS):
            frames=[]
            for i in range(N):
                f=render(k,row,i,src);atlas.paste(f,(i*W,j*H));frames.append(f)
            frames[0].save(preview/(k+"-"+row+".png"))
            frames[0].save(preview/(k+"-"+row+".gif"),save_all=True,append_images=frames[1:],duration=85,loop=0,disposal=2)
        atlas.save(out/("guardian_"+k+".png"),optimize=True)
        print(k,atlas.size,flush=True)
if __name__=="__main__":bake()
