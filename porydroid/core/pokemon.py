"""
Stat calculation, nature, items, abilities and simplified damage for TRE.
Fase 0.2: full item categories from JSON, negative abilities considered,
nature descriptions, exclusive item highlighting.
"""

from pathlib import Path
import json
from .type_chart import effectiveness, normalize_type, TYPES

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# ---------------------------------------------------------------------------
# Natures with descriptions
# ---------------------------------------------------------------------------
NATURES = {
    "Firme":   ("a", "sa", "+Atk / -SpA"),
    "Alegre":  ("s", "sa", "+Spe / -SpA"),
    "Modesta": ("sa", "a", "+SpA / -Atk"),
    "Miedosa": ("s", "a", "+Spe / -Atk"),
    "Osada":   ("d", "a", "+Def / -Atk"),
    "Cauta":   ("sd", "sa", "+SpD / -SpA"),
    "Plácida": ("d", "s", "+Def / -Spe"),
    "Serena":  ("sd", "s", "+SpD / -Spe"),
    "Activa":  ("s", "d", "+Spe / -Def"),
    "Mansa":   ("sa", "d", "+SpA / -Def"),
    "Pícara":  ("a", "sd", "+Atk / -SpD"),
    "Agitada": ("a", "s", "+Atk / -Spe"),
    "Grosera": ("sd", "a", "+SpD / -Atk"),
    "Seria":   (None, None, "Neutral (sin cambios)"),
    "Huraña":  ("a", "d", "+Atk / -Def"),
    "Tímida":  ("s", "a", "+Spe / -Atk"),
    "Alocada": ("sa", "sd", "+SpA / -SpD"),
    "Mítica":  ("sa", "s", "+SpA / -Spe"),
    "Afable":  ("sa", "d", "+SpA / -Def"),
    "Amable":  ("sd", "s", "+SpD / -Spe"),
    "Rara":    (None, None, "Neutral (sin cambios)"),
    "Audaz":   ("a", "s", "+Atk / -Spe"),
    "Fuerte":  ("a", "sa", "+Atk / -SpA"),
}

def nature_description(nature: str) -> str:
    n = (nature or "Seria").strip()
    if n not in NATURES:
        n = n.split()[0] if n else "Seria"
    data = NATURES.get(n, (None, None, "Desconocida"))
    return data[2] if len(data) > 2 else "Desconocida"

def nature_mult(nature: str, stat: str) -> float:
    n = (nature or "Seria").strip()
    if n not in NATURES:
        n = n.split()[0] if n else "Seria"
    raised, lowered, _ = NATURES.get(n, (None, None, ""))
    if stat == raised:
        return 1.1
    if stat == lowered:
        return 0.9
    return 1.0

def suggest_better_nature(current_nature: str, evs: dict, use_phys: bool) -> str:
    """Simple heuristic: recommend nature that boosts the main offensive/speed stat."""
    # Prefer +Spe if invested, else +Atk or +SpA
    if evs.get("s", 0) >= 200:
        return "Alegre" if use_phys else "Miedosa"  # both +Spe
    if use_phys and evs.get("a", 0) >= 200:
        return "Firme" if evs.get("s", 0) < 100 else "Alegre"
    if not use_phys and evs.get("sa", 0) >= 200:
        return "Modesta" if evs.get("s", 0) < 100 else "Miedosa"
    if evs.get("h", 0) >= 200 and evs.get("d", 0) >= 200:
        return "Osada"
    if evs.get("h", 0) >= 200 and evs.get("sd", 0) >= 200:
        return "Cauta"
    return "Seria"

# ---------------------------------------------------------------------------
# Load full items from JSON (categories)
# ---------------------------------------------------------------------------
def _load_items_json():
    path = DATA_DIR / "pokemon_tre_items.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)

_ITEMS_DATA = _load_items_json()

def get_item_categories():
    return list(_ITEMS_DATA.get("categorias", {}).keys())

def get_items_in_category(cat_key: str):
    cats = _ITEMS_DATA.get("categorias", {})
    data = cats.get(cat_key)
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        # bayas etc are nested
        return data
    return []

def find_exclusive_items_for_pokemon(pokemon_name: str):
    """Return list of exclusive items that mention this Pokémon in their effect."""
    if not pokemon_name:
        return []
    name_low = pokemon_name.lower()
    exclusives = _ITEMS_DATA.get("categorias", {}).get("objetos_exclusivos_pokemon_especificos", [])
    found = []
    for it in exclusives:
        efecto = (it.get("efecto") or "").lower()
        # simple name match (also handle Mega forms roughly)
        base = name_low.replace("mega ", "").replace("mega", "")
        if base in efecto or name_low in efecto:
            found.append(it)
    return found

