
"""
Líneas evolutivas TRE – lineal, divergente y convergente.
"""

# Each entry: root name -> structure
# type: linear | divergent | convergent
# For divergent: from base, branches to several
# For convergent: several pre-evos can lead to same or shared methods

EVO_DATA = {
    "eevee": {
        "type": "divergent",
        "root": "Eevee",
        "branches": [
            ("Vaporeon", "Piedra Agua"),
            ("Jolteon", "Piedra Trueno"),
            ("Flareon", "Piedra Fuego"),
            ("Espeon", "Felicidad (día)"),
            ("Umbreon", "Felicidad (noche)"),
            ("Leafeon", "Piedra Hoja / musgo"),
            ("Glaceon", "Piedra Hielo / hielo"),
            ("Sylveon", "Amistad + movimiento hada"),
        ],
    },
    "tyrogue": {
        "type": "divergent",
        "root": "Tyrogue",
        "branches": [
            ("Hitmonlee", "Nv.20 Atk > Def"),
            ("Hitmonchan", "Nv.20 Atk < Def"),
            ("Hitmontop", "Nv.20 Atk = Def"),
        ],
    },
    "oddish": {
        "type": "divergent",
        "root": "Oddish",
        "branches": [
            ("Gloom", "Nv.21"),
            ("Vileplume", "Gloom + Piedra Hoja"),
            ("Bellossom", "Gloom + Piedra Solar"),
        ],
    },
    "poliwag": {
        "type": "divergent",
        "root": "Poliwag",
        "branches": [
            ("Poliwhirl", "Nv.25"),
            ("Poliwrath", "Poliwhirl + Piedra Agua"),
            ("Politoed", "Poliwhirl + Roca del Rey"),
        ],
    },
    "slowpoke": {
        "type": "divergent",
        "root": "Slowpoke",
        "branches": [
            ("Slowbro", "Nv.37"),
            ("Slowking", "Roca del Rey"),
        ],
    },
    "scyther": {
        "type": "divergent",
        "root": "Scyther",
        "branches": [
            ("Scizor", "Piedra Link"),
            ("Kleavor", "Piedra Sagrada (TRE)"),
        ],
    },
    # Piedra Sagrada alterna en ambos sentidos (la fuente lo marca "y viceversa").
    # Qwilfish <-> Qwilfish de Hisui (P.Sagrada), Hisui -> Overqwil (nivel 50),
    # Overqwil <-> Qwoltfish (P.Sagrada). Qwoltfish = Shibirifegu en la fuente antigua.
    "qwilfish": {
        "type": "linear",
        "chain": [
            ("Qwilfish", None),
            ("Qwilfish de Hisui", "Piedra Sagrada (ida y vuelta)"),
            ("Overqwil", "Nivel 50 desde la forma Hisui"),
            ("Qwoltfish", "Piedra Sagrada (ida y vuelta)"),
        ],
    },
    "sneasel": {
        "type": "divergent",
        "root": "Sneasel",
        "branches": [
            ("Weavile", "Garra Afilada + noche"),
            ("Sneasler", "Hisui + Piedra Link / P.Sagrada"),
        ],
    },
    "applin": {
        "type": "divergent",
        "root": "Applin",
        "branches": [
            ("Flapple", "Manzana Ácida"),
            ("Appletun", "Manzana Dulce"),
            ("Dipplin", "Manzana Melosa"),
            ("Hydrapple", "Dipplin + Bramido Dragón"),
        ],
    },
    "charcadet": {
        "type": "divergent",
        "root": "Charcadet",
        "branches": [
            ("Armarouge", "Armadura auspiciosa"),
            ("Ceruledge", "Armadura maldita"),
        ],
    },
    "wurmple": {
        "type": "divergent",
        "root": "Wurmple",
        "branches": [
            ("Silcoon → Beautifly", "Nv.7 / Nv.10"),
            ("Cascoon → Dustox", "Nv.7 / Nv.10"),
        ],
    },
    "ralts": {
        "type": "divergent",
        "root": "Ralts",
        "branches": [
            ("Kirlia", "Nv.20"),
            ("Gardevoir", "Kirlia Nv.30"),
            ("Gallade", "Kirlia macho + Piedra Alba"),
        ],
    },
    "cubone": {
        "type": "linear",
        "chain": [("Cubone", None), ("Marowak", "Nv.28"), ("Guardia", "Nv.105 (TRE)")],
    },
    "charmander": {
        "type": "linear",
        "chain": [("Charmander", None), ("Charmeleon", "Nv.16"), ("Charizard", "Nv.36")],
    },
    "bulbasaur": {
        "type": "linear",
        "chain": [("Bulbasaur", None), ("Ivysaur", "Nv.16"), ("Venusaur", "Nv.32")],
    },
    "squirtle": {
        "type": "linear",
        "chain": [("Squirtle", None), ("Wartortle", "Nv.16"), ("Blastoise", "Nv.36")],
    },
    "pichu": {
        "type": "linear",
        "chain": [("Pichu", None), ("Pikachu", "Felicidad"), ("Raichu", "Piedratrueno")],
    },
    "magikarp": {
        "type": "linear",
        "chain": [("Magikarp", None), ("Gyarados", "Nv.20")],
    },
    "dratini": {
        "type": "linear",
        "chain": [("Dratini", None), ("Dragonair", "Nv.30"), ("Dragonite", "Nv.55")],
    },
    # Convergent-style examples (several species / methods toward related forms)
    "rockruff": {
        "type": "divergent",
        "root": "Rockruff",
        "branches": [
            ("Lycanroc Día", "Nv.25 día"),
            ("Lycanroc Noche", "Nv.25 noche"),
            ("Lycanroc Crepúsculo", "Nv.25 atardecer"),
        ],
    },
}

