"""Original BattleBees sprite pack, preserving the original art and animations."""
from functools import lru_cache
from pathlib import Path
import pickle,zlib,hashlib
from PIL import Image,ImageOps
from evolution import BRANCHES
@lru_cache(maxsize=1)
def source():
    with (Path(__file__).resolve().parent/"assets/sprites.bin").open("rb") as f:
        return pickle.load(f)["imgs"]
@lru_cache(maxsize=20)
def originals(key):
    return tuple(Image.frombytes(mode,size,zlib.decompress(raw)).convert("RGBA")
                 for mode,size,raw in source()["ally_"+key])
def render(n,key,bid,native_size,mutation=None):
    original=originals(key)
    assert all(im.size==tuple(native_size) for im in original)
    if not bid and not mutation:
        frames=[im.copy() for im in original]
        return frames,frames[0].copy()
    spec=BRANCHES[key][bid] if bid else None
    accent=tuple(spec["color"]) if spec else None
    tint={"fer":(229,105,66),"cui":(143,159,179),"vel":(110,206,221)}.get(mutation)
    digest=hashlib.sha256((key+str(bid)+str(mutation)).encode()).digest()
    frames=[]
    for im in original:
        rgb=im.convert("RGB");alpha=im.getchannel("A")
        gray=ImageOps.grayscale(rgb)
        if accent:
            color=ImageOps.colorize(gray,(12,10,9),accent)
            rgb=Image.blend(rgb,color,.21+digest[0]/255*.09)
        if tint:
            color=ImageOps.colorize(gray,(12,10,9),tint)
            rgb=Image.blend(rgb,color,.19+digest[1]/255*.08)
        frame=rgb.convert("RGBA");frame.putalpha(alpha);frames.append(frame)
    return frames,frames[0].copy()
