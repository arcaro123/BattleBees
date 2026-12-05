"""Load independently baked, fully redrawn evolution animations on demand."""
import os
import importlib
import pygame
from evolution import BRANCHES,active
_NS=None
def configure(namespace):
    global _NS
    _NS=namespace
def sprite_key(key,bid):
    return "ally_"+key+"__"+bid if bid else "ally_"+key
def asset(key,bid):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","evolutions",key+"__"+bid+".png")
def ensure(images,key,bid):
    k=sprite_key(key,bid)
    if k in images:return k
    originals=images["ally_"+key]
    w,h=originals[0].get_size()
    path=asset(key,bid)
    if os.path.isfile(path):
        atlas=pygame.image.load(path).convert_alpha()
        assert atlas.get_size()==(w*len(originals),h),(key,bid,atlas.get_size())
        images[k]=[atlas.subsurface((i*w,0,w,h)).copy() for i in range(len(originals))]
    elif _NS and _NS.get("HAS_PIL"):
        # Native source checkout works before baking. Web uses PNG atlases.
        render=importlib.import_module("evolution_render").render
        frames,_=render(_NS,key,bid,(w,h))
        images[k]=[pygame.image.frombuffer(f.tobytes(),f.size,"RGBA").convert_alpha() for f in frames]
    else:
        # Keep old save files playable if a user has an incomplete asset pack.
        images[k]=originals
    return k
def frames(images,key,bid=None):
    return images[ensure(images,key,bid)] if bid else images["ally_"+key]
def icon(images,save,key):
    bid=active(save,key)
    return frames(images,key,bid)[0] if bid else images["beeicon_"+key]
