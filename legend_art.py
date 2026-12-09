"""Original procedural insignia and armour, composited over the existing animated bee frames.

Artwork stays aligned to the source sprite's alpha bounds. No new large atlases.
"""
import pygame,math
from render_cache import BoundedCache
_CACHE=BoundedCache(160)
PALETTE={
 "giant":((111,71,34),(224,157,58),(255,224,142)),
 "killer":((71,30,38),(183,56,60),(255,178,107)),
 "queen":((95,77,124),(213,182,96),(255,243,181)),
}
def clear():_CACHE.clear()
def frame(src,key,path=-1):
    if key not in PALETTE:return src
    cache=(src,key,path)
    if cache in _CACHE:return _CACHE[cache]
    out=src.copy()
    b=src.get_bounding_rect()
    if not b.w or not b.h:return src
    dark,metal,light=PALETTE[key]
    layer=pygame.Surface(src.get_size(),pygame.SRCALPHA)
    def pt(x,y):return (int(b.x+x*b.w),int(b.y+y*b.h))
    def poly(pts,c,w=0):pygame.draw.polygon(layer,c,[pt(x,y) for x,y in pts],w)
    def line(a,b,c,w=1):pygame.draw.line(layer,c,pt(*a),pt(*b),w)
    if key=="giant":
        # Overlapping plate segments, rounded at the central thorax.
        for j in range(3):
            x=.24+j*.16
            shape=[(x,.43),(x+.13,.34),(x+.22,.47),(x+.17,.67),(x+.04,.73),(x-.04,.57)]
            poly(shape,dark);poly(shape,metal,2)
            line((x,.45),(x+.13,.37),light,2)
        if path==0:poly([(.52,.38),(.65,.35),(.72,.49),(.61,.65),(.49,.53)],metal,2)
    elif key=="killer":
        for j in range(3):
            x=.25+j*.16
            poly([(x,.35),(x+.22,.44),(x+.04,.67),(x-.03,.55)],dark)
            line((x,.38),(x+.18,.45),metal,2)
            line((x+.18,.45),(x+.04,.64),light,1)
        if path==0:line((.58,.44),(.78,.57),light,3)
    else:
        poly([(.28,.42),(.48,.33),(.68,.42),(.60,.62),(.48,.69),(.36,.62)],dark)
        poly([(.28,.42),(.48,.33),(.68,.42),(.60,.62),(.48,.69),(.36,.62)],metal,2)
        poly([(.48,.40),(.56,.51),(.48,.62),(.40,.51)],light)
        line((.33,.46),(.48,.51),metal,2);line((.63,.46),(.48,.51),metal,2)
    # Restrict decorative pixels to the visible bee; the original wing/attack timing survives.
    mask=pygame.mask.from_surface(src)
    clip=mask.to_surface(setcolor=(255,255,255,255),unsetcolor=(0,0,0,0))
    layer.blit(clip,(0,0),special_flags=pygame.BLEND_RGBA_MULT)
    out.blit(layer,(0,0))
    _CACHE[cache]=out
    return out
