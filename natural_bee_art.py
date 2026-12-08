"""Supersampled natural-history insect art. No mascot face or flat armor decals.
Species dimensions, wing pigmentation, banding, branches and mutations come
from the actual game catalog. All poses share a single native-size crop.
"""
import math,random

def continuous_pick(ramp,t,px,py,dith=None):
    f=max(0.,min(len(ramp)-1,t*(len(ramp)-1)))
    i=int(f);j=min(i+1,len(ramp)-1);k=f-i
    return tuple(round(a+(b-a)*k) for a,b in zip(ramp[i],ramp[j]))

def pose(n,sp,frame):
    c=n["Canvas"](105,87,sp.get("scale",1.0))
    nf=n["NF"];attack=0 if frame<nf else frame-nf+1
    phase=2*math.pi*frame/nf
    x0,x1,cy,hw=sp["abd"];tx,ty,rx,ry=sp["thx"];hx,hy,hr,hv=sp["head"]
    tilt=sp.get("tilt",-.14)+(0.10 if attack==1 else -.20 if attack==2 else .025*math.sin(phase))
    pk=sp.get("peak",.6);nt=sp.get("n_tail",1.6);nh=sp.get("n_head",2.4)
    ramp=n["make_ramp"];ep=n["ep"];pick=n["pick"];abdr=ramp(sp["abd_col"]);thr=ramp(sp["thx_col"])
    # Narrow compound eye and small head, proportional to the thorax.
    hr*=.90;hv*=.96
    def hair_ring(cx,cy,rx,ry,color,density,length,ang=0,seed=1):
        rng=random.Random(seed)
        for i in range(density):
            a=rng.uniform(0,math.tau);r=rng.uniform(.68,1.02)
            u,v=rx*math.cos(a)*r,ry*math.sin(a)*r
            xx=cx+u*math.cos(ang)-v*math.sin(ang);yy=cy+u*math.sin(ang)+v*math.cos(ang)
            l=length*rng.uniform(.45,1.3);a+=ang+rng.uniform(-.35,.35)
            tone=.78+.30*max(0,-math.sin(a))+rng.uniform(-.18,.18)
            col=tuple(max(0,min(255,round(z*tone))) for z in color[:3])+(235,)
            c.d.line(c.P([(xx,yy),(xx+math.cos(a)*l,yy+math.sin(a)*l)]),fill=col,width=max(1,int(c.k*.18)))
    def leg(points,back=False):
        # Tapered femur, tibia and tarsus, each with its own curved surface.
        col=(43,35,29) if back else (64,48,35)
        for i,(p,q) in enumerate(zip(points,points[1:])):
            dx,dy=q[0]-p[0],q[1]-p[1];l=math.hypot(dx,dy)
            if l<.15:continue
            w=(1.65,1.25,.62)[min(i,2)]*(.83 if back else 1.)
            ep(c,(p[0]+q[0])/2,(p[1]+q[1])/2,l*.55,w,col,ang=math.atan2(dy,dx),gloss=True,ol=False,rim=.08)
            if i<2:ep(c,*q,w*.79,w*.72,(77,57,38) if not back else col,gloss=True,ol=False)
        p=points[-1]
        c.d.line(c.P([p,(p[0]+1.6,p[1]+.6),(p[0]+2.4,p[1]-.5)]),fill=(43,32,25,255),width=max(1,round(c.k*.35)))
    def legs(back):
        for i,(ox,reach) in enumerate(((-7,-14),(0,-4),(6,11))):
            a=phase+i*1.35+(math.pi if back else 0)
            step=math.sin(a)*(1.8 if not attack else .5)
            root=(tx+ox,ty+ry*.35+(0 if back else 1.8))
            knee=(root[0]+reach*.48+(1 if back else 0),root[1]+5+(1 if back else 0))
            ankle=(root[0]+reach*.9+step,root[1]+13+1.7*math.cos(a))
            foot=(ankle[0]+reach*.28+2,ankle[1]+4.2)
            leg([root,knee,ankle,foot],back)
            if i==0 and not back and sp.get("pollen"):
                ep(c,ankle[0]+1,ankle[1]-2,3.8,2.4,sp["pollen"],ang=-.6,fur=.22,ol=False)
    # Back wing and six separate leg silhouettes; wings remain translucent.
    f=sp.get("wing_fill",(224,218,191,112))
    n["wings"](c,tx-1,ty-ry*.55,frame,sp.get("wing_len",32)*1.13,sp.get("wing_w",10)*1.04,f,sp.get("wing_edge",(118,95,61,210)))
    legs(True)
    pts=n["rot"](n["body_pts"](x0,x1,cy,hw,pk,nt,nh,steps=64),x1,cy,tilt)
    tail=n["rot"]([(x0+2,cy)],x1,cy,tilt)[0]
    if sp.get("stinger",True):
        ln=5+(4 if attack==2 else 0)
        c.poly([(tail[0]+2,tail[1]-1.7),(max(.2,tail[0]-ln),tail[1]+.7),(tail[0]+2,tail[1]+1.3)],(49,33,23,255))
    bands=[(bx,bw,ramp(bc)) for bx,bw,bc in sp.get("bands",[])]
    c.paint(pts,n["sh_abd"](x0,x1,cy,hw,pk,nt,nh,tilt,abdr,bands,min(.20,sp.get("fur_abd",.05)),sp.get("gloss",False),2,sp.get("grooves",7)),None)
    if sp.get("tufts_abd"):
        hair_ring((x0+x1)/2,cy,(x1-x0)*.47,hw*.90,sp["abd_col"],180,1.6,tilt,31)
    if sp.get("petiole"):ep(c,x1+1.5,cy+1,3.1,2.5,sp["abd_col"],ol=False)
    if sp.get("evolved_shell"):sp["evolved_shell"](c,tx,ty,rx,ry,frame)
    else:
        ep(c,tx,ty,rx,ry,sp["thx_col"],fur=.10,seed=4,ol=False,rim=.10)
        hair_ring(tx,ty,rx,ry,sp["thx_col"],340 if sp.get("fuzz_thx") else 125,2.4 if sp.get("fuzz_thx") else 1.,seed=4)
    legs(False)
    ep(c,hx,hy,hr,hv,sp["head_col"],fur=.07,seed=6,ol=False,rim=.12)
    hair_ring(hx,hy,hr,hv,sp["head_col"],100,.85,seed=6)
    # Eye is a dark, convex compound surface, never a white cartoon pupil.
    n["eye"](c,hx+hr*.32,hy-.4,hr*.54,hv*.76,ang=-.13,base=(24,22,20))
    for off in (-1.6,1.1):
        a=(hx+hr*.56,hy-hv*.55+off);b=(hx+hr+3,hy-hv-4+off);d=(hx+hr+12,hy-hv-1+off+1.3*math.sin(phase+off))
        c.d.line(c.P([a,b,d]),fill=(43,33,25,255),width=max(1,int(c.k*.80)),joint="curve")
        c.d.line(c.P([b,d]),fill=(101,76,45,255),width=max(1,int(c.k*.20)))
    ep(c,hx+hr*.67,hy+hv*.66,hr*.30,hv*.20,(59,41,26),ang=.55,gloss=True,ol=False)
    if sp.get("extra"):sp["extra"](c,frame)
    if sp.get("tail"):sp["tail"](c)
    return c.result()
