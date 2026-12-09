"""Catalan-only local QA sandbox. All edits are temporary; never writes the real save."""
import copy
import pygame
import localization as loc
import hive_expansion as X
import relics

def enter(g,n):
    if getattr(g,"admin_original",None) is not None:return
    g.admin_original=g.sv
    g.admin_lang=loc.LANG
    g.admin_speed=(g.speed,g.survival_speed)
    g.sv=copy.deepcopy(g.sv)
    n["AUDIO"]["opts"]=g.sv["opts"]
    loc.set_language("ca")
    g.admin_tab="abelles";g.admin_bee=0;g.admin_enemy=0;g.admin_boss=0;g.admin_stage=0
    g.admin_level=n["MAX_LV"];g.admin_hp=1.;g.admin_atk=1.;g.admin_enemy_hp=1.;g.admin_enemy_atk=1.
    g.admin_target_bee=None
    g._go("admin")
def exit(g,n):
    if getattr(g,"admin_original",None) is None:return
    g.sv=g.admin_original;g.admin_original=None
    n["AUDIO"]["opts"]=g.sv["opts"];n["apply_audio"]()
    loc.set_language(g.admin_lang)
    g.speed,g.survival_speed=g.admin_speed
    g.trans=None;g.paused=False;g.cont_prompt=False;g.surv_prompt=False
    g._go("options")
def active(g):return getattr(g,"admin_original",None) is not None
def selected(g,n):
    keys=list(n["BEE_BY_KEY"])
    return keys[g.admin_bee%len(keys)]
def enemy(g,n):
    keys=[k for k in n["ENEMIES"] if k not in n["guardians"].IDS]
    return keys[g.admin_enemy%len(keys)]
def max_profile(g,n):
    g.sv["owned"]={k:n["MAX_LV"] for k in n["BEE_BY_KEY"]}
    g.sv["mel"]=1000000;g.sv["pollen"]=10000;g.sv["frag"]=10000;g.sv["relic_dust"]=10000
    g.sv["progress"]=len(n["STAGES"]);g.sv["slot6"]=True
    g.sv["hive"]={u["id"]:n["HIVE_MAX"] for u in n["HIVE_UPG"]};g.sv["cannon"]=n["MAX_CANNON"]
    g.sv["relics"]=list(relics.CAT);g.sv["relic_levels"]={k:5 for k in relics.CAT}
    g.sv["relic_bosses"]=list(relics.BOSS_NAMES);g.sv["conquest"]={k:3 for k in X.LAND}
    g.sv["chronicles"]=list(X.LAND);g.sv["deck"]=X.fit_deck(g.sv,list(n["BEE_BY_KEY"])[:6],6)
    g.say("Perfil de proves complet.")
def set_bee(g,n):
    key=selected(g,n);g.admin_target_bee=key;g.sv["owned"][key]=g.admin_level
    g.sv["deck"]=X.fit_deck(g.sv,[key]+[k for k in g.sv["deck"] if k!=key],g.deck_size)
def launch(g,n,mode):
    if not active(g):return
    set_bee(g,n)
    i=g.admin_stage%len(n["STAGES"])
    if mode=="nivell":
        g.start(i)
    else:
        stage=g.survival_stage()
        stage["admin_arena"]=True
        stage["spawns"]=[];stage["events"]=[]
        g.start(-1,stage)
        g.surv15_done=g.surv20_done=True
        if mode=="guardia":
            g.surv_guardians=g.admin_boss%len(n["guardians"].ORDER)
            g.surv_guardian_minute=30+10*g.surv_guardians
            g.surv30_started=True;g.time=g.surv_guardian_minute*60
            g.start_survival_guardian()
        elif mode=="enemic":g.spawn_enemy(enemy(g,n))
    g.wallet=n["WALLET_MAX"];g.money=g.max_money
