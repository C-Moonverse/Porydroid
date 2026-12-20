# Type chart and helpers for TRE Meta Calculator
# English type names used internally

TYPES = [
    "Normal", "Fire", "Water", "Electric", "Grass", "Ice",
    "Fighting", "Poison", "Ground", "Flying", "Psychic", "Bug",
    "Rock", "Ghost", "Dragon", "Dark", "Steel", "Fairy"
]

TYPE_CHART = {t: {t2: 1.0 for t2 in TYPES} for t in TYPES}

def _set(atk, defs, mult):
    for d in defs:
        TYPE_CHART[atk][d] = mult

_set("Normal", ["Rock", "Steel"], 0.5)
_set("Normal", ["Ghost"], 0.0)
_set("Fire", ["Grass", "Ice", "Bug", "Steel"], 2.0)
_set("Fire", ["Fire", "Water", "Rock", "Dragon"], 0.5)
_set("Water", ["Fire", "Ground", "Rock"], 2.0)
_set("Water", ["Water", "Grass", "Dragon"], 0.5)
_set("Electric", ["Water", "Flying"], 2.0)
_set("Electric", ["Electric", "Grass", "Dragon"], 0.5)
_set("Electric", ["Ground"], 0.0)
_set("Grass", ["Water", "Ground", "Rock"], 2.0)
_set("Grass", ["Fire", "Grass", "Poison", "Flying", "Bug", "Dragon", "Steel"], 0.5)
_set("Ice", ["Grass", "Ground", "Flying", "Dragon"], 2.0)
_set("Ice", ["Fire", "Water", "Ice", "Steel"], 0.5)
_set("Fighting", ["Normal", "Ice", "Rock", "Dark", "Steel"], 2.0)
_set("Fighting", ["Poison", "Flying", "Psychic", "Bug", "Fairy"], 0.5)
_set("Fighting", ["Ghost"], 0.0)
_set("Poison", ["Grass", "Fairy"], 2.0)
_set("Poison", ["Poison", "Ground", "Rock", "Ghost"], 0.5)
_set("Poison", ["Steel"], 0.0)
_set("Ground", ["Fire", "Electric", "Poison", "Rock", "Steel"], 2.0)
_set("Ground", ["Grass", "Bug"], 0.5)
_set("Ground", ["Flying"], 0.0)
_set("Flying", ["Grass", "Fighting", "Bug"], 2.0)
_set("Flying", ["Electric", "Rock", "Steel"], 0.5)
_set("Psychic", ["Fighting", "Poison"], 2.0)
_set("Psychic", ["Psychic", "Steel"], 0.5)
_set("Psychic", ["Dark"], 0.0)
_set("Bug", ["Grass", "Psychic", "Dark"], 2.0)
_set("Bug", ["Fire", "Fighting", "Poison", "Flying", "Ghost", "Steel", "Fairy"], 0.5)
_set("Rock", ["Fire", "Ice", "Flying", "Bug"], 2.0)
_set("Rock", ["Fighting", "Ground", "Steel"], 0.5)
_set("Ghost", ["Psychic", "Ghost"], 2.0)
_set("Ghost", ["Dark"], 0.5)
_set("Ghost", ["Normal"], 0.0)
_set("Dragon", ["Dragon"], 2.0)
_set("Dragon", ["Steel"], 0.5)
_set("Dragon", ["Fairy"], 0.0)
_set("Dark", ["Psychic", "Ghost"], 2.0)
_set("Dark", ["Fighting", "Dark", "Fairy"], 0.5)
_set("Steel", ["Ice", "Rock", "Fairy"], 2.0)
_set("Steel", ["Fire", "Water", "Electric", "Steel"], 0.5)
_set("Fairy", ["Fighting", "Dragon", "Dark"], 2.0)
_set("Fairy", ["Fire", "Poison", "Steel"], 0.5)

# Spanish / common variants -> English
SPANISH_TYPE = {
    "normal": "Normal", "fuego": "Fire", "agua": "Water",
    "eléctrico": "Electric", "electrico": "Electric",
    "planta": "Grass", "hielo": "Ice", "lucha": "Fighting",
    "veneno": "Poison", "tierra": "Ground", "volador": "Flying",
    "psíquico": "Psychic", "psiquico": "Psychic", "bicho": "Bug",
    "roca": "Rock", "fantasma": "Ghost", "dragón": "Dragon",
    "dragon": "Dragon", "siniestro": "Dark", "acero": "Steel",
    "hada": "Fairy"
}

def normalize_type(t):
    if t is None:
        return None
    s = str(t).strip()
    if not s or s.lower() in ("none", "nan", "-", "ninguno"):
        return None
    low = s.lower()
    if low in SPANISH_TYPE:
        return SPANISH_TYPE[low]
    # already English or close
    cap = s.capitalize()
    if cap in TYPES:
        return cap
    return None

def effectiveness(atk_type, def_t1, def_t2=None, scrappy=False):
    """Return type effectiveness multiplier."""
    if not atk_type or atk_type not in TYPE_CHART:
        return 1.0
    m1 = TYPE_CHART[atk_type].get(def_t1, 1.0)
    if scrappy and atk_type in ("Normal", "Fighting") and def_t1 == "Ghost":
        m1 = 1.0
    m2 = 1.0
    if def_t2:
        m2 = TYPE_CHART[atk_type].get(def_t2, 1.0)
        if scrappy and atk_type in ("Normal", "Fighting") and def_t2 == "Ghost":
            m2 = 1.0
    return m1 * m2
