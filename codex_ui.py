"""Read-only encyclopedia sharing the game's actual catalog, art and evolution stats."""
import math
import pygame
import evolution
import evolution_art

BEE_FILTERS=("Totes","Descobertes","Pendents","Atacant","Tanc","Tirador","Control","Suport")
ENEMY_FILTERS=("Tots","Descoberts","Pendents","Terrestres","Voladors","Caps")
MUTATIONS=(None,"fer","cui","vel")
BOSS_IDS={"obsidian_colossus","silk_matriarch","storm_mantis","eternal_guardian","royal_larva","royal_butterfly","royal_spawn","scorpion_king","crab_king","mantis_king","tarantula","rhino","toad_king"}

def known(g,key,tab):
    return key in g.sv["owned"] or key in g.sv.get("captured",{}) if tab=="bees" else key in g.sv["seen"]

def items(g,n):
    tab=g.btab
    if tab=="bees":
        keys=list(n["BEE_BY_KEY"])
        filters=BEE_FILTERS
    else:
        keys=list(dict.fromkeys([*n["bestiary_order"](),*n["ENEMIES"]]))
        filters=ENEMY_FILTERS
    f=filters[g.codex_filter%len(filters)]
    if f in ("Descobertes","Descoberts"):return [k for k in keys if known(g,k,tab)]
    if f=="Pendents":return [k for k in keys if not known(g,k,tab)]
    if tab=="bees" and f not in ("Totes","Descobertes","Pendents"):
        return [k for k in keys if known(g,k,tab) and n["BEE_BY_KEY"][k]["role"]==f]
    if f in ("Terrestres","Voladors","Caps"):
        return [k for k in keys if known(g,k,tab) and ((f=="Caps" and k in BOSS_IDS) or (f=="Voladors" and n["ENEMIES"][k]["hover"]>=30) or (f=="Terrestres" and n["ENEMIES"][k]["hover"]<30))]
    return keys

def open_detail(g,key):
    g.codex_detail=key;g.codex_form=0;g.codex_mutation=0

def select_filter(g,delta):
    filters=BEE_FILTERS if g.btab=="bees" else ENEMY_FILTERS
    g.codex_filter=(g.codex_filter+delta)%len(filters);g.bpage=0

