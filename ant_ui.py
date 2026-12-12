"""Native BattleBees-style Formicaria interface, with no bee economy references."""
import math
import pygame
import ant_progression as P
import empire_world
import ant_battle
import ant_environment
import campaign_bridge as bridge

_ANT_FIT={}

STATES=("ant_title","ant_news","ant_base","ant_upgrade","ant_equip","ant_colony","ant_lab","ant_shop","ant_codex","ant_stats","ant_options","ant_eggs","ant_egg_open","ant_egg_result","ant_living","ant_daily","ant_campaign","ant_missions","ant_challenges","ant_items","ant_relics","ant_skins","ant_enemy_codex","ant_help")
TITLES={
"ant_base":("Base del formiguer","Anthill base"),"ant_news":("Notícies de BattleAnts","BattleAnts news"),"ant_upgrade":("Millora les formigues","Upgrade ants"),
"ant_equip":("Equipa l'exèrcit","Equip your army"),"ant_colony":("Formiguer","Anthill"),
"ant_lab":("Laboratori imperial","Imperial laboratory"),"ant_shop":("Botiga imperial","Imperial shop"),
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
    s.blit(n["IMG"]["bg_empire_37_sky"],(0,0))
    veil=pygame.Surface((1080,540),pygame.SRCALPHA);veil.fill((23,17,14,218));s.blit(veil,(0,0))
    for y in (0,492):
        pygame.draw.rect(s,(76,53,36),(0,y,1080,48))
        pygame.draw.line(s,(163,119,72),(0,y+1),(1080,y+1),2)
    n["txt_fit"](title or L(*TITLES.get(g.state,("Formicària","Formicaria"))),16,10,570,(M,F),n["C_TXT"])
    for x,w,k,v in ((610,194,"food",p["food"]),(812,130,"crystals",p["crystals"]),(950,118,"fragment",p["fragments"])):
        pygame.draw.rect(s,(39,29,25),(x,8,w,32),border_radius=4)
        icon(s,x+19,24,k)
        n["txt_fit"](str(v),x+w-10,12,w-44,(F,S),n["C_GOLD"],right=True)
    target="ant_egg_result" if g.state=="ant_egg_open" else "ant_eggs" if g.state=="ant_egg_result" else "ant_base"
    if g.state in ("ant_base","ant_news","ant_options"):target="ant_title"
    g.ui_button(pygame.Rect(8,495,80,42),"<",lambda:g._go(target),True,B)
    return L,p
def draw(g,n,E):
    if g.state not in STATES:return False
    if g.state=="ant_title":bridge.draw_ant_title(g,n,E);return True
    s=n["screen"];txt=n["txt"];tf=n["txt_fit"];F=n["FONT"];M=n["FONT_M"];S=n["FONT_S"];B=n["FONT_B"]
    fg=n["C_TXT"];gold=n["C_GOLD"];L,p=frame(g,n,E);state=g.state
    def button(r,ca,en,fn,ok=True,primary=False,font=S):
        g.ui_button(pygame.Rect(*r),L(ca,en),fn,ok,font,"primary" if primary else "normal")
    def go(t):return lambda:g._go(t)
    def center(t,x,y,font=F,c=fg):txt(t,x,y,font,c,center=True)
    def fitcenter(t,x,y,w,font=F,c=fg):tf(t,x,y,w,(font,S),c,center=True)
    def card(r,rar=None):g.card(pygame.Rect(*r),rar)
    def ant(key,x,y,w=90,h=70):
        fr=empire_world.menu_ant(key,p["evo"].get(key,False),p["mut"].get(key))[int(g.anim*8)%6]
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
        button((390,56,160,46),"Notícies","News",go("ant_news"))
        card((562,56,490,183))
        center("BATTLEANTS",807,85,M,gold)
        for i,line in enumerate(n["wrap_text"](L("Construeix una colònia pròpia. Incuba ous, entrena l'exèrcit i protegeix la civilització subterrània.","Build your colony. Hatch eggs, train your army and defend the underground civilization."),F,446)):
            center(line,807,125+i*26,F)
        center(L("Campanya","Campaign")+f" · {p['progress']}/10",807,218,S,gold)
        for i,k in enumerate(p["deck"]):ant(k,600+i*(78 if len(p["deck"])>5 else 89),285,90,70)
        card((390,326,662,147))
        ant("queen",721,386,360,127)
        center(L("Clica la formiga per entrar al Gran Formiguer","Click the ant to enter the Great Anthill"),721,458,S,gold)
        g.btn(pygame.Rect(541,325,360,137),go("ant_living"))
        for j,(ca,en,t,k) in enumerate((("Missions","Quests","ant_missions",None),("Terra","Earth","ant_eggs","soil"),("Cristall","Crystal","ant_eggs","crystal"),("Reial","Royal","ant_eggs","royal"),("Botiga","Shop","ant_shop",None))):
            r=pygame.Rect(28+j*70,330,66,142);g.card(r)
            if k:icon(s,r.centerx,r.y+48,k,23)
            else: (n["draw_book"] if j==0 else n["draw_stall"])(r.centerx,r.y+48,18)
            fitcenter(L(ca,en),r.centerx,r.y+91,66,S)
            if k:
                cap=P.CAPSULES[k];fitcenter(str(cap[3]),r.centerx,r.y+119,60,S,gold)
            g.btn(r,go(t))
        for i,(ca,en,t) in enumerate((("Enciclopèdia","Encyclopedia","ant_codex"),("Diàries","Daily","ant_daily"),("Estadístiques","Stats","ant_stats"),("Opcions","Settings","ant_options"),("Reptes","Challenges","ant_challenges"),("Relíquies","Relics","ant_relics"))):
            button((98+i*145,495,138,42),ca,en,go(t))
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
        pg=max(0,min(1,getattr(g,"ant_campaign_page",min(p["progress"],9)//6)))
        for j,(num,ca,en) in enumerate(E.LEVELS[10+pg*6:16+pg*6]):
            x=22+(j%2)*518;y=60+(j//2)*100
            ok=num<=41+p["progress"];done=num<41+p["progress"]
            card((x,y,502,90));im=n["fit"](ant_battle.finale.scenery(num),122,76)
            s.blit(im,im.get_rect(center=(x+69,y+45)))
            title=f"{num}. "+L(ca,en) if ok else f"{num}. "+L("Bloquejat","Locked")
            tf(title,x+139,y+10,350,(F,S),gold)
            if ok:
                for k in range(3):n["draw_star"](x+150+k*22,y+45,8,k<p["stars"].get(str(num),0))
                spec=ant_battle.MISSIONS[num]
                tf((L("Repetir","Replay")+f": +{spec['reward']//3} "+L("aliment","food")) if done else f"+{spec['reward']} "+L("aliment","food")+f" · +{spec['crystals']} "+L("cristalls","crystals"),x+139,y+62,350,(S,),fg)
            status=L("Superat","Completed") if done else L("Nou","New") if ok else L("Bloquejat","Locked")
            fitcenter(status,x+440,y+45,115,S,gold if ok else (140,130,116))
            g.btn(pygame.Rect(x,y,502,90),lambda num=num:ant_battle.begin(g,num,E),ok)
        card((22,365,1036,113));txt(L("Equip actual","Current army"),36,375,F,gold)
        for i,k in enumerate(p["deck"]):ant(k,64+i*86,437,78,56)
        record=int(p["survival"]["best"])
        button((535,380,255,48),"Supervivència","Survival",lambda:ant_battle.begin_survival(g,E),p["progress"]>=3,True,F)
        center((f"{record//60}:{record%60:02} · "+L("Caps","Bosses")+f": {p['survival']['bosses']}") if p["progress"]>=3 else L("Supera 3 nivells","Clear 3 levels"),662,450,S,gold)
        button((805,380,235,48),"Desafiaments","Challenges",go("ant_challenges"),p["progress"]>=10,True,F)
        center(L("Final de campanya","Campaign end") if p["progress"]<10 else f"{len(p['challenges'])}/3",922,450,S)
        button((276,495,180,42),"Consumibles","Consumables",go("ant_items"))
        center(L("Actius","Active")+f": {len(P.selected_items(p))}/3",550,516,S,gold)
        button((98,495,60,42),"<","<",lambda:setattr(g,"ant_campaign_page",pg-1),pg>0)
        center(f"{pg+1}/2",180,516,F)
        button((204,495,60,42),">",">",lambda:setattr(g,"ant_campaign_page",pg+1),pg<1)
        return True
    if state=="ant_missions":
        for i,(k,(ca,en,measure,goal,food,crystals)) in enumerate(E.QUESTS.items()):
            y=60+i*84;card((25,y,1030,76));done=k in p["claimed"];v=min(goal,measure(p))
            txt(L(ca,en),44,y+8,F,gold)
            txt(f"{v}/{goal}   ·   +{food} "+L("aliment","food")+f" · +{crystals} "+L("cristalls","crystals"),44,y+40,S,fg)
            button((798,y+16,240,44),"Cobrada" if done else "Recull","Claimed" if done else "Claim",lambda k=k:E.claim(g,k),not done and v>=goal,True)
        button((98,495,190,42),"Missions diàries","Daily quests",go("ant_daily"));return True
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
                ca_,en_={"queen_seal":("Supera el nivell 45","Clear level 45"),"origin_heart":("Supera el nivell 50","Clear level 50"),"guardian":("Supera un guardià","Defeat a guardian")}[k]
                fitcenter(L(ca_,en_),x+165,y+168,300,S)
        center(L("Relíquies equipades","Equipped relics")+f": {len(p['relic_equipped'])}/2",540,516,F,gold);return True
    if state=="ant_skins":
        for i,(k,(ca,en,base,unlock)) in enumerate(P.SKINS.items()):
            x=22+i*264;card((x,65,250,410));fitcenter(L(ca,en),x+125,105,235,F,gold)
            im=n["fit"](n["IMG"]["base_empire_"+str(base)],218,230);s.blit(im,im.get_rect(center=(x+125,245)))
            on=p["skin"]==k;ok=p["progress"]>=unlock
            center(L("Disponible","Available") if ok else L("Supera el nivell","Clear level")+f" {40+unlock}",x+125,365,S)
            button((x+10,404,230,45),"Actiu" if on else "Equipa","Active" if on else "Equip",lambda k=k:action(P.choose_skin,k),ok and not on,on)
        return True
    if state=="ant_enemy_codex":
        keys=list(P.ENEMY_NAMES)
        for i,k in enumerate(page(keys,"page_ant_enemy_codex")):
            x=22+(i%4)*264;y=65+(i//4)*206;card((x,y,250,195),"legend" if k in ("corrupt_queen","origin") else None)
            seen=k in p["seen_enemies"]
            fitcenter(L(*P.ENEMY_NAMES[k]) if seen else L("No descobert","Undiscovered"),x+125,y+20,236,F,gold)
            if seen:
                im=n["fit"](ant_battle.surface(n,k,int(g.anim*8)%8),150,105);s.blit(im,im.get_rect(center=(x+125,y+83)))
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
    if state in ("ant_upgrade","ant_equip","ant_shop","ant_codex"):
        if state=="ant_shop":button((300,495,210,42),"Consumibles","Consumables",go("ant_items"))
        if state=="ant_codex":button((300,495,210,42),"Enemics","Enemies",go("ant_enemy_codex"))
        if state=="ant_equip":center(L("Equip","Army")+f": {len(p['deck'])}/{6 if p['slot6'] else 5}",370,516,S,gold)
        keys=list(p["owned"]) if state in ("ant_upgrade","ant_equip") else list(E.ANTS)
        for i,k in enumerate(page(keys,"page_"+state)):
            ca,en,rc,re,hp,atk,cost,col=E.ANTS[k];x=22+(i%4)*264;y=65+(i//4)*206;lv=p["owned"].get(k,0)
            card((x,y,250,195),P.RARITY[k]);fitcenter(L(ca,en),x+125,y+16,236,F,gold)
            ant(k,x+125,y+63,124,80)
            a,b,_=P.multipliers(p,k);f=1+.1*max(0,lv-1)
            center(f"{L(rc,re)} · {L('Nv.','Lv.')} {lv}"+(" ★" if p["evo"].get(k) else ""),x+125,y+105,S)
            center(f"HP {int(hp*f*a*(1+.08*p['research'].get('armor',0)))} · ATK {int(atk*f*b*(1+.08*p['research'].get('force',0)))}",x+125,y+128,S)
            r=(x+10,y+148,230,36)
            if state=="ant_upgrade":
                button(r,f"Millora · {80*lv}" if lv<15 else "Nivell màxim",f"Upgrade · {80*lv}" if lv<15 else "Max level",lambda k=k:E.upgrade(g,k),lv<15 and p["food"]>=80*lv)
            elif state=="ant_equip":
                on=k in p["deck"];button(r,"Treu" if on else "Equipa","Remove" if on else "Equip",lambda k=k:E.equip(g,k),len(p["deck"])>1 if on else len(p["deck"])<(6 if p["slot6"] else 5),on)
            elif state=="ant_shop":button(r,"Reclutada" if lv else f"Recluta · {cost}","Recruited" if lv else f"Recruit · {cost}",lambda k=k:E.recruit(g,k),not lv and p["food"]>=cost)
            else:
                for j,line in enumerate(n["wrap_text"](L(*P.DESCRIPTIONS[k]),S,232)[:3]):
                    center(line,x+125,y+151+j*15,S,gold)
        return True
    if state=="ant_lab":
        mode=getattr(g,"ant_lab_tab",0)
        for i,(ca,en) in enumerate((("Recerca","Research"),("Evolucions","Evolutions"),("Mutacions","Mutations"))):
            button((25+i*345,58,330,40),ca,en,lambda i=i:setattr(g,"ant_lab_tab",i),True,mode==i)
        if mode==0:
            for i,(k,(ca,en,desc,descen)) in enumerate(E.TECH.items()):
                x=25+i*345;card((x,112,330,348));lv=p["research"].get(k,0);cost=4+3*lv
                center(L(ca,en),x+165,155,M,gold);fitcenter(L(desc,descen),x+165,200,310,F)
                center(f"{lv}/3",x+165,270,M)
                button((x+15,390,300,48),f"Investiga · {cost} cristalls",f"Research · {cost} crystals",lambda k=k:E.research(g,k),lv<3 and p["crystals"]>=cost)
        else:
            keys=[k for k in p["owned"] if p["owned"][k]==15]
            if not keys:center(L("Porta una formiga al nivell 15 per desbloquejar-la.","Reach level 15 with an ant to unlock this feature."),540,240,M)
            else:
                for i,k in enumerate(page(keys,"ant_lab_page_"+str(mode))):
                    x=22+(i%4)*264;y=111+(i//4)*182;card((x,y,250,174),P.RARITY[k]);ant(k,x+125,y+42,100,60)
                    fitcenter(L(*E.ANTS[k][:2]),x+125,y+77,235,S,gold)
                    if mode==1:
                        center(L("+15% vida i atac","+15% health and attack"),x+125,y+105,S)
                        button((x+10,y+125,230,39),"Evoluciona · 1800 / 12" if not p["evo"].get(k) else "Evolucionada","Evolve · 1800 / 12" if not p["evo"].get(k) else "Evolved",lambda k=k:action(P.evolve,k),not p["evo"].get(k) and p["food"]>=1800 and p["crystals"]>=12)
                    else:
                        for j,(kind,desc) in enumerate(P.MUTATIONS.items()):
                            button((x+5+j*81,y+111,78,50),{"armor":"Vida","force":"Atac","agility":"Vel."}[kind],{"armor":"HP","force":"ATK","agility":"SPD"}[kind],lambda k=k,kind=kind:action(P.mutate,k,kind),p["evo"].get(k,False) and p["fragments"]>=3 and p["mut"].get(k)!=kind,p["mut"].get(k)==kind)
        if mode==2:tf(L("3 fragments · Vida +15% · Atac +12% · Velocitat +12%","3 fragments · HP +15% · ATK +12% · Speed +12%"),675,516,770,(S,),gold,center=True)
        return True
    if state in ("ant_colony","ant_living"):
        if state=="ant_colony":
            effects={"nursery":("Recàrrega i límit d'exèrcit","Cooldown and army limit"),"storage":("Capacitat i producció","Capacity and production"),"fortress":("Vida del formiguer","Colony health"),"signal":("Durada de l'ordre imperial","Rally duration"),"infirmary":("Potència de recuperació","Recovery strength"),"logistics":("Aliment de combat per segon","Battle food per second")}
            for i,(k,(ca,en)) in enumerate(E.ROOMS.items()):
                x=26+(i%3)*344;y=60+(i//3)*210;card((x,y,330,204));lv=p["rooms"][k]
                im=n["fit"](n["IMG"]["base_empire_"+str(35+i)],84,100);s.blit(im,im.get_rect(center=(x+58,y+93)))
                fitcenter(L(ca,en),x+165,y+22,310,M,gold)
                fitcenter(L(*effects[k]),x+210,y+82,220,S)
                center(f"{lv}/10",x+210,y+118,M)
                button((x+15,y+148,300,42),f"Millora · {150*lv}" if lv<10 else "Nivell màxim",f"Upgrade · {150*lv}" if lv<10 else "Max level",lambda k=k:E.room(g,k),lv<10 and p["food"]>=150*lv)
            button((98,495,180,42),"Aspectes","Skins",go("ant_skins"))
            button((288,495,140,42),"Guia","Guide",go("ant_help"))
            button((675,495,389,42),"6a plaça desbloquejada" if p["slot6"] else "6a plaça · 1200 aliment / 12 cristalls","6th slot unlocked" if p["slot6"] else "6th slot · 1200 food / 12 crystals",lambda:action(P.unlock_slot),not p["slot6"] and p["progress"]>=3 and p["food"]>=1200 and p["crystals"]>=12,True)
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
                return True
            for i,(k,desc) in enumerate(P.CHAMBERS.items()):
                x=22+i*264;card((x,65,250,290));lv=d["rooms"][k]
                center(L(*desc[:2]),x+125,91,F,gold)
                im=ant_environment.room(k,lv)
                if im is not None:s.blit(im,im.get_rect(center=(x+125,165)))
                else:ant(("worker","acid","shield","guard")[i],x+125,164,145,105)
                fitcenter(L(*desc[2:]),x+125,230,237,S)
                center(f"{lv}/5",x+125,260,M)
                cost,cr=P.chamber_cost(p,k)
                button((x+10,298,230,42),f"Amplia · {cost} / {cr}",f"Build · {cost} / {cr}",lambda k=k:action(P.build,k),lv<5 and p["food"]>=cost and p["crystals"]>=cr)
            card((22,370,1036,108));center(L("Producció","Production")+f": {f} "+L("aliment/h","food/h")+f" · {c:.1f} "+L("cristalls/h","crystals/h"),340,397,F,gold)
            center(L("Acumulat","Stored")+f": {int(d['food'])}/2400 · {int(d['crystals'])}/24",340,439,F)
            button((720,397,310,52),"Recull la producció","Collect production",lambda:action(P.collect),int(d["food"])+int(d["crystals"])>0,True)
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
