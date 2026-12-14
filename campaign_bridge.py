"""Native Pygame story bridge. No flattened mockups or generated menu screenshots."""
import math
import pygame
import empire_world
import ant_environment

ENDING=(
 ("La darrera batalla","The last battle",
  "La veritable Cria Reial ha caigut. Amb ella s'acaba el regnat de les vespes. Flor retorna a la superfície.",
  "The true Royal Brood has fallen. With it ends the reign of the wasps. Flor returns to the surface."),
 ("El retorn de Flor","Flor returns",
  "Melissa rep les exploradores al Gran Rusc. Les obreres reprenen la feina, les guardianes reconstrueixen les muralles i la mel torna a omplir les cambres.",
  "Melissa welcomes the scouts at the Great Hive. The workers return to their duties, the guards rebuild the walls, and honey fills the chambers again."),
 ("Una pau merescuda","A well-earned peace",
  "Les colònies de la superfície celebren la victòria. Ningú no imagina el que està a punt de succeir a les profunditats.",
  "The colonies above celebrate victory. Nobody imagines what is about to happen in the depths."),
)
PROLOGUE=(
 ("L'altra cara de la victòria","The other side of victory",
  "Formicària ha quedat en ruïnes. Les formigues mai no van saber que les vespes havien amagat l'ou sota el palau.",
  "Formicaria lies in ruins. The ants never knew the wasps had hidden their egg beneath the palace."),
 ("L'última promesa","The final promise",
  "Reina Escarlata: Fill meu, he reservat les meves darreres forces per alimentar-te. Tu ets el futur de Formicària. Que el nostre regne no desaparegui.",
  "Scarlet Queen: My son, I saved my last strength to nourish you. You are Formicaria's future. Do not let our kingdom disappear."),
 ("El naixement d'un rei","The birth of a king",
  "La reina tanca els ulls. La llum de la cambra s'apaga. Quan torna, el príncep és davant de les formigues supervivents.",
  "The queen closes her eyes. The chamber goes dark. When the light returns, the prince stands before the surviving ants."),
 ("Meruem","Meruem",
  "Meruem: No he nascut per heretar un tron en ruïnes. He nascut per construir un imperi. El meu nom és Meruem. Soc el rei del món.",
  "Meruem: I was not born to inherit a ruined throne. I was born to build an empire. My name is Meruem. I am king of the world."),
 ("L'inici de la venjança","The beginning of revenge",
  "Meruem: Que les abelles celebrin la seva victòria. Serà l'última que celebraran davant de Formicària. Ariadna, prepara el nostre exèrcit.",
  "Meruem: Let the bees celebrate their victory. It will be the last they celebrate before Formicaria. Ariadna, prepare our army."),
)
# Intentionally fictional, in-universe credits rather than false real-person attributions.
CREDITS=(
 ("Direcció creativa","Creative direction","Consell del Gran Rusc"),
 ("Disseny del joc","Game design","Flor i el Gremi de les Exploradores"),
 ("Producció","Production","Melissa, Cambra Reial"),
 ("Programació de galeries","Tunnel programming","Equip de les Sis Potes"),
 ("Sistemes de combat","Battle systems","Capitana Bastió"),
 ("Equilibri de nivells","Level balancing","Mestre Pòlen"),
 ("Disseny de biomes","Biome design","Gremi de Cartògrafes"),
 ("Direcció artística","Art direction","Atelier de l’Ambre"),
 ("Animació de vol","Flight animation","Esquadró Esmeralda"),
 ("Animació d’enemics","Enemy animation","Taller de les Ombres"),
 ("Efectes visuals","Visual effects","Alquimistes del Prat"),
 ("Il·luminació","Lighting","Lluc de les Cuques de Llum"),
 ("Música del rusc","Hive music","Orquestra de les Ales"),
 ("Efectes de so","Sound effects","Cor de les Cigales"),
 ("Història i diàlegs","Story and dialogue","Arxiveres de la Mel"),
 ("Interfície","Interface","Equip de les Bresques"),
 ("Traducció","Localization","Biblioteca de la Corona"),
 ("Proves de joc","Playtesting","Patrulla de les Quaranta Batalles"),
 ("Manteniment de servidors","Server maintenance","Obreres del Torn de Nit"),
 ("Control de qualitat","Quality assurance","Sentinelles de Cristall"),
 ("Economia","Economy","Tresoreria de la Mel"),
 ("Investigació","Research","Laboratori Ancestral"),
 ("Construcció","Construction","Gremi de les Fusteres"),
 ("Transport de pol·len","Pollen transport","Brigada de les Flors"),
 ("Conservació de llavors","Seed preservation","Jardineres del Prat"),
 ("Agraïments","Acknowledgements","Totes les colònies del bosc"),
 ("Gràcies especials","Special thanks","A tu, que has arribat fins aquí"),
)
def L(g,ca,en):return en if g.sv["opts"].get("language")=="en" else ca
def fit_sprite(g,im,w,h):
    cache=getattr(g,"bridge_sprite_cache",None)
    if cache is None:cache={};g.bridge_sprite_cache=cache
    key=(id(im),w,h)
    if key not in cache:
        if len(cache)>96:cache.clear()
        ratio=min(w/im.get_width(),h/im.get_height())
        cache[key]=(im,pygame.transform.scale(im,(max(1,int(im.get_width()*ratio)),max(1,int(im.get_height()*ratio)))))
    return cache[key][1]
