"""Cosmetic hive progression derived from existing upgrades, no new save currency.
Pixel architecture at 70x90, rendered at the original asset dimensions.
The original centre, ground line and cannon attachment remain fixed.
"""
import pygame

STAGES=((0,"Colònia","Rusc original"),
        (15,"Rusc consolidat","Fonaments i reforços de fusta"),
        (40,"Fortalesa","Torres de guàrdia i murs laterals"),
        (75,"Ciutadella","Cambres elevades i arquitectura fortificada"),
        (110,"Rusc imperial","Bastions, corona i acabats reials"))
PALETTES={
    "classic":((89,57,32),(158,111,55),(223,174,89),(255,220,140)),
    "stone":((49,49,53),(103,107,114),(168,171,174),(229,216,167)),
    "crystal":((36,63,78),(65,119,150),(128,204,222),(206,251,250)),
    "castle":((90,58,27),(173,120,49),(225,179,73),(253,231,144)),
    "tree":((49,48,29),(98,80,40),(150,135,72),(206,205,118)),
    "mill":((72,43,29),(151,96,55),(204,158,88),(255,222,140)),
    "palace":((67,43,36),(164,114,65),(237,188,77),(255,239,166)),
    "crypt":((38,32,55),(77,60,101),(138,103,170),(224,137,247)),
    "eternal":((42,33,65),(97,67,133),(185,142,208),(113,240,214)),
}
_CACHE={}

def integer(value,lo,hi):
    try:return max(lo,min(hi,int(value)))
    except (ValueError,TypeError,OverflowError):return lo

def points(save,upgrades,max_lv,max_cannon):
    levels=save.get("hive",{})
    if not isinstance(levels,dict):levels={}
    return sum(integer(levels.get(key,0),0,max_lv) for key in upgrades)+integer(save.get("cannon",1),1,max_cannon)-1

def tier(save,upgrades,max_lv,max_cannon):
    p=points(save,upgrades,max_lv,max_cannon)
    return max(i for i,row in enumerate(STAGES) if p>=row[0])

