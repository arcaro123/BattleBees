"""Catàleg original d’abelles i rols, compartit pel combat i les pantalles."""

def B(key, name, rarity, cost, cd, hp, atk, rng, speed, atkcd, kb, r, hover, desc, style="sting", proj=None):
    cost = int(round(cost * 1.35 / 5.0) * 5)          # més cares...
    cd = round(cd * 1.35, 1)                          # ...i es carreguen més lentes...
    hp, atk = int(hp * 1.15), max(1, int(round(atk * 1.15)))   # ...però una mica més fortes
    return dict(key=key, name=name, rarity=rarity, cost=cost, cd=cd, hp=hp, atk=atk, range=rng, speed=speed,
                atkcd=atkcd, kb=kb, r=r, hover=hover, desc=desc, style=style, proj=proj,
                ranged=style in RANGED_STYLES)


RANGED_STYLES = ("mud", "pollen", "web", "orb", "tongue", "dust", "webvenom")
STYLE_NAME = {
    "sting": "Picada", "slice": "Tall ràpid", "slam": "Cop de cos (àrea)", "crit": "Mossegada crítica (25%)",
    "dash": "Embestida", "mud": "Bola de fang (alenteix)", "sparkle": "Espurnes (pot atordir)",
    "poison": "Verí (dany continu)", "pollen": "Pol·len (àrea)", "flurry": "Ràfega de 3 picades",
    "royal": "Pols reial (àrea + cura)", "bite": "Mossegada", "web": "Teranyina (alenteix)",
    "ram": "Embestida (empeny)", "venom": "Verí (dany continu)", "claw": "Doble garrotada",
    "stomp": "Trepitjada (àrea)", "orb": "Esfera d'energia (alenteix)",
    "tongue": "Llengua (t'estira)", "crunch": "Mossegada múltiple", "burn": "Foc (dany continu)",
    "dive": "Picat en vertical", "slime": "Bava (alenteix)", "drain": "Xucla vida",
    "joust": "Embestida (llança enrere)", "frost": "Gel (alenteix en àrea)", "burrow": "Excavació (àrea + atordeix)",
    "crush": "Aixafament (llança enrere)", "bash": "Escomesa (empeny)", "dust": "Pols d'escates (alenteix)",
    "webvenom": "Teranyina verinosa",
}