# Stat multipliers (kept for simulation). Keys are searchable lowercase.
ITEM_MODS = {
    "ninguno": {},
    "no item": {},
    "none": {},
    "": {},
    "super mineral evolutivo": {"a": 1.5, "d": 1.5, "sa": 1.5, "sd": 1.5, "s": 1.3},
    "super min. evo": {"a": 1.5, "d": 1.5, "sa": 1.5, "sd": 1.5, "s": 1.3},
    "super mineral": {"a": 1.5, "d": 1.5, "sa": 1.5, "sd": 1.5, "s": 1.3},
    "pluma bella": {"a": 1.3, "sa": 1.3, "s": 1.3},
    "condensador gas": {"a": 0.7, "sa": 1.3, "sd": 1.3, "d": 1.3},
    "piedra espíritu": {"sa": 1.3, "sd": 1.3},
    "ala arcoíris": {"a": 1.2, "d": 1.2},
    "ala arcoiris": {"a": 1.2, "d": 1.2},
    "ala plateada": {"sa": 1.2, "sd": 1.2},
    "escamadragón": {"s": 1.3, "d": 1.3},
    "mejora": {"sa": 1.3, "s": 1.3},
    "protector": {"d": 1.3, "sd": 1.3},
    "electrizador": {"a": 1.3, "sd": 1.3},
    "magmatizador": {"sa": 1.3, "sd": 1.3},
    "discoxtraño": {"d": 1.3, "sa": 1.3},
    "disco extraño": {"d": 1.3, "sa": 1.3},
    "telaterrible": {"a": 1.3, "s": 1.3},
    "escama bella": {"sd": 1.3, "s": 1.3},
    "dulce de nata": {"sa": 1.3, "sd": 1.3},
    "saquito fragante": {"d": 1.3, "sd": 1.3},
    "discos de genesect": {"d": 1.3, "sd": 1.3},
    "discos de silvally": {"a": 1.3, "sd": 1.3},
    "escama marina": {"sa": 1.3, "s": 1.3},
    "diente marino": {"a": 1.3, "s": 1.3},
    "roca del rey": {"sa": 1.3, "s": 1.3},
    "revestimiento metálico": {"a": 1.3, "d": 1.3},
    "rev. metálico": {"a": 1.3, "d": 1.3},
    "garra afilada": {"a": 1.3, "d": 1.3},
    "colmillo agudo": {"a": 1.3, "d": 1.3},
    "escama roja": {"d": 1.3, "sd": 1.3},
    "rocío bondad": {"sa": 1.3, "sd": 1.3},
    "mineral negro": {"s": 1.3, "sd": 1.3},
    "bolaluminosa": {"a": 2.0, "sa": 2.0},
    "bola luminosa": {"a": 2.0, "sa": 2.0},
    "hueso grueso": {"a": 2.0},
    "palo": {},  # crit
    "cola plúmbea": {"a": 1.35},
    "bola férrea": {"d": 1.35, "s": 0.5},
    "piedra pómez": {"s": 1.25},
    "metal compuesto": {},
    "cinta elegida": {"a": 1.5},
    "cinta experto": {"a": 1.2},  # SE boost approximated later if needed
    "cinta xperto": {"a": 1.2},
    "gafas elegidas": {"sa": 1.5},
    "pañuelo elegido": {"s": 1.5},
    "p.elegido": {"s": 1.5},
    "vidasfera": {"a": 1.3, "sa": 1.3},
    "chaleco asalto": {"sd": 1.5},
    "chal.asalto": {"sd": 1.5},
    "mineral evolutivo": {"d": 1.5, "sd": 1.5},
    "min.evol": {"d": 1.5, "sd": 1.5},
    "banda fuerte": {"a": 1.1},
    "gafas especiales": {"sa": 1.1},
    "restos": {},
    "lodo negro": {},
    "campana concha": {},
    "raíz grande": {},
    "banda focus": {},
    "casco dentado": {},
    "botas gruesas": {},
    "globo helio": {},
    "seguro debilidad": {},
    "nerviosfera": {},
    "spray bucal": {},
    "seguro fallo": {},
    "llamasfera": {},
    "toxisfera": {},
    "periscopio": {},
    "lupa": {},
    "telescopio": {},
}

def item_mults(item_name: str) -> dict:
    if not item_name:
        return {}
    key = str(item_name).lower().strip()
    for k, v in sorted(ITEM_MODS.items(), key=lambda x: -len(x[0])):
        if k and k in key:
            return v
    return {}

def get_item_effect(item_name: str) -> str:
    """Look up effect text from the full JSON first, then fallback."""
    if not item_name or item_name.lower() in ("ninguno", "none", "no item"):
        return "Sin objeto. Sin modificadores."
    key = str(item_name).lower().strip()
    cats = _ITEMS_DATA.get("categorias", {})
    # search all list-type categories
    for cat_key, cat_data in cats.items():
        items = cat_data if isinstance(cat_data, list) else []
        if isinstance(cat_data, dict) and "efecto" in cat_data:
            # single description categories
            continue
        for it in items:
            if isinstance(it, dict) and key in (it.get("nombre") or "").lower():
                return it.get("efecto", "Sin descripción")
        # nested (bayas)
        if isinstance(cat_data, dict):
            for sub in cat_data.values():
                if isinstance(sub, list):
                    for it in sub:
                        if isinstance(it, dict) and key in (it.get("nombre") or "").lower():
                            return it.get("efecto", "Sin descripción")
                elif isinstance(sub, dict) and "efecto" in sub:
                    if key in cat_key:
                        return sub.get("efecto", "")
    # fallback to mods
    mods = item_mults(item_name)
    if mods:
        parts = [f"{st.upper()}×{mul}" for st, mul in mods.items()]
        return "Modificadores de stats: " + ", ".join(parts)
    return "Efecto no modelado numéricamente en la simulación actual."

