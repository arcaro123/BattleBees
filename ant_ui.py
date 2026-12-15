"""Native BattleBees-style Formicaria interface, with no bee economy references."""
import math
import pygame
import ant_progression as P
import empire_world
import ant_battle
import ant_environment
import ant_menu_art
import ant_enemy_art
import campaign_bridge as bridge
import ant_civilization_ui as civilization

_ANT_FIT={}

STATES=("ant_civilization","ant_mythics","ant_detail","ant_title","ant_news","ant_base","ant_upgrade","ant_equip","ant_colony","ant_lab","ant_shop","ant_codex","ant_stats","ant_options","ant_eggs","ant_egg_open","ant_egg_result","ant_living","ant_daily","ant_campaign","ant_missions","ant_challenges","ant_items","ant_relics","ant_skins","ant_enemy_codex","ant_help")
TITLES={"ant_mythics":("Formigues mítiques — ascensió i mestratge","Mythic ants — ascension and mastery"),"ant_detail":("Fitxa de la formiga","Ant entry"),
"ant_base":("Base del formiguer","Anthill base"),"ant_news":("Notícies de BattleAnts","BattleAnts news"),"ant_upgrade":("Taller: millora les formigues","Workshop: upgrade ants"),
"ant_equip":("Equipa l'exèrcit","Equip your army"),"ant_colony":("Millores del Formiguer","Anthill upgrades"),
"ant_lab":("Laboratori de cristall","Crystal laboratory"),"ant_shop":("Botiga imperial","Imperial shop"),
"ant_codex":("Enciclopèdia de formigues","Ant encyclopedia"),"ant_stats":("Estadístiques","Statistics"),
"ant_options":("Opcions","Settings"),"ant_eggs":("Cambra d'incubació","Hatchery"),
"ant_egg_open":("Incubació","Incubation"),"ant_egg_result":("Eclosió dels ous","Egg hatching"),"ant_living":("Gran Formiguer","Great Anthill"),
"ant_daily":("Missions diàries","Daily quests"),"ant_relics":("Relíquies imperials","Imperial relics"),"ant_skins":("Aspectes del formiguer","Anthill skins"),"ant_enemy_codex":("Bestiari enemic","Enemy bestiary"),"ant_help":("Guia de Formicària","Formicaria guide"),"ant_items":("Consumibles de combat","Battle consumables"),
"ant_campaign":("Campanya imperial","Imperial campaign"),"ant_missions":("Missions imperials","Imperial quests"),
"ant_challenges":("Desafiaments imperials","Imperial challenges"),
}
def icon(screen,x,y,kind,r=13):
    if kind=="food":
        for dx,dy in ((-5,3),(4,2),(0,-5)):
            pygame.draw.ellipse(screen,(60,42,26),(x+dx-r//2,y+dy-r//2,r,r+3))
            pygame.draw.ellipse(screen,(194,156,82),(x+dx-r//2+2,y+dy-r//2+1,r-4,r-1))
            pygame.draw.line(screen,(238,209,135),(x+dx-2,y+dy-3),(x+dx+2,y+dy-5),2)
    elif kind in ("crystals","fragment"):
        c=(97,192,185) if kind=="crystals" else (196,145,218)
        pts=[(x-r,y),(x-r//2,y-r),(x+r//2,y-r),(x+r,y),(x,y+r)]
        pygame.draw.polygon(screen,(31,45,43),pts)
        pygame.draw.polygon(screen,c,[(x-r+2,y),(x-r//2+1,y-r+2),(x,y-r//2),(x,y+r-2)])
        pygame.draw.polygon(screen,tuple(min(255,v+40) for v in c),[(x,y-r//2),(x+r//2-1,y-r+2),(x+r-2,y),(x,y+r-2)])
    elif kind in P.CAPSULES:
        art=ant_environment.image("egg-"+kind+"-0",True)
        if art is not None:
            im=pygame.transform.scale(art,(int(r*2.35),int(r*2.8)));screen.blit(im,im.get_rect(center=(x,y)));return
        col={"soil":(171,133,91),"crystal":(95,171,161),"royal":(216,177,79)}[kind]
        rr=pygame.Rect(x-int(r*.7),y-r,int(1.4*r),2*r)
        pygame.draw.ellipse(screen,(43,30,26),rr.inflate(4,4))
        pygame.draw.ellipse(screen,col,rr)
        pygame.draw.ellipse(screen,tuple(min(255,v+45) for v in col),(rr.x+r//6,rr.y+r//6,r//2,r))
        pygame.draw.arc(screen,(246,220,171),rr.inflate(-8,-8),.4,2.1,2)
def frame(g,n,E,title=None):
    s=n["screen"];F=n["FONT"];M=n["FONT_M"];S=n["FONT_S"];B=n["FONT_B"]
    L=lambda ca,en:en if g.sv["opts"].get("language")=="en" else ca
    p=E.profile(g)
    theme={"ant_campaign":"stages","ant_upgrade":"upgrade","ant_equip":"equip","ant_shop":"shop","ant_colony":"hive","ant_missions":"missions","ant_daily":"missions","ant_lab":"laboratory"}.get(g.state,"base")
    th=n["THEMES"].get(theme,n["THEMES"]["base"])
    if not ant_menu_art.draw_background(s,g.state):s.blit(g.hexbg(theme),(0,0))
    bc=th["bar"];lt=n["_mix"](bc,(255,255,255),.25);dk=n["_mix"](bc,(0,0,0),.45)
    for y in (0,492):
        pygame.draw.rect(s,bc,(0,y,1080,48))
        pygame.draw.rect(s,lt,(0,y,1080,3))
    pygame.draw.rect(s,dk,(0,45,1080,3))
    n["txt_fit"](title or L(*TITLES.get(g.state,("Formicària","Formicaria"))),16,9,740,(M,F),n["C_TXT"])
    for x,w,k,v in ((774,164,"food",p["food"]),(946,124,"crystals",p["crystals"])):
        pygame.draw.rect(s,dk,(x,8,w,32));icon(s,x+19,24,k)
        n["txt_fit"](str(v),x+w-8,12,w-42,(M,F,S),n["C_GOLD"],right=True)
    if g.state in ("ant_base","ant_eggs","ant_lab","ant_relics","ant_mythics"):
        pygame.draw.rect(s,dk,(842,497,224,36),border_radius=3)
        icon(s,861,515,"fragment")
        n["txt"](L("Fragments","Fragments"),882,506,S,n["C_TXT"])
        n["txt_fit"](str(p["fragments"]),1056,505,90,(M,F,S),n["C_GOLD"],right=True)
    target="ant_egg_result" if g.state=="ant_egg_open" else "ant_eggs" if g.state=="ant_egg_result" else "ant_base"
    if g.state in ("ant_base","ant_news","ant_options"):target="ant_title"
    if g.state=="ant_detail":target="ant_codex"
    g.ui_button(pygame.Rect(8,495,80,42),"<",lambda:g._go(target),True,B)
    return L,p
def _browser_render_status(g,error=""):
    """Expose only screen/render status, never save data, for browser smoke tests."""
    if not __import__("sys").platform=="emscripten":return
    state=g.state
    if state=="ant_codex":state+=":"+getattr(g,"ant_codex_mode","ants")
    page=(getattr(g,"ant_campaign_page",0) if g.state=="ant_campaign" else getattr(g,"page_codex_enemies",0) if state=="ant_codex:enemies" else getattr(g,"page_ant_enemy_codex",0) if g.state=="ant_enemy_codex" else 0)
    status=(state,error,page)
    if getattr(g,"_ant_render_status",None)==status:return
    g._ant_render_status=status
    try:
        import platform
        doc=platform.window.document.documentElement
        doc.setAttribute("data-ant-screen",state)
        doc.setAttribute("data-ant-error",error)
        doc.setAttribute("data-ant-page",str(page))
    except Exception:pass

def draw(g,n,E):
    if g.state not in STATES:return False
    # Keep recoverable UI exceptions from terminating the entire web game.
    # Do not mask failures during native validation.
    web=__import__("sys").platform=="emscripten"
    if not web:return _draw(g,n,E)
    try:
        value=_draw(g,n,E)
        _browser_render_status(g)
        return value
    except Exception as exc:
        if g.state not in ("ant_campaign","ant_codex","ant_enemy_codex"):raise
        import traceback
        traceback.print_exc()
        _browser_render_status(g,type(exc).__name__+": "+str(exc))
        return _safe_navigation(g,n,E)

def _safe_navigation(g,n,E):
    """Minimal recovery view with functional mission and bestiary buttons."""
    s=n["screen"];F=n["FONT"];M=n["FONT_M"];S=n["FONT_S"];B=n["FONT_B"]
    p=E.profile(g);en=g.sv["opts"].get("language")=="en"
    L=lambda ca,eng:eng if en else ca
    g.hits=[];s.fill((36,31,34))
    n["txt"](L("Mode de recuperació","Recovery mode"),20,14,M,n["C_GOLD"])
    if g.state=="ant_campaign":
        levels=sorted(ant_battle.MISSIONS)
        pg=max(0,min(2,getattr(g,"ant_campaign_page",min(p["progress"],14)//6)))
        for i,lv in enumerate(levels[pg*6:pg*6+6]):
            r=pygame.Rect(20+i%2*530,65+i//2*116,510,100)
            g.ui_button(r,str(lv-40)+". "+L(*ant_battle.MISSIONS[lv]["name"]),lambda lv=lv:ant_battle.begin(g,lv,E),lv<=41+p["progress"],F)
        g.ui_button(pygame.Rect(850,420,210,48),L("Supervivència","Survival"),lambda:ant_battle.begin_survival(g,E),p["progress"]>=3,F)
        attr="ant_campaign_page"
    else:
        keys=list(P.ENEMY_NAMES)
        pg=max(0,min(1,getattr(g,"page_ant_enemy_codex",0)))
        for i,k in enumerate(keys[pg*8:pg*8+8]):
            x=20+i%4*264;y=65+i//4*195
            pygame.draw.rect(s,(64,49,42),(x,y,250,180))
            known=k in p["seen_enemies"]
            n["txt_fit"](L(*P.ENEMY_NAMES[k]) if known else L("No descobert","Undiscovered"),x+10,y+20,230,(F,S),n["C_GOLD"])
            if known and k in ant_battle.ENEMIES:
                v=ant_battle.ENEMIES[k];n["txt"](f"PV {v[1]} · ATQ {v[2]}",x+10,y+72,F,n["C_TXT"])
        attr="page_ant_enemy_codex"
    g.ui_button(pygame.Rect(8,495,80,42),"<",lambda:g._go("ant_base"),True,B)
    g.ui_button(pygame.Rect(98,495,60,42),"<",lambda:setattr(g,attr,pg-1),pg>0,F)
    g.ui_button(pygame.Rect(204,495,60,42),">",lambda:setattr(g,attr,pg+1),pg<(2 if g.state=="ant_campaign" else 1),F)
    return True

def _draw(g,n,E):
    if g.state not in STATES:return False
    if g.state=="ant_title":bridge.draw_ant_title(g,n,E);return True
    if g.state=="ant_civilization":return civilization.draw(g,n,E)
    s=n["screen"];txt=n["txt"];tf=n["txt_fit"];F=n["FONT"];M=n["FONT_M"];S=n["FONT_S"];B=n["FONT_B"]
    fg=n["C_TXT"];gold=n["C_GOLD"];L,p=frame(g,n,E);state=g.state
    def button(r,ca,en,fn,ok=True,primary=False,font=S):
        g.ui_button(pygame.Rect(*r),L(ca,en),fn,ok,font,"primary" if primary else "normal")
    def go(t):return lambda:g._go(t)
    def center(t,x,y,font=F,c=fg):txt(t,x,y,font,c,center=True)
    def fitcenter(t,x,y,w,font=F,c=fg):tf(t,x,y,w,(font,S),c,center=True)
    def card(r,rar=None):g.card(pygame.Rect(*r),rar)
    def ant(key,x,y,w=90,h=70):
        fr=ant_menu_art.idle(key,g.anim,p["evo"].get(key,False),p["mut"].get(key))
        cache=(id(fr),w,h)
        if cache not in _ANT_FIT:
            ratio=min(w/fr.get_width(),h/fr.get_height())
            if len(_ANT_FIT)>512:_ANT_FIT.clear()
            _ANT_FIT[cache]=pygame.transform.scale(fr,(max(1,int(fr.get_width()*ratio)),max(1,int(fr.get_height()*ratio))))
        im=_ANT_FIT[cache];s.blit(im,im.get_rect(center=(x,y)))
    def page(keys,attr,size=8):
        pages=max(1,(len(keys)+size-1)//size)
        pg=min(pages-1,max(0,getattr(g,attr,0)))
        setattr(g,attr,pg)
        if pages>1:
            button((98,495,60,42),"<","<",lambda:setattr(g,attr,pg-1),pg>0)
            center(f"{pg+1}/{pages}",180,516,F)
            button((204,495,60,42),">",">",lambda:setattr(g,attr,pg+1),pg+1<pages)
        return keys[pg*size:(pg+1)*size]
    def action(fn,*args):
        value=fn(p,*args)
        if value:g.save()
        return value
    def incubate(k,count):
        if g.state!="ant_eggs":return
        results=action(P.open_eggs,k,count)
        if results:
            g.ant_egg_results=results;g.ant_egg_kind=k;g.ant_egg_hits=0;g._go("ant_egg_open")
    def crack():
        if g.state!="ant_egg_open":return
        g.ant_egg_hits=min(3,getattr(g,"ant_egg_hits",0)+1)
        if g.ant_egg_hits>=3:g._go("ant_egg_result")
    if state=="ant_base":
        for i,(ca,en,t) in enumerate((("Jugar","Play","ant_campaign"),("Millora","Upgrade","ant_upgrade"),("Equipa","Equip","ant_equip"),("Formiguer","Anthill","ant_colony"),("Laboratori","Laboratory","ant_lab"))):
            button((24,56+i*53,350,46),ca,en,go(t),True,i==0,M)
        tray=pygame.Rect(24,326,360,146)
        pygame.draw.rect(s,n["C_BORDER"],tray.inflate(4,4));pygame.draw.rect(s,n["C_WOOD"],tray)
        pygame.draw.rect(s,n["C_WOOD_L"],(tray.x,tray.y,tray.w,3))
        for j,(ca,en,t,k) in enumerate((("Missions","Quests","ant_missions",None),("Terra","Earth","ant_eggs","soil"),("Cristall","Crystal","ant_eggs","crystal"),("Reial","Royal","ant_eggs","royal"),("Botiga","Shop","ant_shop",None))):
            r=pygame.Rect(32+j*70,336,64,126);g.card(r,"common" if k=="soil" else "rare" if k else None)
            if k:
                icon(s,r.centerx,r.y+50,k,23)
                cap=P.CAPSULES[k];fitcenter(L(ca,en),r.centerx,r.bottom-36,60,S)
                fitcenter(str(cap[3])+" "+L("alim.","food") if cap[2]=="food" else str(cap[3])+" "+L("crist.","cryst."),r.centerx,r.bottom-16,60,S,gold)
            else:
                (n["draw_book"] if j==0 else n["draw_stall"])(r.centerx,r.y+50,23)
                fitcenter(L(ca,en),r.centerx,r.bottom-22,60,S)
            g.btn(r,go(t))
        button((560,56,400,40),"NOTÍCIES I ESDEVENIMENTS (3)","NEWS AND EVENTS (3)",go("ant_news"),font=F)
        pygame.draw.circle(s,n["C_RED"],(954,60),11);center("3",954,60,S,(255,255,255))
        bub=pygame.Rect(560,108,400,112)
        pygame.draw.rect(s,n["C_BORDER"],bub.inflate(6,6))
        pygame.draw.rect(s,(66,80,76),bub);pygame.draw.rect(s,(150,170,160),bub,2)
        pygame.draw.polygon(s,(66,80,76),[(700,220),(760,220),(750,246)])
        pygame.draw.lines(s,(150,170,160),False,[(700,220),(750,246),(760,220)],2)
        tips=(("Incuba ous per descobrir formigues noves.","Hatch eggs to discover new ants."),
              ("Millora el formiguer: més vida i aliment de combat.","Upgrade the anthill: more health and battle food."),
              ("Combina tres rols diferents per guanyar vida.","Combine three different roles to gain health."),
              ("Construeix cambres al Gran Formiguer.","Build chambers in the Great Anthill."))
        lines=n["wrap_text"](L(*tips[int(g.anim//8)%len(tips)]),F,365)
        for i,line in enumerate(lines):center(line,760,144+i*29,F)
        ant_menu_art.showcase(s,g.anim,(560,248,400,210),ant_menu_art.idle("queen",g.anim,p["evo"].get("queen",False),p["mut"].get("queen")))
        g.btn(pygame.Rect(560,248,400,216),go("ant_living"))
        fitcenter(L("Clica la formiga per entrar al Gran Formiguer","Click the ant to enter the Great Anthill"),760,466,550,F,gold)
        entries=((lambda x,y:n["draw_book"](x,y,13,n["C_DARK"]),go("ant_codex"),0),
                 (lambda x,y:n["draw_gift"](x,y,12),go("ant_daily"),int(P.day(p)["gift"]<P.day(p)["date"])),
                 (lambda x,y:n["draw_house"](x,y,13),go("ant_skins"),0),
                 (lambda x,y:n["draw_star"](x,y,12,True),go("ant_mythics"),0),
                 (lambda x,y:n["draw_chart"](x,y,13,n["C_DARK"]),go("ant_stats"),0),
                 (lambda x,y:n["draw_gear"](x,y,14,n["C_DARK"]),go("ant_options"),0))
        for i,(fn,act,bd) in enumerate(entries):g.icon_button(pygame.Rect(98+i*88,495,80,42),fn,act,bd)
        button((630,500,200,32),"Veure la història","Watch the story",lambda:ant_battle.begin_replay(g,E),font=S)
        if civilization.unlocked(p):
            card((394,326,152,146))
            fitcenter(L("L’IMPERI","THE EMPIRE"),470,348,142,F,gold)
            button((400,374,140,48),"Entra","Enter",lambda:civilization.open_mode(g,E),True,True,F)
            fitcenter(L("Construeix i evoluciona","Build and evolve"),470,445,144,S)
        return True
    if state=="ant_news":
        notes=(
            ("Una nova història","A new story","Formicària s'ha convertit en BattleAnts. El progrés de les dues colònies es conserva per separat.","Formicaria is now BattleAnts. The two colonies keep separate progress."),
            ("Gran Formiguer","Great Anthill","Clica la formiga reial per construir cambres i recollir la producció.","Click the royal ant to build rooms and collect resources."),
            ("Desafiaments de la colònia","Colony challenges","La supervivència es desbloqueja després de tres nivells; els desafiaments, després de la campanya.","Survival unlocks after three levels; challenges after the campaign."),
        )
        for j,(ca,en,body,body_en) in enumerate(notes):
            y=65+j*135;card((110,y,860,122))
            fitcenter(L(ca,en),540,y+23,820,M,gold)
            for i,line in enumerate(n["wrap_text"](L(body,body_en),F,795)):
                center(line,540,y+64+i*25,F)
        return True
    if state=="ant_campaign":
        levels=[(lv,*spec["name"]) for lv,spec in sorted(ant_battle.MISSIONS.items())]
        pages=(len(levels)+5)//6
        pg=max(0,min(pages-1,getattr(g,"ant_campaign_page",min(p["progress"],len(levels)-1)//6)))
        g.ant_campaign_page=pg
        for j,(num,ca,en) in enumerate(levels[pg*6:(pg+1)*6]):
            r=pygame.Rect(20+(j%2)*490,56+(j//2)*100,470,92)
            ok=num<=41+p["progress"];done=num<41+p["progress"];spec=ant_battle.MISSIONS[num]
            g.ui_button(r,"",lambda num=num:ant_battle.begin(g,num,E),ok)
            fc=n["C_DARK"] if ok else (126,114,100)
            if ok:
                im=ant_menu_art.campaign_citadel(num);s.blit(im,im.get_rect(center=(r.x+56,r.centery)))
                lab=L("SUPERAT","CLEARED") if done else L("NOU!","NEW!")
                tw=S.size(lab)[0]+16;tag=pygame.Rect(r.right-tw-6,r.y+6,tw,18)
                pygame.draw.rect(s,(70,128,62) if done else (196,64,52),tag,border_radius=8)
                txt(lab,tag.centerx,tag.centery,S,(255,250,236),center=True,shadow=False)
                for k in range(3):n["draw_star"](r.x+132+k*22,r.y+48,8,k<p["stars"].get(str(num),0))
                tf(L("Repetir","Replay")+f": +{spec['reward']//3} "+L("aliment","food") if done else f"+{spec['reward']} "+L("aliment","food")+f" · +{spec['crystals']} "+L("cristalls","crystals"),r.x+120,r.y+74,340,(S,),fc,shadow=False)
                txt(L("Nivell recomanat","Recommended level")+f": {min(15,1+(num-41)*2)}",r.x+120,r.y+58,S,fc,shadow=False)
                ids=list(dict.fromkeys(k for k,_,_ in spec["spawns"]))[:3]
                for i,k in enumerate(ids):
                    im=ant_enemy_art.portrait(k,36,36);s.blit(im,im.get_rect(center=(r.x+330+i*40,r.y+52)))
            tf(f"{num-40}. "+(L(ca,en) if ok else L("Bloquejat","Locked")),r.x+120,r.y+8,235,(M,F,S),fc,shadow=False)
        txt(L("Estrelles: conserva un 60% de vida i guanya en 180 s.","Stars: keep 60% health and win within 180 s."),20,380,S,gold)
        txt(L("Campanya","Campaign")+f": {p['progress']}/{len(levels)}",1058,380,S,gold,right=True)
        txt(L("Equip actual:","Current army:"),20,404,F,fg)
        for i,k in enumerate(p["deck"]):
            r=pygame.Rect(20+i*86,426,80,56);g.card(r,P.RARITY[k]);ant(k,r.centerx,r.centery,70,42)
        txt(L("Consumibles:","Consumables:"),540,404,F,fg)
        for i,(k,it) in enumerate(P.ITEMS.items()):
            r=pygame.Rect(540+i*112,426,106,56);have=p["items"][k];on=k in P.selected_items(p)
            g.card(r,hl=on);fitcenter(L(*it[:2]),r.centerx,r.y+16,98,S,gold if on else fg)
            center((L("ACTIU ","ACTIVE ") if on else "")+f"x{have}",r.centerx,r.y+38,S)
            g.btn(r,lambda k=k:action(P.toggle_item,k),have>0)
        record=int(p["survival"]["best"])
        button((884,410,106,50),"Supervivència","Survival",lambda:ant_battle.begin_survival(g,E),p["progress"]>=3)
        center(L("Rècord","Record")+f" {record//60}:{record%60:02}",937,472,S)
        button((98,495,60,42),"<","<",lambda:setattr(g,"ant_campaign_page",pg-1),pg>0,font=B)
        center(f"{pg+1}/{pages}",180,516,F)
        button((204,495,60,42),">",">",lambda:setattr(g,"ant_campaign_page",pg+1),pg<pages-1,font=B)
        button((280,495,180,42),"Desafiaments","Challenges",go("ant_challenges"),p["progress"]>=10)
        return True
    if state in ("ant_missions","ant_daily"):
        mode="daily" if state=="ant_daily" else getattr(g,"ant_mission_tab","daily")
        def tab(k):
            g.ant_mission_tab=k;g._go("ant_missions")
        for i,(k,ca,en) in enumerate((("daily","Diàries","Daily"),("weekly","Setmanals","Weekly"),("hist","Històriques","Historical"))):
            g.tab_button(pygame.Rect(20+i*180,56,172,34),L(ca,en),lambda k=k:tab(k),mode==k,F)
        def quest(i,ca,en,v,goal,food,crystals,done,fn):
            r=pygame.Rect(16,104+i*62,968,54);g.card(r,hl=not done and v>=goal)
            tf(L(ca,en),r.x+12,r.y+17,320,(F,S),fg if not done else (130,124,110))
            txt(f"{min(goal,v)}/{goal}",r.x+340,r.y+17,F,gold)
            tf(L("Premi: ","Reward: ")+f"{food} "+L("aliment","food")+f" · {crystals} "+L("cristalls","crystals"),r.x+450,r.y+19,365,(S,),fg)
            br=pygame.Rect(r.right-124,r.y+10,112,34)
            if done:g.ui_button(br,L("FET","DONE"),lambda:None,False,F)
            elif v>=goal:g.ui_button(br,L("COBRA","CLAIM"),fn,True,F,"primary")
            else:g.progress_box(br,v,goal)
        if mode=="hist":
            for i,(k,(ca,en,measure,goal,food,crystals)) in enumerate(E.QUESTS.items()):
                quest(i,ca,en,measure(p),goal,food,crystals,k in p["claimed"],lambda k=k:E.claim(g,k))
        else:
            d=P.day(p) if mode=="daily" else P.week(p)
            goals={"wins":(2,200,2),"kills":(25,150,3)} if mode=="daily" else P.WEEKLY
            for i,(k,(goal,food,crystals)) in enumerate(goals.items()):
                ca,en=(f"Guanya {goal} batalles",f"Win {goal} battles") if k=="wins" else (f"Derrota {goal} enemics",f"Defeat {goal} enemies")
                quest(i,ca,en,d[k],goal,food,crystals,k in d["claimed"],lambda k=k:action(P.daily_claim if mode=="daily" else P.weekly_claim,k))
            if mode=="daily":
                r=pygame.Rect(16,304,968,78);g.card(r);n["draw_gift"](r.x+46,r.y+40,22)
                txt(L("Regal diari gratuït","Free daily gift"),r.x+90,r.y+14,M,fg)
                txt(L("150 aliment + 2 cristalls","150 food + 2 crystals"),r.x+90,r.y+48,S,fg)
                ready=d["gift"]<d["date"]
                button((r.right-190,r.y+18,176,42),"RECULL" if ready else "JA RECOLLIT","COLLECT" if ready else "COLLECTED",lambda:action(P.gift),ready,True,F)
            center(L("Les missions es renoven cada dia.","Quests reset every day.") if mode=="daily" else L("Les missions es renoven cada dilluns.","Quests reset every Monday."),540,420,S)
        return True
    if state=="ant_challenges":
        for i,(lv,ca,en,desc,descen) in enumerate(((43,"Setge implacable","Relentless siege","Muralles més resistents","Stronger walls"),(49,"Resistència suprema","Ultimate defense","Resisteix 195 segons","Hold out for 195 seconds"),(50,"L'Origen renascut","Origin reborn","Cap i reforços més forts","Stronger boss and reinforcements"))):
            x=25+i*345;card((x,65,330,410));im=n["fit"](ant_battle.finale.scenery(lv),300,155);s.blit(im,im.get_rect(center=(x+165,162)))
            fitcenter(L(ca,en),x+165,266,310,M,gold);fitcenter(L(desc,descen),x+165,310,310,F)
            center(L("Superat","Completed") if str(lv) in p["challenges"] else L("Primera victòria: cristalls","First win: crystals"),x+165,352,S)
            button((x+15,400,300,48),"Jugar","Play",lambda lv=lv:ant_battle.begin_challenge(g,lv,E),p["progress"]>=10,True)
        return True
    if state=="ant_eggs":
        for j,(k,cap) in enumerate(P.CAPSULES.items()):
            ca,en,cur,cost,odds,pity=cap;x=25+j*345;card((x,63,330,415),"legend" if k=="royal" else "rare" if k=="crystal" else "common")
            icon(s,x+165,150,k,64)
            center(L(ca,en),x+165,234,M,gold)
            for i,(odds_,label) in enumerate(zip(odds,(L("Comuna","Common"),L("Rara","Rare"),L("Llegendària","Legendary")))):
                center(f"{odds_}% · {label}",x+165,269+i*25,S)
            fitcenter(L("Garantia llegendària","Legendary guarantee")+f" {p['pity'][k]}/{pity}",x+165,353,310,S,gold)
            for i,count in enumerate((1,10)):
                button((x+10+i*156,390,150,55),f"{count} · {cost*count} "+L("aliment","food") if cur=="food" else f"{count} · {cost*count} "+L("cristalls","crystals"),f"{count} · {cost*count} "+("food" if cur=="food" else "crystals"),lambda k=k,count=count:incubate(k,count),p[cur]>=cost*count,True)
        return True
    if state=="ant_mythics":
        for i,(k,data) in enumerate(P.MYTHICS.items()):
            x=16+i*350;y=72;r=pygame.Rect(x,y,338,404);g.card(r,"legend",hl=k in p["mythics"])
            d=p["mythics"].get(k);lv=d["level"] if d else 0
            pygame.draw.rect(s,(202,110,177),r,2)
            fitcenter(L(*data[:2]),r.centerx,y+24,320,M,gold)
            pygame.draw.ellipse(s,(212,163,91),(x+40,y+85,258,94),2)
            im=bridge.fit_sprite(g,ant_menu_art.idle(k,g.anim,True,p["mut"].get(k)),260,152)
            s.blit(im,im.get_rect(center=(r.centerx,y+129)))
            fitcenter(L(*P.DESCRIPTIONS[k]),r.centerx,y+205,320,S)
            center(L("Mítica · 2 places","Mythic · 2 slots")+f" · Nv {lv}/3",r.centerx,y+231,F,gold)
            if d:
                for j,(choice,ca,en,desc,descen) in enumerate((("a",data[2],data[3],"+15% vida","+15% health"),("b",data[4],data[5],"+10% atac i +8% vel.","+10% attack and +8% speed"))):
                    yy=y+264+j*44;button((x+10,yy,130,38),ca,en,lambda k=k,choice=choice:action(P.mythic_path,k,choice),lv>=3 and d["path"]!=choice,d["path"]==choice)
                    tf(L(desc,descen),x+148,yy+12,180,(S,),fg)
                button((x+10,y+359,318,36),f"Millora · {10*lv} cristalls / {15*lv} fragments" if lv<3 else "MÀXIM",f"Upgrade · {10*lv} crystals / {15*lv} fragments" if lv<3 else "MAX",lambda k=k:action(P.train_mythic,k),lv<3 and p["crystals"]>=10*lv and p["fragments"]>=15*lv)
            else:
                checks=((p["evo"].get(k,False),L("Formiga original evolucionada","Original ant evolved")),(p["progress"]>=10,L("Supera el nivell 10","Clear level 10")),(p["crystals"]>=30 and p["fragments"]>=40,L("30 cristalls · 40 fragments","30 crystals · 40 fragments")),(k not in p["deck"] or P.used(p)<(6 if p["slot6"] else 5),L("Una plaça extra lliure","One extra free slot")))
                for j,(ok,label) in enumerate(checks):
                    pygame.draw.circle(s,(109,199,127) if ok else (162,94,83),(x+20,y+263+j*23),4);tf(label,x+32,y+254+j*23,294,(S,),fg)
                button((x+10,y+359,318,36),"Ascendir a mítica","Ascend to mythic",lambda k=k:action(P.ascend,k),all(ok for ok,_ in checks),True)
        return True
    if state=="ant_relics":
        for i,(k,(ca,en,desc,descen,effect,value,cost)) in enumerate(P.RELICS.items()):
            x=25+(i%3)*345;y=60+(i//3)*210;card((x,y,330,204),"rare" if cost else "legend")
            fitcenter(L(ca,en),x+165,y+20,310,F,gold)
            icon(s,x+62,y+88,"fragment" if cost else "crystals",30)
            fitcenter(L(desc,descen),x+206,y+72,220,F)
            owned=k in p["relics"];on=k in p["relic_equipped"]
            if owned:
                button((x+15,y+148,300,42),"Treu" if on else "Equipa","Remove" if on else "Equip",lambda k=k:action(P.toggle_relic,k),on or len(p["relic_equipped"])<2,on)
            elif cost:
                button((x+15,y+148,300,42),f"Forja · {cost} fragments",f"Forge · {cost} fragments",lambda k=k:action(P.forge_relic,k),p["fragments"]>=cost)
            else:
                ca_,en_={"queen_seal":("Supera el nivell 5","Clear level 5"),"origin_heart":("Supera el nivell 10","Clear level 10"),"guardian":("Supera un guardià","Defeat a guardian")}[k]
                fitcenter(L(ca_,en_),x+165,y+168,300,S)
        center(L("Relíquies equipades","Equipped relics")+f": {len(p['relic_equipped'])}/2",540,516,F,gold);return True
    if state=="ant_skins":
        for i,(k,(ca,en,base,unlock)) in enumerate(P.SKINS.items()):
            x=22+i*264;card((x,65,250,410));fitcenter(L(ca,en),x+125,105,235,F,gold)
            im=n["fit"](n["IMG"]["base_empire_"+str(base)],218,230);s.blit(im,im.get_rect(center=(x+125,245)))
            on=p["skin"]==k;ok=p["progress"]>=unlock
            center(L("Disponible","Available") if ok else L("Supera el nivell","Clear level")+f" {unlock}",x+125,365,S)
            button((x+10,404,230,45),"Actiu" if on else "Equipa","Active" if on else "Equip",lambda k=k:action(P.choose_skin,k),ok and not on,on)
        return True
    if state=="ant_enemy_codex":
        keys=[k for k in P.ENEMY_NAMES if k in ant_battle.ENEMIES and k in ant_enemy_art.DESIGNS]
        for i,k in enumerate(page(keys,"page_ant_enemy_codex")):
            x=22+(i%4)*264;y=65+(i//4)*206;card((x,y,250,195),"legend" if k in ("corrupt_queen","origin","seal_guardian") else None)
            seen=k in p["seen_enemies"]
            fitcenter(L(*P.ENEMY_NAMES[k]) if seen else L("No descobert","Undiscovered"),x+125,y+20,236,F,gold)
            if seen:
                im=ant_enemy_art.portrait(k,150,105);s.blit(im,im.get_rect(center=(x+125,y+83)))
                data=ant_battle.ENEMIES[k];center(f"HP {data[1]} · ATK {data[2]}",x+125,y+158,S)
            else:center("?",x+125,y+96,B)
        button((300,495,210,42),"Formigues","Ants",go("ant_codex"))
        center(f"{len(p['seen_enemies'])}/{len(keys)}",600,516,F,gold);return True
    if state=="ant_help":
        sections=(
            ("1 · La teva colònia","1 · Your colony","L'aliment serveix per millorar i reclutar formigues. Els cristalls permeten investigar i incubar ous especials.","Food upgrades and recruits ants. Crystals unlock research and special eggs."),
            ("2 · Combat","2 · Battle","Utilitza 1–6 per desplegar, W per ampliar el magatzem, Q per donar una ordre, E per recuperar i Tab per canviar la velocitat.","Use 1–6 to deploy, W to expand storage, Q to rally, E to heal and Tab to change speed."),
            ("3 · Progressió","3 · Progression","Evoluciona les formigues al nivell 15. Els fragments obtinguts d'ous duplicats desbloquegen mutacions i relíquies.","Evolve ants at level 15. Fragments from duplicate eggs unlock mutations and relics."),
            ("4 · Dos bàndols","4 · Two factions","Pots tornar a l'altra colònia des de la base. Les formigues, l'aliment i els cristalls es desen de manera independent.","Switch colonies from the base. Ants, food and crystals are saved independently."),
        )
        for i,(ca,en,desc,descen) in enumerate(sections):
            x=25+(i%2)*518;y=60+(i//2)*210;card((x,y,505,202))
            fitcenter(L(ca,en),x+252,y+30,470,M,gold)
            for j,line in enumerate(n["wrap_text"](L(desc,descen),F,455)):center(line,x+252,y+78+j*26,F)
        return True
    if state=="ant_items":
        for i,(k,(ca,en,cur,cost,desc,descen)) in enumerate(P.ITEMS.items()):
            x=25+i*345;card((x,65,330,410))
            center(L(ca,en),x+165,100,M,gold)
            if k=="provisions":icon(s,x+165,170,"food",42)
            elif k=="walls":ant("shield",x+165,170,170,110)
            else:icon(s,x+165,170,"crystals",45)
            fitcenter(L(desc,descen),x+165,252,315,F)
            center(L("Disponibles","Available")+f": {p['items'][k]}",x+165,292,M)
            on=p["armed"][k] and p["items"][k]>0
            button((x+15,330,300,48),f"Compra · {cost} "+L("aliment","food") if cur=="food" else f"Compra · {cost} "+L("cristalls","crystals"),f"Buy · {cost} "+("food" if cur=="food" else "crystals"),lambda k=k:action(P.buy_item,k),p[cur]>=cost)
            button((x+15,395,300,48),"Desactiva" if on else "Activa","Deactivate" if on else "Activate",lambda k=k:action(P.toggle_item,k),p["items"][k]>0,on)
        button((98,495,200,42),"Campanya","Campaign",go("ant_campaign"))
        return True
    if state=="ant_egg_open":
        k=getattr(g,"ant_egg_kind","soil");hits=getattr(g,"ant_egg_hits",0)
        center(L(*P.CAPSULES[k][:2]),540,94,M,gold)
        art=ant_environment.image("egg-"+k+"-"+str(min(3,hits)),True)
        y=248+int(4*math.sin(g.anim*3))
        if art is not None:
            im=n["fit"](art,300,285);s.blit(im,im.get_rect(center=(540,y)))
        else:icon(s,540,y,k,92)
        g.btn(pygame.Rect(365,120,350,270),crack)
        for i in range(3):pygame.draw.circle(s,(224,176,77) if i<hits else (86,69,55),(510+i*30,395),8)
        center(L("Clica l'ou per obrir-lo","Click the egg to hatch it"),540,425,F,gold)
        button((380,449,320,36),"Mostra el resultat","Show result",go("ant_egg_result"),True)
        return True
    if state=="ant_egg_result":
        for i,(k,result) in enumerate(getattr(g,"ant_egg_results",[])):
            x=25+(i%5)*208;y=72+(i//5)*183;card((x,y,196,171),P.RARITY[k])
            ant(k,x+98,y+61,144,90)
            fitcenter(L(*E.ANTS[k][:2]),x+98,y+116,188,S)
            ca,en={"new":("Nova formiga","New ant"),"upgrade":("Nivell +1","Level +1"),"fragment":("Fragment +1","Fragment +1")}[result]
            center(L(ca,en),x+98,y+144,S,gold)
        button((390,438,300,42),"Continua","Continue",go("ant_eggs"),True,True);return True
    def stats(k,lv):
        hp,atk=E.ANTS[k][4:6];a,b,_=P.multipliers(p,k);f=1+.1*max(0,lv-1)
        return int(hp*f*a*(1+.08*p["research"].get("armor",0))),int(atk*f*b*(1+.08*p["research"].get("force",0)))
    def select_ant(k,tab=0):
        g.ant_selected=k;g.ant_lab_tab=tab;g._go("ant_lab")
    if state=="ant_upgrade":
        keys=[k for k in E.ANTS if k in p["owned"]]
        for i,k in enumerate(page(keys,"page_ant_upgrade",9)):
            x=16+(i%3)*350;y=58+(i//3)*143;r=pygame.Rect(x,y,338,136);lv=p["owned"][k]
            g.card(r,P.RARITY[k])
            tf(L(*E.ANTS[k][:2]),x+8,y+6,265,(S,),fg)
            button((r.right-61,y+3,56,22),"Arbre","Tree",lambda k=k:select_ant(k,1))
            ant(k,x+73,y+46,132,65)
            txt(f"Nv {lv}/15",x+150,y+26,F,gold)
            for j,(label,v,new) in enumerate(zip((L("PV","HP"),L("ATQ","ATK")),stats(k,lv),stats(k,min(15,lv+1)))):
                yy=y+46+j*14;txt(f"{label} {v}",x+150,yy,S,fg)
                if new>v:txt("→ "+str(new),x+150+S.size(f"{label} {v}")[0]+8,yy,S,(150,230,140))
            txt(L(*E.ANTS[k][2:4]),x+8,y+70,S,gold)
            tf(L(*P.DESCRIPTIONS[k]),x+8,y+84,322,(S,),fg)
            if lv<15:button((x+8,y+100,322,28),f"Millora   {80*lv} aliment",f"Upgrade   {80*lv} food",lambda k=k:E.upgrade(g,k),p["food"]>=80*lv,font=F)
            elif not p["evo"].get(k):button((x+8,y+100,322,28),"Tria evolució","Choose evolution",lambda k=k:select_ant(k,1))
            else:
                mut=p["mut"].get(k);name=L(*P.MUTATIONS[mut][:2]) if mut in P.MUTATIONS else L("Tria","Choose")
                button((x+8,y+100,322,28),"Mutació: "+name,"Mutation: "+name,lambda k=k:select_ant(k,2))
        return True
    if state=="ant_equip":
        keys=[k for k in E.ANTS if k in p["owned"]];deck=p["deck"];cap=6 if p["slot6"] else 5
        txt(L("Formigues que lluitaran","Ants in battle")+f" ({P.used(p)}/{cap})",24,54,F,fg)
        display=[]
        for k in deck:
            display.append(k)
            if P.weight(p,k)==2:display.append(None)
        for i in range(cap):
            cx=int(540+(i-(cap-1)/2)*160);cy=120
            pts=[(cx+56*math.cos(math.radians(60*j-30)),cy+56*math.sin(math.radians(60*j-30))) for j in range(6)]
            k=display[i] if i<len(display) else None
            pygame.draw.polygon(s,n["C_CARD"] if k else (40,66,70),pts)
            pygame.draw.polygon(s,n["RAR_COL"][P.RARITY[k]] if k else (80,120,120),pts,3)
            if k:
                ant(k,cx,cy-4,90,62)
                n["rar_icon"](cx,cy-44,P.RARITY[k],6)
                fitcenter(f"Nv{p['owned'][k]} "+L(*E.ANTS[k][:2]),cx,cy+68,154,S)
                g.btn(pygame.Rect(cx-52,cy-52,104,104),lambda k=k:E.equip(g,k),len(deck)>1)
            elif i<len(display):center(L("Reservada","Reserved"),cx,cy-7,S,gold);center(L("Mítica","Mythic"),cx,cy+12,S,fg)
            else:center(L("buit","empty"),cx,cy,S,(110,140,140))
        txt(L("Les teves formigues (clica per afegir / treure)","Your ants (click to add / remove)"),24,196,F,fg)
        tf(L("Equip equilibrat: +8% de vida","Balanced army: +8% health") if P.balanced(p,E.ANTS) else L("Combina 3 rols diferents: +8% de vida","Combine 3 different roles: +8% health"),1058,198,500,(S,),gold,right=True)
        for i,k in enumerate(page(keys,"page_ant_equip",12)):
            r=pygame.Rect(20+(i%6)*160,222+(i//6)*124,150,114);on=k in deck
            g.card(r,P.RARITY[k],hl=on);ant(k,r.centerx,r.y+40,130,56)
            fitcenter(L(*E.ANTS[k][:2]),r.centerx,r.y+80,140,S)
            txt(f"Nv {p['owned'][k]}",r.x+10,r.y+92,S,gold)
            if on:tf(L("EQUIPADA","EQUIPPED"),r.right-6,r.y+92,80,(S,),gold,right=True)
            n["rar_icon"](r.right-12,r.y+12,P.RARITY[k],6)
            g.btn(r,lambda k=k:E.equip(g,k),len(deck)>1 if on else P.used(p)+P.weight(p,k)<=cap)
        for i in range(3):
            button((280+i*190,498,80,36),f"Desa {i+1}",f"Save {i+1}",lambda i=i:action(P.preset,i))
            button((364+i*190,498,100,36),f"Carrega {i+1}",f"Load {i+1}",lambda i=i:action(P.preset,i,True),bool(p["presets"][i]))
        button((344,4,43,38),"<","<",go("ant_relics"),font=B)
        center(L("Formigues","Ants"),540,24,M,gold)
        button((690,4,43,38),">",">",go("ant_relics"),font=B)
        return True
    if state=="ant_shop":
        import datetime
        idx=datetime.date.today().toordinal();keys=list(E.ANTS)
        missing=[k for k in keys if k not in p["owned"]];train=[k for k in keys if k in p["owned"] and p["owned"][k]<15]
        g.shelf(54,104,L("FORMIGUES","ANTS"),lambda x,y:n["draw_book"](x,y,14))
        for i,pool in enumerate((missing,train)):
            r=pygame.Rect(142+i*424,62,414,88)
            if not pool:
                g.card(r);center(L("Totes al màxim","All maxed"),r.centerx,r.centery,S);continue
            k=pool[idx%len(pool)];g.card(r,P.RARITY[k]);ant(k,r.x+58,r.y+40,100,58)
            tf(L(*E.ANTS[k][:2]),r.x+116,r.y+8,290,(S,),fg)
            txt(L("Formiga nova","New ant") if i==0 else L("+1 nivell","+1 level"),r.x+116,r.y+28,S,gold)
            cost=E.ANTS[k][6] if i==0 else 80*p["owned"][k]
            button((r.right-150,r.y+44,140,38),f"{cost} aliment",f"{cost} food",lambda k=k,i=i:E.recruit(g,k) if i==0 else E.upgrade(g,k),p["food"]>=cost)
        g.shelf(164,104,L("ALIMENT","FOOD"),lambda x,y:icon(s,x,y,"food",17));d=P.exchange_state(p)
        for i,(cost,amount,limit) in enumerate(P.EXCHANGES):
            r=pygame.Rect(142+i*282,172,274,88);g.card(r)
            txt(f"{amount} "+L("aliment","food"),r.x+12,r.y+8,M,gold)
            txt(L("Intercanvi il·limitat","Unlimited exchange"),r.x+12,r.y+40,S,fg)
            button((r.x+12,r.y+54,r.w-24,28),f"{cost} cristalls",f"{cost} crystals",lambda i=i:action(P.exchange,i),p["crystals"]>=cost)
        g.shelf(274,104,L("CONSUMIBLES","ITEMS"),lambda x,y:n["draw_gift"](x,y,13))
        for i,(k,it) in enumerate(P.ITEMS.items()):
            r=pygame.Rect(142+i*282,282,274,88);g.card(r)
            txt(L(*it[:2]),r.x+12,r.y+6,S,gold);tf(L(*it[4:6]),r.x+12,r.y+24,250,(S,),fg)
            txt(L("Tens","Owned")+f": {p['items'][k]}",r.x+12,r.y+40,S,fg)
            unit=L("aliment","food") if it[2]=="food" else L("cristalls","crystals")
            button((r.x+12,r.y+56,r.w-24,26),f"x1 {it[3]} {unit}",f"x1 {it[3]} {unit}",lambda k=k:action(P.buy_item,k),p[it[2]]>=it[3])
        g.shelf(384,104,L("EQUIP","ARMY"),lambda x,y:n["draw_gear"](x,y,14))
        r=pygame.Rect(142,392,414,88);g.card(r)
        txt(L("6a formiga a la batalla","6th ant in battle"),r.x+12,r.y+8,F,gold)
        txt(L("Porta una formiga més a l'equip","Take one more ant into battle"),r.x+12,r.y+34,S,fg)
        button((r.right-250,r.y+44,238,38),"DESBLOQUEJADA" if p["slot6"] else "1200 aliment / 12 cristalls","UNLOCKED" if p["slot6"] else "1200 food / 12 crystals",lambda:action(P.unlock_slot),not p["slot6"] and p["progress"]>=3 and p["food"]>=1200 and p["crystals"]>=12)
        r=pygame.Rect(566,392,414,88);g.card(r);txt(L("Fragments","Fragments")+f": {p['fragments']}",r.x+12,r.y+8,S,gold)
        for i,(rar,ca,en) in enumerate((("common","Comuna","Common"),("rare","Rara","Rare"),("legend","Llegend.","Legend."))):
            cost=P.CRAFT[rar];button((r.x+10+i*133,r.y+36,126,44),f"{ca} {cost}",f"{en} {cost}",lambda rar=rar:action(P.craft,rar),p["fragments"]>=cost and any(P.RARITY[k]==rar and p["owned"].get(k,0)<15 for k in keys))
        return True
    if state=="ant_codex":
        mode=getattr(g,"ant_codex_mode","ants")
        for i,(k,ca,en) in enumerate((("ants","Formigues","Ants"),("enemies","Enemics","Enemies"),("mut","Mutacions","Mutations"))):
            g.tab_button(pygame.Rect(16+i*168,56,160,34),L(ca,en),lambda k=k:setattr(g,"ant_codex_mode",k),mode==k,F)
        if mode=="mut":
            for i,(k,desc) in enumerate(P.MUTATIONS.items()):
                x=20+i*350;card((x,108,338,355),"rare")
                im=bridge.fit_sprite(g,ant_menu_art.idle("queen",g.anim,True,k),250,138);s.blit(im,im.get_rect(center=(x+169,218)))
                fitcenter(L(*desc[:2]),x+169,137,320,M,gold);fitcenter(L(*desc[2:]),x+169,323,320,F)
                fitcenter(L("Disponible després de l'evolució","Available after evolution"),x+169,407,320,S)
            return True
        keys=list(E.ANTS) if mode=="ants" else [k for k in P.ENEMY_NAMES if k in ant_battle.ENEMIES and k in ant_enemy_art.DESIGNS]
        seen=p["owned"] if mode=="ants" else p["seen_enemies"]
        center(L("Descoberts","Discovered")+f": {len(seen)}/{len(keys)}",635,73,S,gold)
        for i,k in enumerate(page(keys,"page_codex_"+mode,12)):
            r=pygame.Rect(16+(i%4)*264,102+(i//4)*125,252,116)
            known=k in seen;g.card(r,P.RARITY[k] if mode=="ants" and known else None)
            if not known:
                center("?",r.centerx,r.centery,M);continue
            if mode=="ants":
                tf(L(*E.ANTS[k][:2]),r.x+8,r.y+6,224,(F,S),gold)
                ant(k,r.x+60,r.y+55,108,65)
                txt(L(*E.ANTS[k][2:4]),r.x+120,r.y+34,S,fg)
                txt(f"Nv {p['owned'][k]}",r.x+120,r.y+52,S,fg)
                txt(L("Veure fitxa >","View entry >"),r.x+120,r.y+84,S,gold)
                g.btn(r,lambda k=k:(setattr(g,"ant_detail",k),g._go("ant_detail")))
            else:
                tf(L(*P.ENEMY_NAMES[k]),r.x+8,r.y+6,236,(F,S),gold)
                im=ant_enemy_art.portrait(k,110,75);s.blit(im,im.get_rect(center=(r.x+63,r.y+65)))
                v=ant_battle.ENEMIES[k];txt(f"PV {v[1]}",r.x+125,r.y+48,S,fg);txt(f"ATQ {v[2]}",r.x+125,r.y+66,S,fg)
        return True
    if state=="ant_detail":
        k=getattr(g,"ant_detail","worker");v=E.ANTS[k]
        g.card(pygame.Rect(20,66,1040,410),P.RARITY[k])
        ant(k,300,245,420,270);fitcenter(L(*v[:2]),300,100,500,M,gold)
        hp,atk=stats(k,p["owned"].get(k,1))
        txt(L(*v[2:4]),580,125,M,gold);txt(f"PV {hp} · ATQ {atk}",580,176,M,fg)
        for i,line in enumerate(n["wrap_text"](L(*P.DESCRIPTIONS[k]),F,435)):txt(line,580,234+i*26,F,fg)
        button((580,390,400,48),"Arbre d'evolució","Evolution tree",lambda:select_ant(k,1))
        return True
    if state=="ant_lab":
        mode=getattr(g,"ant_lab_tab",0);keys=[k for k in E.ANTS if k in p["owned"]]
        k=getattr(g,"ant_selected",keys[0]);k=k if k in keys else keys[0];g.ant_selected=k
        idx=keys.index(k)
        button((344,4,43,38),"<","<",lambda:setattr(g,"ant_selected",keys[(idx-1)%len(keys)]),font=B)
        fitcenter(L(*E.ANTS[k][:2]),540,24,290,F,gold)
        button((690,4,43,38),">",">",lambda:setattr(g,"ant_selected",keys[(idx+1)%len(keys)]),font=B)
        for i,(ca,en) in enumerate((("Gens","Genes"),("Evolució","Evolution"),("Mutació","Mutation"),("Recerca","Research"))):
            g.tab_button(pygame.Rect(330+i*175,58,168,32),L(ca,en),lambda i=i:setattr(g,"ant_lab_tab",i),mode==i,F)
        fitcenter(L(*E.ANTS[k][:2]),165,115,300,F,gold)
        ant(k,165,245,300,210)
        center(f"Nv {p['owned'][k]}",165,342,M,gold)
        center(L("Gen actiu","Active gene"),165,383,S)
        gene=p["genes"].get(k);center(L(*P.GENES[gene][:2]) if gene in P.GENES else L("Cap","None"),165,410,F,gold)
        if mode==0:
            for i,(key,desc) in enumerate(P.GENES.items()):
                x=330+(i%2)*350;y=102+(i//2)*124;lv=p["gene_levels"].get(key,0);cost=4+3*lv;on=p["genes"].get(k)==key
                card((x,y,338,116));tf(L(*desc[:2])+f" · {lv}/3",x+12,y+9,310,(F,S),gold)
                tf(L(*desc[2:]),x+12,y+38,310,(S,),fg)
                button((x+10,y+72,152,34),"ACTIU" if on else "Aplica · 3","ACTIVE" if on else "Apply · 3",lambda key=key:action(P.apply_gene,k,key),lv>0 and not on and p["fragments"]>=3,on)
                button((x+174,y+72,154,34),f"Investiga · {cost}" if lv<3 else "MÀXIM",f"Research · {cost}" if lv<3 else "MAX",lambda key=key:action(P.research_gene,key),lv<3 and p["fragments"]>=cost)
            center(L("Un gen actiu per formiga; investigar millora les que l'utilitzen.","One active gene per ant; research improves ants using it."),690,479,S)
        elif mode==3:
            for i,(key,(ca,en,desc,descen)) in enumerate(E.TECH.items()):
                x=330+(i%2)*350;y=102+(i//2)*124;lv=p["research"].get(key,0);cost=4+3*lv
                card((x,y,338,116));tf(L(ca,en)+f" · {lv}/3",x+12,y+9,310,(F,S),gold)
                txt(L(desc,descen),x+12,y+42,S,fg)
                button((x+10,y+72,318,34),f"Investiga · {cost} cristalls" if lv<3 else "MÀXIM",f"Research · {cost} crystals" if lv<3 else "MAX",lambda key=key:E.research(g,key),lv<3 and p["crystals"]>=cost)
            center(L("Tria millores de combat, suport i economia per a la colònia.","Choose combat, support and economy upgrades for the colony."),690,479,S)
        elif mode==1:
            card((330,102,688,348),P.RARITY[k])
            center(L("Arbre d'evolució","Evolution tree"),674,134,M,gold)
            for i,(evo,lab) in enumerate(((False,L("Original","Original")),(True,L("Evolució","Evolution")))):
                x=500+i*345;im=bridge.fit_sprite(g,ant_menu_art.idle(k,g.anim,evo),240,140)
                s.blit(im,im.get_rect(center=(x,241)));center(lab,x,331,F,gold)
            center(L("+15% vida i atac"," +15% health and attack"),674,368,F,gold)
            ok=p["owned"][k]==15 and not p["evo"].get(k) and p["food"]>=1800 and p["crystals"]>=12
            button((470,390,410,44),"Evoluciona · 1800 aliment / 12 cristalls" if not p["evo"].get(k) else "Evolucionada","Evolve · 1800 food / 12 crystals" if not p["evo"].get(k) else "Evolved",lambda:action(P.evolve,k),ok,True,F)
        else:
            for i,(kind,desc) in enumerate(P.MUTATIONS.items()):
                x=330+(i%2)*350;y=102+(i//2)*124;card((x,y,338,116))
                tf(L(*desc[:2]),x+12,y+9,310,(F,S),gold);txt(L(*desc[2:]),x+12,y+42,S,fg)
                on=p["mut"].get(k)==kind
                button((x+10,y+72,318,34),"ACTIVA" if on else "Aplica · 3 fragments","ACTIVE" if on else "Apply · 3 fragments",lambda kind=kind:action(P.mutate,k,kind),p["evo"].get(k,False) and p["fragments"]>=3 and not on,on)
            center(L("Una mutació activa per formiga evolucionada.","One active mutation per evolved ant."),690,467,S)
        return True
    if state in ("ant_colony","ant_living"):
        if state=="ant_colony":
            # One concise line, with the actual bonus for each purchased level.
            effects={
                "nursery":("−2,5% recàrrega; +1 plaça cada 2 nivells","−2.5% cooldown; +1 slot every 2 levels"),
                "storage":("+35 capacitat i +0,5 aliment/s","+35 capacity and +0.5 food/s"),
                "fortress":("+8% vida màxima del formiguer","+8% maximum colony health"),
                "signal":("+0,4 s de durada de l'ordre","+0.4 s rally duration"),
                "infirmary":("+1,5 punts de % de curació","+1.5 percentage points of healing"),
                "logistics":("+0,6 aliment de combat/s","+0.6 battle food/s"),
                "loot":("+8% aliment per enemic derrotat","+8% food per defeated enemy"),
                "reserve":("+5% aliment inicial","+5% starting food"),
                "victory":("+5% aliment de victòria","+5% victory food"),
                "repair":("+0,02% vida màxima regenerada/s","+0.02% max health restored/s"),
                "rally_cd":("−1 s de recàrrega de l'ordre","−1 s rally cooldown"),
                "heal_cd":("−1 s de recàrrega de la cura","−1 s heal cooldown"),
            }
            for i,(k,(ca,en)) in enumerate(E.ROOMS.items()):
                r=pygame.Rect(14+(i%3)*326,56+(i//3)*104,318,96);g.card(r);lv=p["rooms"][k]
                tf(L(ca,en),r.x+10,r.y+6,296,(F,S),gold)
                tf(L(*effects[k]),r.x+10,r.y+30,296,(S,),fg)
                for j in range(10):
                    pw=(r.w-140)//10;pygame.draw.rect(s,gold if j<lv else (60,50,40),(r.x+10+j*pw,r.y+54,pw-3,10))
                txt(f"Nv {lv}/10",r.x+10,r.y+70,S,fg)
                button((r.right-124,r.y+50,114,40),f"{150*lv} aliment" if lv<10 else "MÀXIM",f"{150*lv} food" if lv<10 else "MAX",lambda k=k:E.room(g,k),lv<10 and p["food"]>=150*lv)
            button((98,495,180,42),"Aspectes","Skins",go("ant_skins"))
            button((288,495,140,42),"Guia","Guide",go("ant_help"))
            button((800,495,264,42),"Evolució visual","Visual evolution",go("ant_living"))
        else:
            P.accrue(p);d=p["living"];f,c=P.rates(p)
            mode=getattr(g,"ant_living_view","interior")
            button((722,495,160,42),"Interior","Interior",lambda:setattr(g,"ant_living_view","interior"),True,mode=="interior")
            button((890,495,174,42),"Exterior","Exterior",lambda:setattr(g,"ant_living_view","exterior"),True,mode=="exterior")
            if mode=="exterior":
                total=sum(d["rooms"].values());tier=min(4,total//4)
                im=ant_environment.image("exterior-"+str(tier))
                if im is not None:s.blit(im,im.get_rect(center=(540,225)))
                else:ant("royal",540,225,330,220)
                center(L("Ciutadella imperial","Imperial citadel")+f" · {total}/20",540,387,M,gold)
                if tier<4:center(L("Següent etapa","Next stage")+f": {total}/{(tier+1)*4}",540,430,F)
                else:center(L("Ciutadella completada","Citadel complete"),540,430,F,gold)
                pygame.draw.rect(s,(62,49,39),(340,453,400,9),border_radius=4)
                if total:pygame.draw.rect(s,(200,167,89),(340,453,int(400*min(20,total)/20),9),border_radius=4)
                return True
            for i,(k,desc) in enumerate(P.CHAMBERS.items()):
                x=22+i*264;card((x,65,250,290));lv=d["rooms"][k]
                center(L(*desc[:2]),x+125,91,F,gold)
                im=ant_environment.room(k,lv)
                if im is not None:s.blit(im,im.get_rect(center=(x+125,165)))
                else:ant(("worker","acid","shield","guard")[i],x+125,164,145,105)
                fitcenter(L(*desc[2:]),x+125,230,237,S)
                for j in range(5):
                    pygame.draw.rect(s,(183,155,82) if j<lv else (74,61,49),(x+18+j*43,249,38,7),border_radius=3)
                center(L("Nivell","Level")+f" {lv}/5",x+125,275,S,gold)
                cost,cr=P.chamber_cost(p,k)
                button((x+10,298,230,42),L("MÀXIM","MAX") if lv>=5 else f"Amplia · {cost} / {cr}",L("MÀXIM","MAX") if lv>=5 else f"Build · {cost} / {cr}",lambda k=k:action(P.build,k),lv<5 and p["food"]>=cost and p["crystals"]>=cr)
            card((22,370,1036,108))
            for j,(key,cap,rate,col,unit) in enumerate((("food",P.FOOD_CAP,f,(194,156,78),L("aliment","food")),("crystals",P.CRYSTAL_CAP,c,(107,189,204),L("cristalls","crystals")))):
                x=42+j*326
                icon(s,x+13,394,key,12)
                tf(unit.capitalize()+f" · +{rate:g}/h",x+31,384,272,(F,S),gold)
                pygame.draw.rect(s,(54,44,38),(x,414,300,9),border_radius=4)
                fill=int(300*min(1.,d[key]/cap))
                if fill:pygame.draw.rect(s,col,(x,414,fill,9),border_radius=4)
                txt(f"{int(d[key])} / {int(cap)}",x,435,S,fg)
                full=d[key]>=cap
                tf(L("PLE","FULL") if full else L("Producció activa","Producing") if rate else L("Sense producció","No production"),x+300,435,160,(S,),gold if full else fg,right=True)
            button((720,385,310,46),"Recull la producció","Collect production",lambda:action(P.collect),int(d["food"])+int(d["crystals"])>0,True)
            fitcenter(L("Reserva fora de línia: 48 h","Offline reserve: 48 h"),875,452,310,S,fg)
        return True
    if state=="ant_daily":
        d=P.day(p)
        for i,(k,goal,ca,en) in enumerate((("wins",2,"Guanya dues batalles","Win two battles"),("kills",25,"Supera 25 enemics","Defeat 25 enemies"))):
            y=76+i*115;card((25,y,1030,100));txt(L(ca,en),45,y+16,M,gold);txt(f"{min(goal,d[k])}/{goal}",45,y+57,F,fg)
            button((775,y+25,260,52),"Recull","Claim",lambda k=k:action(P.daily_claim,k),d[k]>=goal and k not in d["claimed"],True)
        card((25,320,1030,130));center(L("Regal diari · 150 aliment + 2 cristalls","Daily gift · 150 food + 2 crystals"),540,350,M,gold)
        button((390,390,300,48),"Recull el regal","Collect gift",lambda:action(P.gift),d["gift"]<d["date"],True);return True
    if state=="ant_stats":
        rows=((L("Formigues","Ants"),len(p["owned"])),(L("Evolucions","Evolutions"),len(p["evo"])),(L("Ous incubats","Eggs hatched"),p["eggs_opened"]),(L("Victòries","Wins"),p["stats"]["wins"]),(L("Derrotes","Losses"),p["stats"]["losses"]),(L("Estrelles","Stars"),sum(p["stars"].values())))
        for i,(name,v) in enumerate(rows):
            x=25+(i%3)*345;y=76+(i//3)*195;card((x,y,330,180));center(name,x+165,y+43,M);center(str(v),x+165,y+115,B,gold)
        return True
    if state=="ant_options":
        for i,(ca,en,k) in enumerate((("Música","Music","music"),("Efectes de so","Sound effects","sfx"),("Pantalla completa","Fullscreen","fullscreen"),("Flaixos","Flashes","flashes"),("Lletra gran","Large text","bigfont"))):
            on=g.sv["opts"].get(k,False);button((45,65+i*76,470,60),ca+(" · Sí" if on else " · No"),en+(" · On" if on else " · Off"),lambda k=k:g.toggle_opt(k),True,on,F)
        button((600,100,200,50),"Català","Català",lambda:g.choose_language("ca"))
        button((820,100,200,50),"English","English",lambda:g.choose_language("en"))
        center(L("Bàndol · Formigues","Faction · Ants"),810,166,S,gold)
        button((600,185,420,39),"Canvia a les abelles","Switch to bees",lambda:bridge.switch(g,E,"bees"),True,True)
        for i,(k,ca,en) in enumerate((("music_volume","Volum música","Music volume"),("sfx_volume","Volum efectes","Effects volume"))):
            y=248+i*103;center(L(ca,en),810,y,F,gold);center(f"{int(g.sv['opts'].get(k,.6)*100)}%",810,y+44,M)
            button((610,y+22,85,44),"-","-",lambda k=k:g.vol_step(-.1,k))
            button((925,y+22,85,44),"+","+",lambda k=k:g.vol_step(.1,k))
        return True
    return False
