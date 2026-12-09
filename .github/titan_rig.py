"""Layered 2D rig. Independent limb pivots, foot IK, timed slam and amber collapse."""
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import math, random
N=24; W,H=300,220; S=.60; CW,CH=492,366; OFF=(36,50)
PARTS={
 'left_arm': ([(130,201),(165,197),(190,215),(180,257),(152,290),(111,305),(90,288),(96,258),(125,236)],(159,226)),
 'left_claw': ([(96,256),(145,279),(131,316),(112,332),(141,356),(141,410),(100,423),(70,438),(0,438),(0,343),(47,295),(68,274)],(112,289)),
 'right_arm': ([(345,199),(411,190),(445,217),(471,237),(510,271),(473,307),(430,278),(409,249),(366,235)],(379,214)),
 'right_claw': ([(471,253),(527,220),(569,268),(574,323),(616,363),(618,449),(545,467),(423,454),(410,376),(450,325)],(477,278)),
 'left_thigh': ([(231,282),(284,290),(280,328),(245,364),(198,366),(174,341),(192,310)],(240,302)),
 'left_foot': ([(198,340),(245,341),(253,374),(284,392),(311,430),(120,444),(120,405),(158,388)],(222,350)),
 'right_thigh': ([(320,272),(371,273),(421,321),(425,356),(381,375),(338,343),(298,313)],(342,301)),
 'right_foot': ([(370,340),(425,337),(447,374),(482,419),(466,444),(289,444),(295,409),(333,386)],(390,352)),
}
ORDER=['left_thigh','left_foot','right_thigh','right_foot','left_arm','left_claw','right_arm','right_claw']
def xy(p):return (p[0]*S,p[1]*S)
def plus(a,b):return (a[0]+b[0],a[1]+b[1])
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def rot(p,a):return (p[0]*math.cos(a)-p[1]*math.sin(a),p[0]*math.sin(a)+p[1]*math.cos(a))
def smooth(t):return t*t*(3-2*t)
def key(t,frames):
 for (a,v),(b,w) in zip(frames,frames[1:]):
  if t<=b:return v+(w-v)*smooth(max(0,(t-a)/(b-a)))
 return frames[-1][1]
def split(src):
 src=src.convert('RGBA').resize((420,282),Image.Resampling.LANCZOS)
 alpha=src.getchannel('A');taken=Image.new('L',src.size);layers={}
 for name in reversed(ORDER):
  mask=Image.new('L',src.size);ImageDraw.Draw(mask).polygon([xy(v) for v in PARTS[name][0]],fill=255)
  mask=mask.filter(ImageFilter.GaussianBlur(.45));mask=ImageChops.multiply(mask,ImageChops.invert(taken));taken=ImageChops.lighter(taken,mask)
  im=src.copy();im.putalpha(ImageChops.multiply(alpha,mask));layers[name]=im
 body=src.copy();body.putalpha(ImageChops.multiply(alpha,ImageChops.invert(taken)));layers['body']=body
 return layers
def transform(im,pivot,target,angle=0):
 c,s=math.cos(angle),math.sin(angle);px,py=pivot;tx,ty=target
 return im.transform((CW,CH),Image.Transform.AFFINE,(c,s,px-c*tx-s*ty,-s,c,py+s*tx-c*ty),Image.Resampling.BICUBIC)
def limb(out,layers,upper,lower,hip,ang1,ang2):
 p=xy(PARTS[upper][1]);q=xy(PARTS[lower][1]);joint=plus(hip,rot(sub(q,p),ang1))
 out.alpha_composite(transform(layers[upper],p,hip,ang1));out.alpha_composite(transform(layers[lower],q,joint,ang1+ang2))
def leg(out,layers,side,hip,step,lift):
 upper=side+'_thigh';lower=side+'_foot';p=xy(PARTS[upper][1]);q=xy(PARTS[lower][1]);ankle=xy((190,414) if side=='left' else (392,417));v=sub(q,p);w=sub(ankle,q);l1=math.hypot(*v);l2=math.hypot(*w)
 target=plus(plus(ankle,OFF),(step,-lift));delta=sub(target,hip);dist=min(l1+l2-.2,max(abs(l1-l2)+.2,math.hypot(*delta)))
 direction=math.atan2(delta[1],delta[0]);bend=-1 if v[0]*w[1]-v[1]*w[0]>0 else 1
 a=direction+bend*math.acos(max(-1,min(1,(dist*dist+l1*l1-l2*l2)/(2*dist*l1))))
 b=direction-bend*math.acos(max(-1,min(1,(dist*dist+l2*l2-l1*l1)/(2*dist*l2))))
 r1=a-math.atan2(v[1],v[0]);r2=b-math.atan2(w[1],w[0]);limb(out,layers,upper,lower,hip,r1,r2-r1)
