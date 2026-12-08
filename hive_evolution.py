"""Independent hive XP, visual stages and functional tower bonuses.
Pixel architecture at 70x90, rendered at the original asset dimensions.
The original centre, ground line and cannon attachment remain fixed.
"""
import pygame

STAGES=((0,"Colònia","Rusc original"),
        (300,"Rusc consolidat","Fonaments i reforços de fusta"),
        (1200,"Fortalesa","Gran portal, merlets i castell central"),
        (3000,"Ciutadella","Cambra hexagonal elevada i torres altes"),
        (6500,"Rusc imperial","Palau reial amb vitrall, corona i ales laterals"))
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

# Functional bonuses, separate from purchased permanent upgrades.
# Original level-one benefits stay unchanged except the new classic benefit.
BONUSES={
    "classic":{"hp":.05},
    "stone":{"hp":.15},
    "crystal":{"cannon_cd":.10},
    "castle":{"loot":.10},
    "tree":{"regen":.0004},
    "mill":{"income":.08},
    "palace":{"bee_cd":.06},
    "crypt":{"attack":.06},
    "eternal":{"hp":.20,"attack":.10},
}
BONUS_LABELS={
    "hp":"vida del rusc","cannon_cd":"recàrrega de la trompa",
    "loot":"diners per enemic","regen":"vida del rusc/s",
    "income":"ingressos","bee_cd":"recàrrega de les abelles","attack":"atac de les abelles",
}
def bonus_at(skin,stage,effect):
    stage=integer(stage,0,4)
    return BONUSES.get(skin,{}).get(effect,0.)*(1+stage*.25)

def bonus(save,effect,skin=None):
    skin=skin or save.get("skin","classic")
    return bonus_at(skin,tier(save,skin=skin),effect)

def bonus_text(skin,stage):
    lines=[]
    for effect in BONUSES.get(skin,{}):
        v=bonus_at(skin,stage,effect)*100
        value=("{:.3f}".format(v).rstrip("0").rstrip(".")).replace(".",",")
        sign="-" if effect in ("cannon_cd","bee_cd") else "+"
        lines.append(sign+value+"% "+BONUS_LABELS[effect])
    return " · ".join(lines)

def integer(value,lo,hi):
    try:return max(lo,min(hi,int(value)))
    except (ValueError,TypeError,OverflowError):return lo

def points(save,upgrades=None,max_lv=None,max_cannon=None,skin=None):
    levels=save.get("hive_xp",{})
    return integer(levels.get(skin or save.get("skin","classic"),0),0,1000000000) if isinstance(levels,dict) else 0

def tier(save,upgrades=None,max_lv=None,max_cannon=None,skin=None):
    p=points(save,skin=skin)
    return max(i for i,row in enumerate(STAGES) if p>=row[0])

def migrate(save,upgrades,max_lv,max_cannon,legacy=False):
    xp=save.get("hive_xp",{})
    save["hive_xp"]={k:integer(v,0,1000000000) for k,v in xp.items() if k in PALETTES} if isinstance(xp,dict) else {}
    if legacy:
        old=sum(integer(save.get("hive",{}).get(k,0),0,max_lv) for k in upgrades)+integer(save.get("cannon",1),1,max_cannon)-1
        stage=max(i for i,t in enumerate((0,15,40,75,110)) if old>=t)
        save["hive_xp"][save.get("skin","classic")]=STAGES[stage][0]

