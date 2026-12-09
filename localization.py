"""Localisation: Catalan source text, English interface and cinematic subtitles."""
import re
LANG="ca"
def set_language(lang):
    global LANG
    LANG="en" if lang=="en" else "ca"
def tr(s):
    if LANG!="en" or not isinstance(s,str): return s
    if s in LABELS:return LABELS[s]
    for pattern,replacement in PATTERNS:
        if pattern.fullmatch(s):return pattern.sub(replacement,s)
    return s
def story(kind,scenes):
    if LANG!="en":return scenes
    texts=STORIES.get(kind,())
    return [(d,texts[i] if i<len(texts) else t,fx) for i,(d,t,fx) in enumerate(scenes)]
LABELS={
"JUGAR":"PLAY","SORTIR":"EXIT","La història":"Story","El tutorial":"Tutorial","Base del Rusc":"Hive base",
"Comença!!":"Battle","Millora":"Upgrade","Equipa":"Equip","Rusc":"Hive","Relíquies":"Relics","Cambra de relíquies":"Relic chamber",
"Missions":"Quests","Càpsula":"Capsule","Reial":"Royal","Botiga":"Shop","Opcions":"Settings","Estadístiques":"Statistics","Ajuda":"Help",
"Pantalla completa  (F11)":"Fullscreen (F11)","Efectes de so":"Sound effects","Música":"Music","Flaixos de llum (llamps, cap final)":"Light flashes (lightning, final boss)",
"Lletra gran":"Large text","SÍ":"YES","NO":"NO","Esborrar partida":"Reset save","Segur? Clica de nou per esborrar":"Confirm reset",
"Comença: tria nivell":"Choose a stage","NOU!":"NEW!","SUPERAT":"CLEARED","Bloquejat":"Locked","Equip de batalla":"Battle deck",
"Les teves abelles (clica per afegir / treure)":"Your bees (click to add/remove)","Equip equilibrat: +8% de vida":"Balanced deck: +8% health",
"Combina 3 rols diferents: +8% de vida":"Combine 3 roles: +8% health","buit":"empty","EQUIPADA":"EQUIPPED","Arbre":"Skill tree",
"Tria evolució":"Choose evolution","Millores del Rusc":"Hive upgrades","Evolució visual":"Visual evolution","MÀXIM":"MAX",
"Guanya XP i potencia l’avantatge del rusc":"Earn XP to improve hive bonuses","Continua":"Continue","Salta >>":"Skip >>","Salta tot":"Skip all",
"Clica per continuar  >":"Click to continue >","clica per mostrar tot el text":"Click to reveal text","Clica per picar la bola!":"Click to crack the amber!",
"Sembla que és especial...":"It seems special...","Veure el resum":"See summary","Resum de l'obertura":"Opening summary",
"NOVA!":"NEW!","+1 nivell":"+1 level","VICTÒRIA!":"VICTORY!","DERROTA...":"DEFEAT...","Recompenses":"Rewards","Dany per abella":"Damage per bee",
"SUPERVIVÈNCIA INFINITA":"ENDLESS SURVIVAL","Victòria":"Victory","Espai lliure":"Empty slot","Clica per desequipar":"Click to unequip",
"Desequipa":"Unequip","Comuna":"Common","Rara":"Rare","Èpica":"Epic","Llegenda":"Legendary","Mítica":"Mythic",
"Els efectes s'apliquen a la pròxima partida.":"Effects apply to the next battle.",
"Enemics i càpsules d'ambre":"Enemies and amber capsules","Torna":"Back","Tornar":"Back","Pausa":"Pause","Reprendre":"Resume","Abandonar":"Abandon",
"Equipa almenys una abella!":"Equip at least one bee!","Partida esborrada.":"Save reset.","Idioma":"Language",
"Segell de cera":"Wax seal","Gra de pol·len":"Pollen grain","Espina del prat":"Meadow thorn","Closca de roure":"Oak shell","Gota de mel":"Honey drop",
"Ala de seda":"Silk wing","Lent de cristall":"Crystal lens","Arrel viva":"Living root","Ullal del bosc":"Forest fang","Vas de cera antiga":"Ancient wax vessel",
"Calze de mel eterna":"Eternal honey chalice","Fragment de tempesta":"Storm shard","Segell reial":"Royal seal","Mel cristal·litzada":"Crystallized honey",
"Cor de l'Ambre":"Heart of Amber","Cuirassa ancestral":"Ancestral armour","Ala del buit":"Void wing","Llavor immortal":"Immortal seed",
"Corona de l'eixam":"Swarm crown","Ull de l'eternitat":"Eye of eternity","Pols de relíquia":"Relic dust","Millorar relíquia":"Upgrade relic",
"Abella de Mel":"Honey bee","Talladora de Fulles":"Leafcutter bee","Borinot":"Bumblebee","Abella sense agulló":"Stingless bee","Abella guardiana":"Guardian bee",
"Abella Fustera":"Carpenter bee","Abella de la Suor":"Sweat bee","Abella Paletera":"Mason bee","Abella de les orquídies":"Orchid bee","Abella cuc":"Cuckoo bee",
"Abella zumbadora":"Blue-banded bee","Abella minera":"Mining bee","Abella cardadora":"Wool carder bee","Borinot àrtic":"Arctic bumblebee",
"Abella nodrissa":"Nurse bee","Abella africanitzada":"Africanized bee","Abella gegant de Wallace":"Wallace's giant bee","Abella de l'Himàlaia":"Himalayan bee",
"Abella de la Llum":"Light bee","Tità de l'Ambre":"Amber Titan","Colós d'Obsidiana":"Obsidian Colossus","Devoradora del Buit":"Void Devourer",
"Cor del Bosc Mort":"Heart of the Dead Forest","Drac de l'Eternitat":"Eternity Dragon",
}
PATTERNS=[(re.compile(a),b) for a,b in [
(r"Notícies \((\d+)\)",r"News (\1)"),(r"NOTÍCIES I ESDEVENIMENTS \((\d+)\)",r"NEWS AND EVENTS (\1)"),
(r"Volum de la música: (\d+)%",r"Music volume: \1%"),(r"Volum dels efectes: (\d+)%",r"Effects volume: \1%"),
(r"Abelles que lluitaran \((.*?)\)",r"Battle bees (\1)"),(r"Nivell recomanat: (.*)",r"Recommended level: \1"),
(r"Col·lecció (.*?)  ·  Equipades (.*)",r"Collection \1  ·  Equipped \2"),(r"Desa (\d+)",r"Save \1"),(r"Carrega (\d+)",r"Load \1"),
(r"Relíquies noves: (.*)",r"New relics: \1"),(r"RELÍQUIA: (.*)",r"RELIC: \1"),
(r"\+(\d+)% vida de les abelles",r"+\1% bee health"),(r"\+(\d+)% atac( de les abelles)?",r"+\1% bee attack"),
(r"\+(\d+)% ingressos",r"+\1% income"),(r"\+(\d+)% vida del rusc",r"+\1% hive health"),(r"\+(\d+)% diners per enemic",r"+\1% money per enemy"),
(r"-(\d+)% recàrrega d'abelles",r"-\1% bee cooldown"),(r"Càpsula (\d+/\d+)",r"Capsule \1"),
]]
STORIES={
"intro":[
"Long ago, in the Flower Meadow, the Great Hive lived in peace. The bees gathered pollen and made the sweetest honey in the world.",
"Queen Melissa, mother of all bees, watched over the hive from her golden throne.",
"But one day a dark cloud hid the sun... and the roar of wings filled the sky.",
"It was the Wasp Queen, cruel and greedy. She vowed to claim all the honey in the world.",
"Her armies swept through forests, deserts, beaches, mines and volcanoes. Territory after territory fell!",
"The Great Hive fought to the last drop of honey... but Queen Melissa was wounded.",
"Before falling, she entrusted her light to a young bee: you.",
"With the Queen's light, bees of every caste rose at dawn to defend their home.",
"Upgrade your bees, unite the swarm and defeat the Wasp Queen in her nest. Are you ready?",
""],
"win":["The Wasp Queen let out one last cry... and her nest collapsed in flashes of light.","The sky cleared. All the territories were freed, and the hives buzzed with joy again.","Queen Melissa recovered and crowned Flor Guardian of the Great Hive.","The Flower Meadow bloomed again... but a dark egg burst from the ashes. A new threat had been born.",""],
"lose":["The Wasp Queen laughed as the Great Hive fell into darkness.","Her power erased the light of the bees that fought: they lost their levels and were captured.","But Flor refused to give up. Defeat enemies to rescue each captured bee. See Rescue in the menu."],
"finale":["The butterfly beat its wings one final time... and dissolved into a thousand lights.","The Royal Brood's nest fell with it. The last shadow of the Wasp Queen had vanished.","Flor looked up: the sky shone brighter than ever, and honey flowed through the meadows again.","But among the ashes, a tiny black seed began to pulse... the story continues.",""]
}