# ---------------------------------------------------------------------------
# Abilities – positive AND negative
# ---------------------------------------------------------------------------
DAMAGE_ABILITIES = {
    # Positive / neutral multipliers
    "huge power": {"a": 2.0},
    "pure power": {"a": 2.0},
    "hustle": {"a": 1.5},
    "guts": {"a": 1.5},
    "marvel scale": {"d": 1.5},
    "toxic boost": {"a": 1.5},
    "flare boost": {"sa": 1.5},
    "solar power": {"sa": 1.5},
    "adaptability": {"stab": 2.0},
    "technician": {"power_low": 1.5},
    "sheer force": {"power": 1.3},
    "tough claws": {"power": 1.3},
    "iron fist": {"power": 1.2},
    "strong jaw": {"power": 1.5},
    "mega launcher": {"power": 1.5},
    "reckless": {"power": 1.2},
    "analytic": {"power": 1.3},
    "tinted lens": {"eff_boost": True},
    "neuroforce": {"eff_boost": True},
    "multiscale": {"def_mult": 0.5},
    "shadow shield": {"def_mult": 0.5},
    "filter": {"se_reduction": 0.75},
    "solid rock": {"se_reduction": 0.75},
    "prism armor": {"se_reduction": 0.75},
    "fur coat": {"d": 2.0},
    "ice scales": {"sd": 2.0},
    "fluffy": {"d": 2.0},
    "chlorophyll": {"s": 2.0},
    "swift swim": {"s": 2.0},
    "sand rush": {"s": 2.0},
    "slush rush": {"s": 2.0},
    "unburden": {"s": 2.0},
    "quick feet": {"s": 1.5},
    "moxie": {},          # after KO
    "intimidate": {},     # -1 Atk on switch
    "sand stream": {},    # weather
    # Negative
    "truant": {"truant": True},
    "slow start": {"a": 0.5, "s": 0.5},
    "defeatist": {"a": 0.5, "sa": 0.5},
    # Más ofensivas / defensivas
    "parental bond": {"power": 1.25},  # aprox segundo golpe 25%
    "sheer force": {"power": 1.3},
    "tough claws": {"power": 1.3},
    "strong jaw": {"power": 1.5},
    "mega launcher": {"power": 1.5},
    "iron fist": {"power": 1.2},
    "reckless": {"power": 1.2},
    "technician": {"power_low": 1.5},
    "tinted lens": {"eff_boost": True},
    "neuroforce": {"eff_boost": True},
    "adaptability": {"stab": 2.0},
    "huge power": {"a": 2.0},
    "pure power": {"a": 2.0},
    "hustle": {"a": 1.5},
    "guts": {"a": 1.5},
    "toxic boost": {"a": 1.5},
    "flare boost": {"sa": 1.5},
    "solar power": {"sa": 1.5},
    "marvel scale": {"d": 1.5},
    "fur coat": {"d": 2.0},
    "ice scales": {"sd": 2.0},
    "fluffy": {"d": 2.0},
    "multiscale": {"def_mult": 0.5},
    "shadow shield": {"def_mult": 0.5},
    "filter": {"se_reduction": 0.75},
    "solid rock": {"se_reduction": 0.75},
    "prism armor": {"se_reduction": 0.75},
    "sturdy": {"sturdy": True},
    "intimidate": {"intimidate": True},
    "levitate": {"immune_ground": True},
    "flash fire": {"immune_fire": True},
    "water absorb": {"immune_water": True},
    "volt absorb": {"immune_electric": True},
    "lightning rod": {"immune_electric": True},
    "motor drive": {"immune_electric": True},
    "storm drain": {"immune_water": True},
    "dry skin": {"immune_water": True},
    "sap sipper": {"immune_grass": True},
    "well-baked body": {"immune_fire": True},
    "earth eater": {"immune_ground": True},
    "wonder guard": {"wonder_guard": True},
    "thick fat": {"thick_fat": True},
    "chlorophyll": {"s": 2.0},
    "swift swim": {"s": 2.0},
    "sand rush": {"s": 2.0},
    "slush rush": {"s": 2.0},
    "unburden": {"s": 2.0},
    "quick feet": {"s": 1.5},
    # --- expansión ---
    "compound eyes": {"accuracy": 1.3},
    "super luck": {"crit": True},
    "sniper": {"crit_dmg": 1.5},
    "skill link": {"multihit_full": True},
    "serene grace": {"secondary": 2.0},
    "magic guard": {"magic_guard": True},
    "infiltrator": {"infiltrator": True},
    "mold breaker": {"mold_breaker": True},
    "teravolt": {"mold_breaker": True},
    "turboblaze": {"mold_breaker": True},
    "unaware": {"unaware": True},
    "simple": {"simple": True},
    "contrary": {"contrary": True},
    "defiant": {"defiant": True},
    "competitive": {"competitive": True},
    "clear body": {"clear_body": True},
    "full metal body": {"clear_body": True},
    "white smoke": {"clear_body": True},
    "magic bounce": {"magic_bounce": True},
    "natural cure": {"natural_cure": True},
    "shed skin": {"shed_skin": True},
    "regenerator": {"regenerator": True},
    "poison heal": {"poison_heal": True},
    "rough skin": {"rough_skin": True},
    "iron barbs": {"rough_skin": True},
    "static": {"static": True},
    "flame body": {"flame_body": True},
    "poison point": {"poison_point": True},
    "effect spore": {"effect_spore": True},
    "stamina": {"stamina": True},
    "justified": {"justified": True},
    "rattled": {"rattled": True},
    "weak armor": {"weak_armor": True},
    "download": {"download": True},
    "beast boost": {"beast_boost": True},
    "soul-heart": {"soul_heart": True},
    "sword of ruin": {"ruin_def": True},
    "tablets of ruin": {"ruin_atk": True},
    "vessel of ruin": {"ruin_spa": True},
    "beads of ruin": {"ruin_spd": True},
    "orichalcum pulse": {"sun": True, "a": 1.33},
    "hadron engine": {"electric_terrain": True, "sa": 1.33},
    "protosynthesis": {"proto": True},
    "quark drive": {"quark": True},
    "grassy surge": {"grassy_terrain": True},
    "electric surge": {"electric_terrain": True},
    "psychic surge": {"psychic_terrain": True},
    "misty surge": {"misty_terrain": True},
    "drought": {"sun": True},
    "drizzle": {"rain": True},
    "snow warning": {"snow": True},
    "sand stream": {"sand": True},
    "primordial sea": {"heavy_rain": True},
    "desolate land": {"harsh_sun": True},
    "delta stream": {"strong_winds": True},
    "air lock": {"air_lock": True},
    "cloud nine": {"air_lock": True},
    "soundproof": {"soundproof": True},
    "bulletproof": {"bulletproof": True},
    "good as gold": {"good_as_gold": True},
    "overcoat": {"overcoat": True},
    "shield dust": {"shield_dust": True},
    "inner focus": {"inner_focus": True},
    "own tempo": {"own_tempo": True},
    "oblivious": {"oblivious": True},
    "insomnia": {"insomnia": True},
    "vital spirit": {"insomnia": True},
    "immunity": {"immunity_poison": True},
    "limber": {"limber": True},
    "water veil": {"water_veil": True},
    "magma armor": {"magma_armor": True},
    "leaf guard": {"leaf_guard": True},
    "hyper cutter": {"hyper_cutter": True},
    "big pecks": {"big_pecks": True},
    "keen eye": {"keen_eye": True},
    "gooey": {"gooey": True},
    "tangling hair": {"gooey": True},
    "cotton down": {"cotton_down": True},
    "water compaction": {"water_compaction": True},
    "anger point": {"anger_point": True},
    "berserk": {"berserk": True},
    "moxie": {"moxie": True},
    "chilling neigh": {"moxie": True},
    "grim neigh": {"grim_neigh": True},
    "dauntless shield": {"dauntless_shield": True},
    "as one": {"as_one": True},
    "truant": {"truant": True},
    "klutz": {"klutz": True},
    "sharpness": {"power": 1.5},
}

# Abilities we still consider (even if negative) so they appear in selection
RELEVANT_ABILITIES = set(DAMAGE_ABILITIES.keys()) | {
    "truant", "slow start", "defeatist", "klutz", "unaware",
    "intimidate", "moxie", "sand stream", "drizzle", "drought",
    "snow warning", "electric surge", "grassy surge", "psychic surge",
    "misty surge", "download", "beast boost", "dauntless shield",
    "as one", "chilling neigh", "grim neigh",
}

def ability_mults(ability_name: str) -> dict:
    if not ability_name:
        return {}
    key = str(ability_name).lower().strip()
    for k, v in DAMAGE_ABILITIES.items():
        if k in key:
            return v
    return {}