def live(g,n,action):
    if not active(g) or g.state!="play":return
    if action=="diners":g.wallet=n["WALLET_MAX"];g.money=g.max_money
    elif action=="recarrega":g.cds=[0.]*len(g.deck);g.abil_cd=[0.,0.];g.cannon=g.cannon_time
    elif action=="cura":
        g.cat_base.hp=g.cat_base.max
        for u in g.cats:u.hp=u.max
    elif action=="enemic":
        if len(g.enemies)<30:g.spawn_enemy(enemy(g,n))
    elif action=="fase":
        boss=getattr(g,"surv_guardian",None)
        if boss:boss.hp=min(boss.hp,boss.max*.18)
        elif g.stage.get("boss"):g.enemy_base.hp=min(g.enemy_base.hp,g.enemy_base.max*.18)
    elif action=="derrota":
        for u in g.enemies:u.hp=0
    elif action=="victoria":g.finish(True)
def adjust(d,g,enemy=False):
    if active(g) and (enemy or d.get("key")==g.admin_target_bee):
        d["hp"]*=g.admin_enemy_hp if enemy else g.admin_hp
        d["atk"]*=g.admin_enemy_atk if enemy else g.admin_atk
    return d
def draw(g,n):
    g.chrome("ADMIN — banc de proves local",theme="options",back=False)
    screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"];fg=n["C_TXT"]
    txt("Partida temporal · No es desa cap canvi",540,61,font,(247,182,94),center=True)
    for i,(tab,label) in enumerate((("abelles","Abelles"),("enemics","Enemics"),("caps","Caps"),("nivells","Nivells"),("millores","Millores"))):
        g.tab_button(pygame.Rect(20+i*210,85,200,40),label,lambda tab=tab:setattr(g,"admin_tab",tab),g.admin_tab==tab,font)
    tab=g.admin_tab
    def button(x,y,w,label,fn,enabled=True,kind="normal"):
        g.ui_button(pygame.Rect(x,y,w,42),label,fn,enabled,font,kind)
    def step(attr,delta):
        setattr(g,attr,getattr(g,attr)+delta)
    def select(attr,label,total):
        button(36,152,64,"<",lambda:step(attr,-1))
        tf(label,540,160,844,(n["FONT_M"],font),gold,center=True)
        button(980,152,64,">",lambda:step(attr,1))
        txt(str(getattr(g,attr)%total+1)+"/"+str(total),540,193,small,fg,center=True)
    if tab=="abelles":
        key=selected(g,n);d=n["BEE_BY_KEY"][key]
        select("admin_bee",d["name"],len(n["BEE_BY_KEY"]))
        f=n["fit"](n["anim_img"](n["IMG"]["ally_"+key],g.anim,10),210,120);screen.blit(f,f.get_rect(center=(228,282)))
        txt("Nivell de prova: "+str(g.admin_level),460,233,font,gold)
        button(745,222,70,"-",lambda:setattr(g,"admin_level",max(1,g.admin_level-1)));button(830,222,70,"+",lambda:setattr(g,"admin_level",min(n["MAX_LV"],g.admin_level+1)))
        for j,(attr,label) in enumerate((("admin_hp","Vida"),("admin_atk","Atac"))):
            y=278+j*49
            txt(label+" ×"+("%.1f"%getattr(g,attr)),460,y+9,font,fg)
            button(745,y,70,"-",lambda attr=attr:setattr(g,attr,max(.1,round(getattr(g,attr)-.5,1))))
            button(830,y,70,"+",lambda attr=attr:setattr(g,attr,min(10.,round(getattr(g,attr)+.5,1))))
        button(40,404,420,"Provar en una arena",lambda:launch(g,n,"arena"),True,"primary")
        button(480,404,560,"Afegir a l'equip temporal",lambda:set_bee(g,n))
    elif tab=="enemics":
        key=enemy(g,n);d=n["ENEMIES"][key]
        select("admin_enemy",d["name"],len([k for k in n["ENEMIES"] if k not in n["guardians"].IDS]))
        f=n["fit"](n["anim_img"](n["IMG"]["enemy_"+d.get("sprite",key)],g.anim,10),250,135);screen.blit(f,f.get_rect(center=(240,290)))
        txt("Vida: "+str(d["hp"])+"   Atac: "+str(d["atk"]),480,250,font,gold)
        txt("Velocitat: "+str(d["speed"])+"   Abast: "+str(d["range"]),480,285,font,fg)
        for j,(attr,label) in enumerate((("admin_enemy_hp","Vida"),("admin_enemy_atk","Atac"))):
            y=319+j*41
            txt(label+" ×"+("%.1f"%getattr(g,attr)),470,y+8,small,fg)
            button(730,y,64,"-",lambda attr=attr:setattr(g,attr,max(.1,round(getattr(g,attr)-.5,1))))
            button(805,y,64,"+",lambda attr=attr:setattr(g,attr,min(10.,round(getattr(g,attr)+.5,1))))
        button(320,404,440,"Provar enemic",lambda:launch(g,n,"enemic"),True,"primary")
    elif tab=="caps":
        key=n["guardians"].ORDER[g.admin_boss%len(n["guardians"].ORDER)]
        select("admin_boss",n["guardians"].SPECS[key]["name"],len(n["guardians"].ORDER))
        k="titan_walk" if key=="amber" else "guardian_"+key+"_walk"
        f=n["fit"](n["anim_img"](n["IMG"][k],g.anim,10),340,185);screen.blit(f,f.get_rect(center=(260,305)))
        txt("Prova el combat real i les fases del guardià.",490,258,font,fg)
        txt("Des de la pausa pots activar la fase final.",490,295,small,gold)
        txt("Multiplicadors enemics: vida ×%.1f · atac ×%.1f"%(g.admin_enemy_hp,g.admin_enemy_atk),490,327,small,fg)
        button(600,384,420,"Provar guardià",lambda:launch(g,n,"guardia"),True,"primary")
    elif tab=="nivells":
        i=g.admin_stage%len(n["STAGES"]);d=n["STAGES"][i]
        select("admin_stage",d["name"],len(n["STAGES"]))
        # Keep the navigation visible above the stage summary.
        screen.fill((37,29,23),(24,212,1032,250))
        txt("Vida del niu: "+str(d["base_hp"]),540,248,font,gold,center=True)
        txt("Prova qualsevol nivell, inclosos els caps de campanya.",540,291,font,fg,center=True)
        button(320,375,440,"Iniciar nivell",lambda:launch(g,n,"nivell"),True,"primary")
    else:
        txt("Edita els recursos i prova les pantalles reals amb la còpia temporal.",540,155,font,fg,center=True)
        button(40,196,490,"Desbloquejar i millorar-ho tot",lambda:max_profile(g,n))
        button(550,196,490,"Afegir 1.000 fragments",lambda:g.sv.__setitem__("frag",g.sv["frag"]+1000))
        for i,(label,st) in enumerate((("Rusc viu","living_hive"),("Laboratori","laboratory"),("Relíquies","relics"),("Mítiques","legends"),("Taller","upgrade"),("Millores del rusc","hive"),("Conquesta","conquest"),("Càpsules","capsules"))):
            button(40+(i%2)*510,251+(i//2)*50,490,label,lambda st=st:g.go(st))
    button(20,493,235,"Sortir de l'admin",lambda:exit(g,n),True,"danger")
    txt("F8: tornar a l'admin des de qualsevol pantalla",1048,516,small,gold,right=True)
def pause(g,n):
    screen=n["screen"];txt=n["txt"];small=n["FONT_S"];font=n["FONT"];gold=n["C_GOLD"]
    veil=pygame.Surface((n["W"],n["H"]),pygame.SRCALPHA);veil.fill((15,11,8,224));screen.blit(veil,(0,0))
    g.hits=[]
    txt("ADMIN — controls de combat",540,92,n["FONT_B"],gold,center=True)
    for i,(label,action) in enumerate((("Omplir diners","diners"),("Recarregar habilitats","recarrega"),("Curar rusc i abelles","cura"),("Generar enemic","enemic"),("Fase final del cap","fase"),("Derrotar enemics","derrota"))):
        g.ui_button(pygame.Rect(80+(i%2)*465,145+(i//2)*66,445,52),label,lambda action=action:live(g,n,action),True,font)
    g.ui_button(pygame.Rect(80,360,445,54),"Continuar prova",g.resume,True,font,"primary")
    g.ui_button(pygame.Rect(545,360,445,54),"Tornar a l'admin",lambda:g._go("admin"),True,font)
    txt("Cap canvi de la prova es desa.",540,450,small,gold,center=True)