def can_reveal(g,E):
    d=g.sv["empire"]
    return E.can_enter(g.sv) and d.get("credits_seen",False) and not d.get("ants_revealed",False)
def begin_ending(g):
    g.bridge_page=0;g.go("bee_epilogue")
def begin_credits(g):
    g.credit_offset=0.;g.credit_done=0.;g.go("bee_credits")
def finish_credits(g):
    d=g.sv["empire"];d["credits_seen"]=True;d["handoff_done"]=True
    g.save();g.go("title")
def begin_prologue(g,E,replay=False):
    if not (can_reveal(g,E) or (replay and g.sv["empire"].get("ants_revealed"))):return False
    g.bridge_page=0;g.go("battleants_prologue");return True
def finish_prologue(g,E):
    if not E.can_enter(g.sv):return
    E.enter(g);g._go("ant_title")
def switch(g,E,side):
    if side=="ants":
        if not (E.can_enter(g.sv) and g.sv["empire"].get("ants_revealed")):return False
        if E.enter(g):g._go("ant_title");return True
    else:
        E.leave(g);g._go("title");return True
    return False
def tick(g,dt):
    if g.state=="bee_credits" and not g.trans:
        max_scroll=len(CREDITS)*34+96
        g.credit_offset=min(max_scroll,getattr(g,"credit_offset",0.)+dt*32)
        if g.credit_offset>=max_scroll:
            g.credit_done=getattr(g,"credit_done",0.)+dt
            if g.credit_done>=2.:finish_credits(g)
def advance(g,E):
    if g.state=="bee_epilogue":
        if getattr(g,"bridge_page",0)+1>=len(ENDING):begin_credits(g)
        else:g.bridge_page+=1
    elif g.state=="battleants_prologue":
        if getattr(g,"bridge_page",0)+1>=len(PROLOGUE):finish_prologue(g,E)
        else:g.bridge_page+=1
def draw_secret(g,n,E):
    if not can_reveal(g,E):return
    s=n["screen"];x,y=174,356
    # Native ant silhouette inside an earthy rift, pulsing without flashing.
    g._glow(x,y,79,(195,43,47),int(64+20*math.sin(g.anim*2)))
    pygame.draw.ellipse(s,(53,33,25),(x-84,y-50,168,104))
    pygame.draw.ellipse(s,(120,70,44),(x-84,y-50,168,104),5)
    pygame.draw.ellipse(s,(24,15,20),(x-65,y-37,130,78))
    for j in range(6):
        a=j*math.tau/6;xx=x+int(74*math.cos(a));yy=y+int(45*math.sin(a))
        pygame.draw.line(s,(185,58,51),(xx,yy),(xx+int(13*math.cos(a+.4)),yy+int(10*math.sin(a+.4))),3)
    im=fit_sprite(g,empire_world.menu_ant("guard")[0],94,60)
    glyph=pygame.mask.from_surface(im).to_surface(setcolor=(240,103,85,255),unsetcolor=(0,0,0,0))
    s.blit(glyph,glyph.get_rect(center=(x,y)))
    n["txt"]("?",x,y-68,n["FONT_B"],(255,154,109),center=True)
    g.btn(pygame.Rect(x-88,y-72,176,132),lambda:begin_prologue(g,E))
