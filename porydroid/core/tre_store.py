"""
Store TRE único (fuente: TREGuia, data/tre/oleada*).

Reemplaza para el Ranker y el análisis individual las lecturas de:
- dex.json (stats legacy)
- learnsets vanilla (showdown / learnsets_compact)
- coverage por tipo genérico

Todo dato devuelto proviene de los JSON de TREGuia. Si algo no existe, se devuelve None
o lista vacía; nunca se inventa.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

ROOT = Path(__file__).resolve().parent.parent
TRE = ROOT / "data" / "tre"

# Nombres legibles para formas con etiquetas feas de TREGuia
FORM_DISPLAY = {
    "calyrex (psíquico/hielo)": "Calyrex Jinete Glacial",
    "calyrex (psiquico/hielo)": "Calyrex Jinete Glacial",
    "calyrex (psíquico/fantasma)": "Calyrex Jinete Espectral",
    "calyrex (psiquico/fantasma)": "Calyrex Jinete Espectral",
    "ursaluna (forma alternativa)": "Ursaluna Luna Carmesí",
}

def display_form_name(name: str) -> str:
    if not name:
        return name
    low = name.strip().lower()
    if low in FORM_DISPLAY:
        return FORM_DISPLAY[low]
    k = norm(name)
    for raw, pretty in FORM_DISPLAY.items():
        if norm(raw) == k:
            return pretty
    return name


STAT_KEYS = ("hp", "atk", "def", "spa", "spd", "spe")

# Orden de tipos de la ROM TRE. type_raw (1-based) → ROM[type_raw - 1].
# Validado contra tre_move_changes.json: 39/39 tipos hackeados coinciden.
# El campo "type" de moves_tre.json NO sirve: usa PREF[raw-1] y es incorrecto.
ROM_TYPES = [
    "Normal", "Lucha", "Volador", "Veneno", "Tierra", "Roca", "Bicho", "Fantasma",
    "Acero", None, "Fuego", "Agua", "Planta", "Eléctrico", "Psíquico", "Hielo",
    "Dragón", "Siniestro", "Hada",
]


def norm(text: Any) -> str:
    """Clave canónica: sin tildes, minúsculas, solo alfanumérico. ♂→m, ♀→f."""
    s = str(text or "").replace("♂", "m").replace("♀", "f")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _load(rel: str) -> List[Dict[str, Any]]:
    p = TRE / rel
    if not p.exists():
        raise FileNotFoundError(f"Falta el dato TRE requerido: {p}")
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Formato inesperado en {p}: se esperaba lista")
    return data


@lru_cache(maxsize=1)
def _species() -> Dict[str, Dict[str, Any]]:
    """norm(name) -> especie TREGuia (con forms)."""
    out: Dict[str, Dict[str, Any]] = {}
    for sp in _load("oleada1/species_tre.json"):
        out.setdefault(norm(sp.get("name")), sp)
    return out


@lru_cache(maxsize=1)
def _movepools() -> Dict[int, Dict[str, Any]]:
    """species_id -> movepool TREGuia."""
    return {int(m["species_id"]): m for m in _load("oleada2/movepools_tre.json")}


@lru_cache(maxsize=1)
def _move_changes() -> Dict[str, Dict[str, Any]]:
    """Cambios de movimientos TRE (Hackrom). Prioridad sobre el dato base."""
    p = ROOT / "data" / "tre_move_changes.json"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        ch = {norm(k): v for k, v in json.load(f).items()}
    # Alias: el documento usa el nombre completo y TRE el abreviado. Se añade la clave
    # TRE sin tocar tre_move_changes.json (lo lee también el generador del paquete de conocimiento).
    ap = ROOT / "data" / "tre_move_changes_alias.json"
    if ap.exists():
        with open(ap, encoding="utf-8") as f:
            for origen, destino in json.load(f).items():
                if norm(origen) in ch and norm(destino) not in ch:
                    ch[norm(destino)] = ch[norm(origen)]
    return ch


@lru_cache(maxsize=1)
def _moves() -> Dict[str, Dict[str, Any]]:
    """norm(name) -> movimiento TRE: tipo ROM + cambios Hackrom aplicados."""
    out: Dict[str, Dict[str, Any]] = {}
    changes = _move_changes()
    for mv in _load("oleada1/moves_tre.json"):
        raw = mv.get("type_raw")
        if isinstance(raw, int) and 1 <= raw <= len(ROM_TYPES):
            mv = dict(mv, type=ROM_TYPES[raw - 1] or mv.get("type"))
        ch = changes.get(norm(mv.get("name")))
        if ch:
            mv = dict(mv)
            for k in ("power", "accuracy", "pp"):
                if ch.get(k) is not None:
                    mv[k] = ch[k]
            if ch.get("type_es"):
                mv["type"] = str(ch["type_es"]).capitalize()
            if ch.get("secondary"):
                mv["secondary"] = ch["secondary"]
            mv["hack_changed"] = True
        out.setdefault(norm(mv.get("name")), mv)
        if mv.get("name_en"):
            out.setdefault(norm(mv["name_en"]), mv)
    return out


def species(name: str) -> Optional[Dict[str, Any]]:
    return _species().get(norm(name))


@lru_cache(maxsize=1)
def _stat_overrides() -> Dict[str, Dict[str, int]]:
    """Stats Hackrom del documento de reglas (verificados por total). Prioridad sobre TREGuia."""
    p = TRE / "reconciliacion" / "stats_reconciliacion.json"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    return {norm(k): v["valores"] for k, v in (data.get("overrides_doc") or {}).items()}


# Correcciones de texto de TREGuia confirmadas por captura en juego
TRE_TEXT_FIXES = {"Francotiradr": "Francotirador", "Nebulogénes": "Nebulogénesis", "Coránina": "Coránima"}


def base_form(name: str) -> Optional[Dict[str, Any]]:
    """Forma base con stats, tipos y habilidades TREGuia (+ reconciliación con doc)."""
    sp = species(name)
    if not sp:
        return None
    forms = sp.get("forms") or []
    base = next((f for f in forms if f.get("form_key") == "base"), forms[0] if forms else None)
    if not base:
        return None
    bs = base.get("base_stats") or {}
    return {
        "species_id": sp.get("id"),
        "form_id": base.get("form_id"),
        "name": sp.get("name"),
        "form_key": base.get("form_key"),
        "types": base.get("types") or [],
        "abilities": [TRE_TEXT_FIXES.get(a, a) for a in (base.get("abilities") or []) if a],
        "base_stats": _stat_overrides().get(norm(sp.get("name")), {k: bs.get(k) for k in STAT_KEYS}),
        "stats_source": "doc" if norm(sp.get("name")) in _stat_overrides() else "treguia",
        "category": base.get("category"),
        "dex_text": base.get("dex_text"),
    }


def move(name: str) -> Optional[Dict[str, Any]]:
    return _moves().get(norm(name))


def learnset(name: str) -> Dict[str, Any]:
    """
    Aprendibles reales de la especie según TREGuia.
    Devuelve dict con: level_up {move_norm: nivel mínimo}, tm {move_norm}, egg {move_norm},
    y level0 (movimientos con nivel 0 en el dato fuente; deben verificarse con la guía).
    """
    sp = species(name)
    if not sp:
        return {"level_up": {}, "tm": set(), "egg": set(), "level0": set(), "found": False}
    pool = _movepools().get(int(sp.get("id", -1)))
    if not pool:
        return {"level_up": {}, "tm": set(), "egg": set(), "level0": set(), "found": False}
    lu: Dict[str, int] = {}
    level0: Set[str] = set()
    for e in pool.get("level_up") or []:
        k = norm(e.get("name"))
        lvl = int(e.get("level") or 0)
        if lvl == 0:
            level0.add(k)
        if k not in lu or lvl < lu[k]:
            lu[k] = lvl
    tm = {norm(e.get("name")) for e in pool.get("tm") or []}
    egg = {norm(e.get("name")) for e in pool.get("egg") or []}
    herencia = {norm(e.get("name")) for e in pool.get("herencia") or []}
    return {"level_up": lu, "tm": tm, "egg": egg, "herencia": herencia, "level0": level0, "found": True}


def validate_moves(name: str, moves: List[str], level: int = 100) -> Dict[str, Any]:
    """
    Verifica cada movimiento contra el aprendible real TREGuia.
    legal: aprendible por nivel (<= level), MT o huevo.
    unverified: aparece solo con nivel 0 en el dato (requiere verificación en la guía).
    illegal: no aparece en el movepool de la especie.
    """
    ls = learnset(name)
    res: Dict[str, List[str]] = {"legal": [], "unverified": [], "illegal": []}
    for m in moves or []:
        if not m:
            continue
        k = norm(m)
        if k in ls["level_up"] and ls["level_up"][k] <= level and k not in ls["level0"]:
            res["legal"].append(m)
        elif k in ls["tm"] or k in ls["egg"] or k in ls.get("herencia", set()):
            res["legal"].append(m)
        elif k in ls["level0"]:
            res["unverified"].append(m)
        else:
            res["illegal"].append(m)
    res["found"] = ls["found"]
    return res


def coverage_types(moves: List[str]) -> Set[str]:
    """Tipos de los movimientos reales (TREGuia), no cobertura genérica."""
    out: Set[str] = set()
    for m in moves or []:
        mv = move(m)
        if mv and mv.get("type"):
            out.add(str(mv["type"]))
    return out


def _display(name: str) -> str:
    mv = move(name)
    return mv["name"] if mv else str(name)


def learnset_display(name: str) -> Dict[str, Any]:
    """Aprendibles con nombre legible, listos para la UI del Ranker."""
    sp = species(name)
    if not sp:
        return {"found": False, "level_up": [], "tm": [], "egg": [], "level0": []}
    pool = _movepools().get(int(sp.get("id", -1))) or {}
    lu = []
    seen = set()
    for e in pool.get("level_up") or []:
        k = norm(e.get("name"))
        if k in seen:
            continue
        seen.add(k)
        lu.append({"name": _display(e.get("name")), "level": int(e.get("level") or 0),
                   "verify": int(e.get("level") or 0) == 0})
    lu.sort(key=lambda x: (x["level"], x["name"]))
    tm = sorted({_display(e.get("name")) for e in pool.get("tm") or []})
    egg = sorted({_display(e.get("name")) for e in pool.get("egg") or []})
    herencia = sorted({_display(e.get("name")) for e in pool.get("herencia") or []})
    return {"found": bool(pool), "level_up": lu, "tm": tm, "egg": egg, "herencia": herencia,
            "level0": [x["name"] for x in lu if x["verify"]]}


def species_list() -> List[Dict[str, Any]]:
    out = []
    for sp in _load("oleada1/species_tre.json"):
        bf = base_form(sp.get("name") or "")
        if bf:
            out.append({"id": sp.get("id"), "name": sp.get("name"), "types": bf["types"]})
    return sorted(out, key=lambda x: x["id"] or 0)


def form_options(name: str) -> List[Dict[str, str]]:
    """Formas alternativas resolubles por nombre para los selectores de UI."""
    sp = species(name)
    if not sp:
        return []
    out: List[Dict[str, str]] = []
    for i, f in enumerate(sp.get("forms") or []):
        if i == 0 or _user_excluded(sp.get("name"), i):
            continue
        raw = (f.get("name") or "").strip()
        if not raw:
            continue
        card = form_card(raw)
        display = card["form_name"] if card else display_form_name(raw)
        out.append({"name": display, "form_key": f.get("form_key") or ""})
    return out


# ---------------------------------------------------------------------------
# Formas y tarjeta completa (Dex). Prioridad: capturas del juego > doc > TREGuia.
# ---------------------------------------------------------------------------
_FORM_MAP_PATH = TRE / "reconciliacion" / "form_map_capturas.json"
_CAPTURAS_PATH = TRE / "reconciliacion" / "formas_capturas_juego.json"


@lru_cache(maxsize=1)
def _captures_by_alias() -> Dict[str, Dict[str, Any]]:
    """alias normalizado -> entrada de captura (stats, habilidades, efectos, índice de forma)."""
    out: Dict[str, Dict[str, Any]] = {}
    if not _FORM_MAP_PATH.exists():
        return out
    rows = json.loads(_FORM_MAP_PATH.read_text(encoding="utf-8"))
    for r in rows:
        sk = norm(r["species"])
        base_alias = norm(r["species"])
        keyed = {norm(r["captura_form"]), norm(f"{r['species']} {r['captura_form']}")}
        if r["form_key"] in ("base", None) and r["captura_form"] in ("Normal",):
            keyed.add(base_alias)
        for k in keyed:
            if k:
                out.setdefault(k, r)
        out.setdefault(sk + norm(r["captura_form"]), r)
    return out


def _species_by_norm(name: str) -> Optional[Dict[str, Any]]:
    return species(name)


_USER_PATH = TRE / "reconciliacion" / "formas_usuario_pokemon_data.json"


@lru_cache(maxsize=1)
def _user_forms() -> Dict[str, Dict[str, Any]]:
    """alias normalizado (especie + forma) -> entrada del JSON del usuario. Prioridad máxima."""
    if not _USER_PATH.exists():
        return {}
    d = json.loads(_USER_PATH.read_text(encoding="utf-8"))
    out = {}
    for e in d.get("pokemon", []):
        out[norm(e["nombre"] + " " + e["forma"])] = e
    return out


def _user_excluded(species_name: str, idx: int) -> bool:
    if not _USER_PATH.exists():
        return False
    d = json.loads(_USER_PATH.read_text(encoding="utf-8"))
    return any(norm(x["especie"]) == norm(species_name) and x["tre_form_index"] == idx
               for x in d.get("excluidas", []))


_ALIAS_OK = {"VERIFICADO_POR_STATS", "CONFIRMADO_POR_DESCRIPCION"}
_ALIAS_CACHE = None


def _aliases_by_key():
    """Alias de formas verificados (solo los de estado aprobado; pendientes y no coincidentes se ignoran)."""
    global _ALIAS_CACHE
    if _ALIAS_CACHE is None:
        _ALIAS_CACHE = {}
        ruta = TRE / "reconciliacion" / "alias_formas_tre.json"
        if ruta.exists():
            for a in json.loads(ruta.read_text(encoding="utf-8")):
                if a.get("estado") in _ALIAS_OK:
                    _ALIAS_CACHE.setdefault(norm(a["nombre_usuario"]), []).append(a)
    return _ALIAS_CACHE


def resolve_form(name: str) -> Optional[Dict[str, Any]]:
    """
    Resuelve un nombre (especie o forma) a {species, form_index, form}.
    Orden: 1) captura del juego por alias; 2) nombre de forma TRE; 3) forma base de la especie.
    """
    text = (name or "").strip()
    if not text:
        return None
    k = norm(text)
    usr = _user_forms().get(k)
    if usr:
        sp = species(usr["nombre"])
        if sp:
            return {"species": sp, "form_index": usr["tre_form_index"],
                    "form_id": (sp.get("forms") or [])[usr["tre_form_index"]].get("form_id"),
                    "source": "usuario"}
    cap = _captures_by_alias().get(k)
    if cap and cap.get("form_index") is not None:
        sp = species(cap["species"])
        if sp:
            return {"species": sp, "form_index": cap["form_index"],
                    "form_id": (sp.get("forms") or [])[cap["form_index"]].get("form_id"),
                    "source": "captura_juego"}
    # tabla de alias verificada (formas sin nombre propio o con nombre distinto en el índice)
    for a in _aliases_by_key().get(k, []):
        sp = species(a["especie"])
        if sp:
            return {"species": sp, "form_index": a["form_index"],
                    "form_id": (sp.get("forms") or [])[a["form_index"]].get("form_id"),
                    "source": "alias_verificado",
                    "display": a["nombre_usuario"]}
    # nombre exacto de forma TRE (ej. "Weezing de Galar", "Mega Absol")
    for sp in _load("oleada1/species_tre.json"):
        for i, f in enumerate(sp.get("forms") or []):
            if i == 0 or _user_excluded(sp.get("name"), i):
                continue
            fname = f.get("name") or ""
            # norm() borra '&' y '-': "Salamence-&" colisionaría con la base "Salamence".
            # Si la forma se normaliza igual que su especie, solo vale la coincidencia exacta del texto.
            if norm(fname) == k and (norm(fname) != norm(sp.get("name")) or fname.strip().lower() == text.lower()):
                return {"species": sp, "form_index": i, "form_id": f.get("form_id"),
                        "source": "nombre_forma_tre"}
    sp = species(text)
    if sp:
        return {"species": sp, "form_index": 0,
                "form_id": (sp.get("forms") or [])[0].get("form_id"),
                "source": "base"}
    return None


def _forma_excluded_check(sp_name: str, idx: int) -> bool:
    return _user_excluded(sp_name, idx)


def form_card(name: str) -> Optional[Dict[str, Any]]:
    """Tarjeta de Dex completa desde el store."""
    r = resolve_form(name)
    if not r:
        return None
    sp = r["species"]
    forms = sp.get("forms") or []
    f = forms[r["form_index"]]
    bs = f.get("base_stats") or {}
    stats = {k: bs.get(k) for k in STAT_KEYS}
    # overrides del documento (solo si la forma no está fijada por captura)
    if r["source"] != "captura_juego":
        ov = _stat_overrides().get(norm(f.get("name")))
        if ov:
            stats = dict(ov)
    cap = _captures_by_alias().get(norm(name))
    abilities_src = [a for a in (f.get("abilities") or []) if a]
    if r["source"] == "captura_juego" and cap:
        stats = dict(zip(STAT_KEYS, cap["stats"]))
        abilities_src = cap["abilities_captura"]
    effects = (cap or {}).get("effects_captura", {})
    abilities = []
    seen_abilities = set()
    for a in abilities_src:
        a = TRE_TEXT_FIXES.get(a, a)
        ability_key = norm(a)
        if ability_key in seen_abilities:
            continue
        seen_abilities.add(ability_key)
        d = effects.get(a, "")
        fuente = "captura_juego" if d else ""
        if not d:
            info = ability_description(a)
            d, fuente = info["descripcion"], info["fuente"]
        abilities.append({"name": a, "description": d, "description_source": fuente, "hidden": False})
    dex_text = ""
    form_id = f.get("form_id")
    for d in _dex_entries():
        if (form_id is not None and d.get("form_id") == form_id) or (
            d.get("species_id") == sp.get("id")
            and d.get("form_key") == f.get("form_key")
            and d.get("name") == f.get("name")
        ):
            dex_text = d.get("flavor_text") or ""
            break
    if not dex_text:
        dex_text = f.get("dex_text") or ""
    usr = None
    if r["source"] == "usuario":
        usr = next((e for e in _user_forms().values() if e.get("tre_form_index") == r["form_index"] and norm(e["nombre"]) == norm(sp.get("name"))), None)
    if usr:
        st = usr["estadisticas_base"]
        stats = {"hp": st["ps"], "atk": st["ataque"], "def": st["defensa"],
                 "spa": st["ataque_especial"], "spd": st["defensa_especial"], "spe": st["velocidad"]}
        abilities_src = []
        seen_abilities = set()
        abilities = []
        for h in usr.get("habilidades", []):
            ability_key = norm(h["nombre"])
            if ability_key in seen_abilities:
                continue
            seen_abilities.add(ability_key)
            abilities.append({"name": h["nombre"], "description": h["efecto"], "hidden": False})
    form_name = f.get("name")
    if r.get("display"):
        form_name = r["display"]
    if r["source"] == "captura_juego" and cap:
        dup = sum(1 for x in forms if norm(x.get("name")) == norm(f.get("name")))
        if dup > 1:
            form_name = re.sub(r"\s*\(.*?\)\s*", " ", cap["captura_form"]).strip()
    if usr:
        form_name = f"{usr['nombre']} {usr['forma']}" if usr["forma"] not in ("Original",) else usr["nombre"]
        types_out = usr["tipos"]
        dex_text = usr.get("descripcion") or dex_text
    else:
        types_out = f.get("types") or []
    return {
        "species": sp.get("name"),
        "species_id": sp.get("id"),
        "form_id": form_id,
        "form_name": display_form_name(form_name),
        "form_key": f.get("form_key"),
        "form_index": r["form_index"],
        "types": types_out,
        "base_stats": stats,
        "abilities": abilities,
        "category": f.get("category") or "",
        "dex_text": dex_text,
        "source": r["source"],
        "stats_source": ("usuario" if usr else ("captura_juego" if r["source"] == "captura_juego" else ("doc" if _stat_overrides().get(norm(f.get("name"))) else "treguia"))),
        "height": usr.get("altura") if usr else None,
        "weight": usr.get("peso") if usr else None,
        "learnset": learnset_display(sp.get("name")),
    }


@lru_cache(maxsize=1)
def _dex_entries() -> List[Dict[str, Any]]:
    return _load("oleada1/dex_entries_tre.json")


# ---------------------------------------------------------------------------
# Descripciones de habilidades. Cascada: captura/usuario > abilities_es.json (proyecto) > tabla propia.
# ---------------------------------------------------------------------------
_ABS_ES = ROOT / "data" / "abilities_es.json"
_ABS_EXTRA = TRE / "reconciliacion" / "habilidades_descripciones.json"


@lru_cache(maxsize=1)
def _ability_index() -> Dict[str, Dict[str, str]]:
    idx: Dict[str, Dict[str, str]] = {}
    if _ABS_ES.exists():
        for _, v in json.loads(_ABS_ES.read_text(encoding="utf-8")).items():
            if v.get("description"):
                idx.setdefault(norm(v.get("name")), {"descripcion": v["description"], "fuente": "abilities_es.json (proyecto)"})
    if _ABS_EXTRA.exists():
        d = json.loads(_ABS_EXTRA.read_text(encoding="utf-8"))
        for k, v in d.get("descripciones", {}).items():
            idx.setdefault(norm(k), {"descripcion": v["descripcion"], "fuente": v["fuente"]})
    return idx


def ability_description(name: str) -> Dict[str, str]:
    """Descripción de una habilidad TRE. Devuelve {descripcion, fuente} o vacío."""
    n = TRE_TEXT_FIXES.get(name, name)
    d = json.loads(_ABS_EXTRA.read_text(encoding="utf-8")).get("alias_nombre_tre", {}) if _ABS_EXTRA.exists() else {}
    n = d.get(n, n)
    return _ability_index().get(norm(n), {"descripcion": "", "fuente": ""})


# ---------------------------------------------------------------------------
# Adaptador para /api/dex: el contrato interno de la UI y del motor usa
# tipos y habilidades en INGLÉS (dataset.key). El store los guarda en español.
# ---------------------------------------------------------------------------
TYPE_EN = {"Normal": "Normal", "Fuego": "Fire", "Agua": "Water", "Eléctrico": "Electric", "Planta": "Grass",
           "Hielo": "Ice", "Lucha": "Fighting", "Veneno": "Poison", "Tierra": "Ground", "Volador": "Flying",
           "Psíquico": "Psychic", "Bicho": "Bug", "Roca": "Rock", "Fantasma": "Ghost", "Dragón": "Dragon",
           "Siniestro": "Dark", "Acero": "Steel", "Hada": "Fairy"}


@lru_cache(maxsize=1)
def _ability_en() -> Dict[str, str]:
    p = TRE / "oleada1" / "abilities_tre.json"
    rows = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    return {norm(TRE_TEXT_FIXES.get(r.get("name"), r.get("name"))): r.get("name_en") for r in rows if r.get("name_en")}


def _ability_key(name_es: str) -> str:
    """Clave interna en inglés para una habilidad TRE; si no hay equivalente, conserva el español."""
    n = TRE_TEXT_FIXES.get(name_es, name_es)
    return _ability_en().get(norm(n)) or n


def dex_payload(name: str) -> Optional[Dict[str, Any]]:
    """Forma de respuesta de /api/dex desde el store TRE. None si la especie/forma no existe en TRE."""
    card = form_card(name)
    if not card:
        return None
    st = card["base_stats"]
    types_en = [TYPE_EN.get(t, t) for t in card["types"]]
    return {
        "n": display_form_name(card["form_name"] or card["species"]),
        "species": card["species"],
        "h": st["hp"], "a": st["atk"], "d": st["def"], "sa": st["spa"], "sd": st["spd"], "s": st["spe"],
        "t1": types_en[0] if types_en else None,
        "t2": types_en[1] if len(types_en) > 1 else None,
        "ab": [_ability_key(a["name"]) for a in card["abilities"]],
        "ab_es": [a["name"] for a in card["abilities"]],   # nombre visible en español
        "c": True,
        "source": "store_tre",
        "stats_source": card["stats_source"],
        "form_key": card["form_key"],
    }


# ---------- evolución y obtención desde TREGuia ----------
@lru_cache(maxsize=1)
def _evo_families() -> List[Dict[str, Any]]:
    p = TRE / "oleada1" / "evolution_tre.json"
    return json.loads(p.read_text(encoding="utf-8")).get("families", [])


@lru_cache(maxsize=1)
def _id_name() -> Dict[int, str]:
    return {int(s["id"]): s["name"] for s in _load("oleada1/species_tre.json") if s.get("id") is not None}


def evolution_lines(name: str) -> List[str]:
    """Líneas legibles de la familia evolutiva de `name` (aristas desde/hacia ella), o [] si TREGuia no la tiene."""
    sp = species(name)
    if not sp:
        return []
    sid = int(sp["id"]); names = _id_name()
    for fam in _evo_families():
        ids = {e["from"] for e in fam["edges"]} | {e["to"] for e in fam["edges"]}
        if sid in ids:
            return [f"  {names.get(e['from'], e['from'])} → {names.get(e['to'], e['to'])}  [{e['method']}]" for e in fam["edges"]]
    return []


@lru_cache(maxsize=1)
def _obtain_by_id() -> Dict[int, Dict[str, Any]]:
    return {int(r["species_id"]): r for r in _load("oleada1/obtain_tre.json") if r.get("species_id") is not None}


def obtain(name: str) -> Optional[Dict[str, Any]]:
    sp = species(name)
    if not sp:
        return None
    r = _obtain_by_id().get(int(sp["id"]))
    return {"metodo": r.get("method_label"), "tipo": r.get("method_kind"), "primera_aparicion": r.get("first_appear")} if r else None


# ---------- adaptadores de movimientos / aprendibles / búsqueda para las rutas /api (contrato legacy) ----------
_CAT_EN = {"physical": "Physical", "special": "Special", "status": "Status"}


def _move_ui(mv: Dict[str, Any]) -> Dict[str, Any]:
    """Movimiento TRE en la forma que espera la UI: id en inglés mayúsculas, tipo inglés en mayúsculas."""
    en = mv.get("name_en") or mv.get("name")
    cat = _CAT_EN.get(str(mv.get("category") or "").lower(), "Status")
    pw = mv.get("power") or 0
    return {"id": re.sub(r"[^A-Z0-9]", "", str(en).upper()), "name": mv.get("name"), "name_en": mv.get("name_en"),
            "type": (TYPE_EN.get(mv.get("type"), mv.get("type")) or "").upper(), "category": cat,
            "power": pw, "accuracy": mv.get("accuracy"), "pp": mv.get("pp"),
            "description": mv.get("description") or "", "tre_modified": bool(mv.get("hack_changed")),
            "display_power": pw if pw else None}


def moves_catalog() -> List[Dict[str, Any]]:
    seen, out = set(), []
    for mv in _moves().values():
        if id(mv) in seen:
            continue
        seen.add(id(mv)); out.append(_move_ui(mv))
    return out


def move_learners(move_name: str):
    """Lista de aprendices del movimiento.
    Devuelve dicts {pokemon, how} para la UI del Dex; compatible también como nombres.
    """
    mv = move(move_name)
    if not mv:
        return []
    k = norm(mv["name"]); res = []
    for sp in _load("oleada1/species_tre.json"):
        pool = _movepools().get(int(sp["id"])) if sp.get("id") is not None else None
        if not pool:
            continue
        hows = []
        for e in pool.get("level_up") or []:
            if norm(e.get("name")) == k:
                lv = e.get("level")
                hows.append(f"Nv {lv}" if lv not in (None, 0) else "Nivel")
        if any(norm(e.get("name")) == k for e in pool.get("tm") or []):
            hows.append("MT")
        if any(norm(e.get("name")) == k for e in pool.get("egg") or []):
            hows.append("Huevo")
        if any(norm(e.get("name")) == k for e in pool.get("herencia") or []):
            hows.append("Herencia")
        if hows:
            res.append({"pokemon": sp["name"], "how": " / ".join(hows), "name": sp["name"]})
    return res


def learnset_detailed(name: str) -> Dict[str, Any]:
    """Aprendibles de la especie con ficha de cada movimiento (contrato de /api/learnset)."""
    sp = species(name)
    pool = _movepools().get(int(sp["id"])) if sp and sp.get("id") is not None else None
    if not pool:
        return {"found": False, "moves": []}
    out, seen = [], set()
    for method, key in (("level", "level_up"), ("tm", "tm"), ("egg", "egg"), ("herencia", "herencia")):
        for e in pool.get(key) or []:
            k = (method, norm(e.get("name")))
            if k in seen:
                continue
            seen.add(k)
            mv = move(e.get("name"))
            ui = _move_ui(mv) if mv else {"id": norm(e.get("name")).upper(), "name": _display(e.get("name")), "type": None,
                                          "category": None, "power": None, "accuracy": None, "pp": None,
                                          "description": "", "tre_modified": False}
            out.append(dict(ui, move=ui["id"], method=method, level=int(e.get("level") or 0) if method == "level" else None,
                            verify_level0=(method == "level" and int(e.get("level") or 0) == 0)))
    order = {"level": 0, "tm": 1, "egg": 3, "herencia": 4}
    out.sort(key=lambda x: (order[x["method"]], x["level"] or 0, x["name"] or ""))
    return {"found": True, "moves": out}


def search_names(query: str, limit: int = 15) -> List[str]:
    """Lista especies base. Formas alternativas solo si el query las nombra (Dex tiene botones de forma)."""
    q = norm(query)
    bases: List[str] = []
    forms: List[str] = []
    seen: Set[str] = set()
    for s in _load("oleada1/species_tre.json"):
        base = s.get("name") or ""
        if base and norm(base) not in seen:
            bases.append(base); seen.add(norm(base))
        for i, f in enumerate(s.get("forms") or []):
            if i == 0 or _user_excluded(s.get("name"), i):
                continue
            fname = (f.get("name") or "").strip()
            if not fname:
                continue
            pretty = display_form_name(fname)
            if norm(pretty) in seen or norm(fname) in seen:
                continue
            if norm(fname) == norm(base) and fname.lower() == base.lower():
                continue
            forms.append(pretty); seen.add(norm(pretty)); seen.add(norm(fname))
    if not q:
        return bases[:limit]
    b_hit = [n for n in bases if norm(n).startswith(q)] + [n for n in bases if q in norm(n) and not norm(n).startswith(q)]
    f_hit = [n for n in forms if norm(n).startswith(q) or q in norm(n)]
    out = []
    for n in b_hit:
        if n not in out:
            out.append(n)
        if len(out) >= limit:
            return out
    for n in f_hit:
        if n not in out:
            out.append(n)
        if len(out) >= limit:
            break
    return out[:limit]



def abilities_catalog() -> List[Dict[str, Any]]:
    out = []
    for a in _load("oleada1/abilities_tre.json"):
        d = ability_description(a["name"])
        out.append({"id": a.get("name_en") or a["name"], "name": TRE_TEXT_FIXES.get(a["name"], a["name"]), "name_en": a.get("name_en"),
                    "description": d.get("descripcion", "")})
    return out


@lru_cache(maxsize=1)
def ability_users() -> Dict[str, List[str]]:
    """norm(nombre ES de habilidad) -> especies (forma base) que la tienen. Barato: no pasa por form_card."""
    out: Dict[str, List[str]] = {}
    for s in species_list():
        b = base_form(s["name"])
        for a in (b or {}).get("abilities") or []:
            out.setdefault(norm(a), []).append(s["name"])
    return out
