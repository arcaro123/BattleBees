"""Pixel-art variants derived from the game's actual animated sprites.

One-time generation during asset loading; same frame count and collision sizes.
"""
import pygame
from evolution import BRANCHES
def sprite_key(key,bid):
    return "ally_"+key+"__"+bid if bid else "ally_"+key
def decorate(im,spec):
    src=im.copy()
    c=spec["color"];w,h=src.get_size()
    # Restrained palette shift of the authentic sprite, plus readable silhouette details.
    tint=tuple(min(255,round(155+v*.39)) for v in c)
    src.fill((*tint,255),special_flags=pygame.BLEND_RGBA_MULT)
    box=im.get_bounding_rect()
    if not box.width:return src
    x=box.centerx;y=round(box.top+box.height*.65);r=max(4,min(11,box.height//6))
    dark=(43,34,32);light=tuple(min(255,k+32) for k in c)
    shape=spec["shape"]
    if shape in ("shield","ward","crest"):
        pts=[(x-r,y-r),(x+r,y-r),(x+r,y+1),(x,y+r),(x-r,y+1)]
        pygame.draw.polygon(src,dark,pts)
        pygame.draw.polygon(src,c,[(x-r+2,y-r+2),(x+r-2,y-r+2),(x+r-2,y),(x,y+r-2),(x-r+2,y)])
        if shape=="crest":pygame.draw.line(src,light,(x-r+3,y),(x+r-3,y),2)
        elif shape=="ward":pygame.draw.line(src,light,(x,y-r+3),(x,y+r-3),2)
        else:pygame.draw.line(src,light,(x-r+3,y-r+3),(x,y-r+3),2)
    elif shape=="horn":
        pygame.draw.polygon(src,dark,[(x-r,y+r),(x-r//2,y-r),(x+r,y-r//2),(x+r,y+r)])
        pygame.draw.polygon(src,c,[(x-r+2,y+r-2),(x,y-r+2),(x+r-2,y+r-2)])
        pygame.draw.line(src,light,(x,y-r+3),(x+r-3,y+r-3),2)
    elif shape=="cannon":
        pygame.draw.rect(src,dark,(x-r,y-r//2,2*r+2,r+2))
        pygame.draw.rect(src,c,(x-r+2,y-r//2+2,2*r-2,max(2,r-2)))
        pygame.draw.rect(src,light,(x+r-2,y-r//2,3,r+2))
    elif shape=="orb":
        pygame.draw.circle(src,dark,(x,y),r)
        pygame.draw.circle(src,c,(x,y),max(2,r-2))
        pygame.draw.circle(src,light,(x-r//3,y-r//3),max(1,r//3))
    else:
        pygame.draw.rect(src,dark,(x-r,y-r,2*r,2*r))
        pygame.draw.rect(src,c,(x-r+2,y-r+2,2*r-4,2*r-4))
        pygame.draw.line(src,light,(x-r+3,y),(x+r-3,y),2)
        pygame.draw.line(src,light,(x,y-r+3),(x,y+r-3),2)
    return src
def install(images):
    for k,branches in BRANCHES.items():
        frames=images["ally_"+k]
        for bid,spec in branches.items():
            images[sprite_key(k,bid)]=[decorate(im,spec) for im in frames]
