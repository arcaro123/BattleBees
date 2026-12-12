"""In-game evolution tree overlay. Main's existing UI toolkit is injected explicitly."""
import pygame
import evolution
import evolution_art
def open_tree(g,key):
    g.mut_sel=None;g.evo_tree=key;g.evo_pending=None
def close_tree(g):
    g.evo_tree=None;g.evo_pending=None
def confirm(g,n):
    key,bid=g.evo_tree,g.evo_pending
    ok,msg=evolution.choose(g.sv,key,bid,n["MAX_LV"],n["EVO_MEL"],n["EVO_POLLEN"])
    if ok:
        n["sfx"]("levelup");g.save();g.evo_pending=None
    g.say(msg)
def draw(g,n):
    screen=n["screen"];W,H=n["W"],n["H"]
    txt,txt_fit,wrap,fit=n["txt"],n["txt_fit"],n["wrap_text"],n["fit"]
    font,small,medium=n["FONT"],n["FONT_S"],n["FONT_M"]
    gold,fg=n["C_GOLD"],n["C_TXT"]
    key=g.evo_tree;base=n["BEE_BY_KEY"][key];branches=evolution.BRANCHES[key]
    lv=g.sv["owned"].get(key,0);mx=n["MAX_LV"];current=evolution.active(g.sv,key)
    g.btn(pygame.Rect(0,0,W,H),lambda:None)
    veil=pygame.Surface((W,H),pygame.SRCALPHA);veil.fill((0,0,0,185));screen.blit(veil,(0,0))
    panel=pygame.Rect(30,52,W-60,H-88);g.card(panel,"legend",hl=True)
    txt("Arbre evolutiu · "+base["name"],panel.centerx,68,medium,gold,center=True)
    g.ui_button(pygame.Rect(panel.right-85,64,70,30),"Tanca",lambda:close_tree(g),True,small)
    # Display the original/active animated sprite and the root of the tree.
    root_x=panel.centerx;root_y=116
    frames=evolution_art.frames(n["IMG"],key,current,g.sv.get("mut",{}).get(key))
    im=fit(n["anim_img"](frames,g.anim,10),60,36);screen.blit(im,im.get_rect(center=(root_x-170,root_y)))
    active_name=branches[current]["name"] if current else ("Evolució clàssica" if g.sv["evo"].get(key) else "Forma original")
    txt_fit(f"{active_name} · Nv {lv}/{mx}",root_x,root_y,310,(small,),fg,center=True)
    mel,pol=evolution.price(g.sv,key,n["EVO_MEL"],n["EVO_POLLEN"])
    cost="Primera especialització gratuïta" if mel==pol==0 else f"Cost: {mel} mel"+(f" + {pol} pol·len" if pol else "")
    txt_fit(f"Comparació a nivell {mx} · {cost}",panel.centerx,139,panel.w-36,(small,),gold,center=True)
    g.ui_button(pygame.Rect(49,109,108,27),"Laboratori",lambda:(close_tree(g),setattr(g,"lab_index",[b["key"] for b in g.owned_bees()].index(key)),g.go("laboratory")),key in g.sv["owned"],small)
    gap=12;cw=min(312,(panel.w-40-gap*(len(branches)-1))//len(branches))
    total=len(branches)*cw+(len(branches)-1)*gap
    rects=[pygame.Rect(panel.centerx-total//2+i*(cw+gap),176,cw,264) for i in range(len(branches))]
    for r in rects:
        pygame.draw.lines(screen,(169,130,73),False,[(root_x,153),(root_x,161),(r.centerx,161),(r.centerx,176)],2)
    for (bid,spec),r in zip(branches.items(),rects):
        selected=g.evo_pending==bid
        g.card(r,hl=current==bid or selected)
        pygame.draw.rect(screen,spec["color"],(r.x+4,r.y+4,r.w-8,3))
        txt_fit(spec["name"],r.centerx,r.y+13,r.w-22,(medium,font,small),spec["color"],center=True)
        txt(spec["role"],r.centerx,r.y+39,small,fg,center=True)
        sprite=n["anim_img"](evolution_art.frames(n["IMG"],key,bid,g.sv.get("mut",{}).get(key)),g.anim,10)
        im=fit(sprite,120,56);screen.blit(im,im.get_rect(center=(r.centerx,r.y+81)))
        d=evolution.permanent(base,mx,g.sv,n["MUTATIONS"],n["EVO_MULT"],preview=bid)
        txt(f"PV {int(d['hp'])} · ATQ {int(d['atk'])}",r.centerx,r.y+118,font,fg,center=True)
        txt_fit(f"Rang {int(d['range'])} · Rec. {d['cd']:.1f}s · Atac {d['atkcd']:.2f}s",r.centerx,r.y+138,r.w-18,(small,),fg,center=True)
        for j,line in enumerate(wrap(spec["skill"],small,r.w-22)[:3]):txt(line,r.x+11,r.y+159+j*15,small,spec["color"])
        for j,line in enumerate(wrap(spec["limit"],small,r.w-22)[:3]):txt(line,r.x+11,r.y+205+j*14,small,fg)
        # Entire card is a preview selector; selection is not a purchase.
        g.btn(r,lambda bid=bid:setattr(g,"evo_pending",bid))
        if current==bid:txt("ACTIVA",r.right-8,r.y+43,small,gold,right=True)
    selected=g.evo_pending
    if selected:
        ok,msg=evolution.can_choose(g.sv,key,selected,mx,n["EVO_MEL"],n["EVO_POLLEN"])
        txt_fit(("Confirma "+branches[selected]["name"]+" · "+cost) if ok else msg, panel.x+16,455,630,(small,),fg)
        g.ui_button(pygame.Rect(panel.right-244,447,222,39),"Confirma" if ok else "No disponible",lambda:confirm(g,n),ok,font,"primary")
    else:
        txt("Selecciona una branca per comparar-la i confirmar l'evolució.",panel.centerx,463,small,fg,center=True)
