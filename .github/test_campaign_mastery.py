import os,sys,math,copy
from pathlib import Path
os.environ["SDL_VIDEODRIVER"]="dummy";os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import main as B
X=B.expansion
B.IMG=B.HeadlessImg()
g=B.Game(headless=True)
assert B.CAPSULES[0]["cost"]==("mel",300)
assert B.CAPSULES[2]["cost"]==("pollen",8)
assert B.CAPSULES[1]["cost"]==("pollen",40)
assert B.SHOP_SLOT_COST==90
assert B.STAGE_REWARD[0]==(390,3) and B.STAGE_REWARD[23]==(30000,80)
assert B.UPG_BASE=={"common":80,"rare":160,"legend":320}
assert g.upg_cost("honey")==80
assert B.balance.reward(B.STAGE_REWARD,39,True)[0]<B.STAGE_REWARD[39][0]
assert B.STAGES[30]["mastery"] and B.STAGES[39]["mastery"]
assert B.STAGES[39]["mult"]>B.STAGES[30]["mult"]
sv=g.sv;sv["owned"]["honey"]=15;sv["evo"]["honey"]=True
sv["mel"]=3000;sv["pollen"]=100
before=copy.deepcopy(sv)
assert g.set_mutation("honey","fer") is False and sv==before
d=B.evolution.permanent(B.BEE_BY_KEY["honey"],15,sv,B.MUTATIONS,B.EVO_MULT)
sv["mut"]["honey"]="fer"
assert d==B.evolution.permanent(B.BEE_BY_KEY["honey"],15,sv,B.MUTATIONS,B.EVO_MULT)
sv["mut"].clear()
sv["frag"]=100;assert X.gene(sv,"honey","shell")
assert X.research_gene(sv,"shell") and X.research_gene(sv,"shell")
assert math.isclose(X.enhance(sv,dict(d))["hp"],d["hp"]*1.40)
assert B.balance.loot(100000,39,True)<10000
# Alternate mythic routes are based on earned achievements, not elapsed time.
for key,(boss,land,rank,pol,frag,*_) in X.MYTHIC_TRIALS.items():
    save=B.default_save();save["owned"][key]=15;save["pollen"]=pol;save["frag"]=frag
    chapter,goal={"giant":(24,52),"killer":(28,64),"queen":(30,72)}[key]
    save["progress"]=chapter;save["conquest"][land]=rank
    assert not X.can_awaken(save,key,15,5)
    save["stars"]={str(i):3 for i in range(chapter)}
    assert X.can_awaken(save,key,15,5)
    assert X.awaken(save,key,15,5) and X.weight(save,key)==2
# Reinforcement scheduler runs against the real engine and respects the enemy cap.
g.start(30);g.mastery_clock=0.
before=len(g.enemies);B.balance.formation(g,1.,vars(B))
assert len(g.enemies)>before and len(g.enemies)<=g.stage["cap"]
g.start(0);before=len(g.enemies);B.balance.formation(g,100.,vars(B));assert len(g.enemies)==before
print("Mastery progression, original prices, mutation retirement, genes, optional mythics and formation rules verified.")

# All owned and undiscovered bees share the same order, without changing battle slots.
g=B.Game(headless=True)
g.sv["owned"]={b["key"]:1 for b in reversed(B.BEE_UNITS)}
g.sv["deck"]=["honey","leafcutter"]
order={"common":0,"rare":1,"legend":2,"mythic":3}
ranks=[order[X.rarity(g.sv,b["key"],b["rarity"])] for b in g.owned_bees()]
assert ranks==sorted(ranks)
assert g.sv["deck"]==["honey","leafcutter"]
g.sv["pollen"]=300;before=g.sv["mel"]
g.sv["shop"]["mel"]={"0":999,"1":999,"2":999}
for _ in range(10):g.buy_mel(2)
assert g.sv["pollen"]==0 and g.sv["mel"]==before+36000
g.buy_mel(2);assert g.sv["mel"]==before+36000 and g.sv["pollen"]==0
g.stage={"survival":True}
assert len(g.btn_surv_speeds)==5
for speed,rect in enumerate(g.btn_surv_speeds,1):
    assert g.click_battle_speed(rect.center) and g.speed==speed
g.toggle_speed();assert g.speed==1
g.set_battle_speed(5);assert g.survival_speed==5
g.stage={};g.set_battle_speed(5);assert g.speed==2
print("Rarity order, unlimited exchanges, and x5 survival controls verified.")
