"""Especialitzacions de les 17 abelles restants. Efectes i valors declaratius."""
EXTRA_BRANCHES = {
  "honey": {
    "daurada": {
      "name": "Daurada",
      "role": "Atac sostingut",
      "shape": "blade",
      "color": [
        245,
        183,
        66
      ],
      "hp": 0.9,
      "atk": 1.15,
      "atkcd": 0.92,
      "effect": "finish",
      "value": 0.3,
      "cooldown": 1.8,
      "skill": "Cop final: +30% de dany contra objectius amb menys del 35% de vida.",
      "limit": "Menys vida."
    },
    "recol_lectora": {
      "name": "Recol·lectora",
      "role": "Suport d'eixam",
      "shape": "pouch",
      "color": [
        148,
        207,
        98
      ],
      "hp": 1.1,
      "atk": 0.78,
      "cd": 0.9,
      "effect": "heal",
      "value": 0.05,
      "cooldown": 4,
      "skill": "Cura un 5% de vida a la companya més ferida a 100 px cada 4 s.",
      "limit": "Menys dany."
    }
  },
  "leafcutter": {
    "fulla_falç": {
      "name": "Fulla falç",
      "role": "Atac múltiple",
      "shape": "leaf",
      "color": [
        100,
        218,
        122
      ],
      "hp": 0.82,
      "atk": 1.15,
      "effect": "splash",
      "value": 0.42,
      "cooldown": 3,
      "skill": "Tall secundari: 42% de dany a 2 enemics a 55 px cada 3 s.",
      "limit": "Més fràgil."
    },
    "teixidora": {
      "name": "Teixidora",
      "role": "Desplegament",
      "shape": "wing",
      "color": [
        160,
        220,
        184
      ],
      "hp": 0.9,
      "atk": 0.83,
      "cd": 0.77,
      "speed": 1.15,
      "effect": "shield",
      "value": 1.3,
      "cooldown": 4,
      "skill": "Protegeix la companya més ferida a 100 px durant 1,3 s cada 4 s.",
      "limit": "Menys vida i atac."
    }
  },
  "bumble": {
    "mur": {
      "name": "Mur de vellut",
      "role": "Tanc",
      "shape": "armor",
      "color": [
        211,
        163,
        88
      ],
      "hp": 1.24,
      "atk": 0.72,
      "speed": 0.83,
      "cd": 1.1,
      "effect": "resist",
      "value": 0.13,
      "cooldown": 0,
      "skill": "Rep un 13% menys de dany directe.",
      "limit": "Més lent i menys atac."
    },
    "terratrèmol": {
      "name": "Terratrèmol",
      "role": "Control",
      "shape": "hammer",
      "color": [
        215,
        124,
        76
      ],
      "hp": 0.85,
      "atk": 1.16,
      "atkcd": 1.06,
      "effect": "stunarea",
      "value": 0.35,
      "cooldown": 5,
      "skill": "Atordeix fins a 3 enemics a 65 px durant 0,35 s cada 5 s.",
      "limit": "Menys vida."
    }
  },
  "stingless": {
    "veladora": {
      "name": "Veladora",
      "role": "Protecció",
      "shape": "halo",
      "color": [
        172,
        224,
        237
      ],
      "hp": 1.12,
      "atk": 0.74,
      "effect": "shield",
      "value": 2,
      "cooldown": 4.5,
      "skill": "Protegeix la companya més ferida a 100 px durant 2 s cada 4,5 s.",
      "limit": "Menys atac."
    },
    "espurna": {
      "name": "Espurna",
      "role": "Atac veloç",
      "shape": "wing",
      "color": [
        247,
        205,
        88
      ],
      "hp": 0.78,
      "atk": 1.15,
      "speed": 1.18,
      "effect": "slow",
      "value": 1.2,
      "cooldown": 3,
      "skill": "Alenteix l'objectiu durant 1,2 s cada 3 s.",
      "limit": "Menys vida."
    }
  },
  "carpenter": {
    "ferrera": {
      "name": "Ferrera",
      "role": "Dany concentrat",
      "shape": "hammer",
      "color": [
        213,
        133,
        84
      ],
      "hp": 0.87,
      "atk": 1.14,
      "atkcd": 1.09,
      "effect": "finish",
      "value": 0.4,
      "cooldown": 2,
      "skill": "+40% de dany contra enemics amb menys del 35% de vida.",
      "limit": "Menys resistència i atac més lent."
    },
    "roure": {
      "name": "Roure",
      "role": "Combat resistent",
      "shape": "armor",
      "color": [
        154,
        184,
        99
      ],
      "hp": 1.22,
      "atk": 0.8,
      "speed": 0.9,
      "effect": "selfheal",
      "value": 0.045,
      "cooldown": 4,
      "skill": "Recupera un 4,5% de vida en atacar cada 4 s.",
      "limit": "Menys dany i moviment."
    }
  },
  "sweat": {
    "llamp": {
      "name": "Llamp",
      "role": "Assalt",
      "shape": "bolt",
      "color": [
        248,
        222,
        103
      ],
      "hp": 0.78,
      "atk": 1.18,
      "speed": 1.15,
      "effect": "stun",
      "value": 0.3,
      "cooldown": 4,
      "skill": "Atordeix l'objectiu 0,3 s cada 4 s.",
      "limit": "Més fràgil."
    },
    "vent": {
      "name": "Vent tallant",
      "role": "Antiaèria",
      "shape": "wing",
      "color": [
        130,
        202,
        239
      ],
      "hp": 0.93,
      "atk": 0.83,
      "speed": 1.22,
      "effect": "air",
      "value": 0.4,
      "cooldown": 0,
      "skill": "+40% de dany directe contra enemics voladors.",
      "limit": "Menys dany contra enemics terrestres."
    }
  },
  "orchid": {
    "prisma": {
      "name": "Prisma",
      "role": "Control en grup",
      "shape": "crystal",
      "color": [
        178,
        130,
        236
      ],
      "hp": 0.85,
      "atk": 0.83,
      "effect": "stunarea",
      "value": 0.3,
      "cooldown": 4,
      "skill": "Atordeix fins a 3 enemics a 65 px durant 0,3 s cada 4 s.",
      "limit": "Menys vida i dany."
    },
    "iris": {
      "name": "Iris",
      "role": "Antiaèria",
      "shape": "wing",
      "color": [
        97,
        221,
        214
      ],
      "hp": 0.9,
      "atk": 0.88,
      "atkcd": 0.92,
      "effect": "air",
      "value": 0.45,
      "cooldown": 0,
      "skill": "+45% de dany directe contra voladors.",
      "limit": "Menys dany terrestre i vida."
    }
  },
  "cuckoo": {
    "toxica": {
      "name": "Tòxica",
      "role": "Verí sostingut",
      "shape": "fang",
      "color": [
        143,
        215,
        91
      ],
      "hp": 0.85,
      "atk": 1.05,
      "effect": "venom",
      "value": 0.22,
      "cooldown": 4,
      "skill": "Verí reforçat durant 4 s en atacar; no s'acumula.",
      "limit": "Menys vida."
    },
    "paràsita": {
      "name": "Paràsita",
      "role": "Autocuració",
      "shape": "fang",
      "color": [
        185,
        116,
        176
      ],
      "hp": 1.12,
      "atk": 0.83,
      "effect": "selfheal",
      "value": 0.055,
      "cooldown": 4,
      "skill": "Recupera un 5,5% de vida en atacar cada 4 s.",
      "limit": "Menys dany."
    }
  },
  "bluebanded": {
    "ressò": {
      "name": "Ressò",
      "role": "Àrea",
      "shape": "resonator",
      "color": [
        97,
        172,
        244
      ],
      "hp": 0.84,
      "atk": 1.04,
      "atkcd": 1.12,
      "effect": "splash",
      "value": 0.45,
      "cooldown": 4,
      "skill": "Pols secundari: 45% de dany a 2 enemics propers cada 4 s.",
      "limit": "Menys vida i freqüència d'atac."
    },
    "pol·linitzadora": {
      "name": "Pol·linitzadora",
      "role": "Suport",
      "shape": "pouch",
      "color": [
        232,
        194,
        88
      ],
      "hp": 1.06,
      "atk": 0.78,
      "effect": "heal",
      "value": 0.065,
      "cooldown": 4,
      "skill": "Cura un 6,5% de vida a la companya més ferida a 100 px cada 4 s.",
      "limit": "Menys dany."
    }
  },
  "miner": {
    "geoda": {
      "name": "Geoda",
      "role": "Control",
      "shape": "crystal",
      "color": [
        162,
        132,
        237
      ],
      "hp": 1.12,
      "atk": 0.81,
      "effect": "slowarea",
      "value": 2.5,
      "cooldown": 4,
      "skill": "Alenteix fins a 3 enemics a 65 px durant 2,5 s cada 4 s.",
      "limit": "Menys dany."
    },
    "perforadora": {
      "name": "Perforadora",
      "role": "Assalt",
      "shape": "drill",
      "color": [
        230,
        148,
        75
      ],
      "hp": 0.85,
      "atk": 1.17,
      "effect": "splash",
      "value": 0.38,
      "cooldown": 4,
      "skill": "Impacte secundari: 38% de dany a 2 enemics propers cada 4 s.",
      "limit": "Menys vida."
    }
  },
  "woolcarder": {
    "llança": {
      "name": "Llança territorial",
      "role": "Atac",
      "shape": "blade",
      "color": [
        236,
        146,
        101
      ],
      "hp": 0.85,
      "atk": 1.16,
      "effect": "stun",
      "value": 0.4,
      "cooldown": 4.5,
      "skill": "Atordeix l'objectiu 0,4 s cada 4,5 s.",
      "limit": "Menys vida."
    },
    "baluard": {
      "name": "Baluard territorial",
      "role": "Protecció",
      "shape": "armor",
      "color": [
        184,
        190,
        135
      ],
      "hp": 1.16,
      "atk": 0.8,
      "effect": "resist",
      "value": 0.12,
      "cooldown": 0,
      "skill": "Rep un 12% menys de dany directe.",
      "limit": "Menys atac."
    }
  },
  "arctic": {
    "glacial": {
      "name": "Glacial",
      "role": "Control",
      "shape": "crystal",
      "color": [
        135,
        215,
        250
      ],
      "hp": 0.9,
      "atk": 0.8,
      "effect": "slowarea",
      "value": 3,
      "cooldown": 4,
      "skill": "Alenteix fins a 3 enemics a 65 px durant 3 s cada 4 s.",
      "limit": "Menys vida i dany."
    },
    "nevera": {
      "name": "Cor de neu",
      "role": "Tanc",
      "shape": "armor",
      "color": [
        210,
        232,
        248
      ],
      "hp": 1.24,
      "atk": 0.78,
      "speed": 0.9,
      "effect": "resist",
      "value": 0.13,
      "cooldown": 0,
      "skill": "Rep un 13% menys de dany directe.",
      "limit": "Menys dany i velocitat."
    }
  },
  "killer": {
    "vespertina": {
      "name": "Vespertina",
      "role": "Dany concentrat",
      "shape": "blade",
      "color": [
        219,
        94,
        83
      ],
      "hp": 0.78,
      "atk": 1.13,
      "effect": "finish",
      "value": 0.32,
      "cooldown": 2,
      "skill": "+32% de dany contra enemics amb menys del 35% de vida.",
      "limit": "Molt fràgil."
    },
    "vortex": {
      "name": "Vòrtex",
      "role": "Atac múltiple",
      "shape": "wing",
      "color": [
        151,
        124,
        223
      ],
      "hp": 0.91,
      "atk": 0.86,
      "atkcd": 0.94,
      "effect": "splash",
      "value": 0.4,
      "cooldown": 3,
      "skill": "Picada secundària: 40% de dany a 2 enemics propers cada 3 s.",
      "limit": "Menys atac directe."
    }
  },
  "giant": {
    "colos": {
      "name": "Colós",
      "role": "Tanc",
      "shape": "armor",
      "color": [
        211,
        167,
        96
      ],
      "hp": 1.23,
      "atk": 0.78,
      "speed": 0.85,
      "effect": "resist",
      "value": 0.12,
      "cooldown": 0,
      "skill": "Rep un 12% menys de dany directe.",
      "limit": "Menys dany i moviment."
    },
    "titan": {
      "name": "Tità",
      "role": "Àrea",
      "shape": "hammer",
      "color": [
        228,
        116,
        87
      ],
      "hp": 0.87,
      "atk": 1.15,
      "atkcd": 1.08,
      "effect": "stunarea",
      "value": 0.4,
      "cooldown": 5,
      "skill": "Atordeix fins a 3 enemics a 65 px durant 0,4 s cada 5 s.",
      "limit": "Menys vida i freqüència d'atac."
    }
  },
  "himalayan": {
    "muntanya": {
      "name": "Muntanya",
      "role": "Tanc",
      "shape": "armor",
      "color": [
        167,
        183,
        202
      ],
      "hp": 1.23,
      "atk": 0.79,
      "speed": 0.9,
      "effect": "resist",
      "value": 0.12,
      "cooldown": 0,
      "skill": "Rep un 12% menys de dany directe.",
      "limit": "Menys dany i moviment."
    },
    "allau": {
      "name": "Allau",
      "role": "Control",
      "shape": "hammer",
      "color": [
        116,
        202,
        232
      ],
      "hp": 0.9,
      "atk": 1.07,
      "effect": "slowarea",
      "value": 2.5,
      "cooldown": 4,
      "skill": "Alenteix fins a 3 enemics a 65 px durant 2,5 s cada 4 s.",
      "limit": "Menys vida."
    }
  },
  "light": {
    "solar": {
      "name": "Solar",
      "role": "Dany a distància",
      "shape": "sun",
      "color": [
        248,
        195,
        90
      ],
      "hp": 0.83,
      "atk": 1.13,
      "range": 1.1,
      "atkcd": 1.08,
      "effect": "splash",
      "value": 0.42,
      "cooldown": 4,
      "skill": "Esclat de llum: 42% de dany a 2 enemics propers cada 4 s.",
      "limit": "Menys vida i freqüència d'atac."
    },
    "lunar": {
      "name": "Lunar",
      "role": "Control",
      "shape": "halo",
      "color": [
        139,
        177,
        242
      ],
      "hp": 1.08,
      "atk": 0.79,
      "range": 1.08,
      "effect": "slowarea",
      "value": 2.7,
      "cooldown": 4,
      "skill": "Alenteix fins a 3 enemics a 65 px durant 2,7 s cada 4 s.",
      "limit": "Menys dany."
    }
  },
  "queen": {
    "regent": {
      "name": "Regent",
      "role": "Protecció",
      "shape": "crown",
      "color": [
        238,
        199,
        91
      ],
      "hp": 1.13,
      "atk": 0.78,
      "effect": "shield",
      "value": 2.5,
      "cooldown": 4,
      "skill": "Protegeix fins a 3 aliades a 100 px durant 2,5 s cada 4 s.",
      "limit": "Menys atac."
    },
    "emperadriu": {
      "name": "Emperadriu",
      "role": "Ofensiva",
      "shape": "crown",
      "color": [
        191,
        115,
        228
      ],
      "hp": 0.88,
      "atk": 1.13,
      "atkcd": 1.05,
      "effect": "splash",
      "value": 0.4,
      "cooldown": 4,
      "skill": "Pols reial extra: 40% de dany a 2 enemics propers cada 4 s.",
      "limit": "Menys vida i freqüència d'atac."
    }
  }
}
