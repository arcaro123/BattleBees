"""Independent Formicaria battle simulation and UI.
The first playable mission validates the faction handoff; later chapters extend MISSIONS.
No writes to the bee collection, currencies, items, or battle statistics.
"""
import math
from dataclasses import dataclass
import pygame
import empire_world
import empire_story
import ant_progression as P
import ant_roster
import ant_civilization as civilization
import empire_finale as finale
import ant_enemy_art

STATES=("ant_story","ant_battle","ant_result")
# cost, cooldown, speed, range, attack interval, radius, special
SPECS={
"worker":(35,2.3,72,16,.85,15,"basic"),
"guard":(85,4.5,43,17,1.15,21,"guard"),
"scout":(45,3.0,105,23,.8,14,"mark"),
"fire":(110,5.5,68,22,.95,17,"fire"),
"acid":(115,6.0,48,145,1.35,17,"acid"),
"shield":(145,7.5,35,20,1.5,25,"shield"),
"medic":(115,7.0,48,90,1.2,17,"heal"),
"royal":(225,11.0,40,28,1.5,29,"royal"),
}
SPECS.update(ant_roster.combat())
# enemy roster uses recognisable corrupted bee silhouettes with individual stats.
ENEMIES={
"corrupt_worker":("honey",120,13,64,18,1.1,16),
"corrupt_guard":("guard",340,18,36,19,1.4,22),
"corrupt_shooter":("orchid",140,16,43,130,1.65,17),
}
MISSIONS={
41:dict(hp=2800,enemy_hp=1850,food=180,reward=360,crystals=8,
        spawns=(("corrupt_worker",5,8),("corrupt_guard",30,23),("corrupt_shooter",55,24)),
        name=("El retorn a casa","The return home")),
}
ENEMIES.update(finale.ENEMIES)
MISSIONS.update(finale.missions())
LEFT,RIGHT=105,975
FLOOR=388
STEP=1/30
# Campaign-only tuning: health, damage, wave interval, base income, fortress health.
CAMPAIGN_BALANCE=(
 (1.12,1.10,.78,12.5,1.08), (1.20,1.15,.85,12.,1.05),
 (1.28,1.22,.75,12.,1.12), (1.28,1.20,.80,12.,1.12),
 (1.08,1.05,.94,12.8,1.04), (1.17,1.14,.91,12.6,1.08),
 (1.19,1.15,.90,12.6,1.09), (1.12,1.12,.94,12.8,1.10),
 (1.20,1.17,.90,12.6,1.), (1.12,1.10,.91,12.5,1.12),
 (1.30,1.25,.84,12.5,1.12), (1.32,1.26,.83,12.5,1.),
 (1.18,1.15,.90,12.5,1.14), (1.24,1.20,.90,12.6,1.12),
 (1.22,1.18,.88,12.5,1.18),
)
CAMPAIGN_BOSS_BONUS={45:(1.02,1.00),50:(1.08,1.04),53:(1.05,1.02),55:(1.22,1.12)}
SURVIVAL_GUARDIANS=("root_sentinel","corrupt_queen","seal_guardian","origin")
SURVIVAL_POOLS=(("corrupt_worker","corrupt_runner","corrupt_guard"),("root_worker","root_wisp","root_sentinel","corrupt_runner"),("amber_sentry","root_worker","root_wisp","cave_mender"),("root_sentinel","amber_sentry","cave_mender","corrupt_mystic","root_wisp"))

@dataclass(eq=False)
class Unit:
    key:str
    side:int
    x:float
    hp:float
    maxhp:float
    atk:float
    speed:float
    rng:float
    interval:float
    radius:int
    cd:float=0.
    skill_cd:float=0.
    mark:float=0.
    slow:float=0.
    flash:float=0.
    moving:bool=True
    lane:int=0
    attacks:int=0
    buff:float=0.
    lifetime:float=-1.
    summoned:bool=False

