"""Build browser-ready BattleAnts enemy and idle-menu atlases offline."""
import os,math
from pathlib import Path
from PIL import Image
import pygame
import ant_enemy_art as art

def bake(root):
    root=Path(root)
    enemies=root/"assets/ant_enemies";enemies.mkdir(parents=True,exist_ok=True)
    idle=root/"assets/ant_menu";idle.mkdir(parents=True,exist_ok=True)
    portraits=root/"assets/ant_portraits";portraits.mkdir(parents=True,exist_ok=True)
    art._atlas.cache_clear();art.frame.cache_clear()
    for folder in (enemies,idle,portraits):
        for old in folder.glob("*.png"):old.unlink()
    for key in art.DESIGNS:
        frames=[art.frame(key,i) for i in range(16)]
        w,h=frames[0].get_size()
        atlas=pygame.Surface((w*16,h),pygame.SRCALPHA)
        for i,fr in enumerate(frames):
            assert fr.get_size()==(w,h)
            atlas.blit(fr,(i*w,0))
        assert len({pygame.image.tobytes(f,"RGBA") for f in frames[:8]})>=4,key
        pygame.image.save(atlas,str(enemies/(key+".png")))
        src=frames[0];box=src.get_bounding_rect();assert box.width and box.height,key
        src=src.subsurface(box)
        ratio=min(150/src.get_width(),105/src.get_height())
        thumb=pygame.transform.scale(src,(max(1,int(src.get_width()*ratio)),max(1,int(src.get_height()*ratio))))
        pygame.image.save(thumb,str(portraits/(key+".png")))
        for mw,mh in ((36,36),(110,75),(150,105)):
            ratio=min(mw/src.get_width(),mh/src.get_height())
            im=pygame.transform.scale(src,(max(1,int(src.get_width()*ratio)),max(1,int(src.get_height()*ratio))))
            pygame.image.save(im,str(portraits/(key+"-"+str(mw)+"x"+str(mh)+".png")))
    # Idle: keep legs planted and body still, flex only the upper antenna tips.
    # Work in the painted native pixel grid, with no interpolation or whole-image bob.
    for path in sorted((root/"assets/ant_visuals").glob("*.png")):
        with Image.open(path) as a:
            w,h=a.width//8,a.height;src=a.crop((0,0,w,h)).convert("RGBA")
        box=src.getbbox();assert box,path
        x0,y0,x1,y1=box;sw=x1-x0;sh=y1-y0
        atlas=Image.new("RGBA",(w*6,h));pixels=src.load()
        for i in range(6):
            if i==0:fr=src
            else:
                fr=Image.new("RGBA",(w,h));out=fr.load()
                t=i*math.tau/6
                for y in range(h):
                    top=max(0.,min(1.,(y0+sh*.32-y)/max(1,sh*.28)))
                    for x in range(w):
                        head=max(0.,min(1.,(x-(x0+sw*.60))/max(1,sw*.22)))
                        weight=top*top*head
                        dx=round(math.sin(t)*3*weight);dy=round((math.cos(t)-1)*1.3*weight)
                        sx,sy=x-dx,y-dy
                        if 0<=sx<w and 0<=sy<h:out[x,y]=pixels[sx,sy]
            atlas.paste(fr,(i*w,0))
        atlas.save(idle/path.name,optimize=True)
    art._atlas.cache_clear();art.frame.cache_clear();art.portrait.cache_clear();art._portrait_source.cache_clear()
    assert len(list(portraits.glob("*.png")))==56
    assert len(list(enemies.glob("*.png")))==14
    assert len(list(idle.glob("*.png")))==len(list((root/"assets/ant_visuals").glob("*.png")))
    print("Baked BattleAnts enemy animations and grounded menu idle atlases.",flush=True)
