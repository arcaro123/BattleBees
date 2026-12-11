"""Native animation atlases; one source for battle, menus and mutations."""
import os,importlib,pygame
import empire_bees
from collections import OrderedDict
_FORM_ORDER=OrderedDict()
_OWNER=None
FORM_LIMIT=48
from evolution import BRANCHES,active
_NS=None
def configure(namespace):
    global _NS
    _NS=namespace
def sprite_key(key,bid=None,mutation=None):
    if not bid and not mutation:return "ally_"+key
    return "ally_"+key+"__"+(bid or "base")+("__"+mutation if mutation else "")
def asset(key,bid=None,mutation=None):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","evolutions",key+"__"+(bid or "base")+("__"+mutation if mutation else "")+".png")
def read_atlas(path,w,h,count):
    atlas=pygame.image.load(path).convert_alpha()
    assert atlas.get_size()==(w*count,h),(path,atlas.get_size())
    return [atlas.subsurface((i*w,0,w,h)).copy() for i in range(count)]
def load_base(images,key):
    k="ally_"+key;old=images[k];w,h=old[0].get_size()
    path=asset(key)
    if os.path.isfile(path):images[k]=read_atlas(path,w,h,len(old))
    return images[k]
def ensure(images,key,bid=None,mutation=None):
    global _OWNER
    if _OWNER is not images:
        _FORM_ORDER.clear();_OWNER=images
    k=sprite_key(key,bid,mutation)
    if k in images:
        if k in _FORM_ORDER:_FORM_ORDER.move_to_end(k)
        return k
    originals=images["ally_"+key];w,h=originals[0].get_size()
    path=asset(key,bid,mutation)
    if key in empire_bees.DATA:
        images[k]=empire_bees.frames(key,mutation,evolved=bool(bid or mutation))
    elif os.path.isfile(path):
        images[k]=read_atlas(path,w,h,len(originals))
    elif _NS and _NS.get("HAS_PIL"):
        render=importlib.import_module("evolution_render").render
        frames,_=render(_NS,key,bid,(w,h),mutation)
        images[k]=[pygame.image.frombuffer(f.tobytes(),f.size,"RGBA").convert_alpha() for f in frames]
    else:
        images[k]=frames(images,key,bid) if mutation else originals
    if bid or mutation:
        _FORM_ORDER[k]=None
        while len(_FORM_ORDER)>FORM_LIMIT:
            old,_=_FORM_ORDER.popitem(last=False)
            images.pop(old,None)
    return k
def frames(images,key,bid=None,mutation=None):
    return images[ensure(images,key,bid,mutation)]
def icon(images,save,key):
    return frames(images,key,active(save,key),save.get("mut",{}).get(key))[0]
