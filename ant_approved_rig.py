"""BattleAnts-only animation rig using the twelve approved original sprites.
The body stays painted; each visible articulated leg is segmented and posed
independently. The remaining nine species are role-specific adaptations.
"""
import base64,io,math
from PIL import Image,ImageDraw,ImageOps,ImageChops
from ant_approved_assets import ASSETS

# Hand-traced hip, knee and toe positions on the original 132x90 sprites.
LEGS={
 "worker":(((45,57),(29,65),(11,88)),((60,57),(55,68),(52,88)),((72,59),(78,65),(94,88))),
 "guard":(((48,60),(34,66),(16,88)),((60,59),(56,70),(55,88)),((72,60),(80,65),(96,88))),
 "scout":(((53,58),(38,65),(15,88)),((70,58),(64,68),(54,88)),((83,60),(91,69),(102,88))),
 "fire":(((48,63),(35,71),(20,88)),((64,61),(59,72),(55,88)),((75,62),(81,73),(90,88))),
 "acid":(((48,60),(36,71),(26,88)),((66,57),(64,72),(61,88)),((78,60),(84,72),(98,88))),
 "shield":(((50,60),(35,71),(20,88)),((68,59),(62,73),(59,88))),
 "medic":(((49,58),(33,68),(18,88)),((63,58),(59,71),(59,88)),((76,58),(84,67),(102,88))),
 "royal":(((50,60),(37,70),(20,88)),((66,60),(62,72),(59,88)),((81,60),(87,68),(104,88))),
 "leafcutter":(((48,62),(36,71),(22,88)),((65,61),(62,72),(60,88)),((78,62),(86,72),(97,88))),
 "crystal":(((49,58),(35,69),(16,88)),((65,57),(59,72),(56,88)),((79,59),(85,70),(100,88))),
 "obsidian":(((51,62),(35,73),(20,88)),((64,61),(59,75),(50,88)),((79,63),(86,71),(96,88))),
 "queen":(((58,56),(43,69),(24,88)),((69,64),(64,75),(60,88)),((88,60),(92,73),(100,88)),((96,58),(107,68),(123,88))),
}
# A related approved chassis, subtle palette and a unique role detail.
ADAPT={
 "harvester":("worker",(225,164,76),"grain"),
 "carpenter":("guard",(147,106,65),"wood"),
 "weaver":("scout",(205,181,212),"silk"),
 "trapjaw":("worker",(224,113,62),"jaw"),
 "fungus":("leafcutter",(171,199,112),"fungus"),
 "legionary":("guard",(218,83,70),"crest"),
 "mason":("shield",(149,160,169),"stone"),
 "amber":("acid",(244,158,50),"amber"),
 "hunter":("scout",(91,205,186),"hunter"),
}
SIZES={"scout":(94,66),"worker":(100,70),"guard":(122,83),"shield":(132,88),
       "royal":(142,95),"queen":(148,100),"obsidian":(145,96),"carpenter":(118,81),
       "legionary":(122,83),"harvester":(103,72),"trapjaw":(112,76),"hunter":(105,72)}
def load(key):
    b=base64.b64decode(ASSETS[key][0],validate=True)
    im=Image.open(io.BytesIO(b)).convert("RGBA")
    if im.size!=(132,90):raise ValueError((key,im.size))
    return im

def adapt(im,key):
    if key not in ADAPT:return im.copy()
    _,col,role=ADAPT[key]
    alpha=im.getchannel("A")
    grey=ImageOps.grayscale(im)
    rgb=Image.blend(im.convert("RGB"),ImageOps.colorize(grey,(24,18,26),col),.55)
    rgb.putalpha(alpha)
    d=ImageDraw.Draw(rgb)
    def shade(f):return tuple(max(0,min(255,round(v*f))) for v in col)+(255,)
    def gem(x,y,w,h):
        p=[(x-w,y),(x-w+2,y-h+3),(x,y-h),(x+w,y-2),(x+w-2,y+3),(x,y+5)]
        d.polygon(p,fill=(38,24,30,255));d.polygon(p[1:],fill=shade(.77));d.line(p[1:4],fill=shade(1.34),width=2)
    if role=="grain":
        for x,y in ((17,42),(26,38),(33,45)):
            d.ellipse((x-5,y-7,x+5,y+5),fill=shade(.52));d.ellipse((x-4,y-6,x+4,y+2),fill=shade(1.07));d.line((x-2,y-5,x+1,y-6),fill=shade(1.4))
    elif role=="wood":
        d.line((15,43,44,62),fill=(43,28,25,255),width=7);d.line((15,42,44,60),fill=shade(1.07),width=4)
        d.polygon([(34,45),(43,40),(51,47),(43,53)],fill=(109,143,147,255));d.line((35,44,43,41,49,46),fill=(209,220,211,255),width=2)
    elif role=="silk":
        for j in range(3):d.line((11,50+j*5,25,43+j*5,45,48+j*4),fill=shade(1.17),width=2)
    elif role=="jaw":
        for dy in (0,6):
            p=[(93,56+dy),(108,59+dy),(113,65+dy),(106,69+dy),(103,64+dy),(94,61+dy)]
            d.polygon(p,fill=(36,22,28,255));d.line(p[:3],fill=shade(1.35),width=2)
    elif role=="fungus":
        for x,y in ((25,34),(40,30),(54,35)):
            d.line((x,y+8,x,y-1),fill=(213,190,144,255),width=3)
            d.ellipse((x-7,y-6,x+7,y+3),fill=shade(.68));d.pieslice((x-7,y-6,x+7,y+3),180,360,fill=shade(1.2))
    elif role=="crest":
        d.line((36,43,47,37,56,41),fill=shade(1.35),width=3);gem(68,39,6,9)
    elif role=="stone":
        for x in (20,35):gem(x,46,8,7)
    elif role=="amber":
        for x,y in ((14,53),(25,47),(36,52)):gem(x,y,5,7)
    elif role=="hunter":
        d.line((15,51,28,44,40,47),fill=shade(1.27),width=2);gem(77,42,5,5)
    return rgb

