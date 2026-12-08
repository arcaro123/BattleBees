"""Four survival guardians. Existing animated game sprites as first-pass art."""
ORDER=("eternal_guardian","obsidian_colossus","silk_matriarch","storm_mantis")
SPECS={
 "eternal_guardian":dict(label="ONA D'ENERGIA!",color=(255,175,65),radius=(185,205,225),windup=1.30,interval=(5.,4.,3.),speed=(64,76,88),cd=(1.20,1.02,.87)),
 "obsidian_colossus":dict(label="CÀRREGA DEL COLÓS!",color=(230,137,78),radius=(180,220,260),windup=1.25,interval=(7.,6.,5.),speed=(45,56,70),cd=(1.55,1.35,1.15)),
 "silk_matriarch":dict(label="XARXA DE LA MATRIARCA!",color=(181,150,230),radius=(245,280,315),windup=1.5,interval=(8.,7.,6.),speed=(34,42,50),cd=(1.65,1.45,1.25)),
 "storm_mantis":dict(label="TEMPESTA DE TALLS!",color=(116,214,177),radius=(155,185,215),windup=.95,interval=(5.,4.,3.2),speed=(88,106,125),cd=(1.05,.90,.75)),
}
def key_for(count):
    return ORDER[max(0,int(count))%len(ORDER)]
def special(g,boss,phase,n):
    spec=SPECS[boss.d["id"]];key=boss.d["id"];p=phase-1
    radius=spec["radius"][p];center=boss.x
    if key=="obsidian_colossus":
        # A telegraphed short charge; do not jump beyond the hive.
        boss.x=max(n["CAT_BASE_X"]+boss.r+45,boss.x-(100+35*p))
        center=(center+boss.x)/2
    for u in tuple(g.cats):
        if u.hp<=0 or abs(u.x-center)>radius:continue
        if key=="silk_matriarch":
            g.hurt(boss,u,max(boss.d["atk"]*.45,u.max*.13))
            u.slow_t=max(u.slow_t,3.0+p)
            u.stun_t=max(u.stun_t,.35+.15*p)
            g.spawn_fx("fx_hit",u.x,u.y-u.d["hover"]-22)
        elif key=="storm_mantis":
            g.hurt(boss,u,max(boss.d["atk"]*1.1,u.max*(.26+.05*p)))
            g.spawn_fx("fx_slash_g",u.x,u.y-u.d["hover"]-20)
        else:
            g.hurt(boss,u,max(boss.d["atk"]*.90,u.max*(.29+.07*p)))
            u.knock()
    if abs(g.cat_base.x-center)<=radius+g.cat_base.r:
        g.hurt(boss,g.cat_base,boss.d["atk"]*(1.35 if key=="obsidian_colossus" else .85))
    boss.lunge_len=.8;boss.lunge=.30
    g.spawn_fx("fx_ring_big",center,n["GROUND"]+8,fps=15)
    g.puff(center,n["GROUND"]-5,spec["color"],35)
    g.add_shake(.45 if key=="obsidian_colossus" else .25)
    g.surv_guardian_timer=spec["interval"][p]