# Flat fallback linear lines (name lower -> list of stage names)
LINEAR_FALLBACK = {
    "bulbasaur": ["Bulbasaur", "Ivysaur", "Venusaur"],
    "charmander": ["Charmander", "Charmeleon", "Charizard"],
    "squirtle": ["Squirtle", "Wartortle", "Blastoise"],
    "caterpie": ["Caterpie", "Metapod", "Butterfree"],
    "weedle": ["Weedle", "Kakuna", "Beedrill"],
    "pidgey": ["Pidgey", "Pidgeotto", "Pidgeot"],
    "rattata": ["Rattata", "Raticate"],
    "spearow": ["Spearow", "Fearow"],
    "ekans": ["Ekans", "Arbok"],
    "sandshrew": ["Sandshrew", "Sandslash"],
    "nidoran♀": ["Nidoran♀", "Nidorina", "Nidoqueen"],
    "nidoran♂": ["Nidoran♂", "Nidorino", "Nidoking"],
    "zubat": ["Zubat", "Golbat", "Crobat"],
    "diglett": ["Diglett", "Dugtrio"],
    "meowth": ["Meowth", "Persian"],
    "psyduck": ["Psyduck", "Golduck"],
    "mankey": ["Mankey", "Primeape", "Annihilape"],
    "growlithe": ["Growlithe", "Arcanine"],
    "abra": ["Abra", "Kadabra", "Alakazam"],
    "machop": ["Machop", "Machoke", "Machamp"],
    "bellsprout": ["Bellsprout", "Weepinbell", "Victreebel"],
    "tentacool": ["Tentacool", "Tentacruel"],
    "geodude": ["Geodude", "Graveler", "Golem"],
    "ponyta": ["Ponyta", "Rapidash"],
    "magnemite": ["Magnemite", "Magneton", "Magnezone"],
    "doduo": ["Doduo", "Dodrio"],
    "seel": ["Seel", "Dewgong"],
    "grimer": ["Grimer", "Muk"],
    "shellder": ["Shellder", "Cloyster"],
    "gastly": ["Gastly", "Haunter", "Gengar"],
    "drowzee": ["Drowzee", "Hypno"],
    "krabby": ["Krabby", "Kingler"],
    "voltorb": ["Voltorb", "Electrode"],
    "exeggcute": ["Exeggcute", "Exeggutor"],
    "cubone": ["Cubone", "Marowak", "Guardia"],
    "koffing": ["Koffing", "Weezing"],
    "rhyhorn": ["Rhyhorn", "Rhydon", "Rhyperior"],
    "horsea": ["Horsea", "Seadra", "Kingdra"],
    "goldeen": ["Goldeen", "Seaking"],
    "staryu": ["Staryu", "Starmie"],
    "magikarp": ["Magikarp", "Gyarados"],
    "omanyte": ["Omanyte", "Omastar"],
    "kabuto": ["Kabuto", "Kabutops"],
    "dratini": ["Dratini", "Dragonair", "Dragonite"],
    "chikorita": ["Chikorita", "Bayleef", "Meganium"],
    "cyndaquil": ["Cyndaquil", "Quilava", "Typhlosion"],
    "totodile": ["Totodile", "Croconaw", "Feraligatr"],
    "mareep": ["Mareep", "Flaaffy", "Ampharos"],
    "hoppip": ["Hoppip", "Skiploom", "Jumpluff"],
    "swinub": ["Swinub", "Piloswine", "Mamoswine"],
    "larvitar": ["Larvitar", "Pupitar", "Tyranitar"],
    "slakoth": ["Slakoth", "Vigoroth", "Slaking"],
    "bagon": ["Bagon", "Shelgon", "Salamence"],
    "beldum": ["Beldum", "Metang", "Metagross"],
    "feebas": ["Feebas", "Milotic"],
    "shinx": ["Shinx", "Luxio", "Luxray"],
    "gible": ["Gible", "Gabite", "Garchomp"],
    "riolu": ["Riolu", "Lucario"],
    "froakie": ["Froakie", "Frogadier", "Greninja"],
    "fletchling": ["Fletchling", "Fletchinder", "Talonflame"],
    "goomy": ["Goomy", "Sliggoo", "Goodra"],
    "rowlet": ["Rowlet", "Dartrix", "Decidueye"],
    "litten": ["Litten", "Torracat", "Incineroar"],
    "popplio": ["Popplio", "Brionne", "Primarina"],
    "jangmo-o": ["Jangmo-o", "Hakamo-o", "Kommo-o"],
    "dreepy": ["Dreepy", "Drakloak", "Dragapult"],
    "frigibax": ["Frigibax", "Arctibax", "Baxcalibur"],
}