def dist(p,a,b):
    vx=b[0]-a[0];vy=b[1]-a[1]
    t=max(0.,min(1.,((p[0]-a[0])*vx+(p[1]-a[1])*vy)/max(1,vx*vx+vy*vy)))
    return math.hypot(p[0]-a[0]-t*vx,p[1]-a[1]-t*vy),t

def segment(im,paths):
    # Assign original painted pixels to the closest traced limb, retaining the
    # abdomen, ornaments and head. All visible limbs use their own image layer.
    masks=[Image.new("L",im.size) for _ in range(2*len(paths))]
    alpha=im.getchannel("A");ap=alpha.load();mp=[m.load() for m in masks]
    for y in range(54,90):
        for x in range(132):
            if not ap[x,y]:continue
            best=(100,None)
            for j,path in enumerate(paths):
                if y<path[0][1]+2:continue
                for s in (0,1):
                    d,t=dist((x,y),path[s],path[s+1])
                    limit=4.8 if s==0 else 4.1
                    if d<limit and d<best[0]:best=(d,j*2+s)
            if best[1] is not None:mp[best[1]][x,y]=255
    union=Image.new("L",im.size)
    pieces=[]
    for mask in masks:
        union=ImageChops.lighter(union,mask)
        f=im.copy();f.putalpha(ImageChops.multiply(alpha,mask));pieces.append(f)
    body=im.copy();body.putalpha(ImageChops.multiply(alpha,ImageChops.invert(union)))
    return body,pieces

def pose_piece(piece,a,b,c,d):
    # Inverse affine maps an original textured upper/lower leg to its new
    # endpoints. Rotation and longitudinal flex preserve the painted width.
    ux=b[0]-a[0];uy=b[1]-a[1];old=math.hypot(ux,uy)
    vx=d[0]-c[0];vy=d[1]-c[1];new=math.hypot(vx,vy)
    if old<.01 or new<.01:return piece
    ux/=old;uy/=old;vx/=new;vy/=new
    q=old/new
    aa=ux*vx*q+uy*vy;bb=ux*vy*q-uy*vx
    cc=uy*vx*q-ux*vy;dd=uy*vy*q+ux*vx
    # All frames use the same padded coordinate system.
    cx,cy=c[0]+10,c[1]+4
    return piece.transform((152,100),Image.Transform.AFFINE,
        (aa,bb,a[0]-aa*cx-bb*cy,cc,dd,a[1]-cc*cx-dd*cy),Image.Resampling.NEAREST)

def frames(key):
    chassis=ADAPT[key][0] if key in ADAPT else key
    original=adapt(load(chassis),key)
    paths=LEGS[chassis]
    body,pieces=segment(original,paths)
    result=[]
    for i in range(8):
        canvas=Image.new("RGBA",(152,100))
        if i==0:
            canvas.alpha_composite(original,(10,4))
        else:
            t=i*math.tau/6 if i<6 else 0
            for j,(hip,knee,foot) in enumerate(paths):
                sw=math.sin(t+j*math.pi) if i<6 else (1.0 if i==6 else -.65)*(1 if j==len(paths)-1 else -.4)
                lift=max(0,math.cos(t+j*math.pi))*4 if i<6 else (4 if i==6 and j==len(paths)-1 else 0)
                k=(knee[0]+3.2*sw,knee[1]-lift*.35)
                f=(foot[0]+6.2*sw,foot[1]-lift)
                canvas.alpha_composite(pose_piece(pieces[2*j],hip,knee,hip,k))
                canvas.alpha_composite(pose_piece(pieces[2*j+1],knee,foot,k,f))
            canvas.alpha_composite(body,(10,4))
        result.append(canvas)
    w,h=SIZES.get(key,(112,76))
    ratio=min(w/152,h/100)
    size=(max(1,round(152*ratio)),max(1,round(100*ratio)))
    out=[]
    for f in result:
        f=f.resize(size,Image.Resampling.NEAREST)
        canvas=Image.new("RGBA",(w,h));canvas.alpha_composite(f,((w-size[0])//2,h-size[1]));out.append(canvas)
    return out
