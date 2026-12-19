"""Editor de sets — lógica de mapeo y filtro (equivalente en Python a web/set_editor_core.js).
La validación autoritativa es core.set_contract.validate (base); aquí solo se mapea y filtra.
tests/test_plugin.py comprueba que Python y JS dan lo mismo con las mismas entradas."""
import re
import unicodedata

STATS = ["hp", "atk", "def", "spa", "spd", "spe"]
LEGACY = {"hp": "h", "atk": "a", "def": "d", "spa": "sa", "spd": "sd", "spe": "s"}
MOVES = 4


def empty_set():
    return {"species": "", "level": 50, "nature": "", "ability": "", "item": "", "moves": ["", "", "", ""],
            "evs": {"hp": 0, "atk": 252, "def": 0, "spa": 0, "spd": 0, "spe": 252}, "ivs": {k: 31 for k in STATS}}


def _num(x):
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return f if f == f and f not in (float("inf"), float("-inf")) else None


def team_mon_to_set(m):
    """Miembro del equipo (claves h,a,d,sa,sd,s) -> set del editor (claves hp..spe)."""
    e = empty_set()
    if not m:
        return e
    e["species"] = m.get("name") or ""
    lv = m.get("level")
    e["level"] = lv if isinstance(lv, (int, float)) and not isinstance(lv, bool) and lv > 0 else 50
    e["nature"] = m.get("nature") or ""
    e["ability"] = m.get("ability") or ""
    e["item"] = m.get("item") or ""
    mv = list(m.get("moves") or [])[:MOVES]
    e["moves"] = [mv[i] if i < len(mv) and mv[i] else "" for i in range(MOVES)]
    evs = m.get("evs") or {}
    for k in STATS:
        v = _num(evs.get(LEGACY[k])) if isinstance(evs, dict) and evs.get(LEGACY[k]) is not None else None
        if v is not None:
            e["evs"][k] = int(v) if v == int(v) else v
    ivs = m.get("ivs")
    if isinstance(ivs, dict):
        for k in STATS:
            v = _num(ivs.get(k)) if ivs.get(k) is not None else None
            if v is not None:
                e["ivs"][k] = int(v) if v == int(v) else v
    return e


def set_to_team_mon(e, prev=None):
    """Set del editor -> miembro del equipo, conservando lo que el editor no maneja (coverage, etc.)."""
    base = dict(prev or {})
    evs = {LEGACY[k]: (_num(e["evs"].get(k)) or 0) for k in STATS}
    evs = {k: (int(v) if v == int(v) else v) for k, v in evs.items()}
    base.update({"name": e["species"], "level": e["level"], "nature": e["nature"], "ability": e["ability"],
                 "item": e["item"], "moves": [x for x in e["moves"] if x], "evs": evs, "ivs": dict(e["ivs"]),
                 "coverage": base.get("coverage") or []})
    return base


def to_contract(e):
    """Set del editor -> cuerpo del contrato (core.set_contract.validate)."""
    return {"species": e["species"], "level": int(e["level"]), "nature": e["nature"], "ability": e["ability"],
            "item": e["item"], "moves": [x for x in e["moves"] if x], "evs": dict(e["evs"]), "ivs": dict(e["ivs"])}


def _fold(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _clave_es(n):
    """Orden como localeCompare(…, "es") del JS: sin distinguir tildes al principio, la ñ va tras la n,
    y a igualdad la minúscula antes que la mayúscula y la sin tilde antes que la con tilde."""
    base = unicodedata.normalize("NFC", str(n).lower()).replace("ñ", "n{")
    return (_fold(base).replace("n{", "n{"), n.lower(), n.swapcase())


def filter_moves(learn, level, query=""):
    """Aprendibles (level_up hasta `level`, tm y egg) filtrados por texto, únicos y ordenados."""
    q = _fold(query)
    lv = _num(level) or 0
    nm = lambda x: x if isinstance(x, str) else ((x or {}).get("name") or "")
    names = []
    seen = set()
    def add(n):
        if n and n not in seen:
            seen.add(n); names.append(n)
    for x in (learn or {}).get("level_up") or []:
        if (_num(x.get("level")) or 0) <= lv:
            add(nm(x))
    for x in (learn or {}).get("tm") or []:
        add(nm(x))
    for x in (learn or {}).get("egg") or []:
        add(nm(x))
    for x in (learn or {}).get("herencia") or []:
        add(nm(x))
    return sorted((n for n in names if not q or q in _fold(n)), key=_clave_es)
