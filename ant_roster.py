"""Additional Formicaria species; single source of truth for economy, battle and art."""
# key: (names/roles/stats/recruit price/color, combat spec, rarity, description, art rig)
NEW={
"harvester":(
 ("Recol·lectora","Harvester","Economia","Economy",155,14,330,(173,136,68)),
 (50,4.0,66,65,1.1,16,"harvest"),"common",
 ("Genera 9 d'aliment de combat cada 7 s.","Generates 9 battle food every 7 s."),
 ((151,105,47),(193,150,78),1.0)),
"carpenter":(
 ("Fustera","Carpenter","Tanc","Tank",525,25,470,(108,70,44)),
 (115,6.0,39,22,1.4,23,"carpenter"),"common",
 ("Carapassa robusta: rep un 18% menys de dany.","Sturdy carapace: takes 18% less damage."),
 ((85,53,34),(126,87,56),1.25)),
"weaver":(
 ("Teixidora","Weaver","Control","Control",195,25,520,(182,116,87)),
 (110,6.0,55,125,1.5,17,"weave"),"rare",
 ("Alenteix l'objectiu durant 3 s.","Slows its target for 3 s."),
 ((156,86,57),(207,137,96),1.05)),
"trapjaw":(
 ("Mandíbula ràpida","Trap-jaw","Atacant","Attacker",230,46,600,(179,109,48)),
 (135,6.5,82,22,.95,18,"trapjaw"),"rare",
 ("Cada tercer atac causa un 75% més de dany.","Every third attack deals 75% more damage."),
 ((146,76,33),(205,135,58),1.08)),
"leafcutter":(
 ("Tallafulles","Leafcutter","Atacant","Attacker",310,36,570,(129,139,68)),
 (140,6.3,60,25,1.1,20,"cleave"),"rare",
 ("Atac en ventall: dany parcial a tres enemics propers.","Cleave: partial damage to three nearby foes."),
 ((111,87,39),(158,120,63),1.14)),
"fungus":(
 ("Cultivadora","Cultivator","Suport","Support",245,19,630,(163,172,111)),
 (140,7.5,45,95,1.3,18,"fungus"),"rare",
 ("Cura fins a dues aliades i genera aliment de combat.","Heals up to two allies and generates battle food."),
 ((110,116,59),(162,174,103),1.08)),
"legionary":(
 ("Legionària","Legionary","Suport","Support",460,35,760,(154,101,64)),
 (165,8.5,50,65,1.2,22,"rally"),"rare",
 ("Potencia dues aliades prioritzant les que fan més dany durant 4 s.","Boosts two allies for 4 s, prioritizing high damage dealers."),
 ((119,71,44),(178,112,68),1.25)),
"crystal":(
 ("Formiga de cristall","Crystal ant","Tirador","Ranged",340,48,1050,(94,157,167)),
 (205,9.5,43,165,1.45,22,"crystal"),"legend",
 ("Projectil de cristall que travessa un segon enemic.","Crystal projectile pierces a second foe."),
 ((59,106,119),(104,165,176),1.16)),
"obsidian":(
 ("Formiga d'obsidiana","Obsidian ant","Tanc","Tank",1150,44,1300,(101,85,126)),
 (245,11.0,34,29,1.5,30,"obsidian"),"legend",
 ("Protegeix dues aliades properes i resisteix els impactes.","Protects two nearby allies and resists impacts."),
 ((64,48,78),(125,98,143),1.50)),
"queen":(
 ("Reina imperial","Imperial queen","Suport","Support",850,42,1800,(211,163,70)),
 (270,14.0,34,95,1.7,30,"queen"),"legend",
 ("Invoca fins a dues obreres temporals cada 16 s.","Summons up to two temporary workers every 16 s."),
 ((143,93,36),(226,181,83),1.55)),
"mason":(
 ("Terrissaire","Mason ant","Tanc","Tank",370,21,390,(135,113,91)),
 (100,5.5,40,20,1.3,21,"mason"),"common",
 ("Redueix un 40% un impacte cada 6 s.","Reduces one hit by 40% every 6 s."),
 ((100,77,57),(158,125,94),1.18)),
"amber":(
 ("Formiga d'ambre","Amber ant","Control","Control",205,21,690,(207,145,54)),
 (150,7.0,48,125,1.65,18,"amber"),"rare",
 ("Alenteix l'objectiu i fins a dos enemics propers durant 2,5 s.","Slows its target and up to two nearby enemies for 2.5 s."),
 ((150,92,29),(225,164,64),1.08)),
"hunter":(
 ("Caçadora","Hunter ant","Atacant","Attacker",245,37,710,(79,115,116)),
 (155,7.0,85,24,1.0,19,"hunter"),"rare",
 ("Fa un 35% més de dany contra objectius marcats.","Deals 35% more damage to marked targets."),
 ((49,75,79),(94,143,141),1.12)),
}
def ants():return {k:v[0] for k,v in NEW.items()}
def combat():return {k:v[1] for k,v in NEW.items()}
def rarity():return {k:v[2] for k,v in NEW.items()}
def descriptions():return {k:v[3] for k,v in NEW.items()}
def art():return {k:v[4] for k,v in NEW.items()}