def draw_scene(g,n,E):
    ant=g.state=="battleants_prologue";pages=PROLOGUE if ant else ENDING
    i=min(len(pages)-1,getattr(g,"bridge_page",0));ca,en,body,body_en=pages[i]
    s=n["screen"];W,H=n["W"],n["H"];gold=n["C_GOLD"]
    if getattr(g,"bridge_shot",None)!=(g.state,i):
        g.bridge_shot=(g.state,i);g.bridge_shot_start=g.anim
    t=max(0.,g.anim-g.bridge_shot_start)
    g._bg(("bg_empire_40" if i>=1 else "bg_empire_37") if ant else ("bg_empire_40" if i==0 else "bg_meadow"))
    g._veil(.36 if ant else .13,(35,10,19) if ant else (65,37,21))
    # A sequence of distinct shots, rather than a portrait beside a text card.
    def ant_actor(key,x,y,w,h,royal=False,flip=False,opacity=255):
        fr=empire_world.menu_ant(key,royal,"agility" if royal else None)
        im=fit_sprite(g,fr[int(g.anim*6)%len(fr)],w,h)
        if flip:im=pygame.transform.flip(im,True,False)
        if opacity!=255:im=im.copy();im.set_alpha(opacity)
        s.blit(im,im.get_rect(midbottom=(x,y)))
    def bee_actor(key,x,y,w,h,flip=False):
        fr=n["IMG"]["ally_"+key];im=fit_sprite(g,n["anim_img"](fr,g.anim,8),w,h)
        if flip:im=pygame.transform.flip(im,True,False)
        s.blit(im,im.get_rect(midbottom=(x,y+int(math.sin(g.anim*3)*4))))
    if ant:
        if i==0:
            # Survivors gather around the ruined palace.
            for j,(x,key) in enumerate(((150,"worker"),(350,"scout"),(600,"guard"),(850,"worker"))):
                ant_actor(key,x,342+(j%2)*10,145,100,flip=j>=2)
        elif i==1:
            g._glow(420,247,170,(202,136,68),60)
            ant_actor("queen",430,335,385,230)
            ant_actor("guard",840,335,150,95,flip=True)
        elif i==2:
            # Non-graphic birth: the chamber darkens, then the new prince appears.
            ant_actor("queen",430,335,385,230,opacity=max(0,255-int(t*125)))
            g._veil(max(0.,1.-abs(t-1.6)/1.1),(8,5,12))
            if t>1.8:
                g._glow(620,248,172,(138,170,84),min(72,int((t-1.8)*65)))
                ant_actor("royal",620,335,310,210,royal=True,opacity=min(255,int((t-1.8)*180)))
        else:
            g._glow(540,245,190,(139,181,88),64)
            ant_actor("royal",540,335,340,220,royal=True)
            for x in (185,890):ant_actor("guard",x,346,175,100,flip=x>540)
    else:
        if i==0:
            bee_actor("honey",310,325,245,170)
            bee_actor("guard",740,335,215,145,True)
        elif i==1:
            g._glow(350,218,165,(255,205,98),78)
            bee_actor("queen",350,334,330,210)
            bee_actor("honey",730,325,270,180,True)
        else:
            for j,k in enumerate(("honey","bumble","carpenter","queen","nurse","orchid","sweat")):
                x=130+j*135;bee_actor(k,x,300+int(math.sin(g.anim*2+j)*25),120,88,j>=4)
    pygame.draw.rect(s,(19,15,17),(0,0,W,55))
    n["txt_fit"](L(g,ca,en),W//2,13,W-50,(n["FONT_B"],n["FONT_M"]),gold,center=True)
    panel=pygame.Rect(32,356,W-64,100)
    pygame.draw.rect(s,(23,18,19),panel);pygame.draw.rect(s,(169,114,64),panel,2)
    for j,line in enumerate(n["wrap_text"](L(g,body,body_en),n["FONT_M"],panel.w-40)[:3]):
        n["txt"](line,panel.centerx,370+j*27,n["FONT_M"],n["C_TXT"],center=True)
    for j in range(len(pages)):
        pygame.draw.circle(s,gold if j==i else (107,80,54),(int(W//2+(j-(len(pages)-1)/2)*25),469),4)
    g.ui_button(pygame.Rect(390,478,300,48),L(g,"Continua","Continue") if i<len(pages)-1 or not ant else L(g,"Comença BattleAnts","Start BattleAnts"),lambda:advance(g,E),True,n["FONT_M"],"primary")
    g._veil(max(0.,1.-t/.36),(9,6,12))
    
def draw_credits(g,n):
    s=n["screen"];W,H=n["W"],n["H"];g._bg("bg_meadow");g._veil(.50,(34,19,30))
    gold=n["C_GOLD"];fg=n["C_TXT"]
    n["txt_fit"](L(g,"Gràcies per jugar a BattleBees","Thank you for playing BattleBees"),W//2,38,W-50,(n["FONT_B"],n["FONT_M"]),gold,center=True)
    r=pygame.Rect(162,78,756,367);g.card(r)
    pygame.draw.rect(s,(172,126,69),r,3)
    n["txt"](L(g,"CRÈDITS","CREDITS"),540,101,n["FONT_M"],gold,center=True)
    n["txt"](L(g,"Crèdits ficticis del món del joc","Fictional in-world credits"),540,129,n["FONT_S"],fg,center=True)
    clip=s.get_clip();s.set_clip(pygame.Rect(183,153,714,270))
    offset=getattr(g,"credit_offset",0.)
    for j,(ca,en,name) in enumerate(CREDITS):
        yy=162+j*34-int(offset)
        if 110<yy<450:
            n["txt_fit"](L(g,ca,en),195,yy,300,(n["FONT"],n["FONT_S"]),gold)
            n["txt_fit"](name,505,yy,375,(n["FONT"],n["FONT_S"]),fg)
            pygame.draw.line(s,(83,66,47),(195,yy+24),(882,yy+24))
    yy=162+len(CREDITS)*34-int(offset)
    n["txt_fit"](L(g,"El Gran Rusc sempre serà casa teva.","The Great Hive will always be your home."),540,yy,680,(n["FONT_M"],n["FONT"]),gold,center=True)
    s.set_clip(clip)
    g.ui_button(pygame.Rect(390,466,300,55),L(g,"Tornar al menú","Return to menu"),lambda:finish_credits(g),True,n["FONT_M"])
    g.ui_button(pygame.Rect(188,466,172,55),L(g,"Més amunt","Scroll up"),lambda:setattr(g,"credit_offset",max(0.,g.credit_offset-170)),True,n["FONT_S"])
    g.ui_button(pygame.Rect(720,466,172,55),L(g,"Més avall","Scroll down"),lambda:setattr(g,"credit_offset",min(len(CREDITS)*34+96,g.credit_offset+170)),True,n["FONT_S"])
def draw_ant_title(g,n,E):
    s=n["screen"];W,H=n["W"],n["H"];p=E.profile(g)
    import ant_menu_art
    if not ant_menu_art.draw_background(s,"ant_title"):g._bg("bg_empire_37")
    g._veil(.12,(31,20,23))
    for j,key in enumerate(("worker","scout","harvester","guard")):
        x=int((g.anim*(24+j*5)+j*255)%(W+120))-60;y=390
        im=fit_sprite(g,empire_world.menu_ant(key)[int(g.anim*7+j)%6],90,65)
        s.blit(im,im.get_rect(midbottom=(x,y)))
    if not hasattr(g,"ant_logo"):g.ant_logo=g.build_logo("BattleAnts")
    logo=fit_sprite(g,g.ant_logo,720,148)
    s.blit(logo,logo.get_rect(center=(W//2,117)))
    pygame.draw.rect(s,(65,40,28),(0,440,W,H-440))
    pygame.draw.line(s,(154,102,61),(0,440),(W,440),4)
    def btn(r,ca,en,fn,primary=False,font=None):
        g.ui_button(pygame.Rect(*r),L(g,ca,en),fn,True,font or n["FONT_M"],"primary" if primary else "normal")
    btn((390,262,300,66),"JUGAR","PLAY",lambda:g._go("ant_base"),True,n["FONT_B"])
    btn((390,344,300,54),"SORTIR","EXIT",g.quit_game)
    import ant_battle
    btn((390,407,146,40),"Veure història","Watch story",lambda:ant_battle.begin_replay(g,E),font=n["FONT_S"])
    btn((544,407,146,40),"El tutorial","Tutorial",lambda:g._go("ant_help"),font=n["FONT_S"])
    btn((850,14,216,42),"Notícies","News",lambda:g._go("ant_news"),font=n["FONT"])
    key="queen"
    im=fit_sprite(g,ant_menu_art.idle(key,g.anim),320,202)
    g._glow(881,324,111,(218,134,65),55)
    r=im.get_rect(center=(879,324));s.blit(im,r)
    g.btn(r,lambda:g._go("ant_living"))
    n["txt_fit"](L(g,"Gran Formiguer","Great Anthill"),879,424,300,(n["FONT_M"],n["FONT"]),n["C_GOLD"],center=True)
    g.icon_button(pygame.Rect(14,H-72,58,58),lambda x,y:n["draw_chart"](x,y,15,n["C_DARK"]),lambda:g._go("ant_stats"))
    g.icon_button(pygame.Rect(W//2-29,H-72,58,58),lambda x,y:n["txt"]("?",x,y,n["FONT_M"],n["C_DARK"],center=True,shadow=False),lambda:g._go("ant_help"))
    g.icon_button(pygame.Rect(W-72,H-72,58,58),lambda x,y:n["draw_gear"](x,y,20,n["C_DARK"]),lambda:g._go("ant_options"))

def dialogue_cinema(g,n,lines,speakers,index,elapsed,full,chapter,advance,skip,ants=False):
    """Two-character stage, native animations and camera cuts; no static mockups."""
    screen=n["screen"];W,H=n["W"],n["H"];gold=n["C_GOLD"];F=n["FONT"];M=n["FONT_M"];S=n["FONT_S"]
    index=min(index,len(lines)-1);speaker=speakers[index]
    # Preserve the sides of the characters throughout the conversation.
    cast=list(dict.fromkeys(speakers))
    if len(cast)==1:
        cast.append("Ariadna" if ants and speaker!="Ariadna" else "Meruem" if ants else "Melissa" if speaker!="Melissa" else "Flor")
    left=cast[0]
    right=speaker if speaker!=left else next((k for k in speakers[index+1:] if k!=left),cast[1])
    if index and speaker==left and speakers[index-1]!=left:right=speakers[index-1]
    if speaker not in (left,right):right=speaker
    g._veil(.23,(14,9,17))
    # A gentle entrance and alternating close framing direct attention to the speaker.
    for j,who in enumerate((left,right)):
        active=who==speaker;cx=(270,810)[j];t=g.anim
        if who in ("Flor","Melissa","Exploradora","Scout"):
            key={"Flor":"honey","Melissa":"queen","Exploradora":"scout","Scout":"scout"}[who]
            frames=n["IMG"]["ally_"+key]
        elif who in ("Origen","Origin"):
            import ant_battle as A
            frames=[A.finale.boss_frame("origin",i,5,A.surface(n,"origin",i)) for i in range(8)]
        else:
            key="royal" if who=="Meruem" else "queen" if who in ("Reina de Formicària","Queen of Formicaria","Reina Escarlata","Scarlet Queen") else "guard"
            frames=empire_world.menu_ant(key,who=="Meruem","agility" if who=="Meruem" else None)
        im=fit_sprite(g,frames[int(t*(8 if active else 4))%len(frames)],330 if active else 265,210 if active else 180)
        if j:im=pygame.transform.flip(im,True,False)
        if not active:
            im=im.copy();im.fill((145,139,145,255),special_flags=pygame.BLEND_RGBA_MULT)
        offset=int((1-min(1.,elapsed/.35))*35)*(1 if j else -1)
        cy=237+int(math.sin(t*2+j)*4)
        g._glow(cx+offset,cy,135,(204,152,83) if not ants else (165,110,183),62 if active else 22)
        screen.blit(im,im.get_rect(center=(cx+offset,cy)))
        n["txt_fit"](who,cx,319,420,(M,F),gold if active else (171,165,155),center=True)
    # Letterbox with chapter heading; readable subtitle area remains fixed.
    pygame.draw.rect(screen,(19,15,17),(0,0,W,52))
    pygame.draw.line(screen,(125,92,55),(0,51),(W,51),2)
    n["txt_fit"](chapter,18,14,820,(M,F),gold)
    g.ui_button(pygame.Rect(W-140,9,118,34),L(g,"Salta >>","Skip >>"),skip,True,S)
    panel=pygame.Rect(32,352,W-64,176)
    pygame.draw.rect(screen,(20,15,18),panel)
    pygame.draw.rect(screen,(175,130,72),panel,2)
    n["txt"](speaker,panel.x+22,panel.y+12,M,gold)
    text=lines[index];visible=len(text) if full else int(elapsed*36)
    for i,ln in enumerate(n["wrap_text"](text,M,panel.w-44)[:3]):
        part=ln[:max(0,visible)];visible-=len(ln)+1
        if part:n["txt"](part,panel.x+22,panel.y+49+i*28,M,n["C_TXT"])
    n["txt"](f"{index+1}/{len(lines)}",panel.x+22,panel.bottom-23,S,gold)
    g.ui_button(pygame.Rect(W-235,484,178,36),L(g,"Continua >","Continue >"),advance,True,S,"primary")
    # Pixel motes give movement even to quiet establishing shots.
    for i in range(12):
        x=(i*173+int(g.anim*8))%W;y=65+(i*53+int(g.anim*5))%260
        if math.sin(g.anim*1.7+i)>.3:pygame.draw.rect(screen,(179,143,89),(x,y,2,2))