def planted_arm(out,layers,hip):
 # The non-striking hand stays on the ground during the entire slam.
 upper='right_arm';lower='right_claw';p=xy(PARTS[upper][1]);q=xy(PARTS[lower][1]);hand=xy((548,437))
 v=sub(q,p);w=sub(hand,q);l1=math.hypot(*v);l2=math.hypot(*w)
 target=plus(hand,OFF);delta=sub(target,hip)
 dist=min(l1+l2-.2,max(abs(l1-l2)+.2,math.hypot(*delta)))
 direction=math.atan2(delta[1],delta[0]);bend=-1 if v[0]*w[1]-v[1]*w[0]>0 else 1
 a=direction+bend*math.acos(max(-1,min(1,(dist*dist+l1*l1-l2*l2)/(2*dist*l1))))
 b=direction-bend*math.acos(max(-1,min(1,(dist*dist+l2*l2-l1*l1)/(2*dist*l2))))
 r1=a-math.atan2(v[1],v[0]);r2=b-math.atan2(w[1],w[0])
 limb(out,layers,upper,lower,hip,r1,r2-r1)

def honey(out,t,impact=False):
 d=ImageDraw.Draw(out,'RGBA');ground=OFF[1]+260;rng=random.Random(44)
 if impact:
  q=max(0,min(1,t));r=8+q*58
  d.ellipse((75-r,ground-6-r*.15,75+r,ground+6+r*.15),outline=(255,188,58,round(210*(1-q))),width=3)
  for i in range(14):
   x=75+rng.uniform(-1,1)*r;y=ground-math.sin(math.pi*q)*rng.uniform(12,48)
   d.ellipse((x-2,y-2,x+2,y+2),fill=(255,202,79,round(230*(1-q))))
 else:
  q=max(0,min(1,t));r=15+100*smooth(q);cx=OFF[0]+210
  d.ellipse((cx-r,ground-4-r*.11,cx+r,ground+5+r*.11),fill=(132,65,11,220))
  d.ellipse((cx-r+3,ground-3-r*.09,cx+r-3,ground+3+r*.09),fill=(229,136,18,235))
  d.arc((cx-r+6,ground-2-r*.07,cx+r-6,ground+3+r*.07),180,335,fill=(255,222,100,245),width=2)
  for i in range(25):
   delay=rng.uniform(0,.35);u=max(0,(q-delay)/(1-delay));x=cx+rng.uniform(-110,110)*u;y=min(ground,ground-rng.uniform(60,200)*(1-u*u));rr=2+rng.random()*4
   d.ellipse((x-rr,y-rr*1.3,x+rr,y+rr*1.3),fill=(237,146,23,240));d.ellipse((x-rr*.5,y-rr*.65,x,y),fill=(255,232,138,240))