def find_evo_entry(name: str):
    if not name:
        return None
    key = name.lower().strip()
    # direct
    if key in EVO_DATA:
        return EVO_DATA[key]
    # search if name is in any branch/chain
    for k, data in EVO_DATA.items():
        if data.get("root", "").lower() == key:
            return data
        if data.get("type") == "divergent":
            for bname, _ in data.get("branches", []):
                if key in bname.lower() or bname.lower() in key:
                    return data
        if data.get("type") == "linear":
            for stage, _ in data.get("chain", []):
                if stage.lower() == key:
                    return data
    return None


def format_evolution(name: str):
    """
    Returns list of lines to print describing evolution
    as linear, divergent or convergent.
    """
    entry = find_evo_entry(name)
    lines = []
    if entry:
        et = entry["type"]
        if et == "divergent":
            lines.append(f"  Tipo: EVOLUCIÓN DIVERGENTE (1 origen → varias formas)")
            lines.append(f"  Origen: {entry['root']}")
            for bname, method in entry["branches"]:
                lines.append(f"    ├─→ {bname}  [{method}]")
        elif et == "convergent":
            lines.append(f"  Tipo: EVOLUCIÓN CONVERGENTE (varias rutas → formas afines)")
            for bname, method in entry.get("branches", []):
                lines.append(f"    • {bname}  [{method}]")
        elif et == "linear":
            lines.append(f"  Tipo: EVOLUCIÓN LINEAL")
            parts = []
            for stage, method in entry["chain"]:
                if method:
                    parts.append(f"{stage} ({method})")
                else:
                    parts.append(stage)
            lines.append("  " + " → ".join(parts))
        return lines

    # fallback linear
    key = name.lower().strip()
    for k, chain in LINEAR_FALLBACK.items():
        if key == k or key in [c.lower() for c in chain]:
            lines.append("  Tipo: EVOLUCIÓN LINEAL")
            lines.append("  " + " → ".join(chain))
            return lines

    lines.append("  Línea evolutiva: (sin datos de cadena; ver obtención)")
    lines.append(f"  Pokémon: {name}")
    return lines