def earn(save,skin,seconds,kills,spawned,win,guardians):
    old=tier(save,skin=skin)
    gain=(int(seconds/6)+min(500,kills)*2+min(200,spawned)+ (50 if win and seconds>=15 else 0)+120*guardians) if seconds>=10 else 0
    levels=save.setdefault("hive_xp",{})
    levels[skin]=min(1000000000,points(save,skin=skin)+gain)
    return gain,old,tier(save,skin=skin)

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
    # Each skin retains its own original architecture at every level.
    # A growing rear silhouette plus functional, theme-specific additions.
    def ellipse(col,x,y,w,h):pygame.draw.ellipse(art,col,(x,y,w,h))
    def crystal(x,y,w,h):
        poly(edge,[(x,y+h),(x,y+5),(x+w//2,y),(x+w,y+5),(x+w,y+h)])
        poly(mid,[(x+1,y+h-1),(x+1,y+6),(x+w//2,y+2),(x+w-1,y+6),(x+w-1,y+h-1)])
        poly(light,[(x+1,y+6),(x+w//2,y+2),(x+w//2,y+h-1),(x+1,y+h-1)])
    def wax(x,y,w,h):
        ellipse(dark,x,y,w,h);ellipse(mid,x+1,y+1,w-2,h-2)
        ellipse(light,x+3,y+2,w-7,max(2,h//3))
    if stage>=2:
        if skin=="stone":
            for x in (2,55):
                masonry(x,40-stage*5,13,44+stage*5)
                for dx in (0,5,10):rect(light,x+dx,35-stage*5,3,5)
        elif skin in ("crystal","eternal"):
            for x,w in ((2,13),(53,15)):
                crystal(x,46-stage*8,w,38+stage*8)
                if stage>=3:crystal(x+3,17-stage*3,7,30)
        elif skin=="tree":
            for x in (12,58):
                line(dark,(35,71),(x,24-stage*4));line(mid,(35,70),(x,24-stage*4))
                ellipse(dark,x-11,13-stage*2,22,25)
                ellipse(mid,x-9,11-stage*2,18,20)
                ellipse(light,x-7,12-stage*2,11,7)
        elif skin=="mill":
            for x in (2,53):
                masonry(x,58-stage*3,15,26+stage*3);roof(x,48-stage*3,15,11)
        elif skin=="crypt":
            for x in (2,56):
                masonry(x,46-stage*7,12,38+stage*7);roof(x,34-stage*7,12,13)
                rect(glow,x+5,48-stage*7,2,10)
        elif skin=="castle":
            for x in (1,54):wax(x,39-stage*5,15,44+stage*5)
        elif skin=="palace":
            for x in (2,54):tower(x,14,43-stage*6)
        else:
            for x in (2,54):wax(x,46-stage*5,14,39+stage*5)
    # Preserve the source tower and its material, silhouette and identity.
    orig=pygame.transform.scale(base,(70,90))
    margin=max(0,5-stage)
    orig=pygame.transform.scale(orig,(70-2*margin,90-margin))
    art.blit(orig,(margin,margin))
    masonry(2,83,66,5)
    if skin=="mill":
        # Separate storage barrels and pipes, keeping the original sails.
        for x in (2,56):
            wax(x,72-stage*2,12,12+stage*2)
            line(light,(x+6,72-stage*2),(x+6,65-stage*2))
        if stage>=3:
            for x in (11,59):
                pygame.draw.circle(art,dark,(x,67),6)
                pygame.draw.circle(art,light,(x,67),5,1)
                line(light,(x-4,67),(x+4,67));line(light,(x,63),(x,71))
    elif skin=="tree":
        for x in (0,55):
            poly(dark,[(35,69),(x+8,78),(x,86),(x+15,84),(35,79)])
            poly(mid,[(35,71),(x+8,79),(x+4,84),(35,77)])
        if stage>=3:
            for x,y in ((12,38),(58,29),(15,65)):wax(x-3,y,7,10)
    elif skin=="stone":
        for x in (2,55):
            masonry(x,74-stage*2,13,9+stage*2)
            if stage>=3:arch(x+3,70-stage*2,6,9)
    elif skin in ("crystal","eternal"):
        for x in (4,57):crystal(x,72-stage*4,9,10+stage*4)
    elif skin=="crypt":
        for x in (4,57):
            masonry(x,72-stage*3,9,11+stage*3);roof(x,63-stage*3,9,10)
            ellipse(glow,x+3,67-stage*3,3,6)
    else:
        for x in (3,55):
            wax(x,73-stage*3,12,10+stage*3)
            if stage>=3:hexagon(x+6,73-stage*3,4,glow)
    if stage>=4:
        # Distinct prestige markings, never replace the central structure.
        if skin in ("crystal","eternal"):crystal(31,2,8,15)
        elif skin=="tree":ellipse(light,29,3,12,7)
        elif skin=="mill":wax(30,8,10,8)
        elif skin=="crypt":poly(glow,[(35,2),(39,10),(35,15),(31,10)])
        elif skin=="stone":masonry(28,4,14,7)
        else:poly(light,[(27,12),(25,4),(31,8),(35,1),(39,8),(45,4),(43,12)])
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
        txt("Desbloquejat" if st<=current else f"Calen {STAGES[st][0]-p} XP més",r.x+260,r.y+181,small,(158,208,129) if st<=current else gold)
        for j,ln in enumerate(n["wrap_text"](bonus_text(skin,st),small,232)[:3]):
            txt(ln,r.x+260,r.y+207+j*17,small,(158,208,129))
    txt(f"{p} XP · Nivell {current+1} · "+("Màxim" if current==4 else f"Falten {STAGES[current+1][0]-p} XP"),W//2,350,font,gold,center=True)
    txt("XP en acabar la partida: 1/6 s, +2/enemic, +1/abella, +50/victòria, +120/Tità (amb límits).",W//2,367,small,fg,center=True)
    start=STAGES[current][0];target=STAGES[min(current+1,4)][0]
    frac=1.0 if current==4 else min(1.0,max(0.,(p-start)/max(1,target-start)))
    pygame.draw.rect(screen,(41,30,22),(W//2-230,382,460,9))
    pygame.draw.rect(screen,gold,(W//2-230,382,int(460*frac),9))
    for i,(threshold,name,desc) in enumerate(STAGES):
        r=pygame.Rect(18+i*211,390,202,78)
        g.card(r,hl=preview==i)
        tf(name,r.centerx,r.y+12,r.w-16,(font,small),gold if i<=current else fg,center=True)
        txt(f"{threshold} XP",r.centerx,r.y+39,small,fg,center=True)
        txt("ACTUAL" if i==current else "Disponible" if i<current else "Bloquejat",r.centerx,r.y+59,small,(158,208,129) if i<=current else fg,center=True)
        g.btn(r,lambda i=i:setattr(g,"hive_preview",i))
    if current<4:
        next_p=STAGES[current+1][0]
        g.ui_button(pygame.Rect(W-240,H-42,224,36),f"Següent: {next_p-p} XP",lambda:setattr(g,"hive_preview",current+1),True,small)
    else:txt("Evolució màxima",W-24,H-24,font,gold,right=True)