def render(layers,action,i):
 t=i/(N-1);phase=i/N*math.tau;out=Image.new('RGBA',(CW,CH));bob=0;lean=0;arm=0;elbow=0;support=0
 if action=='walk':bob=-2.3*abs(math.sin(phase));lean=math.sin(phase)*.025;arm=.13*math.sin(phase);elbow=.12*math.sin(phase)
 if action in ('attack','charge'):
  # A long anticipation, short hold, then a continuous downswing ending at impact.
  # The special attack's runtime switches to the attack recovery at this point.
  if action=='charge':t=key(t,[(0,0),(.60,.52),(.78,.52),(1,.66)])
  arm=math.radians(key(t,[(0,0),(.18,28),(.38,91),(.52,98),(.66,-9),(.80,-12),(1,0)]));elbow=math.radians(key(t,[(0,0),(.35,25),(.49,12),(.66,1),(1,0)]));lean=math.radians(key(t,[(0,0),(.45,6),(.67,-7),(1,0)]));bob=key(t,[(0,0),(.45,-4),(.68,6),(1,0)]);support=-arm*.12
 if action=='idle':bob=-1.2*math.sin(phase);arm=.025*math.sin(phase)
 center=xy((300,290));target=plus(plus(center,OFF),(0,bob))
 def joint(p):return plus(target,rot(sub(xy(p),center),lean))
 if action=='death':
  honey(out,t);rng=random.Random(73)
  for piece,p in layers['fragments']:
   delay=rng.uniform(0,.24);q=max(0,(t-delay)/(1-delay));cx=p[0]+rng.uniform(-65,65)*q;cy=min(OFF[1]+260-piece.height*.25,p[1]+210*q*q)
   tinted=Image.new('RGBA',piece.size,(220,129,24,255));tinted.putalpha(piece.getchannel('A'));piece=Image.blend(piece,tinted,min(.8,q*.9));piece=piece.rotate(rng.uniform(-110,110)*q,Image.Resampling.BICUBIC,expand=True);piece.putalpha(piece.getchannel('A').point(lambda a:round(a*max(0,1-q**2))))
   out.alpha_composite(piece,(round(cx-piece.width/2),round(cy-piece.height/2)))
 else:
  for side,offset in [('left',0),('right',math.pi)]:
   step=lift=0
   if action=='walk':
    u=((phase+offset)/math.tau)%1
    if u<.56:step=-13+26*u/.56;lift=0
    else:
     q=(u-.56)/.44;step=13-26*smooth(q);lift=14*math.sin(math.pi*q)
   leg(out,layers,side,joint(PARTS[side+'_thigh'][1]),step,lift)
  out.alpha_composite(transform(layers['body'],center,target,lean))
  if action in ('attack','charge'):planted_arm(out,layers,joint(PARTS['right_arm'][1]))
  else:limb(out,layers,'right_arm','right_claw',joint(PARTS['right_arm'][1]),-arm*.45+support,elbow*-.3)
  limb(out,layers,'left_arm','left_claw',joint(PARTS['left_arm'][1]),arm+lean,elbow)
  if action=='attack' and t>.66:honey(out,(t-.66)/.34,True)
 out=out.crop((0,0,CW,OFF[1]+267));out.thumbnail((W,H),Image.Resampling.LANCZOS)
 frame=Image.new('RGBA',(W,H));frame.alpha_composite(out,((W-out.width)//2,H-out.height));return frame
def fragments(src):
 im=src.convert('RGBA').resize((420,282),Image.Resampling.LANCZOS)
 rng=random.Random(96);pts=[];alpha=im.getchannel('A')
 while len(pts)<32:
  x=rng.randrange(420);y=rng.randrange(282)
  if alpha.getpixel((x,y))>180:pts.append((x,y))
 result=[]
 for x,y in pts:
  poly=[(0.,0.),(420.,0.),(420.,282.),(0.,282.)]
  for xx,yy in pts:
   if (xx,yy)==(x,y):continue
   dx,dy=xx-x,yy-y;c=(xx*xx+yy*yy-x*x-y*y)/2
   clipped=[]
   for a,b in zip(poly,poly[1:]+poly[:1]):
    fa=a[0]*dx+a[1]*dy-c;fb=b[0]*dx+b[1]*dy-c
    if fa<=0:clipped.append(a)
    if (fa<=0)!=(fb<=0):
     q=fa/(fa-fb);clipped.append((a[0]+q*(b[0]-a[0]),a[1]+q*(b[1]-a[1])))
   poly=clipped
   if not poly:break
  if not poly:continue
  m=Image.new('L',im.size);ImageDraw.Draw(m).polygon(poly,fill=255);part=im.copy();part.putalpha(ImageChops.multiply(alpha,m));bb=part.getbbox()
  if bb:result.append((part.crop(bb),plus(((bb[0]+bb[2])/2,(bb[1]+bb[3])/2),OFF)))
 return result
def make_atlas(src):
 layers=split(src);layers['fragments']=fragments(src);atlas=Image.new('RGBA',(W*N,H*5));frames={}
 for j,action in enumerate(('idle','walk','attack','charge','death')):
  frames[action]=[render(layers,action,i) for i in range(N)]
  for i,im in enumerate(frames[action]):atlas.alpha_composite(im,(W*i,H*j))
 return atlas,frames