# ---------------------------------------------------------------------------
# Interacciones de tipo por habilidad (daño)
# ---------------------------------------------------------------------------
# Inmunidades / absorciones del DEFENSOR cuando recibe un tipo concreto.
ABILITY_TYPE_IMMUNITY = {
    # atk_type -> abilities that nullify (or absorb) it
    "Ground": {"levitate", "earth eater"},
    "Electric": {"volt absorb", "lightning rod", "motor drive"},
    "Water": {"water absorb", "dry skin", "storm drain"},
    "Fire": {"flash fire", "well-baked body", "well baked body"},
    "Grass": {"sap sipper"},
}

# Multiplicadores extra del ATACANTE según tipo del movimiento
ABILITY_OFFENSE_TYPE = {
    "steelworker": {"Steel": 1.5},
    "transistor": {"Electric": 1.3},
    "dragon's maw": {"Dragon": 1.5},
    "dragons maw": {"Dragon": 1.5},
    "rocky payload": {"Rock": 1.5},
    "sharpness": {"power": 1.5},
}


def ability_key(name) -> str:
    return str(name or "").lower().strip()


def defensive_type_modifier(defender_ability, atk_type) -> float:
    """
    Multiplicador al daño RECIBIDO por tipo (habilidad del defensor).
    0.0 = inmunidad / absorción (pseudo-inmunidad).
    """
    if not atk_type:
        return 1.0
    ab = ability_key(defender_ability)
    if not ab:
        return 1.0
    atk = str(atk_type)
    for typ, abs_set in ABILITY_TYPE_IMMUNITY.items():
        if atk == typ:
            for a in abs_set:
                if a in ab:
                    return 0.0
    # Wonder Guard: only SE hits (handled outside with type_eff)
    if "wonder guard" in ab:
        return 1.0  # flag handled by caller via type_eff
    return 1.0


def offensive_ability_modifiers(attacker_ability, move_type, type_eff, power) -> dict:
    """
    Ajustes del ATACANTE: STAB adaptable, technician, tinted lens, etc.
    Devuelve dict: power, stab_override, type_eff, ability_boost.
    """
    ab = ability_mults(attacker_ability)
    key = ability_key(attacker_ability)
    out = {
        "power": power,
        "stab_override": ab.get("stab"),  # 2.0 Adaptability
        "type_eff": type_eff,
        "ability_boost": float(ab.get("power", 1.0) or 1.0),
    }
    # Technician: movimientos ≤60 BP (nuestro default 90 no; si power bajo sí)
    if ab.get("power_low") and power <= 60:
        out["ability_boost"] *= float(ab["power_low"])
    # Tinted Lens / Neuroforce
    if ab.get("eff_boost"):
        if "tinted" in key and type_eff > 0 and type_eff < 1.0:
            out["type_eff"] = type_eff * 2.0
        if "neuroforce" in key and type_eff >= 2.0:
            out["type_eff"] = type_eff * 1.25
    # Type-specific offense
    for ab_name, mapping in ABILITY_OFFENSE_TYPE.items():
        if ab_name in key and move_type in mapping:
            out["ability_boost"] *= mapping[move_type]
    # Truant
    if ab.get("truant"):
        out["ability_boost"] *= 0.5
    return out


def incoming_damage_modifiers(defender_ability, type_eff, attacker_at_full_hp=True) -> float:
    """
    Multiplicador al daño ENTRANTE (defensor): Solid Rock, Multiscale, etc.
    """
    ab = ability_mults(defender_ability)
    key = ability_key(defender_ability)
    mult = 1.0
    # Filter / Solid Rock / Prism Armor: SE ×0.75
    if type_eff >= 2.0 and ab.get("se_reduction"):
        mult *= float(ab["se_reduction"])
    # Multiscale / Shadow Shield at full HP
    if attacker_at_full_hp and ab.get("def_mult"):
        mult *= float(ab["def_mult"])
    # Fluffy: half physical is handled via stats sometimes; skip move category here
    # Thick Fat-style: not type-chart; leave for future Fire/Ice half
    if "thick fat" in key:
        pass  # needs move type Fire/Ice – applied in matchup when known
    return mult


def is_relevant_ability(ability_name: str) -> bool:
    if not ability_name:
        return False
    key = str(ability_name).lower().strip()
    if key in RELEVANT_ABILITIES:
        return True
    # also accept by keyword
    useful = ["power", "boost", "force", "guard", "armor", "skin", "scales",
              "fur", "swift", "swim", "rush", "chlorophyll", "sand", "slush",
              "unburden", "guts", "hustle", "sheer", "technician", "adaptability",
              "tinted", "neuroforce", "multiscale", "filter", "solid rock",
              "prism", "fluffy", "ice scales", "fur coat", "marvel", "toxic",
              "flare", "solar", "overgrow", "blaze", "torrent", "swarm",
              "tough claws", "iron fist", "strong jaw", "mega launcher",
              "reckless", "analytic", "intimidate", "moxie", "truant",
              "slow start", "defeatist", "download", "beast boost"]
    return any(kw in key for kw in useful)

def filter_abilities_for_mon(ability_list, for_individual=True):
    """Return abilities that matter (positive or negative). Never silently drop Truant etc."""
    if not ability_list:
        return [None]
    relevant = []
    for ab in ability_list:
        if is_relevant_ability(ab):
            relevant.append(ab)
    if not relevant:
        # keep the first one so user still sees it, even if not modeled
        return ability_list[:1] if ability_list else [None]
    return relevant

