"""Cosmetic hive progression derived from existing upgrades, no new save currency.
Pixel architecture at 70x90, rendered at the original asset dimensions.
The original centre, ground line and cannon attachment remain fixed.
"""
import pygame

STAGES=((0,"Colònia","Rusc original"),
        (15,"Rusc consolidat","Fonaments i reforços de fusta"),
        (40,"Fortalesa","Gran portal, merlets i castell central"),
        (75,"Ciutadella","Cambra hexagonal elevada i torres altes"),
        (110,"Rusc imperial","Palau reial amb vitrall, corona i ales laterals"))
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
    # Entire new centre replaces the old hive for the advanced forms.
    # Pixel-material details use the skin palette, and the original frame,
    # ground anchor and gun attachment remain fixed.
    def hexagon(x,y,r,col):
        poly(edge,[(x-r,y),(x-r//2,y-r),(x+r//2,y-r),(x+r,y),(x+r//2,y+r),(x-r//2,y+r)])
        poly(col,[(x-r+1,y),(x-r//2,y-r+1),(x+r//2,y-r+1),(x+r-1,y),(x+r//2,y+r-1),(x-r//2,y+r-1)])
    def arch(x,y,w,h):
        p=[(x,y+h),(x,y+5),(x+w//2,y),(x+w,y+5),(x+w,y+h)]
        poly(light,p)
        poly(edge,[(x+2,y+h),(x+2,y+7),(x+w//2,y+3),(x+w-2,y+7),(x+w-2,y+h)])
        rect(dark,x+3,y+h-5,w-5,4)
        line(glow,(x+3,y+8),(x+3,y+h-3))
    def chamfered(x,y,w,h):
        pts=[(x+5,y),(x+w-5,y),(x+w,y+6),(x+w,y+h-5),(x+w-5,y+h),(x+5,y+h),(x,y+h-5),(x,y+6)]
        poly(edge,pts)
        poly(mid,[(x+5,y+2),(x+w-5,y+2),(x+w-2,y+7),(x+w-2,y+h-6),(x+w-5,y+h-2),(x+5,y+h-2),(x+2,y+h-6),(x+2,y+7)])
        poly(dark,[(x+w-9,y+3),(x+w-2,y+8),(x+w-2,y+h-6),(x+w-9,y+h-2)])
        line(light,(x+5,y+2),(x+w-5,y+2))
        line(light,(x+2,y+7),(x+2,y+h-6))
        for yy in range(y+13,y+h-7,8):
            line(dark,(x+3,yy),(x+w-3,yy))
    def roof(x,y,w,height):
        poly(edge,[(x-2,y+height),(x+w//2,y),(x+w+2,y+height)])
        poly(mid,[(x,y+height-2),(x+w//2,y+2),(x+w,y+height-2)])
        poly(light,[(x,y+height-2),(x+w//2,y+2),(x+w//2,y+height-2)])
        line(glow,(x+w//2,y+3),(x+w//2,y+height-3))
    if stage==1:
        art.blit(pygame.transform.scale(base,(70,90)),(0,0))
        masonry(2,81,66,7)
        for x in (4,58):
            poly(edge,[(x,81),(x+5,59),(x+9,81)])
            poly(mid,[(x+1,79),(x+5,63),(x+7,79)])
            line(light,(x+1,79),(x+5,63))
        for x in (11,52):hexagon(x,73,4,light)
    elif stage==2:
        masonry(2,76,66,12)
        for x in (2,53):tower(x,15,34)
        chamfered(14,32,42,49)
        roof(16,19,38,16)
        for x in (17,29,41,51):rect(edge,x,32,4,5);rect(light,x,32,4,1)
        for x in (23,47):arch(x-3,44,6,13)
        arch(26,59,18,22)
        hexagon(35,42,5,glow)
        for x in (2,54):
            masonry(x,68,14,12)
            for dx in (0,5,10):rect(light,x+dx,65,3,4)
    elif stage==3:
        for x in (1,55):tower(x,14,20)
        chamfered(15,35,40,47)
        chamfered(21,17,28,34)
        roof(21,6,28,14)
        hexagon(35,30,8,glow)
        arch(27,58,16,24)
        for x in (16,47):arch(x,46,6,12)
        for x in (2,55):
            masonry(x,65,13,16);arch(x+3,65,6,10)
        masonry(2,82,66,6)
        for x in (9,60):hexagon(x,54,4,glow)
    else:
        for x in (1,55):tower(x,14,15)
        chamfered(10,40,50,43)
        chamfered(18,23,34,40)
        roof(18,5,34,22)
        poly(edge,[(26,18),(22,6),(29,10),(35,0),(41,10),(48,6),(44,18)])
        poly(light,[(27,16),(25,9),(30,12),(35,3),(40,12),(45,9),(43,16)])
        hexagon(35,36,11,light);hexagon(35,36,8,glow);hexagon(35,36,3,dark)
        for x in (17,47):arch(x-3,50,7,14)
        arch(25,57,20,26)
        for x in (1,55):
            masonry(x,61,14,21);arch(x+3,64,7,12)
            poly(light,[(x,61),(x+7,48),(x+14,61)])
        masonry(1,83,68,5)
        for x in (9,61):hexagon(x,43,4,glow)
    if stage>=2:
        if skin=="tree":
            for y in range(44,78,10):
                for x in (15,54):poly(light,[(x,y),(x-3,y-3),(x-5,y),(x-2,y+3)])
        elif skin in ("crystal","eternal","crypt"):
            for x in (9,61):poly(glow,[(x,38),(x+3,44),(x,50),(x-3,44)])
        elif skin=="mill":
            for x in (8,62):
                line(light,(x-4,46),(x+4,54));line(light,(x+4,46),(x-4,54))
        elif skin in ("palace","castle"):
            for x in (8,62):poly(glow,[(x-3,43),(x+3,43),(x+3,51),(x,48),(x-3,51)])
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
