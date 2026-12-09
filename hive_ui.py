"""Grouped navigation and hand-drawn pixel-style living hive rooms."""
import math
import pygame
import hive_expansion as X
from render_cache import BoundedCache
ROOMS=BoundedCache(12)
GROUPS={
 "battle_menu":("Batalla","Battle",[
 ("Campanya i supervivència","Campaign and survival","stages","Nivells i mode infinit","Stages and endless mode"),
 ("Conquesta","Conquest","conquest","Territoris i defenses","Territories and defences"),
 ("Cròniques","Chronicles","chronicles","Història del Gran Rusc","Story of the Great Hive")]),
 "army_menu":("Abelles i equip","Bees and deck",[
 ("Taller","Workshop","upgrade","Nivells i evolucions","Levels and evolutions"),
 ("Equip de batalla","Battle deck","equip","Configura les abelles","Arrange your bees"),
 ("Mítiques","Mythics","legends","Ascensions especials","Special ascensions"),
 ("Relíquies","Relics","relics","Poders i conjunts","Powers and sets")]),
 "hive_menu":("El Gran Rusc","The Great Hive",[
 ("Millores del rusc","Hive upgrades","hive","Trompa i habilitats","Horn and abilities"),
 ("Rusc viu","Living hive","living_hive","Obreres i cambres","Workers and rooms"),
 ("Laboratori","Laboratory","laboratory","Investigació genètica","Genetic research")]),
 "market_menu":("Mercat i missions","Market and quests",[
 ("Missions","Quests","missions","Objectius i recompenses","Goals and rewards"),
 ("Càpsules d'ambre","Amber capsules","capsules","Abelles i relíquies","Bees and relics"),
 ("Botiga","Shop","shop","Materials i millores","Materials and upgrades")]),
}
PARENT={"relics":"equip","relic_detail":"relics","living_hive":"base"}
def L(ca,en):return X.L(ca,en)
# Only these modes share the central navigation bar. Currency controls remain untouched.
TABS=(
 (("stages","Nivells","Levels"),("conquest","Conquesta","Conquest"),("chronicles","Cròniques","Chronicles")),
 (("equip","Abelles","Bees"),("relics","Relíquies","Relics")),
)
def header(g,n,title):
    state=g.state
    for group in TABS:
        states=[v[0] for v in group]
        if state not in states:continue
        i=states.index(state)
        g.ui_button(pygame.Rect(348,6,40,36),"<",lambda group=group,i=i:g.go(group[(i-1)%len(group)][0]),True,n["FONT_B"])
        g.ui_button(pygame.Rect(690,6,40,36),">",lambda group=group,i=i:g.go(group[(i+1)%len(group)][0]),True,n["FONT_B"])
        n["txt_fit"](L(*group[i][1:]),539,24,290,(n["FONT_M"],n["FONT"]),n["C_GOLD"],center=True)
        return L("Jugar","Play") if state in ("stages","conquest","chronicles") else L("Equip","Deck")
    if state=="laboratory":
        keys=list(g.sv["owned"])
        if keys:
            i=getattr(g,"lab_index",0)%len(keys)
            g.ui_button(pygame.Rect(348,6,40,36),"<",lambda:setattr(g,"lab_index",(i-1)%len(keys)),len(keys)>1,n["FONT_B"])
            g.ui_button(pygame.Rect(690,6,40,36),">",lambda:setattr(g,"lab_index",(i+1)%len(keys)),len(keys)>1,n["FONT_B"])
            n["txt_fit"](X.mythic_name(g.sv,keys[i],n["BEE_BY_KEY"][keys[i]]["name"]),539,24,288,(n["FONT"],n["FONT_S"]),n["C_GOLD"],center=True)
        return L("Laboratori d'ambre","Amber laboratory")
    return title
def panel(screen,r,accent=(174,130,62)):
    pygame.draw.rect(screen,(27,22,18),r.move(0,4),border_radius=9)
    pygame.draw.rect(screen,(46,36,26),r,border_radius=9)
    pygame.draw.rect(screen,accent,r,2,border_radius=9)
    pygame.draw.line(screen,(104,78,43),(r.x+9,r.y+4),(r.right-9,r.y+4),2)
def tile(g,n,r,title,desc,action,icon,primary=False):
    screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];gold=n["C_GOLD"];fg=n["C_TXT"]
    hover=r.collidepoint(pygame.mouse.get_pos())
    panel(screen,r,(199,167,90) if hover or primary else (115,89,51))
    if primary:pygame.draw.rect(screen,(60,86,48),r.inflate(-6,-6),border_radius=7)
    pygame.draw.rect(screen,(27,24,20),(r.x+10,r.y+10,64,r.h-20),border_radius=6)
    icon(r.x+42,r.centery)
    tf(title,r.x+86,r.y+12,r.w-98,(n["FONT_M"],n["FONT"]),gold)
    tf(desc,r.x+86,r.y+43,r.w-98,(n["FONT_S"],),fg)
    g.btn(r,action)
