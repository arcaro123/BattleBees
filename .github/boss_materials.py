"""Material painter using the approved Titan illustration as the texture source.

All pieces are shaded and individually posed. Texture coordinates are local to
each part (no swimming texture when a leg moves). No new runtime dependency.
"""
from PIL import Image,ImageDraw,ImageOps,ImageChops,ImageFilter
from functools import lru_cache
import base64,io,math,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
F=2
@lru_cache(maxsize=1)
def source():
    im=Image.open(io.BytesIO(base64.b64decode((ROOT/"assets/tita_amber.webp.b64").read_text()))).convert("RGBA")
    return im

@lru_cache(maxsize=8)
def texture(material):
    im=source()
    # Normalized crops taken from bark, armor and amber membranes of the approved art.
    bounds={"bark":(.29,.48,.42,.68),"stone":(.47,.33,.56,.45),
            "amber":(.67,.27,.76,.39),"wing":(.77,.30,.87,.40)}
    a,b,c,d=bounds[material]
    tile=im.crop((int(im.width*a),int(im.height*b),int(im.width*c),int(im.height*d)))
    gray=ImageOps.autocontrast(ImageOps.grayscale(tile.convert("RGB")),cutoff=2)
    return gray.resize((192,192),Image.Resampling.LANCZOS)

def mix(a,b,t):return tuple(max(0,min(255,round(x+(y-x)*t))) for x,y in zip(a,b))
def shade(c,f):return tuple(max(0,min(255,round(x*f))) for x in c)
def smooth(t):return t*t*(3-2*t)
def limb_points(a,b,c,phase=0):return a,b,c

class Painter:
    def __init__(self,w,h):
        self.im=Image.new("RGBA",(w*F,h*F))
    def piece(self,points,color,material="stone",edge=True,oval=None):
        if oval:
            x,y,rx,ry=oval
            box=(math.floor(x-rx-3),math.floor(y-ry-3),math.ceil(x+rx+3),math.ceil(y+ry+3))
        else:
            box=(math.floor(min(x for x,y in points)-3),math.floor(min(y for x,y in points)-3),
                 math.ceil(max(x for x,y in points)+3),math.ceil(max(y for x,y in points)+3))
        x0,y0,x1,y1=box;w=max(1,(x1-x0)*F);h=max(1,(y1-y0)*F)
        mask=Image.new("L",(w,h));d=ImageDraw.Draw(mask)
        if oval:d.ellipse(((x-rx-x0)*F,(y-ry-y0)*F,(x+rx-x0)*F,(y+ry-y0)*F),fill=255)
        else:d.polygon([((x-x0)*F,(y-y0)*F) for x,y in points],fill=255)
        tex=texture(material).resize((w,h),Image.Resampling.BICUBIC)
        # Diffuse detail and bevel normal approximation on each individual part.
        blur=mask.filter(ImageFilter.GaussianBlur(max(2,min(w,h)*.095)))
        upper=ImageChops.subtract(blur,ImageChops.offset(blur,2*F,3*F),scale=1)
        lower=ImageChops.subtract(blur,ImageChops.offset(blur,-2*F,-3*F),scale=1)
        field=ImageChops.add(ImageChops.multiply(tex,Image.new("L",(w,h),148)),Image.new("L",(w,h),48))
        field=ImageChops.add(field,upper,scale=1)
        field=ImageChops.subtract(field,lower,scale=1)
        if material in ("amber","wing"):
            rgb=ImageOps.colorize(field,shade(color,.24),mix(color,(255,239,178),.60))
        else:
            rgb=ImageOps.colorize(field,shade(color,.20),mix(color,(226,204,163),.42))
        layer=rgb.convert("RGBA");layer.putalpha(mask)
        if edge:
            # Thin warm metal edge on armor; dark recesses below each plate.
            inner=mask.filter(ImageFilter.MinFilter(5))
            rim=ImageChops.subtract(mask,inner)
            contour=Image.new("RGBA",(w,h),shade(color,.36)+(255,));contour.putalpha(rim)
            layer=Image.alpha_composite(layer,contour)
            lit=ImageChops.multiply(rim,upper.point(lambda p:min(255,p*5)))
            highlights=Image.new("RGBA",(w,h),mix(color,(255,211,129),.68)+(255,));highlights.putalpha(lit)
            layer=Image.alpha_composite(layer,highlights)
        self.im.alpha_composite(layer,(x0*F,y0*F))
    def ellipse(self,x,y,rx,ry,c,mat="stone",edge=True):
        self.piece([],c,mat,edge,(x,y,rx,ry))
    def plate(self,points,c,mat="stone"):
        self.piece(points,c,mat)
    def segment(self,a,b,w,c,mat="bark"):
        dx,dy=b[0]-a[0],b[1]-a[1];l=max(.01,math.hypot(dx,dy));nx,ny=-dy/l,dx/l
        self.plate([(a[0]+nx*w*.55,a[1]+ny*w*.55),(b[0]+nx*w*.37,b[1]+ny*w*.37),
                    (b[0]-nx*w*.37,b[1]-ny*w*.37),(a[0]-nx*w*.55,a[1]-ny*w*.55)],c,mat)
        self.ellipse(a[0],a[1],w*.45,w*.45,c,mat)
    def joint(self,a,b,c,w,color,mat="bark"):
        self.segment(a,b,w,color,mat);self.segment(b,c,w*.82,color,mat)
    def claw(self,x,y,dx,dy,size,color):
        self.plate([(x-3,y-3),(x+dx*size*.48,y+dy*size*.42-3),
                    (x+dx*size,y+dy*size),(x+dx*size*.35,y+dy*size*.76+3),(x+3,y+3)],color,"amber")
    def glow(self,x,y,r,color):
        # Low-alpha local glow, then a crisp luminous material core.
        a=Image.new("RGBA",self.im.size);d=ImageDraw.Draw(a)
        d.ellipse(((x-r*1.35)*F,(y-r*1.35)*F,(x+r*1.35)*F,(y+r*1.35)*F),fill=(*color,95))
        self.im=Image.alpha_composite(self.im,a.filter(ImageFilter.GaussianBlur(r*.50*F)))
        self.ellipse(x,y,r*.75,r,color,"amber")
        ImageDraw.Draw(self.im).ellipse(((x-r*.20)*F,(y-r*.40)*F,(x+r*.12)*F,(y-r*.04)*F),fill=(255,238,172,255))
    def vein(self,points,c,width=2):
        ImageDraw.Draw(self.im).line([(round(x*F),round(y*F)) for x,y in points],fill=c,width=max(1,round(width*F)),joint="curve")
    def wing(self,root,tip,edge,lower,c,membrane):
        self.plate([root,tip,edge,lower],membrane,"wing")
        for q in (tip,edge,lower):
            self.segment(root,q,4,c,"bark")
        self.vein([tip,edge,lower],shade(c,.75),2)