def draw(g,n):
    W,H=n["W"],n["H"];screen=n["screen"];txt=n["txt"];fit=n["fit"];tf=n["txt_fit"]
    font,small,medium=n["FONT"],n["FONT_S"],n["FONT_M"];gold,fg=n["C_GOLD"],n["C_TXT"]
    g.chrome("Enciclopèdia",theme="bestiary")
    if g.codex_detail is not None:
        return detail(g,n)
    for i,(label,tab) in enumerate((("Abelles","bees"),("Enemics","enemies"),("Mutacions","mutations"))):
        g.tab_button(pygame.Rect(16+i*168,54,160,34),label,lambda t=tab:g.set_btab(t),g.btab==tab,font)
    if g.btab=="mutations":
        return mutations(g,n)
    tab=g.btab;catalog=n["BEE_BY_KEY"] if tab=="bees" else n["ENEMIES"]
    discovered=sum(known(g,k,tab) for k in catalog)
    txt(f"Descoberts: {discovered}/{len(catalog)}",536,62,small,gold)
    filters=BEE_FILTERS if tab=="bees" else ENEMY_FILTERS
    g.ui_button(pygame.Rect(747,54,36,32),"<",lambda:select_filter(g,-1),True,font)
    txt(filters[g.codex_filter%len(filters)],881,70,small,fg,center=True)
    g.ui_button(pygame.Rect(1015,54,36,32),">",lambda:select_filter(g,1),True,font)
    keys=items(g,n);pg=g.page_ctl("bpage",max(1,math.ceil(len(keys)/12)))
    if not keys:txt("No hi ha fitxes amb aquest filtre.",W//2,240,medium,fg,center=True)
    for i,key in enumerate(keys[pg*12:(pg+1)*12]):
        r=pygame.Rect(16+(i%4)*265,100+(i//4)*127,252,117)
        d=catalog[key];seen=known(g,key,tab)
        g.card(r,d.get("rarity") if seen and tab=="bees" else None)
        if tab=="bees":
            image=evolution_art.icon(n["IMG"],g.sv,key) if seen else n["IMG"]["sil_"+key]
        else:
            sk=key if key=="eternal_guardian" else d.get("sprite",key);image=n["IMG"]["enemy_"+sk][0] if seen else n["IMG"]["esil_"+sk]
        ic=fit(image,112,68);screen.blit(ic,ic.get_rect(center=(r.x+61,r.y+55)))
        tf(d["name"] if seen else "???",r.x+8,r.y+6,r.w-28,(font,small),gold if seen else fg)
        if seen:
            label=d["role"] if tab=="bees" else ("Volador" if d["hover"]>=30 else "Terrestre")
            tf(label,r.x+122,r.y+34,124,(small,),fg)
            if tab=="bees":
                txt("Nv "+str(g.sv["owned"].get(key,1)),r.x+122,r.y+52,small,fg)
            else:txt("PV "+str(d["hp"]),r.x+122,r.y+52,small,fg)
            txt("Veure fitxa >",r.x+122,r.y+83,small,gold)
            g.btn(r,lambda k=key:open_detail(g,k))
        else:
            txt("Per descobrir",r.x+122,r.y+52,small,(140,130,115))
            txt("Missió o càpsula" if tab=="bees" else "Derrota'l",r.x+122,r.y+83,small,(140,130,115))

def detail(g,n):
    W,H=n["W"],n["H"];screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];wrap=n["wrap_text"];fit=n["fit"]
    font,small,medium=n["FONT"],n["FONT_S"],n["FONT_M"];gold,fg=n["C_GOLD"],n["C_TXT"]
    key=g.codex_detail;tab=g.btab
    if not known(g,key,tab):
        g.codex_detail=None;return
    g.ui_button(pygame.Rect(16,54,150,34),"< Llista",lambda:setattr(g,"codex_detail",None),True,font)
    left=pygame.Rect(16,100,372,380);right=pygame.Rect(404,100,W-420,380)
    d=n["BEE_BY_KEY"][key] if tab=="bees" else n["ENEMIES"][key]
    g.card(left,d.get("rarity"));g.card(right)
    tf(d["name"],left.centerx,110,left.w-32,(medium,font,small),gold,center=True)
    def lines(text,x,y,width,maxlines=3,col=fg):
        for i,line in enumerate(wrap(text,small,width)[:maxlines]):txt(line,x,y+i*17,small,col)
    if tab=="bees":
        branches=[None,*evolution.BRANCHES.get(key,{})]
        bid=branches[g.codex_form%len(branches)]
        spec=evolution.BRANCHES.get(key,{}).get(bid,{})
        mutation=MUTATIONS[g.codex_mutation%len(MUTATIONS)]
        lv=g.sv["owned"].get(key,1);actual_branch=evolution.active(g.sv,key)
        # Compare on a cloned save; never spend, unlock or mutate real progress.
        preview=dict(g.sv)
        preview["evo"]=dict(g.sv.get("evo",{}))
        preview["branches"]=dict(g.sv.get("branches",{}))
        preview["mut"]=dict(g.sv.get("mut",{}))
        preview["evo"][key]=bool(bid or mutation)
        preview["branches"].pop(key,None);preview["mut"].pop(key,None)
        if bid:preview["branches"][key]=bid
        if mutation:preview["mut"][key]=mutation
        level=n["MAX_LV"] if bid or mutation else lv
        stats=evolution.permanent(d,level,preview,n["MUTATIONS"],n["EVO_MULT"],preview=bid)
        fr=evolution_art.frames(n["IMG"],key,bid,mutation)
        im=fit(n["anim_img"](fr,g.anim,8),330,178)
        screen.blit(im,im.get_rect(center=(left.centerx,232)))
        txt(n["RAR_NAME"][d["rarity"]]+" · "+d["role"],left.centerx,318,small,gold,center=True)
        name=spec.get("name","Forma original")
        g.ui_button(pygame.Rect(30,343,37,33),"<",lambda:setattr(g,"codex_form",(g.codex_form-1)%len(branches)),True,font)
        tf(name,left.centerx,359,268,(font,small),gold,center=True)
        g.ui_button(pygame.Rect(337,343,37,33),">",lambda:setattr(g,"codex_form",(g.codex_form+1)%len(branches)),True,font)
        g.ui_button(pygame.Rect(30,390,37,33),"<",lambda:setattr(g,"codex_mutation",(g.codex_mutation-1)%4),True,font)
        tf(n["MUTATIONS"][mutation]["name"] if mutation else "Sense mutació",left.centerx,406,268,(font,small),fg,center=True)
        g.ui_button(pygame.Rect(337,390,37,33),">",lambda:setattr(g,"codex_mutation",(g.codex_mutation+1)%4),True,font)
        txt("Vista prèvia · no modifica l'abella",left.centerx,451,small,fg,center=True)
        x=right.x+16;rw=right.w-32
        txt(f"Estadístiques · nivell {level}",x,115,medium,gold)
        rows=(("Vida",int(stats["hp"])),("Atac",int(stats["atk"])),("Rang",int(stats["range"])),("Velocitat",int(stats["speed"])),("Interval atac",f'{stats["atkcd"]:.2f} s'),("Recàrrega",f'{stats["cd"]:.1f} s'),("Cost de batalla",stats["cost"]),("Antiaèria","Sí" if d["air"] else "No"))
        for i,(label,val) in enumerate(rows):
            xx=x+(i%2)*(rw//2);yy=151+(i//2)*25
            txt(label,xx,yy,small,fg);txt(str(val),xx+rw//2-14,yy,font,gold,right=True)
        txt("Habilitat",x,263,font,gold)
        lines(spec.get("skill",d["desc"]),x,285,rw,3)
        if spec:lines(spec["limit"],x,339,rw,3,(190,166,135))
        else:lines(n["ROLE_INFO"][d["role"]],x,339,rw,2)
        if mutation:lines(n["MUTATIONS"][mutation]["desc"],x,395,rw,2,gold)
        txt("Activa: "+evolution.BRANCHES.get(key,{}).get(actual_branch,{}).get("name","Sense branca"),x,448,small,fg)
    else:
        sk=key if key=="eternal_guardian" else d.get("sprite",key);fr=n["IMG"]["enemy_"+sk];im=fit(n["anim_img"](fr,g.anim,7),330,230)
        screen.blit(im,im.get_rect(center=(left.centerx,260)))
        txt("Volador" if d["hover"]>=30 else "Terrestre",left.centerx,420,font,gold,center=True)
        x=right.x+16;rw=right.w-32
        txt("Estadístiques base",x,115,medium,gold)
        rows=(("Vida",d["hp"]),("Atac",d["atk"]),("Rang",d["range"]),("Velocitat",d["speed"]),("Interval atac",f'{d["atkcd"]:.2f} s'),("Botí base",d["reward"]))
        for i,(label,val) in enumerate(rows):
            xx=x+(i%2)*(rw//2);yy=152+(i//2)*28
            txt(label,xx,yy,small,fg);txt(str(val),xx+rw//2-14,yy,font,gold,right=True)
        txt("Atac: "+n["STYLE_NAME"].get(d["style"],d["style"]),x,245,font,gold)
        txt("On apareix",x,281,font,gold)
        locations=[st["name"] for st in n["STAGES"] if key in n["stage_enemy_ids"](st)]
        if key in ("eternal_guardian","obsidian_colossus","silk_matriarch","storm_mantis"):
            minute=30+10*("eternal_guardian","obsidian_colossus","silk_matriarch","storm_mantis").index(key)
            locations.append(f"Supervivència · cap a partir del minut {minute}")
        elif any(key in g.survival_pool(t) or key in g.survival_minis(t) for t in range(0,1800,30)):locations.append("Supervivència")
        if key in ("royal_larva","royal_butterfly","royal_spawn") and not locations:locations.append("Final de la campanya")
        lines(" · ".join(locations) or "Aparició especial",x,306,rw,5)
        advice="Utilitza tiradors o abelles antiaèries per fer el dany complet." if d["hover"]>=30 else "Combina tancs amb atacants o tiradors per protegir la primera línia."
        lines(advice,x,409,rw,3,gold)

def mutations(g,n):
    screen=n["screen"];txt=n["txt"];fit=n["fit"];small,font,medium=n["FONT_S"],n["FONT"],n["FONT_M"];gold,fg=n["C_GOLD"],n["C_TXT"]
    key="honey"
    for i,mutation in enumerate(MUTATIONS[1:]):
        r=pygame.Rect(16+i*352,108,336,340);g.card(r)
        spec=n["MUTATIONS"][mutation]
        txt(spec["name"],r.centerx,122,medium,gold,center=True)
        im=fit(evolution_art.frames(n["IMG"],key,None,mutation)[0],290,170)
        screen.blit(im,im.get_rect(center=(r.centerx,246)))
        for j,line in enumerate(n["wrap_text"](spec["desc"],font,r.w-24)):txt(line,r.centerx,342+j*22,font,fg,center=True)
        txt(f'{n["MUT_MEL"]} mel + {n["MUT_POLLEN"]} pol·len',r.centerx,404,small,gold,center=True)
    txt("Previsualitza les mutacions de cada espècie a la seva fitxa.",n["W"]//2,470,font,fg,center=True)