def draw_base(g,n):
    screen=n["screen"];W,H=n["W"],n["H"];txt=n["txt"];tf=n["txt_fit"];gold=n["C_GOLD"];fg=n["C_TXT"]
    g.chrome("Base del Rusc",theme="base",back_to="title")
    groups=[
     ("battle_menu",L("Jugar","Play"),L("Campanya, infinit i conquesta","Campaign, endless and conquest"),lambda x,y:n["draw_star"](x,y,18,True)),
     ("army_menu",L("Abelles i equip","Bees and deck"),L("Taller, mítiques i relíquies","Workshop, mythics and relics"),lambda x,y:bee_icon(g,n,x,y)),
     ("hive_menu",L("El Gran Rusc","The Great Hive"),L("Millores, obreres i laboratori","Upgrades, workers and lab"),lambda x,y:n["draw_house"](x,y,20)),
     ("market_menu",L("Mercat i missions","Market and quests"),L("Botiga, càpsules i recompenses","Shop, capsules and rewards"),lambda x,y:n["draw_stall"](x,y,21)),
    ]
    for i,(state,title,desc,icon) in enumerate(groups):
        tile(g,n,pygame.Rect(24,62+i*99,526,85),title,desc,lambda state=state:g.go(state),icon,i==0)
    r=pygame.Rect(572,62,484,382);panel(screen,r)
    key="queen" if "queen" in g.sv["owned"] else "honey"
    txt(L("El teu rusc","Your hive"),r.centerx,83,n["FONT_M"],gold,center=True)
    for i,(lab,val) in enumerate(((L("Abelles","Bees"),len(g.sv["owned"])),(L("Obreres","Workers"),X.workers(g.sv)),(L("Territoris","Territories"),len(g.sv.get("conquest",{}))))):
        x=r.x+80+i*162
        txt(str(val),x,123,n["FONT_M"],gold,center=True);txt(lab,x,147,n["FONT_S"],fg,center=True)
    im=n["fit"](n["anim_img"](n["IMG"]["ally_"+key],g.anim,8),270,151)
    screen.blit(im,im.get_rect(center=(r.centerx,237+math.sin(g.anim*2)*4)))
    for i,line in enumerate(n["TIPS"][g.tip][:3]):
        tf(line,r.centerx,322+i*19,r.w-24,(n["FONT_S"],),fg,center=True)
    nev=len(g.active_events())
    g.ui_button(pygame.Rect(r.x+18,r.bottom-44,r.w-36,34),L("Notícies i esdeveniments","News and events")+" ("+str(nev)+")",lambda:g.go("news"),True,n["FONT"])
    extra=[(lambda x,y:n["draw_book"](x,y,17,n["C_DARK"]),lambda:g.go("bestiary"),0),
           (lambda x,y:n["draw_gift"](x,y,16),g.claim_gift,1 if g.gift_ready() else 0),
           (lambda x,y:n["draw_house"](x,y,17),lambda:g.go("skins"),0)]
    if g.sv["captured"]:extra.append((lambda x,y:n["draw_cage"](x,y,17),lambda:g.go("rescue"),len(g.sv["captured"])))
    if g.sv["progress"]>=n["MAIN_STAGES"]:extra.append((lambda x,y:n["draw_paw"](x,y,17),lambda:g.go("tame"),0))
    for i,(fn,act,badge) in enumerate(extra):g.icon_button(pygame.Rect(98+i*88,H-45,80,42),fn,act,badge)
    count=g.claimable()+g.daily_claimable()
    if count:
        pygame.draw.circle(screen,n["C_RED"],(536,365),11)
        txt(str(count),536,365,n["FONT_S"],(255,255,255),center=True,shadow=False)
def bee_icon(g,n,x,y):
    im=n["fit"](n["anim_img"](n["IMG"]["ally_honey"],g.anim,10),56,40)
    n["screen"].blit(im,im.get_rect(center=(x,y)))
