"""B5 art pass: coherent dark-fantasy materials, articulated creature silhouettes."""
import math,random
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
from boss_materials import Painter,F,shade,mix,smooth
ROOT=Path(__file__).resolve().parents[1]
W,H,N=260,210,16
ROWS=("idle","walk","attack","charge","death")
COLORS={"obsidian":(116,124,159),"void":(163,91,188),"forest":(125,149,74),"dragon":(180,101,49)}
def render(key,row,i):
    t=i/(N-1);phase=math.tau*i/N
    walk=row=="walk";strike=row=="attack";charge=row=="charge"
    # Charge and attack have a continuous anticipation / impact / recovery.
    amount=smooth(min(1,t/.5)) if charge else (math.sin(math.pi*t)**1.4 if strike else 0.)
    beat=math.sin(phase);bob=2*beat if walk else .8*beat
    p=Painter(W,H);col=COLORS[key];gold=(218,142,40);bone=(180,141,94);bark=(107,75,47)
    def step(j,scale=12):
        ph=phase+j*math.pi/2
        return (math.sin(ph)*scale,max(0,math.cos(ph))*scale*.75) if walk else (0,0)
    if key=="obsidian":
        # Low, wide six-legged beetle; articulated legs and layered dark chitin.
        xoff=-12*amount if strike else 0;cy=124+bob
        for back in (True,False):
            if not back:
                # Thorax, abdomen, head and interlocking armour panels.
                p.ellipse(158+xoff,cy,73,43,shade(col,.66))
                for j in range(5):
                    x=114+j*22+xoff;y=cy-4
                    p.plate([(x-14,y-28),(x+9,y-42),(x+24,y-25),(x+20,y+19),(x+5,y+35),(x-17,y+16)],col)
                    p.vein([(x-8,y-25),(x+7,y-31),(x+16,y-20)],(196,157,92),1)
                p.ellipse(93+xoff,cy+4,39,39,shade(col,.82))
                p.plate([(66+xoff,cy-11),(76+xoff,cy-35),(108+xoff,cy-45),(128+xoff,cy-20),(122+xoff,cy+17),(100+xoff,cy+28)],col)
                p.glow(88+xoff,cy+4,9,gold if charge else (201,112,45))
                # Distinct forward horn, not a rescaled ordinary enemy.
                p.plate([(65+xoff,cy+10),(43+xoff,cy+4),(19+xoff,cy-12-24*amount),(32+xoff,cy+19),(54+xoff,cy+27),(78+xoff,cy+24)],shade(col,1.05))
                p.plate([(76+xoff,cy-21),(61+xoff,cy-40),(57+xoff,cy-12),(67+xoff,cy+2)],col)
                p.glow(61+xoff,cy+6,3,(255,185,69))
            for j in range(3):
                x=92+j*42+xoff;dx,lift=step(j+(1 if back else 0))
                hip=(x,cy+16);knee=(x+(j-1)*23,cy+38+(0 if back else 8))
                foot=(x+(j-1)*37+dx,190-lift-(13 if back else 0))
                c=shade(col,.62 if back else .93)
                p.joint(hip,knee,foot,13 if back else 16,c,"stone")
                p.claw(*foot,-1,.12,16,bone)
    elif key=="void":
        # Four independently hinged torn crystal wings, a segmented moth abdomen.
        body=(128,122+bob)
        flap=math.sin(phase)*(24 if walk else 15)
        for side in (-1,1):
            root=(body[0]+side*10,body[1]-16)
            for lower in (True,False):
                a=side
                tip=(root[0]+a*(91 if not lower else 77),35+flap*a*.52+(64 if lower else 0)-12*amount)
                edge=(root[0]+a*(106 if not lower else 93),82+flap*a*.35+(52 if lower else 0))
                tail=(root[0]+a*(58 if not lower else 50),130+flap*a*.26+(35 if lower else 0))
                p.wing(root,tip,edge,tail,shade(col,.64),(132,77,159) if lower else (174,104,197))
                for q in (tip,edge,tail):
                    p.glow(q[0]*.63+root[0]*.37,q[1]*.63+root[1]*.37,3,(190,111,238))
        for j in range(5):
            p.ellipse(128,140+j*8+bob,23-j*2,16-j*.4,shade(col,.7),"stone")
        for side in (-1,1):
            for j in range(3):
                y=121+j*15+bob
                p.joint((128+side*13,y),(128+side*(32+j*5),y+9+beat*3),(128+side*(44+j*6),y+24),5,bark)
        p.ellipse(128,114+bob,28,40,col,"bark")
        p.glow(128,118+bob,13,(174,84,225))
        p.plate([(102,89+bob),(115,68+bob),(140,68+bob),(155,91+bob),(140,105+bob),(117,105+bob)],shade(col,.70))
        for side in (-1,1):
            p.glow(128+side*12,86+bob,5,(222,144,255))
            p.segment((128+side*12,75+bob),(128+side*32,43+bob+beat*4),5,bone)
            p.segment((128+side*32,43+bob+beat*4),(128+side*52,32+bob+beat*7),3,col)
    elif key=="forest":
        # Four root legs, gnarled arms, crown of thorns and moss, amber-green heart.
        cy=103+bob
        for j in (0,3,1,2):
            x=91+j*26;dx,lift=step(j)
            foot=(x+(j-1.5)*22+dx,192-lift)
            p.joint((x,cy+28),(x+(j-1.5)*18,cy+65),foot,17,bark)
            for z in range(3):p.claw(foot[0]+z*5-5,foot[1],(z-1)*.7,.4,13,bone)
        for side in (-1,1):
            for j in range(3):
                a=(128+side*(23+j*7),cy-25)
                b=(128+side*(48+j*8),cy-65-j*3)
                c=(128+side*(66+j*11),cy-90+j*8+beat*2)
                p.joint(a,b,c,9-j,bark)
                p.claw(*c,side*.6,-.85,15,bone)
        p.plate([(85,cy+30),(79,cy-12),(91,cy-47),(123,cy-60),(158,cy-49),(176,cy-15),(167,cy+35),(134,cy+50),(106,cy+43)],bark,"bark")
        for j in range(5):
            x=94+j*16
            p.segment((x,cy-35),(x+math.sin(j)*10,cy+29),14,shade(bark,1.15),"bark")
        rng=random.Random(44)
        for j in range(15):
            x=rng.uniform(83,173);y=cy-rng.uniform(43,66)
            p.ellipse(x,y,rng.uniform(5,12),rng.uniform(4,8),shade(col,rng.uniform(.65,1.15)),"bark")
        p.plate([(100,cy-10),(118,cy-28),(148,cy-24),(158,cy-4),(146,cy+28),(119,cy+33),(100,cy+12)],shade(bark,.58))
        p.glow(130,cy+3,17,(170,215,73))
        p.plate([(103,cy-48),(117,cy-64),(142,cy-63),(156,cy-46),(144,cy-30),(117,cy-31)],bark,"bark")
        p.glow(115,cy-44,3,(233,195,77));p.glow(143,cy-44,3,(233,195,77))
        for side in (1,-1):
            shoulder=(128+side*39,cy-14)
            elbow=(128+side*(65+10*amount),cy+19-36*amount)
            hand=(128+side*(91+8*amount),cy+60-58*amount)
            p.joint(shoulder,elbow,hand,19,bark)
            for j in range(3):p.claw(hand[0]+j*side*4,hand[1]+j*3,side*.7,.75,18,bone)
    else:
        # Long-necked, horned quadruped with articulated bat wings and segmented tail.
        cy=126+bob
        tail=[(163,cy+10),(192,cy+26),(220,cy+17+beat*8),(239,cy-5+beat*10),(246,cy-23+beat*8)]
        for j in range(3,-1,-1):
            p.segment(tail[j],tail[j+1],22-j*4,col)
            p.claw(tail[j][0],tail[j][1]-5,.25,-1,13-j,bone)
        for side in (1,-1):
            root=(143,cy-17)
            tip=(165+side*21,25+side*8+beat*13-amount*10)
            edge=(234-side*8,59+beat*13)
            lower=(211,113+beat*8)
            p.wing(root,tip,edge,lower,bark,(145,76,43))
            p.claw(*tip,-.15,-1,13,bone)
        for j in (0,2):
            x=105+j*27;dx,lift=step(j)
            p.joint((x,cy+15),(x-17,cy+34),(x+dx-12,180-lift),16,shade(col,.58),"stone")
        p.ellipse(144,cy,51,31,col)
        for j in range(6):
            x=103+j*15
            p.plate([(x-7,cy-19),(x+4,cy-34),(x+18,cy-23),(x+15,cy+9),(x+3,cy+22),(x-10,cy+7)],shade(col,1.08),"stone")
            p.claw(x+5,cy-26,.2,-1,13,bone)
        p.glow(113,cy-3,11,gold)
        neck=[(110,cy-3),(88,cy-29-amount*8),(68,cy-48-amount*9)]
        p.joint(*neck,27,col,"stone")
        hx=55-8*amount;hy=cy-48-amount*9
        p.plate([(hx-31,hy-8),(hx+5,hy-25),(hx+26,hy-14),(hx+21,hy+10),(hx-29,hy+11)],col)
        p.plate([(hx-29,hy+12),(hx+19,hy+11),(hx+7,hy+21+amount*11),(hx-27,hy+20+amount*9)],shade(col,.63))
        p.claw(hx+5,hy-18,.5,-1,29,bone);p.claw(hx+17,hy-10,.6,-1,19,bone)
        p.glow(hx-4,hy-7,5,(255,177,49))
        for j in (1,3):
            x=87+j*23;dx,lift=step(j)
            foot=(x+dx-13,192-lift)
            p.joint((x,cy+16),(x-13,cy+40),foot,18,col,"stone")
            for z in range(3):p.claw(foot[0]+z*3,foot[1],-1,.12,12-z,bone)
        if strike and .42<t<.80:
            d=ImageDraw.Draw(p.im)
            for j in range(5):
                x=hx-29-j*7;y=hy+13+math.sin(j+t*8)*3
                r=4+j*.7;d.ellipse(((x-r)*F,(y-r)*F,(x+r)*F,(y+r)*F),fill=(255,169,48,180))
    im=p.im
    if row=="charge":
        a=Image.new("RGBA",im.size);d=ImageDraw.Draw(a);r=round(40+78*t)
        d.ellipse(((130-r)*F,181*F,(130+r)*F,204*F),outline=(*col,190),width=2*F)
        im=Image.alpha_composite(a,im)
    if row=="death":
        # Drop textured chunks along deterministic trajectories rather than dissolve flat pixels.
        base=im.copy();im=Image.new("RGBA",base.size);rng=random.Random(73);d=ImageDraw.Draw(im)
        for y in range(0,H,22):
            for x in range(0,W,22):
                cut=base.crop((x*F,y*F,min(W,x+22)*F,min(H,y+22)*F))
                if not cut.getbbox():continue
                q=max(0,(t-rng.uniform(0,.18))/.82);q=min(q,1.)
                dx=rng.uniform(-30,30)*q;dy=min(194-y,90*q*q)
                cut=cut.rotate(rng.uniform(-75,75)*q,Image.Resampling.BICUBIC,expand=True)
                cut.putalpha(cut.getchannel("A").point(lambda a:int(a*(1-q))))
                im.alpha_composite(cut,(int((x+dx)*F),int((y+dy)*F)))
        if t>.35:
            r=20+60*smooth(t);d=ImageDraw.Draw(im);d.ellipse(((130-r)*F,192*F,(130+r)*F,200*F),fill=(163,88,14,round(220*(1-t*.35))))
    return im.resize((W,H),Image.Resampling.LANCZOS)
def bake():
    out=ROOT/"assets";preview=Path("/tmp/battlebees-new-bosses");preview.mkdir(exist_ok=True)
    for k in COLORS:
        atlas=Image.new("RGBA",(W*N,H*len(ROWS)))
        for j,row in enumerate(ROWS):
            frames=[render(k,row,i) for i in range(N)]
            for i,f in enumerate(frames):atlas.paste(f,(i*W,j*H))
            frames[0].save(preview/(k+"-"+row+".png"))
            frames[0].save(preview/(k+"-"+row+".gif"),save_all=True,append_images=frames[1:],duration=75,loop=0,disposal=2)
        atlas.save(out/("guardian_"+k+".png"),optimize=True)
        print(k,atlas.size,flush=True)
if __name__=="__main__":bake()