class Battle:
    def __init__(self,p,level,ants,challenge=False,survival=False):
        self.level=level;self.spec=dict(MISSIONS[level]);self.challenge=challenge;self.survival=survival;self.deck=tuple(p["deck"]);self.owned=dict(p["owned"])
        # Increasing pressure without changing the level-41 introduction.
        difficulty=max(0,level-42)
        self.enemy_scale=1+.09*difficulty;self.enemy_attack=1+.065*difficulty
        if difficulty:
            self.spec["spawns"]=tuple((k,max(2,t*(1-.055*difficulty)),max(4,interval*(1-.043*difficulty))) for k,t,interval in self.spec["spawns"])
            if self.spec.get("objective")!="defend":self.spec["enemy_hp"]*=1+.065*difficulty
        if level in (43,44,46):
            self.enemy_scale*=1.08;self.enemy_attack*=1.05
            self.spec["spawns"]=tuple((k,t,max(4,interval*.93)) for k,t,interval in self.spec["spawns"])
            if level in (43,44,46):self.spec["enemy_hp"]*=1.08
        if level==45:
            self.enemy_scale*=.96;self.enemy_attack*=.94
        if level in (50,53,55):
            # Final boss is the main obstacle; normal waves must not overwhelm the army.
            self.enemy_scale={50:1.15,53:1.65,55:1.80}[level];self.enemy_attack={50:1.10,53:1.45,55:1.55}[level]
            self.spec["spawns"]=tuple((k,t,max(4,interval*.95)) for k,t,interval in MISSIONS[level]["spawns"])
            self.spec["enemy_hp"]=MISSIONS[level]["enemy_hp"]*1.12
        self.base_income=13.
        if not survival:
            health,attack,wave,self.base_income,fort=CAMPAIGN_BALANCE[level-41]
            self.enemy_scale*=health;self.enemy_attack*=attack
            self.spec["spawns"]=tuple((k,max(1.5,t*.70),max(3.,interval*wave)) for k,t,interval in self.spec["spawns"])
            if level==41:
                self.spec["spawns"]=(("corrupt_worker",2.,5.8),("corrupt_guard",12.,15.),("corrupt_shooter",22.,19.))
            if self.spec.get("objective")!="defend":self.spec["enemy_hp"]*=fort
            else:
                # Defense already scales with campaign depth and timed assault
                # waves. Avoid multiplying wave pressure a second time.
                self.enemy_scale=(1+.09*difficulty)*1.04
                self.enemy_attack=(1+.065*difficulty)*1.02
                self.spec["spawns"]=tuple((k,max(2,t*(1-.055*difficulty)),max(4,interval*(1-.043*difficulty))) for k,t,interval in MISSIONS[level]["spawns"])
                self.base_income=13.
        if challenge:
            self.spec["spawns"]=tuple((k,t,max(4,interval*.8)) for k,t,interval in self.spec["spawns"])
            self.spec["enemy_hp"]*=1.35
            if self.spec.get("objective")=="defend":self.spec["goal"]+=45
        if survival:
            self.spec.update(hp=3100,enemy_hp=10**9,food=180,spawns=(),objective="survive",goal=0,name=("Supervivència infinita","Endless survival"))
            self.enemy_scale=self.enemy_attack=.65
        self.research=dict(p.get("research",{}));self.rooms=dict(p["rooms"]);self.ants=ants
        self.evo=dict(p.get("evo",{}));self.mut=dict(p.get("mut",{}));self.mythics=dict(p.get("mythics",{}));self.genes=dict(p.get("genes",{}));self.gene_levels=dict(p.get("gene_levels",{}));self.living=dict(p.get("living",{}).get("rooms",{}));self.items=P.selected_items(p);self.relics=P.relic_bonuses(p);self.skin=p.get("skin","earth");self.seen=set()
        self.maxhp=self.spec["hp"]*(1+.08*(self.rooms["fortress"]-1))*(1+.04*self.living.get("armory",0))*(1.10 if "walls" in self.items else 1.)*(1+self.relics.get("hp",0.))
        self.hp=self.maxhp;self.enemy_maxhp=self.enemy_hp=float(self.spec["enemy_hp"])
        self.wallet=1;self.food=min(self.maxfood,float(self.spec["food"])*(1+.05*(self.rooms.get("reserve",1)-1))+(150 if "provisions" in self.items else 0));self.time=0.;self.cds=[0.]*len(self.deck)
        self.units=[];self.timers=[v[1] for v in self.spec["spawns"]];self.kills=0;self.deployed=0
        self.rally_cd=0.;self.medic_cd=0.;self.resin_cd=0.;self.resin_flash=0.;self.rally=0.;self.pause=False;self.speed=1
        self.outcome=None;self.acc=0.;self.effects=[]
        self.objective=self.spec.get("objective","siege");self.goal=self.spec.get("goal",0)
        self.nodes=0;self.rescued=0;self.boss=None;self.boss_phase=0;self.boss_timer=0.;self.windup=0.
        self.wave_timer=18.;self.hazard=None;self.alliance_timer=15.;self.notice="";self.notice_t=0.
        self.events=[]
        self.survival_wave=4.;self.survival_next_boss=300.;self.survival_bosses=0
        self.survival_spawn_count=0;self.survival_stage=0
        self.visuals=[]
        self.progress_best=1.;self.progress_time=0.;self.siege_bonus=0.
    @property
    def cap(self):return (14 if self.survival else 10)+(self.rooms["nursery"]-1)//2
    @property
    def maxfood(self):return 300+90*(self.wallet-1)+35*(self.rooms["storage"]-1)
    @property
    def income(self):return (self.base_income+(4 if self.survival else 3.7)*(self.wallet-1)+.5*(self.rooms["storage"]-1)+.6*(self.rooms.get("logistics",1)-1))*(1+self.relics.get("income",0.))*(1+.05*self.research.get("economy",0))
    def deploy(self,index):
        if self.outcome is not None or self.pause or not 0<=index<len(self.deck):return False
        key=self.deck[index];cost,cd,speed,rng,interval,radius,skill=SPECS[key]
        if self.food<cost or self.cds[index]>0 or sum(u.side==0 and u.hp>0 for u in self.units)>=self.cap:return False
        lv=self.owned[key];d=self.ants[key];f=1+.1*(lv-1)
        hp=d[4]*f*(1+.08*self.research.get("armor",0));atk=d[5]*f*(1+.08*self.research.get("force",0))
        a,b,c=P.multipliers({"evo":self.evo,"mut":self.mut,"mythics":self.mythics,"genes":self.genes,"gene_levels":self.gene_levels},key)
        hp*=a*(1.08 if P.balanced({"deck":self.deck},self.ants) else 1.);atk*=b*(1+.03*self.living.get("training",0))*(1.10 if "pheromones" in self.items else 1.)*(1+self.relics.get("attack",0.));speed*=c*(1+.05*self.research.get("speed",0))
        rng*=1+.05*P.gene_level(vars(self),key,"senses");interval*=1-.03*P.gene_level(vars(self),key,"fiber")
        self.food-=cost;self.cds[index]=cd*(1-.025*(self.rooms["nursery"]-1))*(1-self.relics.get("cd",0.))*(1-.04*self.research.get("readiness",0))
        self.units.append(Unit(key,0,LEFT+65,hp,hp,atk,speed,rng,interval,radius,lane=self.deployed%3))
        self.visual("deploy",LEFT+65,self.deployed%3)
        self.deployed+=1;return True
    def expand_wallet(self):
        cost=70*self.wallet
        if self.pause or self.outcome is not None or self.wallet>=6 or self.food<cost:return False
        self.food-=cost;self.wallet+=1;return True
    def command(self):
        if self.pause or self.outcome is not None or self.rally_cd>0:return False
        self.rally=6.+.4*(self.rooms.get("signal",1)-1);self.rally_cd=32.-(self.rooms.get("rally_cd",1)-1);return True
    def resin(self):
        if self.pause or self.outcome is not None or self.resin_cd>0:return False
        targets=[u for u in self.units if u.side==1 and u.hp>0]
        if not targets:return False
        self.resin_cd=30.;self.resin_flash=.65
        for u in targets:
            u.slow=max(u.slow,2.4)
            # Modest control ability; no direct damage or new economy changes.
            self.effects.append((u.x,u.lane,.22,0))
        return True
    def heal(self):
        if self.pause or self.outcome is not None or self.medic_cd>0:return False
        allies=[u for u in self.units if u.side==0 and 0<u.hp<u.maxhp]
        if not allies:return False
        for u in allies:u.hp=min(u.maxhp,u.hp+u.maxhp*(.18+.015*(self.rooms.get("infirmary",1)-1))*(1+.1*self.research.get("support",0)))
        self.medic_cd=38.-(self.rooms.get("heal_cd",1)-1);return True
    def spawn_enemy(self,key):
        self.seen.add(key)
        _,hp,atk,speed,rng,interval,radius=ENEMIES[key]
        if key=="origin" and not self.survival:hp*=1.18*self.enemy_scale;atk*=1.05*self.enemy_attack
        else:
            hp*=self.enemy_scale;atk*=self.enemy_attack
            if key=="corrupt_queen":hp*=1.35
        if key=="corrupt_queen" and not self.survival and self.level==45:hp*=.95;atk*=.97
        if not self.survival and self.level in CAMPAIGN_BOSS_BONUS and key==finale.BOSSES[self.level][0]:
            h,a=CAMPAIGN_BOSS_BONUS[self.level];hp*=h;atk*=a
        if self.challenge:hp*=1.35;atk*=1.22
        u=Unit(key,1,RIGHT-65,hp,hp,atk,speed,rng,interval,radius,lane=len(self.units)%3)
        self.units.append(u);return u
    def hit(self,u,t,amount):
        if t.hp<=0:return
        if t.mark>0:amount*=1.12
        if t.side==1 and t.key=="amber_sentry" and t.mark<=0:amount*=.80
        if u.side==0 and t.side==1 and self.siege_bonus>0:amount*=1+self.siege_bonus
        if t is self.boss and self.windup>0 and self.boss_phase>=3:amount*=.85
        if t.side==0 and any(a.side==0 and a.key=="shield" and a.hp>0 and a is not t and 0<=a.x-t.x<=100 for a in self.units):amount*=.8
        if t.side==0:
            if t.key=="guard":amount*=.88
            elif t.key=="carpenter":amount*=.82
            elif t.key=="obsidian":amount*=.78
            elif t.key=="mason" and t.skill_cd<=0:
                amount*=.60;t.skill_cd=6.
            for protector in self.units:
                if protector.side==0 and protector.key=="obsidian" and protector.hp>0 and protector is not t:
                    protected=sorted((a for a in self.units if a.side==0 and a is not protector and a.hp>0 and abs(a.x-protector.x)<=110),key=lambda a:(abs(a.x-protector.x),a.lane))[:2]
                    if t in protected:amount*=.85;break
        if t.side==0:amount*=1-.03*P.gene_level(vars(self),t.key,"resin")
        dealt=min(t.hp,amount)
        t.hp=max(0.,t.hp-amount);t.flash=.12
        if u.side==0 and u.hp>0:u.hp=min(u.maxhp,u.hp+dealt*.02*P.gene_level(vars(self),u.key,"sap"))
        self.effects.append((t.x,t.lane,.22,u.side))
        if len(self.effects)>96:del self.effects[:-96]
        if t.hp<=0 and t.side==1:
            self.kills+=1;self.food=min(self.maxfood,self.food+(15 if self.survival else 14)*(1+.08*(self.rooms.get("loot",1)-1)))
            if self.objective=="rescue" and t.key=="corrupt_worker":self.rescued+=1
    def visual(self,kind,x,y=0,target=None):
        self.visuals.append((kind,x,y,x if target is None else target,.40))
        if len(self.visuals)>64:del self.visuals[:-64]
    def attack(self,u,t):
        skill=SPECS[u.key][-1] if u.side==0 and u.key in SPECS else "basic"
        u.attacks+=1
        damage=u.atk*(1.22 if u.side==0 and self.rally>0 else 1.)*(1.18 if u.buff>0 else 1.)
        if skill=="trapjaw" and u.attacks%3==0:damage*=1.75
        if skill in ("guard","shield","carpenter","mason","obsidian") and self.objective not in ("survive","defend") and t is None:damage*=1.30
        if t is None:
            if u.side==0:
                if self.objective in ("defend","survive"):return
                damage*=1+self.siege_bonus
                if self.objective=="boss" and (self.boss is None or self.boss.hp>0):self.enemy_hp=max(1.,self.enemy_hp-damage)
                else:self.enemy_hp=max(0.,self.enemy_hp-damage)
            else:self.hp=max(0.,self.hp-damage)
            return
        if u.rng>=100:self.visual("acid" if skill in ("acid","amber","weave") else "shot",u.x,u.lane,t.x)
        elif skill in ("fire","royal","cleave"):self.visual("sweep",t.x,t.lane)
        if skill=="hunter" and t.mark>0:damage*=1.35
        self.hit(u,t,damage)
        if skill=="amber":
            t.slow=max(t.slow,2.5)
            nearby=sorted((a for a in self.units if a.side!=u.side and a is not t and a.hp>0 and abs(a.x-t.x)<=90),key=lambda a:abs(a.x-t.x))[:2]
            for a in nearby:a.slow=max(a.slow,2.5)
        elif skill=="mark":t.mark=4.
        elif skill=="acid" or u.key=="root_wisp":t.slow=2.
        elif skill=="weave":t.slow=max(t.slow,3.)
        elif skill in ("fire","royal","cleave","crystal"):
            radius=120 if skill=="crystal" else 70 if skill=="cleave" else 55
            count=1 if skill=="crystal" else 3 if skill=="cleave" else 2
            other=sorted((a for a in self.units if a.side!=u.side and a is not t and a.hp>0 and abs(a.x-t.x)<=radius and (skill!="crystal" or a.x>=t.x)),key=lambda a:abs(a.x-t.x))[:count]
            for a in other:self.hit(u,a,damage*(.65 if skill=="crystal" else .45))
    def announce(self,code):
        self.notice=code;self.notice_t=3.;self.events.append("warn")
        if len(self.events)>12:self.events=self.events[-12:]
    def update_objective(self,dt):
        self.notice_t=max(0.,self.notice_t-dt)
        if self.objective in ("siege","nodes") and self.goal:
            reached=min(self.goal,int((1-self.enemy_hp/self.enemy_maxhp)*self.goal+1e-8))
            if reached>self.nodes:
                self.nodes=reached;self.announce("node")
                if self.enemy_hp>0 and sum(u.side==1 for u in self.units)<8:self.spawn_enemy("corrupt_guard" if self.level<=45 else "root_sentinel")
        if self.objective in ("siege","nodes","roots","alliance","boss"):
            remaining=self.enemy_hp/self.enemy_maxhp
            if self.objective=="boss":
                remaining=.5*remaining+.5*(self.boss.hp/self.boss.maxhp if self.boss else 1.)
            if remaining<self.progress_best-.015:
                self.progress_best=remaining;self.progress_time=self.time
            stalled=max(0.,self.time-self.progress_time-80.)
            # Long sieges accelerate gradually, even if a small amount of damage was dealt recently.
            sustained=max(0.,self.time-180.)/420.
            self.siege_bonus=min(.85,stalled/165.+min(.45,sustained))
            if self.siege_bonus>0 and self.time-self.progress_time-dt<=80.:self.announce("pressure")
        if self.objective=="roots":
            self.wave_timer-=dt
            if self.hazard is not None:
                x,left=self.hazard;left-=dt
                if left<=0:
                    for u in self.units:
                        if u.side==0 and abs(u.x-x)<=75:u.slow=max(u.slow,3.)
                    self.hazard=None;self.events.append("impact")
                else:self.hazard=(x,left)
            elif self.wave_timer<=0:
                allies=[u for u in self.units if u.side==0 and u.hp>0]
                x=max((u.x for u in allies),default=540)
                self.hazard=(max(220,min(860,x)),1.6);self.wave_timer=18.;self.announce("root")
        # From level 46, Meruem sends independent imperial reinforcements.
        if self.level>=46:
            self.alliance_timer-=dt
            if self.alliance_timer<=0:
                self.alliance_timer=40.
                if sum(u.side==0 and u.hp>0 for u in self.units)<self.cap:
                    self.units.append(Unit("crystal",0,LEFT+65,270,270,28,78,105,1.3,18,lane=1))
                    self.announce("alliance")
        if self.level not in finale.BOSSES:return
        key,phases,arrival=finale.BOSSES[self.level]
        if self.boss is None:
            if self.time>=arrival or self.enemy_hp<=1:
                self.boss=self.spawn_enemy(key);self.boss_phase=1;self.boss_timer=8.
                self.announce("boss")
            return
        b=self.boss
        if b.hp<=0:return
        phase=min(phases,1+int((1-b.hp/b.maxhp)*phases))
        if phase>self.boss_phase:
            self.boss_phase=phase
            self.boss_timer=min(self.boss_timer,3.)
            self.announce("phase")
        if self.windup>0:
            self.windup=max(0.,self.windup-dt)
            if self.windup>0:return
            if self.level==55 and phase in (2,4):
                for ally in self.units:
                    if ally.side==1 and ally is not b and ally.hp>0:ally.buff=max(ally.buff,5.)
                if phase==4:
                    for u in sorted((a for a in self.units if a.side==0 and a.hp>0 and abs(a.x-b.x)<=150),key=lambda a:abs(a.x-b.x))[:4]:
                        self.hit(b,u,b.atk*.85);u.slow=max(u.slow,2.)
            elif self.level==53 and phase==2:
                for ally in self.units:
                    if ally.side==1 and ally is not b and ally.hp>0:ally.buff=max(ally.buff,5.)
            elif self.level==45 and phase%2==1 or self.level==50 and phase in (2,4):
                enemy="corrupt_worker" if self.level==45 else "root_worker"
                for i in range(min(phase+1,max(0,9-sum(u.side==1 and u.hp>0 for u in self.units)))):
                    a=self.spawn_enemy(enemy);a.x=min(RIGHT-40,b.x+b.radius+a.radius+8+i*12)
            else:
                radius=155 if self.level==50 and phase==5 else 125
                for u in sorted((u for u in self.units if u.side==0 and u.hp>0 and abs(u.x-b.x)<=radius),key=lambda u:abs(u.x-b.x))[:5 if phase==5 else 4]:
                    self.hit(b,u,b.atk*(.8+.12*phase));u.slow=max(u.slow,3. if self.level==50 and phase==3 else 1.4)
            self.events.append("impact");self.boss_timer=max(5.,11.-phase)
        else:
            self.boss_timer-=dt
            if self.boss_timer<=0:
                self.windup=1.5;self.announce("special")

    def update_survival(self,dt):
        self.notice_t=max(0.,self.notice_t-dt)
        overtime=max(0.,self.time-1200.)
        self.enemy_scale=.65+.003*self.time+.22*self.survival_bosses+.006*overtime
        self.enemy_attack=.65+.002*self.time+.15*self.survival_bosses+.004*overtime
        stage=min(3,int(self.time//180))
        if stage>self.survival_stage:
            self.survival_stage=stage;self.announce("wave")
        if self.boss is not None and self.boss.hp<=0:
            self.survival_bosses+=1;self.boss=None;self.windup=0.
            self.survival_next_boss=max(self.time+90,300*(self.survival_bosses+1))
            self.announce("guardian_clear")
        if self.boss is None and self.time>=self.survival_next_boss:
            key=SURVIVAL_GUARDIANS[self.survival_bosses%len(SURVIVAL_GUARDIANS)]
            self.boss=self.spawn_enemy(key);self.boss_phase=1
            self.boss.hp=self.boss.maxhp=(2600+1900*self.survival_bosses)*(1+self.time/900)*(1+overtime/850)
            self.boss.atk*=1.35;self.boss.radius=max(28,self.boss.radius)
            self.boss_timer=10.;self.windup=0.
            self.announce("boss")
        elif self.boss is not None:
            b=self.boss;phase=min(3,1+int((1-b.hp/b.maxhp)*3))
            if phase>self.boss_phase:self.boss_phase=phase;self.announce("phase")
            if self.windup>0:
                self.windup=max(0.,self.windup-dt)
                if self.windup<=0:
                    targets=sorted((u for u in self.units if u.side==0 and u.hp>0 and abs(u.x-b.x)<=125),key=lambda u:abs(u.x-b.x))[:3]
                    for u in targets:self.hit(b,u,b.atk*.55);u.slow=max(u.slow,1.5)
                    self.visual("sweep",b.x,b.lane);self.boss_timer=max(6.,12.-phase)
            else:
                self.boss_timer-=dt
                if self.boss_timer<=0:self.windup=1.5;self.announce("special")
        self.survival_wave-=dt
        if self.survival_wave<=0 and sum(u.side==1 and u.hp>0 for u in self.units)<min(22,6+int(self.time//180)+int(overtime//120)):
            pool=SURVIVAL_POOLS[self.survival_stage]
            self.spawn_enemy(pool[self.survival_spawn_count%len(pool)])
            self.survival_spawn_count+=1
            self.survival_wave=max(1.05, max(1.7,6.-self.time/240-.25*self.survival_bosses)-overtime/700)
    def step(self,dt):
        if self.outcome is not None or self.pause:return
        self.time+=dt;self.food=min(self.maxfood,self.food+self.income*dt)
        self.hp=min(self.maxhp,self.hp+self.maxhp*.0002*(self.rooms.get("repair",1)-1)*dt)
        self.cds=[max(0.,c-dt) for c in self.cds]
        self.rally=max(0.,self.rally-dt);self.rally_cd=max(0.,self.rally_cd-dt);self.medic_cd=max(0.,self.medic_cd-dt);self.resin_cd=max(0.,self.resin_cd-dt);self.resin_flash=max(0.,self.resin_flash-dt)
        self.effects=[(x,l,t-dt,s) for x,l,t,s in self.effects if t>dt]
        self.visuals=[(k,x,l,y,t-dt) for k,x,l,y,t in self.visuals if t>dt]
        for j,(key,start,interval) in enumerate(self.spec["spawns"]):
            if self.time>=self.timers[j] and sum(a.side==1 and a.hp>0 for a in self.units)<9:
                self.spawn_enemy(key)
                # Relieve prolonged campaign stalemates without altering early waves or defense.
                relief=1.+min(.9,max(0.,self.time-180.)/260.) if self.objective in ("siege","nodes","roots","alliance","boss") else 1.
                self.timers[j]=self.time+interval*relief
        if self.survival:self.update_survival(dt)
        else:self.update_objective(dt)
        for u in tuple(self.units):
            if u.hp<=0:continue
            u.cd=max(0.,u.cd-dt);u.skill_cd=max(0.,u.skill_cd-dt)
            u.mark=max(0.,u.mark-dt);u.slow=max(0.,u.slow-dt);u.flash=max(0.,u.flash-dt);u.buff=max(0.,u.buff-dt)
            if u.summoned:
                u.lifetime-=dt
                if u.lifetime<=0:u.hp=0;continue
            if not self.survival and self.level>=44 and u.side==1 and u.key in ("corrupt_mystic","root_sentinel","amber_sentry") and u.skill_cd<=0:
                # Nearby allies receive a short, limited formation bonus.
                nearby=sorted((a for a in self.units if a.side==1 and a is not u and a.hp>0 and abs(a.x-u.x)<105 and a.buff<=0),key=lambda a:abs(a.x-u.x))[:2]
                for a in nearby:a.buff=3.
                if nearby:u.skill_cd=14.
            if u.side==1 and u.key=="cave_mender" and u.skill_cd<=0:
                wounded=sorted((a for a in self.units if a.side==1 and a is not u and 0<a.hp<a.maxhp and abs(a.x-u.x)<=140),key=lambda a:a.hp/a.maxhp)[:2]
                for a in wounded:a.hp=min(a.maxhp,a.hp+a.maxhp*(.025 if a is self.boss else .045))
                if wounded:u.skill_cd=6.
            if u.side==0 and u.key=="harvester" and u.skill_cd<=0:
                self.food=min(self.maxfood,self.food+9);u.skill_cd=7.
            if u.side==0 and u.key=="legionary" and u.skill_cd<=0:
                allies=sorted((a for a in self.units if a.side==0 and a is not u and a.hp>0 and abs(a.x-u.x)<=140),key=lambda a:(a.buff>0,-a.atk/max(.1,a.interval),abs(a.x-u.x)))[:2]
                for a in allies:a.buff=max(a.buff,4.)
                if allies:u.skill_cd=6.
            if u.side==0 and u.key=="queen" and u.skill_cd<=0:
                room=self.cap-sum(a.side==0 and a.hp>0 for a in self.units)
                active=sum(a.side==0 and a.summoned and a.hp>0 for a in self.units)
                for j in range(max(0,min(2-active,room))):
                    hp=90+.12*u.maxhp
                    self.units.append(Unit("worker",0,max(LEFT+40,u.x-30-j*12),hp,hp,u.atk*.32,72,16,.85,15,lane=j,lifetime=12.,summoned=True))
                u.skill_cd=16.
            if u.side==0 and u.key in ("medic","fungus") and u.skill_cd<=0:
                targets=sorted((a for a in self.units if a.side==0 and a is not u and 0<a.hp<a.maxhp and abs(a.x-u.x)<=140),key=lambda a:(a.hp/a.maxhp,-(a.maxhp-a.hp)))[:2]
                if targets:
                    for a in targets:
                        a.hp=min(a.maxhp,a.hp+a.maxhp*(.07 if u.key=="fungus" else .09)*(1+.1*self.research.get("support",0)))
                        self.visual("heal",a.x,a.lane)
                    if u.key=="fungus":self.food=min(self.maxfood,self.food+6)
                    u.skill_cd=4.5 if u.key=="fungus" else 3.5
            dir=1 if u.side==0 else -1
            targets=[a for a in self.units if a.side!=u.side and a.hp>0]
            target=min(targets,key=lambda a:abs(a.x-u.x),default=None)
            if u.side==0 and u.rng>=100:
                healers=[a for a in targets if a.key=="cave_mender" and abs(a.x-u.x)-a.radius-u.radius<=u.rng]
                if healers:target=min(healers,key=lambda a:abs(a.x-u.x))
            end=target.x if target else RIGHT if u.side==0 else LEFT
            gap=abs(end-u.x)-u.radius-(target.radius if target else 39)
            if gap<=u.rng:
                u.moving=False
                if u.cd<=0:u.cd=u.interval;self.attack(u,target)
            else:
                u.moving=True
                dx=min(max(0.,gap-u.rng),u.speed*dt*(.65 if u.slow>0 else 1.))
                u.x+=math.copysign(dx,end-u.x)
                u.x=max(LEFT+40,min(RIGHT-40,u.x))
        self.units=[u for u in self.units if u.hp>0]
        if self.hp<=0:self.outcome=False
        elif self.objective=="defend":
            if self.time>=self.goal:self.outcome=True
        elif self.objective=="rescue":
            if self.rescued>=self.goal:self.outcome=True
        elif self.enemy_hp<=0 and (self.objective!="boss" or self.boss is not None and self.boss.hp<=0):self.outcome=True
    def advance(self,dt):
        if self.pause or self.outcome is not None:return
        self.acc+=min(.25,max(0.,dt))*self.speed
        while self.acc>=STEP and self.outcome is None:
            self.step(STEP);self.acc-=STEP

def start(g,level,empire):
    p=empire.profile(g)
    if g.state=="ant_battle" or g.sv["empire"]["faction"]!="ants" or level not in MISSIONS or level>41+p["progress"] or not p["deck"]:return False
    g.ant_battle=Battle(p,level,empire.ANTS);P.consume_items(p,g.ant_battle.items);g.save();g._go("ant_battle");return True

def begin_survival(g,empire):
    p=empire.profile(g)
    if g.state=="ant_battle" or g.sv["empire"]["faction"]!="ants" or p["progress"]<3 or not p["deck"]:return False
    g.ant_battle=Battle(p,47,empire.ANTS,survival=True);P.consume_items(p,g.ant_battle.items);g.save();g._go("ant_battle");return True

def begin_challenge(g,level,empire):
    p=empire.profile(g)
    if g.state=="ant_battle" or g.sv["empire"]["faction"]!="ants" or p["progress"]<10 or level not in (43,49,50):return False
    g.ant_battle=Battle(p,level,empire.ANTS,True);P.consume_items(p,g.ant_battle.items);g.save();g._go("ant_battle");return True

def begin(g,level,empire):
    p=empire.profile(g)
    if g.state in ("ant_story","ant_battle") or level not in MISSIONS or level>41+p["progress"] or g.sv["empire"]["faction"]!="ants":return False
    return story(g,level,"before",lambda:start(g,level,empire))

def story(g,level,phase,after):
    if phase=="before":
        p=g.sv["empire"]["ants"]
        seen=max(p.get("story_seen_before",0),level-40)
        if seen!=p.get("story_seen_before",0):
            p["story_seen_before"]=seen;g.save()
    lines,speakers=empire_story.scene(level,phase,g.sv["opts"].get("language")=="en")
    g.ant_story=dict(lines=lines,speakers=speakers,index=0,t=0.,after=after,level=level)
    g._go("ant_story");return True

def replay_sequence(p):
    # Only the prologue, completed missions, and the actually unlocked intro.
    progress=max(0,min(len(MISSIONS),p.get("progress",0)))
    scenes=[(41,"prologue")]
    for level in sorted(MISSIONS):
        if level-40<=progress:scenes.extend(((level,"before"),(level,"after")))
    if progress<len(MISSIONS) and p.get("story_seen_before",0)>=progress+1:
        scenes.append((41+progress,"before"))
    colony=p.get("civilization")
    if civilization.unlocked(p) and isinstance(colony,dict):
        scenes.extend((55,"civil:"+str(i)) for i in colony.get("milestones",[]) if isinstance(i,int) and 0<=i<len(civilization.MILESTONES))
    return scenes

def begin_replay(g,empire):
    if g.state not in ("ant_base","ant_title","ant_civilization"):return False
    g.ant_replay_return=g.state
    g.ant_replay_queue=replay_sequence(empire.profile(g))
    replay_scene(g,0);return True

def end_replay(g):
    g.ant_story=None;g.ant_replay_queue=[]
    g._go(getattr(g,"ant_replay_return","ant_base"))

def replay_scene(g,position):
    queue=getattr(g,"ant_replay_queue",[])
    if position>=len(queue):end_replay(g);return
    position=max(0,position);level,phase=queue[position]
    english=g.sv["opts"].get("language")=="en"
    if phase=="prologue":
        import campaign_bridge as bridge
        lines=[row[3 if english else 2] for row in bridge.PROLOGUE]
        speakers=["Narrator" if english else "Narrador","Scarlet Queen" if english else "Reina Escarlata","Narrator" if english else "Narrador","Meruem","Meruem"]
    elif phase.startswith("civil:"):
        m=civilization.MILESTONES[int(phase.split(":")[1])];lines=[m[4 if english else 3]];speakers=[m[2]]
    else:lines,speakers=empire_story.scene(level,phase,english)
    g.ant_story=dict(lines=lines,speakers=speakers,index=0,t=0.,level=level,
        after=lambda:replay_scene(g,position+1),replay=True,position=position,paused=False,phase=phase)
    g._go("ant_story")

def replay_previous(g):
    d=getattr(g,"ant_story",None)
    if not d or not d.get("replay"):return
    if d["index"]>0:d["index"]-=1;d["t"]=0.
    else:replay_scene(g,d["position"]-1)

def toggle_replay(g):
    d=getattr(g,"ant_story",None)
    if d and d.get("replay"):d["paused"]=not d["paused"]

def next_line(g,skip=False):
    d=getattr(g,"ant_story",None)
    if not d:return
    if not skip and d["t"]*36<len(d["lines"][d["index"]]):d["t"]=100.;return
    d["index"]+=1
    if skip or d["index"]>=len(d["lines"]):
        g.ant_story=None;d["after"]()
    else:d["t"]=0.

def finish(g,empire):
    b=g.ant_battle
    if getattr(b,"recorded",False) or b.outcome is None:return
    b.recorded=True;p=empire.profile(g)
    if b.survival:
        b.reward,b.crystals=P.record_survival(p,b);b.first=False
        g.save();g._go("ant_result");return
    stats=p["stats"];stats["wins" if b.outcome else "losses"]+=1;stats["kills"]+=b.kills
    first=b.outcome and not b.challenge and p["progress"]==b.level-41
    reward=b.spec["reward"] if first else b.spec["reward"]//3 if b.outcome else min(60,b.kills*5)
    crystals=b.spec["crystals"] if first else 0
    if b.challenge and b.outcome:
        key=str(b.level)
        if key not in p["challenges"]:
            p["challenges"].append(key);reward=b.spec["reward"];crystals=b.spec["crystals"]
        else:reward=b.spec["reward"]//2
    if b.outcome:reward=int(reward*(1+.05*(b.rooms.get("victory",1)-1)))
    p["food"]+=reward;p["crystals"]+=crystals
    P.record_battle(p,b)
    if first:
        p["progress"]=min(max(MISSIONS)-40,p["progress"]+1)
        if civilization.unlocked(p) and not isinstance(p.get("civilization"),dict):p["civilization"]=civilization.defaults()
    b.reward=reward;b.crystals=crystals;b.first=first
    g.save();g._go("ant_result")
def tick(g,dt,empire):
    if g.state=="ant_story" and getattr(g,"ant_story",None):
        d=g.ant_story
        if not d.get("paused",False):d["t"]+=dt
        if d.get("replay") and not d.get("paused") and d["t"]>=max(3.,len(d["lines"][d["index"]])/36.+2.4):
            next_line(g)
    elif g.state=="ant_battle" and getattr(g,"ant_battle",None):
        g.ant_battle.advance(dt)
        if g.ant_battle.outcome is not None:finish(g,empire)
def back(g,empire):
    if g.state=="ant_story":
        if (getattr(g,"ant_story",None) or {}).get("replay"):end_replay(g)
        else:next_line(g,True)
    elif g.state=="ant_battle" and getattr(g,"ant_battle",None):g.ant_battle.pause=not g.ant_battle.pause
    else:proceed(g,empire)
def key(g,k,empire):
    if g.state=="ant_story":
        if k in (pygame.K_SPACE,pygame.K_RETURN,pygame.K_RIGHT):next_line(g)
        elif k==pygame.K_ESCAPE:
            if (getattr(g,"ant_story",None) or {}).get("replay"):end_replay(g)
            else:next_line(g,True)
        elif k==pygame.K_LEFT:replay_previous(g)
        elif k in (pygame.K_p,pygame.K_PAUSE):toggle_replay(g)
    elif g.state=="ant_battle":
        b=getattr(g,"ant_battle",None)
        if b is None:return
        if k in (pygame.K_ESCAPE,pygame.K_p,pygame.K_PAUSE):b.pause=not b.pause
        elif not b.pause:
            if pygame.K_1<=k<=pygame.K_6:b.deploy(k-pygame.K_1)
            elif k==pygame.K_w:b.expand_wallet()
            elif k==pygame.K_q:b.command()
            elif k==pygame.K_e:b.heal()
            elif k==pygame.K_SPACE:b.resin()
            elif k==pygame.K_TAB:b.speed=b.speed%(5 if b.survival else 2)+1
    elif k==pygame.K_ESCAPE:proceed(g,empire)
def proceed(g,empire):
    b=g.ant_battle
    if b.survival:g._go("ant_campaign");return
    if b.outcome and b.first:story(g,b.level,"after",lambda:g._go("ant_campaign"))
    else:g._go("ant_challenges" if b.challenge else "ant_campaign")

_CACHE={}
def surface(n,key,i):
    ix=i%8
    if key in SPECS:return empire_world.menu_ant(key)[ix]
    if key=="allied_bee":return n["IMG"]["ally_honey"][ix%len(n["IMG"]["ally_honey"])]
    return ant_enemy_art.frame(key,ix)
# Rendering-only magnification. Keep the physics radius, reach and speed unchanged.
_VISUAL_SCALE_CACHE={}
def unit_visual_scale(u,boss=False):
    if boss:return 1.25
    if u.side==1:return 1.65
    if P.RARITY.get(u.key)=="legend" or u.key in ("guard","shield","carpenter","mason","obsidian"):return 1.45
    return 1.65 if u.radius<=17 else 1.55

def magnify_sprite(im,factor):
    # Nearest-neighbor scaling preserves hard pixel edges. Bounded cache avoids
    # repeated transformations during accelerated battles.
    w,h=im.get_size()
    size=(max(1,round(w*factor)),max(1,round(h*factor)))
    key=(id(im),size)
    entry=_VISUAL_SCALE_CACHE.get(key)
    if entry is not None and entry[0] is im:return entry[1]
    result=pygame.transform.scale(im,size)
    if len(_VISUAL_SCALE_CACHE)>=2048:_VISUAL_SCALE_CACHE.clear()
    _VISUAL_SCALE_CACHE[key]=(im,result)
    return result

_TRIM_CACHE={}
def trim_sprite(im):
    # Transparent atlas margins must not determine apparent size or ground contact.
    k=id(im);entry=_TRIM_CACHE.get(k)
    if entry is not None and entry[0] is im:return entry[1]
    rect=im.get_bounding_rect(min_alpha=12)
    out=im.subsurface(rect).copy() if rect.width and rect.height else im
    if len(_TRIM_CACHE)>=1024:_TRIM_CACHE.clear()
    _TRIM_CACHE[k]=(im,out);return out

def draw(g,n,empire):
    screen=n["screen"];txt=n["txt"];tf=n["txt_fit"];F=n["FONT"];S=n["FONT_S"];M=n["FONT_M"];B=n["FONT_B"]
    L=lambda ca,en:en if g.sv["opts"].get("language")=="en" else ca
    gold=(241,199,116);fg=(239,229,212)
    def btn(r,ca,en,fn,ok=True):g.ui_button(pygame.Rect(*r),L(ca,en),fn,ok,S)
    def bar(x,y,w,h,frac,c):
        pygame.draw.rect(screen,(32,24,29),(x,y,w,h));pygame.draw.rect(screen,c,(x,y,int(w*max(0.,min(1.,frac))),h));pygame.draw.rect(screen,(112,87,68),(x,y,w,h),1)
    b=getattr(g,"ant_battle",None)
    if g.state=="ant_story":
        d=getattr(g,"ant_story",None)
        screen.fill((34,26,30))
        if d is None:return
        screen.blit(finale.scenery(d["level"]),(0,0))
        import campaign_bridge as bridge
        chapter=L("Pròleg","Prologue") if d.get("phase")=="prologue" else f"{d['level']-40}. "+L(*MISSIONS[d["level"]]["name"])
        if d.get("phase","").startswith("civil:"):
            chapter=L(*civilization.MILESTONES[int(d["phase"].split(":")[1])][:2])
        if d.get("replay"):
            chapter=L("Història","Story")+f" · {d['position']+1}/{len(g.ant_replay_queue)} · "+chapter
        bridge.dialogue_cinema(g,n,d["lines"],d["speakers"],d["index"],d["t"],False,chapter,lambda:next_line(g),lambda:next_line(g,True),True)
        if d.get("replay"):
            btn((365,484,112,36),"Anterior","Previous",lambda:replay_previous(g))
            btn((484,484,112,36),"Reprèn" if d["paused"] else "Pausa","Resume" if d["paused"] else "Pause",lambda:toggle_replay(g))
            btn((603,484,112,36),"Surt","Exit",lambda:end_replay(g))
        return
    if b is None:screen.fill((28,27,29));btn((20,490,110,40),"Torna","Back",lambda:g._go("ant_campaign"));return
    # Surface battlefield: distinct colony UI, no bee resources or abilities.
    if b.level<=42 and not b.survival:
        bg="bg_meadow" if b.level==41 else "bg_farm"
        screen.blit(n["IMG"][bg+"_sky"],(0,0))
        for i in range(3):
            cloud=n["IMG"]["cloud_%d"%i]
            screen.blit(cloud,(int((g.anim*(6+i*4)+i*420)%(1080+380))-190,26+i*46))
        for layer in ("mid","ground"):screen.blit(n["IMG"][bg+"_"+layer],(0,0))
    else:screen.blit(finale.scenery(b.level),(0,0))
    im=n["fit"](trim_sprite(n["IMG"]["base_empire_"+str(P.SKINS.get(b.skin,P.SKINS["earth"])[2])]),150,190)
    if 41<=b.level<=45 and not b.survival:
        enemy=n["fit"](n["IMG"]["base_hive"],160,195)
        if b.level>=43:enemy=n["fit"](finale.citadel(b.level),165,205)
    else:enemy=n["fit"](finale.citadel(b.level),160,205)
    for x,img,hp,mx,col in ((LEFT,im,b.hp,b.maxhp,(97,188,126)),(RIGHT,enemy,b.enemy_hp,b.enemy_maxhp,(194,78,66))):
        img=trim_sprite(img)
        r=img.get_rect(midbottom=(x,FLOOR+10))
        sh=n["shadow_img"](max(28,img.get_width()*3//4));screen.blit(sh,sh.get_rect(center=(x,FLOOR+9)))
        screen.blit(img,r)
        if x==RIGHT and b.survival:
            txt(L("Caps","Bosses")+f": {b.survival_bosses}",x,r.top-16,S,fg,center=True);continue
        bar(x-54,r.top-18,108,12,hp/mx,col)
        txt(f"{int(hp)}/{int(mx)}",x,r.top-31,S,fg,center=True)
    for u in sorted(b.units,key=lambda a:a.lane):
        i=int(g.anim*10)%6 if u.moving else 7 if u.cd>u.interval*.90 else 6 if u.cd>u.interval*.75 else 0
        im=empire_world.menu_ant(u.key,b.evo.get(u.key,False),b.mut.get(u.key))[i] if u.side==0 and u.key in SPECS else surface(n,u.key,i)
        approved_enemy=u.side==1 and ant_enemy_art.has_approved(u.key)
        if u.side==1 and u.key in ant_enemy_art.DESIGNS:
            if u.flash>0:i=12+int(g.anim*22)%3
            elif approved_enemy and not u.moving:
                if u.cd>u.interval*.90:i=6
                elif u.cd>u.interval*.75:i=7
                elif 0<u.cd<u.interval*.15:i=15
                else:i=8+int(g.anim*5)%4
            elif not u.moving and i not in (6,7):i=8+int(g.anim*5)%4
            im=ant_enemy_art.frame(u.key,i,b.boss_phase if u is b.boss else 1)
        if u is b.boss:
            if u.key in ant_enemy_art.DESIGNS:im=ant_enemy_art.boss_frame(u.key,i,b.boss_phase)
            else:im=finale.boss_frame(u.key,i,b.boss_phase,im)
        if u is not b.boss:
            # Start from the old presentation size; magnify only the sprite.
            size=max(40,min(112,int(u.radius*2.9)))
            im=n["fit"](im if approved_enemy else trim_sprite(im),size,int(size*.82))
        im=magnify_sprite(im if approved_enemy else trim_sprite(im),unit_visual_scale(u,u is b.boss))
        y=FLOOR+u.lane*8
        if u.flash>0:
            im=im.copy();im.fill((65,45,65,0),special_flags=pygame.BLEND_RGBA_ADD)
        sh=n["shadow_img"](max(18,im.get_width()//2));screen.blit(sh,sh.get_rect(center=(int(u.x),y-2)))
        screen.blit(im,im.get_rect(midbottom=(int(u.x),y)))
        if u.hp<u.maxhp:bar(int(u.x)-25,y-im.get_height()-10,50,6,u.hp/u.maxhp,(103,190,124) if u.side==0 else (193,99,153))
        if u.mark>0:pygame.draw.circle(screen,(249,192,87),(int(u.x),y-im.get_height()-17),4)
        if u.buff>0:pygame.draw.circle(screen,(129,214,129),(int(u.x)+12,y-im.get_height()-17),4,2)
        if u.slow>0:pygame.draw.ellipse(screen,(106,172,196),(int(u.x)-18,y-5,36,9),1)
    for x,l,t,side in b.effects:pygame.draw.circle(screen,(238,199,111) if side==0 else (183,119,220),(int(x),FLOOR+l*8-20),max(2,int(14*t/.22)),2)
    for kind,x,l,target,t in b.visuals:
        progress=1-t/.40;px=int(x);py=FLOOR+l*8-20
        if kind in ("shot","acid"):
            px=int(x+(target-x)*progress);py-=int(15*math.sin(math.pi*progress))
            color=(137,208,109) if kind=="acid" else (196,218,250)
            pygame.draw.line(screen,color,(px-int(12 if target>=x else -12),py),(px,py),2)
            pygame.draw.circle(screen,color,(px,py),3)
        elif kind=="heal":
            py-=int(22*progress);color=(133,224,166)
            pygame.draw.line(screen,color,(px-5,py),(px+5,py),2)
            pygame.draw.line(screen,color,(px,py-5),(px,py+5),2)
        elif kind=="deploy":
            r=int(8+20*progress)
            pygame.draw.ellipse(screen,(222,184,100),(px-r,FLOOR+l*8-7,r*2,12),2)
        else:
            r=int(10+30*progress)
            pygame.draw.arc(screen,(235,187,115),(px-r,py-r,r*2,r*2),0,math.pi,2)
    if b.resin_flash>0:
        t=1-b.resin_flash/.65
        for j in range(24):
            x=int(LEFT+40+(RIGHT-LEFT-80)*t)
            y=FLOOR-10-int(45*math.sin(j*.72+t*3)**2)
            pygame.draw.circle(screen,(195,170,88),(max(0,min(1079,x+j*4-44)),y),2+j%3)
    if b.hazard:
        x,left=b.hazard;pygame.draw.ellipse(screen,(143,220,154),(int(x)-75,FLOOR-7,150,22),3)
    if b.boss and b.boss.hp>0:
        bar(355,66,370,12,b.boss.hp/b.boss.maxhp,(208,114,221))
        txt(L(*P.ENEMY_NAMES[b.boss.key]),540,84,S,gold,center=True)
        txt(L("Fase","Phase")+f" {b.boss_phase}/{3 if b.survival else b.goal}",540,104,S,fg,center=True)
        if b.windup>0:
            radius=155 if b.level==50 and b.boss_phase==5 else 125
            pygame.draw.ellipse(screen,(238,156,217),(int(b.boss.x)-radius,FLOOR-7,2*radius,25),3)
    else:
        objectives={"rescue":(L("Obreres alliberades","Workers freed"),f"{min(b.rescued,b.goal)}/{b.goal}"),"defend":(L("Resisteix","Hold out"),str(max(0,math.ceil(b.goal-b.time)))+" s"),"nodes":(L("Nodes recuperats","Nodes recovered"),f"{b.nodes}/{b.goal}"),"siege":(L("Muralles superades","Walls breached"),f"{b.nodes}/{b.goal}")}
        if b.survival:
            next_key=SURVIVAL_GUARDIANS[b.survival_bosses%len(SURVIVAL_GUARDIANS)]
            tf(L(*P.ENEMY_NAMES[next_key])+f" · {max(0,int(b.survival_next_boss-b.time))} s",540,70,480,(M,S),gold,center=True)
            txt(L("Onada","Wave")+f" {1+int(b.time//180)}",540,99,S,fg,center=True)
        if b.objective in objectives and b.goal:
            a,c=objectives[b.objective];txt(a+" · "+c,540,70,M,gold,center=True)
    if b.notice_t>0:
        messages={"pressure":("PRESSIÓ DE SETGE","SIEGE PRESSURE"),"wave":("NOVA ONADA","NEW WAVE"),"node":("SECTOR RECUPERAT","SECTOR RECOVERED"),"guardian_clear":("GUARDIÀ DERROTAT","GUARDIAN DEFEATED"),"root":("POLS DE L’ARREL","ROOT PULSE"),"alliance":("REFORÇ IMPERIAL","IMPERIAL REINFORCEMENT"),"boss":("ARRIBA EL GUARDIÀ","GUARDIAN APPROACHES"),"phase":("NOVA FASE","NEW PHASE"),"special":("HABILITAT DEL GUARDIÀ","GUARDIAN ABILITY")}
        txt(L(*messages[b.notice]),540,130,S,gold,center=True)
    # Original BattleBees chrome: no opaque header, identical unit slots, wallet
    # and cooldowns. All values and callbacks belong to the independent ant battle.
    screen.blit(n["IMG"]["ui_panel"],(0,440))
    # Food icon is rendered by the same ant currency helper used in the menus.
    import ant_ui
    ant_ui.icon(screen,23,19,"food",17)
    txt(f"{int(b.food)} / {int(b.maxfood)}",49,8,M,gold)
    txt(f"+{b.income:.0f}/s",49+M.size(f"{int(b.food)} / {int(b.maxfood)}")[0]+10,12,S,(176,214,150))
    tf((L("Repte · ","Challenge · ") if b.challenge else "")+("" if b.survival else f"{b.level-40}. ")+L(*b.spec["name"]),1068,10,360,(F,S),fg,right=True)
    txt(f"{int(b.time)//60}:{int(b.time)%60:02}",1068,39,S,fg,right=True)
    count=sum(u.side==0 and u.hp>0 for u in b.units)
    txt(L("Formigues","Ants")+f": {count}/{b.cap}",263,47,S,(250,120,100) if count>=b.cap else (176,214,150))
    btn((478,5,60,30),f"x{b.speed}",f"x{b.speed}",lambda:setattr(b,"speed",b.speed%(5 if b.survival else 2)+1))
    btn((546,5,60,30),"II","II",lambda:setattr(b,"pause",not b.pause))
    wounded=any(u.side==0 and 0<u.hp<u.maxhp for u in b.units)
    enemies=sum(u.side==1 and u.hp>0 for u in b.units)
    txt(L("Enemics","Enemies")+f": {enemies}",623,47,S,fg)
    for j,(ca,en,cd,total,fn) in enumerate((("Ordre","Rally",b.rally_cd,32.-(b.rooms.get("rally_cd",1)-1),b.command),("Cura","Heal",b.medic_cd,38.-(b.rooms.get("heal_cd",1)-1),b.heal))):
        r=pygame.Rect(10+j*122,40,116,26)
        available=cd<=0 and (j==0 or wounded)
        n["button"](r,n["C_BTN"] if available else n["C_BTN_OFF"])
        if cd>0:
            overlay=pygame.Surface((max(1,int(r.w*min(1,cd/total))),r.h),pygame.SRCALPHA);overlay.fill((16,10,4,150));screen.blit(overlay,r.topleft)
        label=L(ca,en)+f" {math.ceil(cd)}s" if cd>0 else L("Sense ferides","No injuries") if j==1 and not wounded else L(ca,en)+(" [Q]" if j==0 else " [E]")
        txt(label,r.centerx,r.centery,S,n["C_DARK"] if available else fg,center=True,shadow=False)
        g.btn(r,fn,available and not b.pause)
    # Reserve the rightmost card for storage. Up to six slots have stable widths.
    hovered=None
    for j,key in enumerate(b.deck):
        cost=SPECS[key][0];r=pygame.Rect(6+j*112,446,106,88)
        im=n["fit"](empire_world.menu_ant(key,b.evo.get(key,False),b.mut.get(key))[0],76,44)
        can=b.food>=cost and b.cds[j]<=0 and count<b.cap
        g.unit_slot(r,im,str(j+1),cost,b.cds[j],b.cds[j]/SPECS[key][1],r.collidepoint(pygame.mouse.get_pos()),money=b.food)
        g.btn(r,lambda j=j:b.deploy(j),can and not b.pause)
        if r.collidepoint(pygame.mouse.get_pos()):hovered=(j,key,cost)
    if hovered is not None:
        j,key,cost=hovered
        name=L(*b.ants[key][:2]);role=L(*b.ants[key][2:4])
        status=L("En pausa","Paused") if b.pause else L("Exèrcit ple","Army full") if count>=b.cap else f"{math.ceil(b.cds[j])} s" if b.cds[j]>0 else L("Falta aliment","Need food") if b.food<cost else L("A punt","Ready")
        pygame.draw.rect(screen,(43,32,28),(680,446,130,88),border_radius=7)
        tf(name,686,455,118,(S,),gold)
        tf(role,686,479,118,(S,),fg)
        tf(status,686,503,118,(S,),fg)
    r=pygame.Rect(816,446,120,88)
    cost=70*b.wallet;can=b.wallet<6 and b.food>=cost
    n["button"](r,n["C_BTN"] if can else n["C_BTN_OFF"])
    txt("W",r.x+12,r.y+12,S,n["C_DARK"])
    txt(L("Magatzem","Storage"),r.centerx,r.y+12,S,n["C_DARK"],center=True,shadow=False)
    txt(L("Nivell","Level")+f" {b.wallet}",r.centerx,r.y+36,F,n["C_DARK"],center=True,shadow=False)
    pygame.draw.rect(screen,(38,26,14),(r.x+10,r.y+58,r.w-20,21),border_radius=8)
    txt(L("MÀXIM","MAX") if b.wallet>=6 else str(cost),r.centerx,r.y+68,F,gold if can else (255,110,90),center=True,shadow=False)
    g.btn(r,b.expand_wallet,can and not b.pause)
    r=pygame.Rect(944,446,130,88);resin_ready=b.resin_cd<=0 and enemies>0;n["button"](r,(176,100,60) if resin_ready else (92,62,50))
    txt(L("Resina [ESPAI]","Resin [SPACE]"),r.centerx,r.y+12,S,fg,center=True)
    ant_ui.icon(screen,r.x+22,r.y+44,"fragment",12)
    txt(L("A PUNT","READY") if resin_ready else L("BUIT","EMPTY") if b.resin_cd<=0 else f"{int(100*(1-b.resin_cd/30))}%",r.x+76,r.y+44,F,fg,center=True)
    bar(r.x+8,r.bottom-12,r.w-16,6,1-b.resin_cd/30.,gold)
    g.btn(r,b.resin,resin_ready and not b.pause)
    if g.state=="ant_result" or b.pause:
        # Cover the battlefield and disable underlying deploy controls.
        g.hits=[];veil=pygame.Surface((1080,540),pygame.SRCALPHA);veil.fill((10,7,10,205));screen.blit(veil,(0,0))
        r=pygame.Rect(260,105,560,335);pygame.draw.rect(screen,(53,39,35),r,border_radius=12);pygame.draw.rect(screen,gold,r,2,border_radius=12)
        if g.state=="ant_result":
            txt(L("SUPERVIVÈNCIA COMPLETADA","SURVIVAL COMPLETE") if b.survival else L("IMPERI ALLIBERAT","EMPIRE LIBERATED") if b.outcome and b.level==50 else L("VICTÒRIA IMPERIAL","IMPERIAL VICTORY") if b.outcome else L("DERROTA","DEFEAT"),540,144,B,gold,center=True)
            txt(L("Aliment","Food")+f": +{b.reward}   "+L("Cristalls","Crystals")+f": +{b.crystals}",540,226,M,fg,center=True)
            txt(L("Enemics superats","Enemies defeated")+f": {b.kills}",540,265,F,fg,center=True)
            detail=L("Temps","Time")+f": {int(b.time)//60}:{int(b.time)%60:02}   "+(L("Guardians","Guardians")+f": {b.survival_bosses}" if b.survival else L("Desplegades","Deployed")+f": {b.deployed}")
            tf(detail,540,306,480,(F,S),fg,center=True)
            btn((340,350,400,55),"Continua","Continue",lambda:proceed(g,empire))
        else:
            txt(L("PAUSA","PAUSED"),540,153,B,gold,center=True)
            btn((340,237,400,60),"Continua","Resume",lambda:setattr(b,"pause",False))
            def exit_battle():
                if b.survival:b.outcome=False;finish(g,empire)
                else:g._go("ant_challenges" if b.challenge else "ant_campaign")
            btn((340,310,400,60),"Finalitza la partida" if b.survival else "Abandona la batalla","End run" if b.survival else "Leave battle",exit_battle)
