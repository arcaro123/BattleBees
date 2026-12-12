"""Runtime loader: no Pillow or procedural texture baking in the browser."""
import os
import pygame
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","ant_environment")
CACHE={}
ROOMS=("fungus","mine","armory","training")
def image(name,alpha=False):
    key=(name,alpha)
    if key not in CACHE:
        path=os.path.join(ROOT,name+".png")
        if not os.path.isfile(path):return None
        im=pygame.image.load(path)
        CACHE[key]=im.convert_alpha() if alpha else im.convert()
    return CACHE[key]
def room(key,level):
    cache=("room",key,level)
    if cache not in CACHE:
        atlas=image("rooms",True)
        if atlas is None:return None
        CACHE[cache]=atlas.subsurface((192*level,134*ROOMS.index(key),192,134)).copy()
    return CACHE[cache]
