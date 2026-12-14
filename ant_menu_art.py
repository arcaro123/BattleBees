"""BattleAnts-only presentation resources, with bounded caches and no per-pixel browser rendering."""
import os
import math
from functools import lru_cache
import pygame
import ant_environment
import empire_world

ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","ant_menu")
@lru_cache(maxsize=110)
def idle_frames(key,mode):
    path=os.path.join(ROOT,key+"__"+mode+".png")
    if os.path.isfile(path):
        atlas=pygame.image.load(path).convert_alpha()
        w,h=atlas.get_size()
        if w%6==0 and w>=6:
            return tuple(atlas.subsurface((i*w//6,0,w//6,h)).copy() for i in range(6))
    return (empire_world.menu_ant(key,mode!="base",mode if mode not in ("base","evo") else None)[0],)

def idle(key,clock,evolved=False,mutation=None):
    mode=mutation if evolved and mutation in ("armor","force","agility") else "evo" if evolved else "base"
    frames=idle_frames(key,mode)
    return frames[int(clock*4)%len(frames)]

@lru_cache(maxsize=8)
def background(level):
    art=ant_environment.image("map-"+str(level))
    if art is None:return None
    bg=art.copy()
    veil=pygame.Surface(bg.get_size(),pygame.SRCALPHA)
    veil.fill((13,12,23,176))
    bg.blit(veil,(0,0))
    return bg

@lru_cache(maxsize=15)
def campaign_citadel(level):
    # Match the working menu sprite path: nearest-neighbor only, no SDL smoothscale.
    im=ant_environment.image("base-"+str(level),True)
    if im is None:
        im=pygame.Surface((48,64),pygame.SRCALPHA)
        pygame.draw.polygon(im,(154,116,76),[(4,60),(4,24),(24,4),(44,24),(44,60)])
    ratio=min(100/im.get_width(),70/im.get_height())
    return pygame.transform.scale(im,(max(1,int(im.get_width()*ratio)),max(1,int(im.get_height()*ratio))))

def draw_background(screen,state):
    level={"ant_base":47,"ant_title":47,"ant_upgrade":48,"ant_equip":43,"ant_shop":44,
           "ant_colony":46,"ant_lab":52,"ant_codex":51,"ant_enemy_codex":51,
           "ant_detail":51,"ant_campaign":53,"ant_challenges":53,
           "ant_relics":55,"ant_mythics":55,"ant_eggs":44}.get(state,46)
    bg=background(level)
    if bg is None:return False
    screen.blit(bg,(0,0))
    return True

@lru_cache(maxsize=3)
def showcase_panel(w,h):
    art=ant_environment.image("map-47")
    if art is None:return None
    panel=pygame.transform.scale(art,(w,h+34)).subsurface((0,0,w,h)).copy()
    veil=pygame.Surface((w,h),pygame.SRCALPHA);veil.fill((12,17,22,82))
    panel.blit(veil,(0,0))
    return panel

@lru_cache(maxsize=24)
def showcase_sprite(queen,w,h):
    ratio=min((w-52)/queen.get_width(),(h-35)/queen.get_height())
    return pygame.transform.scale(queen,(max(1,int(queen.get_width()*ratio)),max(1,int(queen.get_height()*ratio))))

def showcase(screen,clock,rect,queen):
    """Fixed-foot queen portrait, with a matching grotto, soft grounded shadow
    and slow ambient motes. Never bounce the entire sprite."""
    r=pygame.Rect(rect)
    panel=showcase_panel(r.w,r.h)
    if panel is not None:screen.blit(panel,r.topleft)
    else:pygame.draw.rect(screen,(32,39,34),r)
    pygame.draw.rect(screen,(19,17,22),r,4)
    pygame.draw.rect(screen,(155,120,77),r.inflate(-6,-6),1)
    clip=screen.get_clip();screen.set_clip(r.inflate(-8,-8))
    floor=r.bottom-30
    shadow=pygame.Surface((r.w-60,26),pygame.SRCALPHA)
    for i in range(3):pygame.draw.ellipse(shadow,(8,9,15,34+i*22),(i*16,i*3,shadow.get_width()-i*32,26-i*6))
    screen.blit(shadow,shadow.get_rect(center=(r.centerx,floor-2)))
    im=showcase_sprite(queen,r.w,r.h)
    screen.blit(im,im.get_rect(midbottom=(r.centerx,floor+5)))
    for i in range(8):
        x=r.left+16+(i*53+int(clock*(4+i%3)))%(r.w-32)
        y=r.top+15+int((i*37+7*math.sin(clock*.7+i))%(r.h-60))
        pygame.draw.circle(screen,(118,157,122) if i%2 else (157,128,95),(x,y),1+(i%3==0))
    screen.set_clip(clip)