def image(images,skin,stage):
    base=images.get("base_hive_"+skin,images["base_hive"])
    stage=integer(stage,0,len(STAGES)-1)
    if stage==0:return base
    key=(skin,stage,id(base))
    if key in _CACHE:return _CACHE[key]
    dark,mid,light,glow=PALETTES.get(skin,PALETTES["classic"])
    edge=(24,19,17)
    art=pygame.Surface((70,90),pygame.SRCALPHA)
    def rect(c,x,y,w,h):pygame.draw.rect(art,c,(x,y,w,h))
    def poly(c,pts):pygame.draw.polygon(art,c,pts)
    def line(c,a,b):pygame.draw.line(art,c,a,b)
    def masonry(x,y,w,h):
        rect(edge,x,y,w,h);rect(mid,x+1,y+1,w-2,h-2)
        for yy in range(y+3,y+h-1,5):
            line(dark,(x+1,yy),(x+w-2,yy))
            for xx in range(x+3+(yy%2)*2,x+w-2,6):line(dark,(xx,yy),(xx, min(y+h-2,yy+4)))
        line(light,(x+1,y+1),(x+w-2,y+1))
        line(light,(x+1,y+1),(x+1,y+h-2))
    def tower(x,w,top):
        masonry(x,top+8,w,85-top-8)
        poly(edge,[(x-2,top+9),(x+w//2,top-5),(x+w+1,top+9)])
        poly(mid,[(x,top+7),(x+w//2,top-3),(x+w-1,top+7)])
        line(light,(x,top+7),(x+w//2,top-3))
        rect(dark,x+w//2-2,top+16,4,9)
        rect(glow,x+w//2-1,top+17,1,6)
    # Back silhouette: towers and elevated chambers, never change the art bounds.
    if stage>=2:
        for x in (2,56):tower(x,12,53 if stage==2 else 35 if stage==3 else 22)
    if stage>=3:
        for x in (13,46):
            masonry(x,26 if stage==3 else 18,11,45)
            poly(edge,[(x-1,28 if stage==3 else 20),(x+5,18 if stage==3 else 8),(x+11,28 if stage==3 else 20)])
            poly(light,[(x,27 if stage==3 else 19),(x+5,20 if stage==3 else 10),(x+10,27 if stage==3 else 19)])
    art.blit(pygame.transform.scale(base,(70,90)),(0,0))
    # Foreground foundations and attached fortification. Original entrance stays visible.
    masonry(2,82,66,6)
    rect(light,5,81,60,2)
    if stage>=1:
        for x in (5,59):
            poly(edge,[(x,82),(x+6,63),(x+8,82)])
            poly(mid,[(x+1,80),(x+6,66),(x+7,80)])
            line(light,(x+1,80),(x+6,66))
    if stage>=2:
        for x in (2,55):
            masonry(x,69,13,13)
            for dx in (0,5,10):rect(dark,x+dx,65,3,5);rect(light,x+dx,65,3,1)
    if stage>=3:
        for x in (2,57):
            masonry(x,53,11,15)
            rect(edge,x+3,55,5,8);rect(glow,x+4,56,2,5)
            rect(light,x,52,11,2)
        for x in (18,50):
            line(dark,(x,80),(x,70));rect(glow,x-1,69,3,4)
    if stage>=4:
        # Distinct imperial crest, not a rescaled old sprite.
        poly(edge,[(24,14),(22,5),(29,10),(35,1),(41,10),(48,5),(46,14)])
        poly(light,[(25,13),(24,7),(30,12),(35,3),(40,12),(46,7),(45,13)])
        poly(glow,[(35,6),(38,10),(35,13),(32,10)])
        for x in (2,57):
            rect(edge,x,32,11,16);rect(mid,x+1,33,9,14)
            poly(light,[(x,33),(x+5,23),(x+10,33)])
            rect(glow,x+4,37,2,7)
        for x in (7,62):
            rect(dark,x-2,74,5,7);rect(glow,x-1,75,3,4)
    result=pygame.transform.scale(art,base.get_size())
    _CACHE[key]=result
    return result

def draw(g,n):
    W,H=n["W"],n["H"];screen=n["screen"];txt=n["txt"];tf=n["txt_fit"]
    font,small,medium=n["FONT"],n["FONT_S"],n["FONT_M"];gold,fg=n["C_GOLD"],n["C_TXT"]
    g.chrome("Evolució del rusc",theme="hive",back_to="hive")
    args=(n["HIVE_BY_ID"],n["HIVE_MAX"],n["MAX_CANNON"])
    current=tier(g.sv,*args);p=points(g.sv,*args);preview=integer(getattr(g,"hive_preview",current),0,4)
    skin=g.sv.get("skin","classic")
    # Same actual asset used in battle, enlarged for comparison.
    for i,(label,st) in enumerate((("El teu rusc",current),("Vista prèvia",preview))):
        r=pygame.Rect(18+i*526,65,514,282);g.card(r,hl=i==0)
        txt(label,r.centerx,r.y+12,medium,gold,center=True)
        im=n["fit"](image(n["IMG"],skin,st),160,180)
        screen.blit(im,im.get_rect(center=(r.centerx-114,r.y+145)))
        tf(STAGES[st][1],r.x+260,r.y+87,240,(medium,font,small),gold)
        for j,ln in enumerate(n["wrap_text"](STAGES[st][2],small,230)):txt(ln,r.x+260,r.y+125+j*17,small,fg)
        txt("Desbloquejat" if st<=current else f"Calen {STAGES[st][0]-p} punts més",r.x+260,r.y+181,small,(158,208,129) if st<=current else gold)
    txt(f"Punts de millora: {p}/{len(n['HIVE_BY_ID'])*n['HIVE_MAX']+n['MAX_CANNON']-1}",W//2,362,font,gold,center=True)
    for i,(threshold,name,desc) in enumerate(STAGES):
        r=pygame.Rect(18+i*211,390,202,78)
        g.card(r,hl=preview==i)
        tf(name,r.centerx,r.y+12,r.w-16,(font,small),gold if i<=current else fg,center=True)
        txt(f"{threshold} punts",r.centerx,r.y+39,small,fg,center=True)
        txt("ACTUAL" if i==current else "Disponible" if i<current else "Bloquejat",r.centerx,r.y+59,small,(158,208,129) if i<=current else fg,center=True)
        g.btn(r,lambda i=i:setattr(g,"hive_preview",i))
    if current<4:
        next_p=STAGES[current+1][0]
        g.ui_button(pygame.Rect(W-240,H-42,224,36),f"Següent: {next_p-p} punts",lambda:setattr(g,"hive_preview",current+1),True,small)
    else:txt("Evolució màxima",W-24,H-24,font,gold,right=True)
