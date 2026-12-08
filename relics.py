"""Relíquies permanents, recompenses deterministes i tres espais independents."""
import pygame
CATALOG={
 "amber":("Cor d'ambre","Derrota el primer Tità en supervivència","hp",.10,"+10% vida del rusc",(232,166,63)),
 "wing":("Ala ancestral","Derrota la Vespa Reina de la campanya","bee_cd",.05,"-5% recàrrega de les abelles",(125,188,220)),
 "fang":("Ullal del colós","Derrota 2 guardians en una mateixa partida","attack",.07,"+7% atac de les abelles",(204,104,77)),
 "seed":("Llavor eterna","Derrota 3 guardians en una mateixa partida","regen",.0003,"+0,03% vida del rusc/s",(127,186,99)),
 "prism":("Prisma del tro","Derrota 4 guardians en una mateixa partida","cannon_cd",.08,"-8% recàrrega de la trompa",(174,135,222)),
 "comb":("Bresca imperial","Derrota 5 guardians en una mateixa partida","income",.08,"+8% ingressos",(235,198,103)),
}
ORDER=("amber","fang","seed","prism","comb")
LIMIT=3
def migrate(save):
    for field in ("relics","relic_slots"):
        raw=save.get(field,[])
        save[field]=list(dict.fromkeys(x for x in raw if isinstance(x,str) and x in CATALOG)) if isinstance(raw,list) else []
    save["relic_slots"]=[k for k in save["relic_slots"] if k in save["relics"]][:LIMIT]
    award_survival(save,save.get("surv_guardians_best",0))
    if "royal_spawn" in save.get("seen",[]) and save.get("progress",0)>=24:
        unlock(save,"wing")
def unlock(save,key):
    owned=save.setdefault("relics",[])
    if key not in CATALOG or key in owned:return False
    owned.append(key)
    return True
def award_survival(save,count):
    try: count=max(0,min(5,int(count)))
    except (ValueError,TypeError,OverflowError):count=0
    return [k for k in ORDER[:count] if unlock(save,k)]
def toggle(save,key):
    slots=save.setdefault("relic_slots",[])
    if key in slots:
        slots.remove(key);return True
    if key not in save.get("relics",[]) or len(slots)>=LIMIT:return False
    slots.append(key);return True
def bonus(slots,effect):
    return sum(CATALOG[k][3] for k in dict.fromkeys(slots) if k in CATALOG and CATALOG[k][2]==effect)
def draw(g,n):
    screen=n["screen"];W=n["W"];H=n["H"];txt=n["txt"];tf=n["txt_fit"]
    font,small,medium=n["FONT"],n["FONT_S"],n["FONT_M"];gold=n["C_GOLD"];fg=n["C_TXT"]
    g.chrome("Cambra de relíquies",theme="hive",back_to="base")
    owned=g.sv.get("relics",[]);slots=g.sv.get("relic_slots",[])
    txt(f"Equipades: {len(slots)}/3 · Derrota caps per obtenir relíquies permanents.",W//2,49,small,gold,center=True)
    for i,(key,(name,how,effect,value,desc,col)) in enumerate(CATALOG.items()):
        r=pygame.Rect(22+(i%3)*350,72+(i//3)*202,336,190)
        g.card(r,"legend" if key in owned else None,hl=key in slots)
        cx,cy=r.x+45,r.y+45
        pygame.draw.circle(screen,(36,28,24),(cx,cy),31)
        pygame.draw.circle(screen,col if key in owned else (100,96,88),(cx,cy),29,2)
        # Distinct hand-drawn game UI icons, matching the original pixel palette.
        c=col if key in owned else (110,106,96)
        if key=="amber":
            pygame.draw.polygon(screen,c,[(cx,cy-21),(cx+18,cy-8),(cx+13,cy+18),(cx-13,cy+18),(cx-18,cy-8)])
            pygame.draw.line(screen,(255,224,145),(cx-10,cy-8),(cx,cy-18),3)
        elif key=="wing":
            pygame.draw.ellipse(screen,c,(cx-18,cy-20,34,21));pygame.draw.ellipse(screen,c,(cx-7,cy-2,25,20))
            pygame.draw.line(screen,(52,48,41),(cx-14,cy-15),(cx+14,cy+12),2)
        elif key=="fang":
            pygame.draw.polygon(screen,c,[(cx-17,cy-17),(cx+18,cy-13),(cx+7,cy+5),(cx-5,cy+22),(cx-3,cy-4)])
        elif key=="seed":
            pygame.draw.ellipse(screen,c,(cx-12,cy-5,24,23));pygame.draw.line(screen,c,(cx,cy+1),(cx,cy-19),3)
            pygame.draw.ellipse(screen,c,(cx-17,cy-20,17,11));pygame.draw.ellipse(screen,c,(cx,cy-17,16,10))
        elif key=="prism":
            pygame.draw.polygon(screen,c,[(cx,cy-23),(cx+18,cy),(cx,cy+23),(cx-18,cy)])
            pygame.draw.line(screen,(238,222,255),(cx,cy-18),(cx,cy+18),2)
        else:
            for dx,dy in ((0,-11),(-11,8),(11,8)):
                pygame.draw.circle(screen,c,(cx+dx,cy+dy),11,4)
        tf(name,r.x+85,r.y+19,r.w-95,(medium,font,small),gold if key in owned else fg)
        for j,line in enumerate(n["wrap_text"](desc,small,r.w-96)[:2]):
            txt(line,r.x+85,r.y+46+j*17,small,(158,208,129) if key in owned else fg)
        for j,line in enumerate(n["wrap_text"](how,small,r.w-26)[:2]):
            txt(line,r.x+13,r.y+98+j*17,small,fg)
        state="Treure" if key in slots else "Equipar" if key in owned else "Bloquejada"
        g.ui_button(pygame.Rect(r.x+14,r.bottom-42,r.w-28,32),state,lambda key=key:g.toggle_relic(key),key in owned and (key in slots or len(slots)<LIMIT),small)
    txt("Els efectes s'apliquen a la pròxima partida i no consumeixen la relíquia.",W//2,H-28,small,fg,center=True)