def describe_ability_effect(ability_name: str) -> str:
    if not ability_name:
        return "Ninguna habilidad aplicada."
    key = ability_name.lower()
    if "truant" in key:
        return "TRUANT: solo actúa un turno de cada dos → daño efectivo ~50% y menor presencia ofensiva."
    if "slow start" in key:
        return "SLOW START: Atk y Spe a la mitad durante los primeros 5 turnos."
    if "defeatist" in key:
        return "DEFEATIST: Atk y SpA a la mitad cuando los PS bajan del 50%."
    if "huge power" in key or "pure power" in key:
        return "Duplica el Ataque físico."
    if "adaptability" in key:
        return "STAB pasa de ×1.5 a ×2.0."
    if "multiscale" in key or "shadow shield" in key:
        return "Daño recibido a la mitad cuando está a PS completos (primer golpe)."
    if "intimidate" in key:
        return "Baja 1 etapa el Ataque del rival al entrar."
    if "moxie" in key:
        return "Sube Atk al derrotar a un rival."
    if "sand stream" in key:
        return "Invoca Tormenta de Arena al entrar."
    mults = ability_mults(ability_name)
    if mults:
        bits = []
        for k, v in mults.items():
            if k == "a" and v > 1:
                bits.append(f"Atk ×{v}")
            elif k == "a" and v < 1:
                bits.append(f"Atk ×{v} (penalización)")
            elif k == "sa" and v > 1:
                bits.append(f"SpA ×{v}")
            elif k == "sa" and v < 1:
                bits.append(f"SpA ×{v} (penalización)")
            elif k == "d" and v > 1:
                bits.append(f"Def ×{v}")
            elif k == "sd" and v > 1:
                bits.append(f"SpD ×{v}")
            elif k == "s" and v > 1:
                bits.append(f"Spe ×{v}")
            elif k == "s" and v < 1:
                bits.append(f"Spe ×{v} (penalización)")
            elif k == "power":
                bits.append(f"Potencia de movimientos ×{v}")
            elif k == "power_low":
                bits.append(f"Movimientos ≤60 BP ×{v}")
            elif k == "stab":
                bits.append(f"STAB ×{v}")
            elif k == "def_mult":
                bits.append(f"Daño recibido ×{v} a PS llenos")
            elif k == "se_reduction":
                bits.append(f"Daño SE ×{v}")
            elif isinstance(k, str) and k.startswith("immune_"):
                bits.append(f"Inmunidad a {k.replace('immune_', '')}")
            elif k == "intimidate":
                bits.append("Baja Atk rival al entrar")
            elif k == "sturdy":
                bits.append("Robustez: sobrevive OHKO a 1 PS")
            elif k == "truant":
                bits.append("Solo actúa 1 de cada 2 turnos")
            elif k == "mold_breaker":
                bits.append("Ignora habilidades defensivas del rival")
            elif k == "unaware":
                bits.append("Ignora cambios de stats del rival")
            elif k == "regenerator":
                bits.append("Recupera PS al cambiar")
            elif k in ("sun", "rain", "snow", "sand", "grassy_terrain", "electric_terrain", "psychic_terrain", "misty_terrain"):
                bits.append(f"Activa campo/clima ({k})")
            elif k == "download":
                bits.append("Sube Atk o SpA según defensa rival")
            elif isinstance(v, bool) and v:
                bits.append(str(k).replace("_", " "))
        if bits:
            return "; ".join(bits) + "."
        return f"Multiplicadores aplicados: {mults}"
    return "Habilidad sin efecto numérico modelado en esta versión."

# ---------------------------------------------------------------------------
# Stat calculation
# ---------------------------------------------------------------------------

def _clamp_ev(v: int) -> int:
    try:
        v = int(v)
    except Exception:
        v = 0
    return max(0, min(252, v))


def _normalize_ivs(ivs) -> dict:
    """IVs por stat. Por defecto 31 en todas. Acepta int, dict o '31/31/...'."""
    keys = ("h", "a", "d", "sa", "sd", "s")
    if ivs is None:
        return {k: 31 for k in keys}
    if isinstance(ivs, dict):
        return {k: max(0, min(31, int(ivs.get(k, 31)))) for k in keys}
    if isinstance(ivs, (list, tuple)):
        out = {}
        for i, k in enumerate(keys):
            out[k] = max(0, min(31, int(ivs[i]))) if i < len(ivs) else 31
        return out
    if isinstance(ivs, str):
        parts = []
        try:
            parts = [int(x) for x in ivs.replace(" ", "").split("/") if x != ""]
        except Exception:
            parts = []
        if len(parts) >= 6:
            return {k: max(0, min(31, parts[i])) for i, k in enumerate(keys)}
        if len(parts) == 1:
            v = max(0, min(31, parts[0]))
            return {k: v for k in keys}
        return {k: 31 for k in keys}
    # single int → all stats
    try:
        v = max(0, min(31, int(ivs)))
    except Exception:
        v = 31
    return {k: v for k in keys}


def _normalize_evs(evs) -> dict:
    """EVs por stat, cada una 0–252. No fuerza el tope 510 (lo avisa validate_evs)."""
    keys = ("h", "a", "d", "sa", "sd", "s")
    if isinstance(evs, str):
        ev_map = {k: 0 for k in keys}
        low = evs.lower()
        last_num = 0
        for token in low.replace(",", " ").split():
            if token.isdigit():
                last_num = int(token)
            elif "ps" in token or token in ("hp", "h"):
                ev_map["h"] = last_num
            elif "at.esp" in token or "spa" in token or token == "sa":
                ev_map["sa"] = last_num
            elif "def.esp" in token or "spd" in token or token == "sd":
                ev_map["sd"] = last_num
            elif ("at" in token or token == "a") and "esp" not in token:
                ev_map["a"] = last_num
            elif ("def" in token or token == "d") and "esp" not in token:
                ev_map["d"] = last_num
            elif "vel" in token or "spe" in token or token == "s":
                ev_map["s"] = last_num
        return {k: _clamp_ev(v) for k, v in ev_map.items()}
    if isinstance(evs, (list, tuple)):
        return {keys[i]: _clamp_ev(evs[i] if i < len(evs) else 0) for i in range(6)}
    evs = evs or {}
    return {k: _clamp_ev(evs.get(k, 0)) for k in keys}


def validate_evs(evs: dict) -> dict:
    """Devuelve total y si respeta reglas competitivas (≤252/stat, ≤510 total)."""
    e = _normalize_evs(evs)
    total = sum(e.values())
    return {
        "evs": e,
        "total": total,
        "ok_per_stat": all(0 <= v <= 252 for v in e.values()),
        "ok_total": total <= 510,
        "remaining": max(0, 510 - total),
    }


