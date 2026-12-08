# Kategorijų pavadinimai lietuviškai (rodomi vartotojui)
CATEGORY_NAMES = {
    "milk": "Pienas",
    "yogurt": "Jogurtai ir kefyrai",
    "butter": "Sviestas",
    "cheese": "Sūriai ir varškė",
    "eggs": "Kiaušiniai",
    "bread": "Duona",
    "coffee": "Kava",
    "tea": "Arbata",
    "sweets": "Saldumynai",
    "soft_drinks": "Gaivieji gėrimai",
    "water": "Vanduo",
    "juice": "Sultys",
    "pasta_grains": "Makaronai ir kruopos",
    "fruit": "Vaisiai",
    "vegetables": "Daržovės",
    "snacks": "Užkandžiai",
}

PRODUCTS = [
    # ==========================================================
    # --- Pienas ---
    # ==========================================================
    {
        "category": "milk",
        "brand": "Dvaro",
        "name": "Dvaro pienas",
        "kind": "pienas",   # kas tai per prekė – pagal tai renkama bendra prekė
        "unit": "l",
        "sizes": [1, 2],
        "price_per_unit": 1.20,        # € už 1 l
        "attributes": {
            "fat_pct": [2.5, 3.2],
        },
    },
    {
        "category": "milk",
        "brand": "Rokiškio",
        "name": "Rokiškio naminis pienas",
        "kind": "pienas",
        "unit": "l",
        "sizes": [1, 2],
        "price_per_unit": 1.15,
        "attributes": {
            "fat_pct": [2.5, 3.5],
        },
    },
    {
        "category": "milk",
        "brand": "Pieno žvaigždės",
        "name": "Pieno žvaigždės pienas",
        "kind": "pienas",
        "unit": "l",
        "sizes": [1, 2],
        "price_per_unit": 1.10,
        "attributes": {
            "fat_pct": [1.5, 2.5, 3.5],
        },
    },
    {
        "category": "milk",
        "brand": "Žemaitijos",
        "name": "Žemaitijos pienas",
        "kind": "pienas",
        "unit": "l",
        "sizes": [1, 2],
        "price_per_unit": 1.25,
        "attributes": {
            "fat_pct": [2.5, 3.5],
        },
    },

    # ==========================================================
    # --- Jogurtai ir kefyrai ---
    # ==========================================================
    {
        "category": "yogurt",
        "brand": "Activia",
        "name": "Activia jogurtas",
        "kind": "jogurtas",
        "unit": "g",
        "sizes": [140],
        "price_per_unit": 6.40,        # € už 1 kg
        "attributes": {
            "flavor": ["natūralus", "braškių", "mėlynių", "persikų"],
        },
    },
    {
        "category": "yogurt",
        "brand": "Rokiškio",
        "name": "Rokiškio jogurtas",
        "kind": "jogurtas",
        "unit": "g",
        "sizes": [400],
        "price_per_unit": 4.50,
        "attributes": {
            "flavor": ["natūralus", "vyšnių"],
        },
    },
    {
        "category": "yogurt",
        "brand": "Svalya",
        "name": "Svalya graikiškas jogurtas",
        "kind": "jogurtas",
        "unit": "g",
        "sizes": [400],
        "price_per_unit": 5.20,
        "attributes": {
            "flavor": ["natūralus", "braškių", "vanilės"],
        },
    },
    {
        "category": "yogurt",
        "brand": "Dvaro",
        "name": "Dvaro kefyras",
        "kind": "kefyras",
        "unit": "l",
        "sizes": [0.5, 1],
        "price_per_unit": 1.60,
        "attributes": {
            "fat_pct": [2.5, 3.2],
        },
    },
    {
        "category": "yogurt",
        "brand": "Rokiškio",
        "name": "Rokiškio kefyras",
        "kind": "kefyras",
        "unit": "l",
        "sizes": [1],
        "price_per_unit": 1.50,
        "attributes": {
            "fat_pct": [1.0, 2.5],
        },
    },

    # ==========================================================
    # --- Sviestas ---
    # ==========================================================
    {
        "category": "butter",
        "brand": "Saulės pievos",
        "name": "Saulės pievos sviestas",
        "kind": "sviestas",
        "unit": "g",
        "sizes": [200],
        "price_per_unit": 5.95,
        "attributes": {
            "fat_pct": [82],
        },
    },
    {
        "category": "butter",
        "brand": "Rokiškio",
        "name": "Rokiškio sviestas",
        "kind": "sviestas",
        "unit": "g",
        "sizes": [200],
        "price_per_unit": 7.95,
        "attributes": {
            "fat_pct": [82],
        },
    },
    {
        "category": "butter",
        "brand": "Dvaro",
        "name": "Dvaro sviestas",
        "kind": "sviestas",
        "unit": "g",
        "sizes": [200],
        "price_per_unit": 6.50,
        "attributes": {
            "fat_pct": [72.5, 82],
        },
    },
    {
        "category": "butter",
        "brand": "Valio",
        "name": "Valio sviestas",
        "kind": "sviestas",
        "unit": "g",
        "sizes": [200, 500],
        "price_per_unit": 8.50,
        "attributes": {
            "fat_pct": [82],
        },
    },

    # ==========================================================
    # --- Sūriai ir varškė ---
    # ==========================================================
    {
        "category": "cheese",
        "brand": "Džiugas",
        "name": "Džiugas kietasis sūris",
        "kind": "kietasis sūris",
        "unit": "g",
        "sizes": [180, 300],
        "price_per_unit": 25.00,
        "attributes": {
            "aging": ["12 mėn.", "24 mėn.", "36 mėn."],
        },
    },
    {
        "category": "cheese",
        "brand": "Rokiškio",
        "name": "Rokiškio fermentinis sūris",
        "kind": "fermentinis sūris",
        "unit": "g",
        "sizes": [250, 500],
        "price_per_unit": 9.50,
        "attributes": {
            "type": ["gouda", "edam"],
        },
    },
    {
        "category": "cheese",
        "brand": "Galbani",
        "name": "Galbani mozzarella sūris",
        "kind": "mozzarella sūris",
        "unit": "g",
        "sizes": [125],
        "price_per_unit": 14.00,
        "attributes": {},
    },
    {
        "category": "cheese",
        "brand": "Dvaro",
        "name": "Dvaro varškė",
        "kind": "varškė",
        "unit": "g",
        "sizes": [200, 400],
        "price_per_unit": 5.00,
        "attributes": {
            "fat_pct": [0.5, 9],
        },
    },
    {
        "category": "cheese",
        "brand": "Rokiškio",
        "name": "Rokiškio varškė",
        "kind": "varškė",
        "unit": "g",
        "sizes": [200],
        "price_per_unit": 5.40,
        "attributes": {
            "fat_pct": [5],
        },
    },

    # ==========================================================
    # --- Kiaušiniai ---
    # ==========================================================
    {
        "category": "eggs",
        "brand": "Vilniaus paukštynas",
        "name": "Vilniaus paukštynas kiaušiniai",
        "kind": "kiaušiniai",
        "unit": "vnt",
        "sizes": [10, 30],
        "price_per_unit": 0.25,        # € už 1 vnt.
        "attributes": {
            "egg_size": ["M", "L"],
        },
    },
    {
        "category": "eggs",
        "brand": "Ūkio",
        "name": "Ūkio laisvai laikomų vištų kiaušiniai",
        "kind": "kiaušiniai",
        "unit": "vnt",
        "sizes": [10],
        "price_per_unit": 0.35,
        "attributes": {
            "egg_size": ["L"],
        },
    },

    # ==========================================================
    # --- Duona ---
    # ==========================================================
    {
        "category": "bread",
        "brand": "Vilniaus",
        "name": "Vilniaus Bočių duona",
        "kind": "duona",
        "unit": "g",
        "sizes": [400, 800],
        "price_per_unit": 1.80,
        "attributes": {
            "sliced": ["pjaustyta", "nepjaustyta"],
        },
    },
    {
        "category": "bread",
        "brand": "Morta",
        "name": "Morta duona su medumi",
        "kind": "duona",
        "unit": "g",
        "sizes": [500],
        "price_per_unit": 1.50,
        "attributes": {
            "sliced": ["nepjaustyta"],
        },
    },
    {
        "category": "bread",
        "brand": "Gardėsis",
        "name": "Gardėsis baltas batonas",
        "kind": "batonas",
        "unit": "g",
        "sizes": [400],
        "price_per_unit": 3.00,
        "attributes": {
            "sliced": ["pjaustytas", "nepjaustytas"],
        },
    },
    {
        "category": "bread",
        "brand": "Biržų",
        "name": "Biržų duona su saulėgrąžomis",
        "kind": "duona",
        "unit": "g",
        "sizes": [400, 800],
        "price_per_unit": 3.20,
        "attributes": {
            "sliced": ["pjaustyta"],
        },
    },
    {
        "category": "bread",
        "brand": "Fazer",
        "name": "Fazer skrudinimo duona",
        "kind": "skrudinimo duona",
        "unit": "g",
        "sizes": [500],
        "price_per_unit": 4.00,
        "attributes": {
            "type": ["balta", "pilno grūdo"],
        },
    },

    # ==========================================================
    # --- Kava ---
    # ==========================================================
    {
        "category": "coffee",
        "brand": "Illy",
        "name": "Illy Espresso Classico kava",
        "kind": "kava",
        "unit": "g",
        "sizes": [250, 500],
        "price_per_unit": 35.00,
        "attributes": {
            "type": ["malta", "pupelės"],
        },
    },
    {
        "category": "coffee",
        "brand": "Lavazza",
        "name": "Lavazza Qualita Oro kava",
        "kind": "kava",
        "unit": "g",
        "sizes": [250, 500],
        "price_per_unit": 22.36,
        "attributes": {
            "type": ["malta", "pupelės"],
        },
    },
    {
        "category": "coffee",
        "brand": "Jacobs",
        "name": "Jacobs Krönung kava",
        "kind": "kava",
        "unit": "g",
        "sizes": [250, 500],
        "price_per_unit": 20.00,
        "attributes": {
            "type": ["malta", "pupelės"],
        },
    },
    {
        "category": "coffee",
        "brand": "Paulig",
        "name": "Paulig Presidentti kava",
        "kind": "kava",
        "unit": "g",
        "sizes": [500],
        "price_per_unit": 18.00,
        "attributes": {
            "type": ["malta", "pupelės"],
        },
    },
    {
        "category": "coffee",
        "brand": "Nescafé",
        "name": "Nescafé Gold tirpioji kava",
        "kind": "tirpioji kava",
        "unit": "g",
        "sizes": [100, 200],
        "price_per_unit": 55.00,
        "attributes": {},
    },

    # ==========================================================
    # --- Arbata ---
    # ==========================================================
    {
        "category": "tea",
        "brand": "Lipton",
        "name": "Lipton arbata",
        "kind": "arbata",
        "unit": "vnt",
        "sizes": [20, 50],
        "price_per_unit": 0.09,        # € už 1 arbatžolių pakelį
        "attributes": {
            "type": ["juodoji", "žalioji", "citrininė"],
        },
    },
    {
        "category": "tea",
        "brand": "Ahmad Tea",
        "name": "Ahmad Tea arbata",
        "kind": "arbata",
        "unit": "vnt",
        "sizes": [25],
        "price_per_unit": 0.12,
        "attributes": {
            "type": ["Earl Grey", "English Breakfast"],
        },
    },
    {
        "category": "tea",
        "brand": "Greenfield",
        "name": "Greenfield žalioji arbata",
        "kind": "arbata",
        "unit": "vnt",
        "sizes": [25],
        "price_per_unit": 0.11,
        "attributes": {},
    },

    # ==========================================================
    # --- Saldumynai (šokoladas ir saldainiai) ---
    # ==========================================================
    {
        "category": "sweets",
        "brand": "Milka",
        "name": "Milka pieninis šokoladas",
        "kind": "pieninis šokoladas",
        "unit": "g",
        "sizes": [95],
        "price_per_unit": 23.05,
        "attributes": {
            "flavor": ["su lazdynų riešutais", "alpių pieno", "su braškėmis", "su ryžių traškučiais"],
        },
    },
    {
        "category": "sweets",
        "brand": "Lindt",
        "name": "Lindt Excellence juodasis šokoladas",
        "kind": "juodasis šokoladas",
        "unit": "g",
        "sizes": [100],
        "price_per_unit": 45.90,
        "attributes": {
            "cocoa": ["70%", "85%"],
        },
    },
    {
        "category": "sweets",
        "brand": "Rūta",
        "name": "Rūta pieninis šokoladas",
        "kind": "pieninis šokoladas",
        "unit": "g",
        "sizes": [100, 200],
        "price_per_unit": 16.90,
        "attributes": {
            "flavor": ["klasikinis", "su riešutais", "su razinomis"],
        },
    },
    {
        "category": "sweets",
        "brand": "Ritter Sport",
        "name": "Ritter Sport šokoladas",
        "kind": "pieninis šokoladas",
        "unit": "g",
        "sizes": [100],
        "price_per_unit": 21.90,
        "attributes": {
            "flavor": ["su lazdynų riešutais", "jogurtinis"],
        },
    },
    {
        "category": "sweets",
        "brand": "Karūna",
        "name": "Karūna juodasis šokoladas",
        "kind": "juodasis šokoladas",
        "unit": "g",
        "sizes": [100],
        "price_per_unit": 15.90,
        "attributes": {
            "cocoa": ["50%", "70%"],
        },
    },
    {
        "category": "sweets",
        "brand": "Sour Patch",
        "name": "Sour Patch Kids guminukai",
        "kind": "guminukai",
        "unit": "g",
        "sizes": [99],
        "price_per_unit": 28.18,
        "attributes": {},
    },
    {
        "category": "sweets",
        "brand": "Haribo",
        "name": "Haribo guminukai",
        "kind": "guminukai",
        "unit": "g",
        "sizes": [100, 200],
        "price_per_unit": 15.90,
        "attributes": {
            "type": ["Goldbären", "Happy Cola"],
        },
    },
    {
        "category": "sweets",
        "brand": "Rūta",
        "name": "Rūta Karvutė saldainiai",
        "kind": "saldainiai",
        "unit": "g",
        "sizes": [150, 300],
        "price_per_unit": 14.00,
        "attributes": {},
    },

    # ==========================================================
    # --- Gaivieji ir energiniai gėrimai ---
    # ==========================================================
    {
        "category": "soft_drinks",
        "brand": "Coca-Cola",
        "name": "Coca-Cola gazuotas gėrimas",
        "kind": "kola",
        "unit": "l",
        "sizes": [0.5, 1.5],
        "price_per_unit": 1.90,
        "attributes": {
            "type": ["original", "zero"],
        },
    },
    {
        "category": "soft_drinks",
        "brand": "Sprite",
        "name": "Sprite gaivusis gėrimas",
        "kind": "gazuotas gėrimas",
        "unit": "ml",
        "sizes": [330, 500, 850],
        "price_per_unit": 1.99,
        "attributes": {},
    },
    {
        "category": "soft_drinks",
        "brand": "Fanta",
        "name": "Fanta gazuotas gėrimas",
        "kind": "gazuotas gėrimas",
        "unit": "l",
        "sizes": [0.5, 1.5],
        "price_per_unit": 1.80,
        "attributes": {
            "flavor": ["apelsinų", "exotic"],
        },
    },
    {
        "category": "soft_drinks",
        "brand": "Pepsi",
        "name": "Pepsi gazuotas gėrimas",
        "kind": "kola",
        "unit": "l",
        "sizes": [0.5, 1.5],
        "price_per_unit": 1.70,
        "attributes": {
            "type": ["original", "max"],
        },
    },
    {
        "category": "soft_drinks",
        "brand": "Volfas Engelman",
        "name": "Volfas Engelman gira",
        "kind": "gira",
        "unit": "l",
        "sizes": [0.5, 1.5],
        "price_per_unit": 1.60,
        "attributes": {
            "type": ["klasikinė", "šviesi"],
        },
    },
    {
        "category": "soft_drinks",
        "brand": "Red Bull",
        "name": "Red Bull energinis gėrimas",
        "kind": "energinis gėrimas",
        "unit": "ml",
        "sizes": [250, 355],
        "price_per_unit": 6.76,
        "attributes": {
            "type": ["original", "sugarfree", "tropical"],
        },
    },
    {
        "category": "soft_drinks",
        "brand": "Brite",
        "name": "Brite natūralus energinis gėrimas",
        "kind": "energinis gėrimas",
        "unit": "ml",
        "sizes": [330],
        "price_per_unit": 6.03,
        "attributes": {
            "flavor": ["citrina ir laimas", "uogos"],
        },
    },
    {
        "category": "soft_drinks",
        "brand": "Monster",
        "name": "Monster Energy energinis gėrimas",
        "kind": "energinis gėrimas",
        "unit": "ml",
        "sizes": [500],
        "price_per_unit": 4.20,
        "attributes": {
            "type": ["original", "ultra"],
        },
    },

    # ==========================================================
    # --- Vanduo ---
    # ==========================================================
    {
        "category": "water",
        "brand": "Neptūnas",
        "name": "Neptūnas mineralinis vanduo",
        "kind": "mineralinis vanduo",
        "unit": "l",
        "sizes": [0.5, 1, 1.5],
        "price_per_unit": 0.60,
        "attributes": {
            "type": ["gazuotas", "negazuotas"],
        },
    },
    {
        "category": "water",
        "brand": "Akvilė",
        "name": "Akvilė natūralus mineralinis vanduo",
        "kind": "mineralinis vanduo",
        "unit": "l",
        "sizes": [0.5, 1, 1.5],
        "price_per_unit": 0.55,
        "attributes": {
            "type": ["gazuotas", "negazuotas"],
        },
    },
    {
        "category": "water",
        "brand": "Vytautas",
        "name": "Vytautas mineralinis vanduo",
        "kind": "mineralinis vanduo",
        "unit": "l",
        "sizes": [0.5, 1, 1.5],
        "price_per_unit": 0.80,
        "attributes": {},
    },

    # ==========================================================
    # --- Sultys ---
    # ==========================================================
    {
        "category": "juice",
        "brand": "Cido",
        "name": "Cido sultys",
        "kind": "sultys",
        "unit": "l",
        "sizes": [1],
        "price_per_unit": 1.90,
        "attributes": {
            "flavor": ["apelsinų", "obuolių", "multivitaminų"],
        },
    },
    {
        "category": "juice",
        "brand": "Elmenhorster",
        "name": "Elmenhorster sultys",
        "kind": "sultys",
        "unit": "l",
        "sizes": [1],
        "price_per_unit": 1.70,
        "attributes": {
            "flavor": ["apelsinų", "obuolių"],
        },
    },
    {
        "category": "juice",
        "brand": "Rauch",
        "name": "Rauch Happy Day sultys",
        "kind": "sultys",
        "unit": "l",
        "sizes": [1],
        "price_per_unit": 2.90,
        "attributes": {
            "flavor": ["apelsinų", "ananasų"],
        },
    },

    # ==========================================================
    # --- Makaronai ir kruopos ---
    # ==========================================================
    {
        "category": "pasta_grains",
        "brand": "Barilla",
        "name": "Barilla makaronai",
        "kind": "makaronai",
        "unit": "g",
        "sizes": [500, 1000],
        "price_per_unit": 3.20,
        "attributes": {
            "type": ["spagečiai", "penne", "fusilli", "farfalle"],
        },
    },
    {
        "category": "pasta_grains",
        "brand": "Panzani",
        "name": "Panzani makaronai",
        "kind": "makaronai",
        "unit": "g",
        "sizes": [500, 1000],
        "price_per_unit": 2.60,
        "attributes": {
            "type": ["spagečiai", "penne"],
        },
    },
    {
        "category": "pasta_grains",
        "brand": "Malsena",
        "name": "Malsena makaronai",
        "kind": "makaronai",
        "unit": "g",
        "sizes": [500],
        "price_per_unit": 1.80,
        "attributes": {
            "type": ["spagečiai", "kriauklytės"],
        },
    },
    {
        "category": "pasta_grains",
        "brand": "Malsena",
        "name": "Malsena grikiai",
        "kind": "grikiai",
        "unit": "g",
        "sizes": [400, 800],
        "price_per_unit": 2.50,
        "attributes": {},
    },
    {
        "category": "pasta_grains",
        "brand": "Ūkio",
        "name": "Ūkio ryžiai",
        "kind": "ryžiai",
        "unit": "g",
        "sizes": [500, 1000],
        "price_per_unit": 2.80,
        "attributes": {
            "type": ["ilgagrūdžiai", "basmati"],
        },
    },
    {
        "category": "pasta_grains",
        "brand": "Malsena",
        "name": "Malsena avižiniai dribsniai",
        "kind": "avižiniai dribsniai",
        "unit": "g",
        "sizes": [500, 1000],
        "price_per_unit": 1.60,
        "attributes": {},
    },

    # ==========================================================
    # --- Vaisiai ---
    # ==========================================================
    {
        "category": "fruit",
        "brand": "Chiquita",
        "name": "Chiquita bananai",
        "kind": "bananai",
        "unit": "kg",
        "sizes": [1],
        "price_per_unit": 1.49,
        "attributes": {},
    },
    {
        "category": "fruit",
        "brand": "Jaffa",
        "name": "Jaffa apelsinai",
        "kind": "apelsinai",
        "unit": "kg",
        "sizes": [1, 2],
        "price_per_unit": 1.79,
        "attributes": {},
    },
    {
        "category": "fruit",
        "brand": "Ligol",
        "name": "Ligol obuoliai",
        "kind": "obuoliai",
        "unit": "kg",
        "sizes": [1],
        "price_per_unit": 1.60,
        "attributes": {
            "variety": ["Gala", "Golden"],
        },
    },
    {
        "category": "fruit",
        "brand": "Zespri",
        "name": "Zespri kiviai",
        "kind": "kiviai",
        "unit": "kg",
        "sizes": [0.5],
        "price_per_unit": 6.00,
        "attributes": {
            "color": ["žalieji", "geltonieji"],
        },
    },

    # ==========================================================
    # --- Daržovės ---
    # ==========================================================
    {
        "category": "vegetables",
        "brand": "Ūkio",
        "name": "Ūkio bulvės",
        "kind": "bulvės",
        "unit": "kg",
        "sizes": [2, 5],
        "price_per_unit": 0.90,
        "attributes": {},
    },
    {
        "category": "vegetables",
        "brand": "Ūkio",
        "name": "Ūkio morkos",
        "kind": "morkos",
        "unit": "kg",
        "sizes": [1],
        "price_per_unit": 1.10,
        "attributes": {},
    },
    {
        "category": "vegetables",
        "brand": "Ūkio",
        "name": "Ūkio svogūnai",
        "kind": "svogūnai",
        "unit": "kg",
        "sizes": [1],
        "price_per_unit": 1.00,
        "attributes": {},
    },
    {
        "category": "vegetables",
        "brand": "Bonduelle",
        "name": "Bonduelle konservuoti kukurūzai",
        "kind": "konservuoti kukurūzai",
        "unit": "g",
        "sizes": [340],
        "price_per_unit": 6.00,
        "attributes": {},
    },
    {
        "category": "vegetables",
        "brand": "Bonduelle",
        "name": "Bonduelle konservuoti žirneliai",
        "kind": "konservuoti žirneliai",
        "unit": "g",
        "sizes": [400],
        "price_per_unit": 4.50,
        "attributes": {},
    },

    # ==========================================================
    # --- Užkandžiai ---
    # ==========================================================
    {
        "category": "snacks",
        "brand": "Mr.Check",
        "name": "Mr.Check spraginti kukurūzai",
        "kind": "spraginti kukurūzai",
        "unit": "g",
        "sizes": [150],
        "price_per_unit": 9.93,
        "attributes": {
            "flavor": ["su druska"],
        },
    },
    {
        "category": "snacks",
        "brand": "Mr.Check",
        "name": "Mr.Check spraginti kukurūzai",
        "kind": "spraginti kukurūzai",
        "unit": "g",
        "sizes": [200],
        "price_per_unit": 8.25,
        "attributes": {
            "flavor": ["karamelizuoti"],
        },
    },
    {
        "category": "snacks",
        "brand": "Samlip",
        "name": "Samlip jūrų dumblių užkandis",
        "kind": "jūrų dumblių užkandis",
        "unit": "g",
        "sizes": [12],
        "price_per_unit": 174.17,      # € už 1 kg
        "attributes": {
            "flavor": ["vasabio skonio", "su druska"],
        },
    },
]
