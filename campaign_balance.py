"""Campaign mastery rules. No elapsed-day lock, daily attendance or idle requirement."""
# First 24 levels keep their original first-clear rewards. Advanced chapters
# reward first clears more than repeat farming; survival and conquest are separate.
def configure(stages,rewards):
    for i,stage in enumerate(stages):
        lv=i+1
        if lv>=25:
            mel,pol=rewards[i]
            factor=.72 if lv<=30 else .48
            rewards[i]=(round(mel*factor),max(1,round(pol*(.65 if lv<=30 else .38))))
        # Avoid the early difficulty cliff; put the real mastery test after level 30.
        if 16<=lv<=23:
            stage["mult"]*=.96
        if 25<=lv<=30:
            stage["mult"]*=1.08;stage["amult"]*=1.06
        if lv>=31:
            t=(lv-31)/9
            stage["mult"]*=1.38+.48*t
            stage["amult"]*=1.23+.40*t
            if not (stage.get("defense") or stage.get("hunt_goal")):
                stage["base_hp"]=round(stage["base_hp"]*(1.22+.48*t))
            stage["cap"]=min(17,stage["cap"]+1)
            stage["mastery"]=True

def reward(rewards,i,cleared):
    mel,pol=rewards[i]
    if cleared and i>=24:mel=round(mel*.40)
    return mel,0 if cleared else pol

def loot(mel,i,won):
    if i<24:return mel
    # Limit rewards from endless wave stalls without suppressing new victories.
    return min(mel,2200+(i-24)*180) if won else min(mel,1100+(i-24)*90)

def formation(g,dt,n):
    st=g.stage
    if not st.get("mastery") or st.get("conquest") or st.get("survival"):return
    if getattr(g,"empire_royal_started",False):return
    g.mastery_clock=getattr(g,"mastery_clock",44.)-dt
    if g.mastery_clock>0:return
    g.mastery_clock=max(22.,38.-(st["diff"]-31))
    room=max(0,st["cap"]-len(g.enemies))
    if room<2:return
    # Reuse actual enemy archetypes and powers. No random invisible multipliers.
    keys=list(dict.fromkeys(x[0] for x in st["spawns"])) or st.get("defense_pool",[])
    keys=[k for k in keys if k in n["ENEMIES"]]
    if len(keys)<2:return
    catalog=n["ENEMIES"]
    front=max(keys,key=lambda k:catalog[k]["hp"])
    rear=max((k for k in keys if k!=front),key=lambda k:(catalog[k]["range"],catalog[k]["hover"]))
    fast=max(keys,key=lambda k:catalog[k]["speed"])
    idx=getattr(g,"mastery_formation",0);g.mastery_formation=idx+1
    wave=(front,rear,rear) if idx%2==0 else (front,fast,fast)
    g.banner_say("Reforços coordinats!" if n["loc"].LANG!="en" else "Coordinated reinforcements!")
    for k in wave[:room]:g.spawn_enemy(k)