def calc_hp(base: int, iv: int, ev: int, level: int) -> int:
    """PS: floor((2B + IV + floor(EV/4)) * L / 100) + L + 10"""
    return int(((2 * base + iv + ev // 4) * level) / 100) + level + 10


def calc_other_stat(base: int, iv: int, ev: int, level: int, nature_m: float = 1.0) -> int:
    """
    Otras stats (Gen 3+):
      raw = floor((2B + IV + floor(EV/4)) * L / 100) + 5
      stat = floor(raw * naturaleza)
    La naturaleza se aplica ANTES de objetos/habilidades.
    """
    raw = int(((2 * base + iv + ev // 4) * level) / 100) + 5
    if nature_m != 1.0:
        return int(raw * nature_m)
    return raw


def full_stats(base_dict, level, nature, evs, ivs=31, item=None, ability=None):
    """
    Stats finales a un nivel dado.

    Fórmulas oficiales (Gen 3+ / aplicadas en TRE):
      HP  = floor((2*B + IV + floor(EV/4)) * N / 100) + N + 10
      Stat = floor( (floor((2*B + IV + floor(EV/4)) * N / 100) + 5) * Nat )

    - IV por defecto 31 en las 6 stats.
    - EV por stat limitados a 252; el total debería ser ≤510 (no se corta solo).
    - Después se aplican multiplicadores de objeto y habilidad (p. ej. +Atk).
    """
    try:
        level = int(level)
    except Exception:
        level = 50
    level = max(1, min(100, level))

    iv_map = _normalize_ivs(ivs)
    ev_map = _normalize_evs(evs)
    im = item_mults(item)
    am = ability_mults(ability)

    stats = {}
    bh = int(base_dict.get("h", 1) or 1)
    stats["h"] = calc_hp(bh, iv_map["h"], ev_map["h"], level)
    # HP no usa naturaleza; objetos raros que modifiquen HP se aplicarían aquí
    if "h" in im and im["h"] != 1.0:
        stats["h"] = int(stats["h"] * im["h"])
    if "h" in am and am["h"] != 1.0:
        stats["h"] = int(stats["h"] * am["h"])

    for st in ("a", "d", "sa", "sd", "s"):
        b = int(base_dict.get(st, 1) or 1)
        nm = nature_mult(nature, st)
        base_stat = calc_other_stat(b, iv_map[st], ev_map[st], level, nm)
        imul = float(im.get(st, 1.0) or 1.0)
        amul = float(am.get(st, 1.0) or 1.0)
        # Objeto/habilidad: floor en cascada para acercarse a daño de juego
        val = base_stat
        if imul != 1.0:
            val = int(val * imul)
        if amul != 1.0:
            val = int(val * amul)
        stats[st] = val

    return stats


def stats_breakdown(base_dict, level, nature, evs, ivs=31, item=None, ability=None) -> dict:
    """Detalle educativo: raw sin naturaleza, con naturaleza, con item/ability."""
    level = max(1, min(100, int(level)))
    iv_map = _normalize_ivs(ivs)
    ev_map = _normalize_evs(evs)
    im = item_mults(item)
    am = ability_mults(ability)
    out = {"level": level, "nature": nature, "ivs": iv_map, "evs": ev_map,
           "ev_validation": validate_evs(ev_map), "stats": {}}
    for st in ("h", "a", "d", "sa", "sd", "s"):
        b = int(base_dict.get(st, 1) or 1)
        if st == "h":
            raw = calc_hp(b, iv_map[st], ev_map[st], level)
            with_nat = raw
        else:
            raw = calc_other_stat(b, iv_map[st], ev_map[st], level, 1.0)
            with_nat = calc_other_stat(b, iv_map[st], ev_map[st], level, nature_mult(nature, st))
        final = with_nat
        if float(im.get(st, 1.0) or 1.0) != 1.0:
            final = int(final * im[st])
        if float(am.get(st, 1.0) or 1.0) != 1.0:
            final = int(final * am[st])
        out["stats"][st] = {
            "base": b, "iv": iv_map[st], "ev": ev_map[st],
            "raw": raw, "after_nature": with_nat, "final": final,
            "nature_mult": 1.0 if st == "h" else nature_mult(nature, st),
            "item_mult": float(im.get(st, 1.0) or 1.0),
            "ability_mult": float(am.get(st, 1.0) or 1.0),
        }
    return out

def approx_damage(level, atk, defense, power, stab=1.5, type_eff=1.0, item_boost=1.0, ability_boost=1.0):
    """
    Fórmula aproximada estilo principal (sin random 0.85–1.0, sin críticos):
      base = ((2L/5 + 2) * Power * Atk/Def) / 50 + 2
      dmg  = base * STAB * efectividad * item * habilidad
    type_eff ya debe incluir inmunidades por habilidad (0.0).
    """
    if defense <= 0:
        defense = 1
    if type_eff <= 0:
        return 0
    base = (((2 * level / 5 + 2) * power * atk / defense) / 50) + 2
    return int(base * stab * type_eff * item_boost * ability_boost)

def can_ohko(dmg, foe_hp):
    return dmg >= foe_hp

def can_2hko(dmg, foe_hp):
    return dmg * 2 >= foe_hp


# Nombres de habilidades EN -> ES (oficiales / TRE)
ABILITY_ES = {
    'Adaptability': 'Adaptable',
    'Aerilate': 'Piel Celeste',
    'Aftermath': 'Detonación',
    'Air Lock': 'Bucle Aire',
    'Analytic': 'Cálculo Final',
    'Anger Point': 'Irascible',
    'Anger Shell': 'Caparazón Ira',
    'Anticipation': 'Anticipación',
    'Arena Trap': 'Trampa Arena',
    'Armor Tail': 'Cola Armadura',
    'Aroma Veil': 'Velo Aroma',
    'As One': 'Unidad Ecuestre',
    'Aura Break': 'Rompeaura',
    'Bad Dreams': 'Mal Sueño',
    'Ball Fetch': 'Recogebolas',
    'Battery': 'Batería',
    'Battle Armor': 'Armadura Batalla',
    'Battle Bond': 'Fuerte Afecto',
    'Beads of Ruin': 'Abalorio Debilitante',
    'Beast Boost': 'Ultraimpulso',
    'Berserk': 'Cólera',
    'Big Pecks': 'Sacapecho',
    'Blaze': 'Mar Llamas',
    'Bulletproof': 'Antibalas',
    'Cheek Pouch': 'Carrillo',
    'Chilling Neigh': 'Relincho Blanco',
    'Chlorophyll': 'Clorofila',
    'Clear Body': 'Cuerpo Puro',
    'Cloud Nine': 'Aclimatación',
    'Color Change': 'Cambio Color',
    'Comatose': 'Letargo Néctar',
    'Commander': 'Comandar',
    'Competitive': 'Tenacidad',
    'Compound Eyes': 'Ojocompuesto',
    'Contrary': 'Respondón',
    'Corrosion': 'Corrosión',
    'Costar': 'Encadenado',
    'Cotton Down': 'Pelusa',
    'Cud Chew': 'Rumia',
    'Curious Medicine': 'Medicina Extraña',
    'Cursed Body': 'Cuerpo Maldito',
    'Cute Charm': 'Gran Encanto',
    'Damp': 'Humedad',
    'Dancer': 'Pareja de Baile',
    'Dark Aura': 'Aura Oscura',
    'Dauntless Shield': 'Escudo Recio',
    'Dazzling': 'Deslumbrar',
    'Defeatist': 'Flaqueza',
    'Defiant': 'Competitivo',
    'Delta Stream': 'Ráfaga Delta',
    'Desolate Land': 'Tierra del Ocaso',
    'Disguise': 'Disfraz',
    'Download': 'Descarga',
    "Dragon's Maw": 'Mandíbula Dragón',
    'Drizzle': 'Llovizna',
    'Drought': 'Sequía',
    'Dry Skin': 'Piel Seca',
    'Early Bird': 'Madrugar',
    'Earth Eater': 'Geofagia',
    'Effect Spore': 'Efecto Espora',
    'Electric Surge': 'Electrogénesis',
    'Electromorphosis': 'Dinamo',
    'Embody Aspect': 'Evocarrecuerdos',
    'Emergency Exit': 'Retirada',
    'Fairy Aura': 'Aura Feérica',
    'Filter': 'Filtro',
    'Flame Body': 'Cuerpo Llama',
    'Flare Boost': 'Ímpetu Ardiente',
    'Flash Fire': 'Absorbe Fuego',
    'Flower Gift': 'Don Floral',
    'Flower Veil': 'Velo Flor',
    'Fluffy': 'Vellocidad',
    'Forecast': 'Predicción',
    'Forewarn': 'Alerta',
    'Friend Guard': 'Muro Amigo',
    'Frisk': 'Cacheo',
    'Full Metal Body': 'Metal Pesado',
    'Fur Coat': 'Pelaje Persa',
    'Gale Wings': 'Alas Vendaval',
    'Galvanize': 'Piel Eléctrica',
    'Gluttony': 'Gula',
    'Good as Gold': 'Cuerpo Áureo',
    'Gooey': 'Baba',
    'Gorilla Tactics': 'Monotema',
    'Grass Pelt': 'Manto Frondoso',
    'Grassy Surge': 'Herbogénesis',
    'Grim Neigh': 'Relincho Negro',
    'Guard Dog': 'Perro Guardián',
    'Gulp Missile': 'Tragamisil',
    'Guts': 'Agallas',
    'Hadron Engine': 'Motor Hadrónico',
    'Harvest': 'Cosecha',
    'Healer': 'Alma Cura',
    'Heatproof': 'Ignífugo',
    'Heavy Metal': 'Metal Pesado',
    'Honey Gather': 'Recogemiel',
    'Hospitality': 'Hospitalidad',
    'Huge Power': 'Potencia',
    'Hunger Switch': 'Mutapetito',
    'Hustle': 'Entusiasmo',
    'Hydration': 'Hidratación',
    'Hyper Cutter': 'Corte Fuerte',
    'Ice Body': 'Gélido',
    'Ice Face': 'Cara de Hielo',
    'Ice Scales': 'Escama de Hielo',
    'Illuminate': 'Iluminación',
    'Illusion': 'Ilusión',
    'Immunity': 'Inmunidad',
    'Imposter': 'Impostor',
    'Infiltrator': 'Allanamiento',
    'Innards Out': 'Reacción Visceral',
    'Inner Focus': 'Foco Interno',
    'Insomnia': 'Insomnio',
    'Intimidate': 'Intimidación',
    'Intrepid Sword': 'Espada Indómita',
    'Iron Barbs': 'Punta Acero',
    'Iron Fist': 'Puño Férreo',
    'Justified': 'Justiciero',
    'Keen Eye': 'Vista Lince',
    'Klutz': 'Zoquete',
    'Leaf Guard': 'Defensa Hoja',
    'Levitate': 'Levitación',
    'Libero': 'Líbero',
    'Light Metal': 'Metal Liviano',
    'Lightning Rod': 'Pararrayos',
    'Limber': 'Flexibilidad',
    'Lingering Aroma': 'Olor Persistente',
    'Liquid Ooze': 'Lodo Líquido',
    'Liquid Voice': 'Voz Fluida',
    'Long Reach': 'Remoto',
    'Magic Bounce': 'Espejo Mágico',
    'Magic Guard': 'Muro Mágico',
    'Magician': 'Prestidigitador',
    'Magma Armor': 'Escudo Magma',
    'Magnet Pull': 'Imán',
    'Marvel Scale': 'Escama Especial',
    'Mega Launcher': 'Megadisparador',
    'Merciless': 'Ensañamiento',
    'Mimicry': 'Mimetismo',
    "Mind's Eye": 'Ojo Mental',
    'Minus': 'Menos',
    'Mirror Armor': 'Coraza Reflejo',
    'Misty Surge': 'Nebulogénesis',
    'Mold Breaker': 'Rompemoldes',
    'Moody': 'Variable',
    'Motor Drive': 'Electromotor',
    'Mountaineer': 'Montañero',
    'Moxie': 'Autoestima',
    'Multiscale': 'Multiescamas',
    'Multitype': 'Multitipo',
    'Mummy': 'Momia',
    'Mycelium Might': 'Poder Fúngico',
    'Natural Cure': 'Cura Natural',
    'Neuroforce': 'Fuerza Cerebral',
    'Neutralizing Gas': 'Gas Reactivo',
    'Ninguna': 'Ninguna',
    'No Guard': 'Indefenso',
    'None': 'Ninguna',
    'Normalize': 'Normalidad',
    'Oblivious': 'Despiste',
    'Opportunist': 'Oportunista',
    'Orichalcum Pulse': 'Latido Oricalco',
    'Overcoat': 'Funda',
    'Overgrow': 'Espesura',
    'Own Tempo': 'Ritmo Propio',
    'Parental Bond': 'Amor Filial',
    'Pastel Veil': 'Velo Pastel',
    'Perish Body': 'Cuerpo Mortal',
    'Pickpocket': 'Hurto',
    'Pickup': 'Recogida',
    'Pixilate': 'Piel Feérica',
    'Plus': 'Más',
    'Poison Heal': 'Antídoto',
    'Poison Point': 'Punto Tóxico',
    'Poison Puppeteer': 'Títere Tóxico',
    'Poison Touch': 'Toque Tóxico',
    'Power Construct': 'Agrupamiento',
    'Power Spot': 'Fuente Energía',
    'Power of Alchemy': 'Reacción Química',
    'Prankster': 'Bromista',
    'Pressure': 'Presión',
    'Primordial Sea': 'Mar del Albor',
    'Prism Armor': 'Armadura Prisma',
    'Propeller Tail': 'Hélice Caudal',
    'Protean': 'Mutatipo',
    'Protosynthesis': 'Paleosíntesis',
    'Psychic Surge': 'Psicogénesis',
    'Punk Rock': 'Punk Rock',
    'Pure Power': 'Energía Pura',
    'Purifying Salt': 'Sal Purificadora',
    'Quark Drive': 'Carga Cuark',
    'Queenly Majesty': 'Regia Presencia',
    'Quick Draw': 'Mano Rápida',
    'Quick Feet': 'Pies Rápidos',
    'RKS System': 'Sistema Alfa',
    'Rain Dish': 'Cura Lluvia',
    'Rattled': 'Cobardía',
    'Receiver': 'Receptor',
    'Reckless': 'Audaz',
    'Refrigerate': 'Piel Helada',
    'Regenerator': 'Regeneración',
    'Ripen': 'Maduración',
    'Rivalry': 'Rivalidad',
    'Rock Head': 'Cabeza Roca',
    'Rocky Payload': 'Cargarroca',
    'Rough Skin': 'Piel Tosca',
    'Run Away': 'Fuga',
    'Sand Force': 'Poder Arena',
    'Sand Rush': 'Ímpetu Arena',
    'Sand Spit': 'Expulsarena',
    'Sand Stream': 'Chorro Arena',
    'Sand Veil': 'Velo Arena',
    'Sap Sipper': 'Herbívoro',
    'Schooling': 'Banco',
    'Scrappy': 'Intrépido',
    'Screen Cleaner': 'Antibarrera',
    'Seed Sower': 'Disemillar',
    'Serene Grace': 'Dichoso',
    'Shadow Shield': 'Guardia Espectro',
    'Shadow Tag': 'Sombra Trampa',
    'Sharpness': 'Cortante',
    'Shed Skin': 'Mudar',
    'Shell Armor': 'Caparazón',
    'Shield Dust': 'Polvo Escudo',
    'Shields Down': 'Escudo Limitado',
    'Simple': 'Simple',
    'Skill Link': 'Encadenado',
    'Slow Start': 'Inicio Lento',
    'Slush Rush': 'Quitanieves',
    'Sniper': 'Francotirador',
    'Snow Cloak': 'Manto Níveo',
    'Snow Warning': 'Nevada',
    'Solar Power': 'Poder Solar',
    'Solid Rock': 'Roca Sólida',
    'Soul-Heart': 'Coránima',
    'Soundproof': 'Insonorizar',
    'Speed Boost': 'Impulso',
    'Stakeout': 'Vigilante',
    'Stall': 'Rezagado',
    'Stalwart': 'Acérrimo',
    'Stamina': 'Firmeza',
    'Stance Change': 'Cambio Táctico',
    'Static': 'Elec. Estática',
    'Steadfast': 'Impasible',
    'Steam Engine': 'Combustible',
    'Steelworker': 'Acero Templado',
    'Steely Spirit': 'Alma Acerada',
    'Stench': 'Hedor',
    'Sticky Hold': 'Viscosidad',
    'Storm Drain': 'Colector',
    'Strong Jaw': 'Mandíbula Fuerte',
    'Sturdy': 'Robustez',
    'Suction Cups': 'Ventosas',
    'Super Luck': 'Afortunado',
    'Supersweet Syrup': 'Néctar Dulce',
    'Supreme Overlord': 'General Supremo',
    'Surge Surfer': 'Cola Surf',
    'Swarm': 'Enjambre',
    'Sweet Veil': 'Velo Dulce',
    'Swift Swim': 'Nado Rápido',
    'Sword of Ruin': 'Espada Debilitante',
    'Symbiosis': 'Simbiosis',
    'Synchronize': 'Sincronía',
    'Tablets of Ruin': 'Tablilla Debilitante',
    'Tangled Feet': 'Tumbos',
    'Technician': 'Experto',
    'Telepathy': 'Telepatía',
    'Tera Shell': 'Teracaparazón',
    'Tera Shift': 'Teracambio',
    'Teraform Zero': 'Teraformación 0',
    'Teravolt': 'Terravoltaje',
    'Thermal Exchange': 'Termoconversión',
    'Thick Fat': 'Sebo',
    'Tinted Lens': 'Cromolente',
    'Torrent': 'Torrente',
    'Tough Claws': 'Garra Dura',
    'Toxic Boost': 'Ímpetu Tóxico',
    'Toxic Chain': 'Cadena Tóxica',
    'Toxic Debris': 'Capa Tóxica',
    'Trace': 'Rastro',
    'Transistor': 'Transistor',
    'Triage': 'Primer Auxilio',
    'Truant': 'Ausente',
    'Turboblaze': 'Turbollama',
    'Unaware': 'Ignorante',
    'Unburden': 'Liviano',
    'Unnerve': 'Nerviosismo',
    'Unseen Fist': 'Puño Invisible',
    'Vessel of Ruin': 'Caldero Debilitante',
    'Victory Star': 'Tinovictoria',
    'Vital Spirit': 'Espíritu Vital',
    'Volt Absorb': 'Absorbe Elec.',
    'Wandering Spirit': 'Alma Errante',
    'Water Absorb': 'Absorbe Agua',
    'Water Bubble': 'Pompa',
    'Water Compaction': 'Hidrorrefuerzo',
    'Water Veil': 'Velo Agua',
    'Wave Rider': 'Surfista',
    'Weak Armor': 'Armadura Frágil',
    'Well-Baked Body': 'Cuerpo Horneado',
    'White Smoke': 'Humo Blanco',
    'Wimp Out': 'Huida',
    'Wind Power': 'Energía Eólica',
    'Wind Rider': 'Surcavientos',
    'Wonder Guard': 'Superguarda',
    'Wonder Skin': 'Piel Milagro',
    'Zen Mode': 'Modo Daruma',
    'Zero to Hero': 'Cambio Heroico',
}

def ability_display_name(name: str) -> str:
    if not name:
        return "Ninguna"
    # exact
    if name in ABILITY_ES:
        return ABILITY_ES[name]
    # case-insensitive
    for k, v in ABILITY_ES.items():
        if k.lower() == str(name).lower():
            return v
    # title-case key
    t = str(name).strip().title().replace("'S", "'s")
    if t in ABILITY_ES:
        return ABILITY_ES[t]
    return str(name)

