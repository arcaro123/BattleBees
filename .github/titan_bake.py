"""Bake articulated Titan animations in the development branch only."""
from PIL import Image
import io,base64
from titan_rig import make_atlas
def bake_titan(root):
    data=base64.b64decode((root/"assets/tita_amber.webp.b64").read_text())
    atlas,frames=make_atlas(Image.open(io.BytesIO(data)))
    atlas.save(root/"assets/titan_atlas.png",optimize=True)
    from pathlib import Path
    p=Path("/tmp/battlebees-titan-rig");p.mkdir(exist_ok=True)
    for name in ("idle","walk","attack","charge","death"):
        ims=[]
        for frame in frames[name]:
            bg=Image.new("RGBA",frame.size,(45,37,29,255));bg.alpha_composite(frame);ims.append(bg.convert("RGB"))
        ims[0].save(p/(name+".gif"),save_all=True,append_images=ims[1:],duration=65 if name=="walk" else 85,loop=0,disposal=2)
    print("Articulated Titan: 120 frames, independent limb pivots, ground impact and honey fragments")
