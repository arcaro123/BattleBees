"""Generate animation atlas from the approved illustrated titan, without polygon overlays."""
from PIL import Image,ImageEnhance
import io,base64,hashlib,math
def bake_titan(root):
    data=base64.b64decode((root/"assets/tita_amber.webp.b64").read_text())
    assert hashlib.sha256(data).hexdigest()=="93b286f7d971ae5b343c7a5246fa85897aa34e6c7f1043687eea8cb70c40dbdd"
    src=Image.open(io.BytesIO(data)).convert("RGBA")
    W,H=300,220
    sprite=src.resize((270,181),Image.Resampling.LANCZOS)
    atlas=Image.new("RGBA",(W*8,H*5))
    # Animated mesh deforms limbs in alternating directions; feet remain planted
    # at the bottom of the canvas. Attack and collapse use distinct poses.
    for row in range(5):
        for i in range(8):
            t=i/7;wave=math.sin(i*math.tau/8)
            im=Image.new("RGBA",(W,H));body=sprite.copy()
            if row==1 or row==0:
                # Warp alternating lower-body regions, not a whole-sprite bob.
                mesh=[];bw,bh=body.size
                def pos(x,y):
                    lower=max(0,(y-bh*.60)/(bh*.40))
                    upper=max(0,1-y/(bh*.65))
                    side=math.sin(x/bw*math.pi*3)
                    amp=4 if row==0 else 13
                    return (x+amp*wave*lower*side+upper*wave*2,y+amp*.30*wave*lower*side)
                for y in range(0,bh,10):
                    for x in range(0,bw,10):
                        x2=min(bw,x+10);y2=min(bh,y+10)
                        mesh.append(((x,y,x2,y2),(*pos(x,y),*pos(x,y2),*pos(x2,y2),*pos(x2,y))))
                body=body.transform(body.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
                dy=round(abs(wave)*(2 if row==0 else 5))
                im.alpha_composite(body,((W-body.width)//2,H-body.height-4-dy))
            elif row==2 or row==3:
                arc=math.sin(t*math.pi)
                body=body.rotate((-12 if row==2 else 7)*arc,Image.Resampling.BICUBIC,expand=True)
                body.thumbnail((W-2,H-4),Image.Resampling.LANCZOS)
                if row==3:
                    bright=ImageEnhance.Brightness(body.convert("RGB")).enhance(1+.55*arc)
                    bright.putalpha(body.getchannel("A"));body=bright
                im.alpha_composite(body,(max(0,(W-body.width)//2-round(13*arc)),H-body.height-4))
            else:
                body=body.resize((270, max(16,round(181*(1-.83*t)))),Image.Resampling.LANCZOS)
                body=body.rotate(-14*t,Image.Resampling.BICUBIC,expand=True)
                body.thumbnail((W-2,H-4),Image.Resampling.LANCZOS)
                body.putalpha(body.getchannel("A").point(lambda a:round(a*(1-t))))
                im.alpha_composite(body,((W-body.width)//2,H-body.height-4))
            atlas.alpha_composite(im,(i*W,row*H))
    atlas.save(root/"assets/titan_atlas.png",optimize=True)