BEE_UNITS = [
    B("honey", "Abella de Mel", "common", 50, 2.0, 100, 8, 18, 60, 0.9, 3, 20, 26, "La clàssica. Barata i fiable.", "sting"),
    B("leafcutter", "Talladora de Fulles", "common", 30, 1.2, 50, 5, 16, 95, 0.7, 2, 15, 24,
      "Molt barata: ideal per fer eixam.", "slice"),
    B("bumble", "Borinot", "common", 100, 4.0, 550, 5, 20, 45, 1.1, 4, 24, 24,
      "Gran i resistent. Colpeja amb tot el cos.", "slam"),
    B("stingless", "Abella sense agulló", "common", 40, 1.5, 80, 6, 16, 80, 0.8, 2, 14, 24,
      "Petita i ràpida de recuperar.", "sting"),
    B("guard", "Abella guardiana", "common", 120, 5.0, 720, 6, 20, 42, 1.1, 5, 24, 24,
      "Escut viu: empeny els enemics.", "bash"),
    B("carpenter", "Abella Fustera", "rare", 150, 5.0, 170, 38, 22, 70, 1.2, 3, 24, 26,
      "Mossegada forta, de vegades crítica.", "crit"),
    B("sweat", "Abella de la Suor", "rare", 250, 8.0, 200, 40, 22, 150, 1.0, 2, 16, 28,
      "Velocíssima: s'abalança sobre l'enemic.", "dash"),
    B("mason", "Abella Paletera", "rare", 400, 10.0, 260, 55, 210, 55, 2.0, 2, 20, 26,
      "Llança fang des de lluny i alenteix.", "mud", "proj_mud"),
    B("orchid", "Abella de les orquídies", "rare", 200, 6.0, 180, 34, 20, 130, 0.9, 3, 18, 28,
      "Irisada: les seves espurnes atordeixen.", "sparkle"),
    B("cuckoo", "Abella cuc", "rare", 180, 6.0, 420, 18, 20, 60, 0.9, 4, 22, 26,
      "Dura de pelar, la seva picada enverina.", "poison"),
    B("bluebanded", "Abella brunzidora", "rare", 220, 7.0, 190, 26, 150, 60, 1.2, 2, 18, 26,
      "Brunzit de pol·len que infligeix dany en una àrea.", "pollen", "proj_pollen"),
    B("miner", "Abella minera", "rare", 190, 6.0, 240, 30, 20, 65, 1.1, 3, 19, 22,
      "Excava: dany en àrea i atordeix.", "burrow"),
    B("woolcarder", "Abella cardadora", "rare", 210, 6.0, 220, 36, 22, 115, 1.0, 3, 20, 26,
      "Embestida territorial: llança enrere.", "joust"),
    B("arctic", "Borinot àrtic", "rare", 260, 8.0, 330, 22, 24, 55, 1.1, 4, 24, 24,
      "Gel que alenteix tots els propers.", "frost"),
    B("nurse", "Abella nodrissa", "rare", 220, 8.0, 260, 4, 18, 55, 1.2, 2, 18, 26,
      "Cura les abelles que té a prop.", "sting"),
    B("killer", "Abella africanitzada", "legend", 300, 9.0, 140, 70, 20, 100, 0.7, 2, 20, 26,
      "Fràgil, però llança picades a ràfega.", "flurry"),
    B("giant", "Abella gegant de Wallace", "legend", 700, 26.0, 2400, 95, 30, 48, 1.4, 5, 36, 28,
      "Aixafa tot el que troba.", "crush"),
    B("himalayan", "Abella de l'Himàlaia", "rare", 300, 9.0, 780, 28, 24, 52, 1.2, 4, 28, 26,
      "La més grossa de les abelles de la mel: aguanta i trepitja.", "stomp"),
    B("light", "Abella de la Llum", "rare", 420, 9.0, 230, 46, 190, 58, 1.7, 2, 20, 30,
      "Llança esferes de llum que alenteixen.", "orb", "proj_orb"),
    B("queen", "Abella Reina", "legend", 600, 22.0, 1600, 80, 28, 50, 1.1, 5, 30, 28,
      "El seu pols reial fereix i cura el rusc.", "royal"),
]
BEE_BY_KEY = {b["key"]: b for b in BEE_UNITS}
ROLE_OF = {"honey": "Atacant", "leafcutter": "Atacant", "bumble": "Tanc", "stingless": "Atacant", "guard": "Tanc",
           "carpenter": "Atacant", "sweat": "Atacant", "mason": "Tirador", "orchid": "Control", "cuckoo": "Atacant",
           "bluebanded": "Tirador", "miner": "Control", "woolcarder": "Atacant", "arctic": "Control", "nurse": "Suport",
           "killer": "Atacant", "giant": "Tanc", "queen": "Suport",
           "himalayan": "Tanc", "light": "Tirador"}
ROLE_INFO = {"Tanc": "Els enemics l'ataquen primer", "Atacant": "Molt dany a prop",
             "Tirador": "Ataca de lluny i toca els voladors", "Control": "Alenteix o atordeix",
             "Suport": "Cura les aliades"}
AIR_KEYS = {"sweat", "orchid", "killer"}          # a més dels tiradors: fan dany ple als voladors
for _b in BEE_UNITS:
    _b["role"] = ROLE_OF[_b["key"]]
    _b["tank"] = _b["role"] == "Tanc"
    _b["air"] = _b["ranged"] or _b["key"] in AIR_KEYS

UPG_BASE = {"common": 80, "rare": 160, "legend": 320}

# The expansion species share the existing collection and progression systems.
import empire_bees
empire_bees.install(B,BEE_UNITS,BEE_BY_KEY,ROLE_OF,STYLE_NAME)