def draw_group(g,n,state):
    ca,en,items=GROUPS[state];g.chrome(L(ca,en),theme="base",back_to="base")
    for i,(ca,en,target,desc,de) in enumerate(items):
        x=24+(i%2)*526;y=78+(i//2)*168
        icon=lambda x,y,target=target: n["draw_house"](x,y,20) if target in ("hive","living_hive") else bee_icon(g,n,x,y) if target in ("equip","upgrade","legends") else n["draw_star"](x,y,17,True)
        tile(g,n,pygame.Rect(x,y,510,139),L(ca,en),L(desc,de),lambda target=target:g.go(target),icon,i==0)
def room_image(job,lv):
    key=(job,lv)
    if key in ROOMS:return ROOMS[key]
    # Draw once at half-resolution, scale with nearest-neighbour for consistent pixel art.
    s=pygame.Surface((152,87))
    s.fill((49,37,25))
    for y in range(0,87,3):pygame.draw.line(s,(49+y//6,37+y//9,25+y//13),(0,y),(151,y),3)
    accent={"harvest":(204,146,52),"study":(134,126,180),"guard":(153,170,113)}[job]
    for x in range(-10,170,25):
        for y in range(4,64,22):
            p=[(x+int(13*math.cos(j*math.pi/3)),y+int(11*math.sin(j*math.pi/3))) for j in range(6)]
            pygame.draw.polygon(s,(76,56,35),p,1)
    pygame.draw.rect(s,(79,51,29),(0,69,152,18));pygame.draw.line(s,(151,105,52),(0,69),(151,69),2)
    for x in (4,142):
        pygame.draw.rect(s,(112,74,38),(x,0,6,70));pygame.draw.line(s,(170,111,53),(x,0),(x,69),1)
    for i in range(lv+1):
        x=19+i*36
        if job=="harvest":
            pygame.draw.rect(s,(83,48,22),(x-7,47,24,22),border_radius=3)
            pygame.draw.rect(s,(178,113,35),(x-5,47,20,20),border_radius=3)
            pygame.draw.rect(s,(241,175,63),(x-8,43,26,6),border_radius=2)
            pygame.draw.line(s,(102,59,25),(x-3,55),(x+12,55),2)
            pygame.draw.circle(s,(240,188,77),(x+5,61),3)
        elif job=="study":
            pygame.draw.rect(s,(92,60,37),(x-9,59,28,10))
            pygame.draw.rect(s,(158,116,69),(x-10,57,30,4))
            pygame.draw.polygon(s,accent,[(x,37),(x+8,37),(x+8,48),(x+14,55),(x-6,55),(x,48)])
            pygame.draw.line(s,(224,218,250),(x,51),(x+9,51),2)
            pygame.draw.rect(s,(220,200,150),(x+10,52,9,4))
        else:
            pygame.draw.rect(s,(98,67,38),(x-9,53,28,16))
            pygame.draw.polygon(s,accent,[(x-4,38),(x+14,38),(x+12,51),(x+5,58),(x-2,51)])
            pygame.draw.polygon(s,(216,191,119),[(x-4,38),(x+14,38),(x+12,51),(x+5,58),(x-2,51)],1)
            pygame.draw.line(s,(224,204,141),(x+5,41),(x+5,52),2)
    pygame.draw.rect(s,(38,27,19),(62,8,28,18),border_radius=3)
    pygame.draw.rect(s,accent,(66,12,20,10),2,border_radius=2)
    for i in range(lv):pygame.draw.circle(s,accent,(70+i*6,17),2)
    out=pygame.transform.scale(s,(304,174));ROOMS[key]=out;return out
def room_image_compact(job,lv):
    key=("compact",job,lv)
    if key not in ROOMS:
        ROOMS[key]=pygame.transform.scale(room_image(job,lv),(304,120))
    return ROOMS[key]

def draw_living(g,n):
    screen=n["screen"];W=n["W"];txt=n["txt"];tf=n["txt_fit"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"];fg=n["C_TXT"]
    g.chrome(L("Rusc viu","Living hive"),theme="hive",back_to="base")
    txt(L("Població: ","Population: ")+str(X.workers(g.sv))+L(" obreres   ·   Fragments: "," workers   ·   Shards: ")+str(g.sv["frag"]),W//2,60,font,gold,center=True)
    roles=(("harvest","honey",L("Magatzem de mel","Honey store"),L("Ingressos","Income")),
           ("study","mason",L("Cambra d'investigació","Research room"),L("Fragments","Shards")),
           ("guard","guard",L("Sala de vigilància","Watch room"),L("Vida del rusc","Hive health")))
    names={job:title for job,key,title,desc in roles}
    for i,(job,key,title,desc) in enumerate(roles):
        r=pygame.Rect(24+i*348,84,336,374);lv=X.room_level(g.sv,job);count=g.sv["hive_jobs"][job]
        panel(screen,r);tf(title,r.x+14,r.y+12,r.w-80,(font,small),gold)
        txt(str(lv)+"/3",r.right-15,r.y+13,small,gold,right=True)
        room=pygame.Rect(r.x+16,r.y+38,304,120)
        # Preserve the full illustrated room, reserving room for readable rules.
        screen.blit(room_image_compact(job,lv),room)
        previous=screen.get_clip();screen.set_clip(room)
        for j in range(count):
            # Workers patrol a full route and stop briefly at their station.
            t=(g.anim*.35+j*.21)%2
            x=room.x+25+int((room.w-50)*(t if t<=1 else 2-t))
            y=room.y+40+int(14*math.sin(j*1.8+g.anim*2))+j%2*12
            im=n["fit"](n["anim_img"](n["IMG"]["ally_"+key],g.anim+j,12),53,38)
            if t>1:im=pygame.transform.flip(im,True,False)
            screen.blit(im,im.get_rect(center=(x,y)))
        screen.set_clip(previous)
        power=count*lv
        active=g.sv.get("hive_active",False)
        txt(str(count)+L(" obreres"," workers"),r.x+16,r.y+164,font,fg)
        if job=="study":
            value=L(f"+{power if active else 0} / 35 enemics",f"+{power if active else 0} / 35 enemies")
            lines=[L("Guanya una batalla per cobrar fragments.","Win a battle to collect shards."),
                   L("Cada 35 enemics derrotats: 1 bloc.","Every 35 enemies defeated: 1 block."),
                   L("Màxim 4 blocs (140 enemics).","Up to 4 blocks (140 enemies)."),
                   L(f"35: +{power}  ·  70: +{power*2}  ·  140: +{power*4}",f"35: +{power}  ·  70: +{power*2}  ·  140: +{power*4}")]
        elif job=="harvest":
            value=L("Ingressos ","Income ")+f"+{power if active else 0:.1f}%"
            lines=[L("Guanyes més diners durant el combat.","Earn more money during battle."),
                   L("+1% per obrera i nivell de cambra.","+1% per worker and room level."),
                   L("No genera mel fora de la batalla.","Does not generate honey outside battle."),
                   L(f"Amb {count} obreres: +{power:.1f}% d'ingressos.",f"With {count} workers: +{power:.1f}% income.")]
        else:
            value=L("Vida del rusc ","Hive HP ")+f"+{power*1.5 if active else 0:.1f}%"
            lines=[L("Augmenta la vida màxima del teu rusc.","Increases your hive's maximum health."),
                   L("+1,5% per obrera i nivell de cambra.","+1.5% per worker and room level."),
                   L("No augmenta la vida de les abelles.","Does not increase bee health."),
                   L(f"Amb {count} obreres: +{power*1.5:.1f}% de vida.",f"With {count} workers: +{power*1.5:.1f}% health.")]
        tf(value,r.right-16,r.y+167,205,(small,),gold,right=True)
        for j,line in enumerate(lines):
            tf(line,r.x+16,r.y+190+j*17,r.w-32,(small,),gold if j==3 else fg)
        for j,target in enumerate(k for k in X.JOBS if k!=job):
            label={"harvest":L("Mel","Honey"),"study":L("Recerca","Research"),"guard":L("Guàrdia","Guard")}[target]
            g.ui_button(pygame.Rect(r.x+14+j*157,r.y+262,151,32),L("Mou a ","To ")+label,lambda job=job,target=target:g.transfer_worker(job,target),count>0,small)
        mel,frag=X.room_cost(g.sv,job)
        cost_label=L("Cambra completada","Room fully upgraded") if lv>=X.ROOM_MAX else str(mel)+L(" mel · "," honey · ")+str(frag)+L(" fragments"," shards")
        tf(cost_label,r.centerx,r.y+309,r.w-20,(small,),fg,center=True)
        g.ui_button(pygame.Rect(r.x+14,r.bottom-42,r.w-28,34),L("Ampliar cambra","Expand room") if lv<X.ROOM_MAX else L("MÀXIM","MAX"),lambda job=job:g.upgrade_room(job),lv<X.ROOM_MAX and g.sv["mel"]>=mel and g.sv["frag"]>=frag,small)
    footer=L("Cada ampliació afegeix una obrera. Assignacions aplicades a la pròxima batalla.","Each expansion adds a worker. Assignments apply to the next battle.") if g.sv.get("hive_active") else L("Mou una obrera o amplia una cambra per activar les bonificacions.","Move a worker or expand a room to activate bonuses.")
    tf(footer,W//2,473,W-40,(small,),fg,center=True)
