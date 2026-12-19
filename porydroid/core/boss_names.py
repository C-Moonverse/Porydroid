"""Resolvedor de nombres de los JSON de jefes contra el catálogo TRE.

Niveles:
  exact   -> coincide tal cual tras normalizar (tildes/mayúsculas/puntuación).
  abbrev  -> coincide por abreviatura inequívoca (token a token, un candidato único). SE ACEPTA.
  fuzzy   -> parecido pero no seguro. SOLO SUGERENCIA, nunca se aplica solo.
  none    -> sin candidato. No se inventa.
"""
import re
import difflib
from functools import lru_cache
from core import tre_store as S

KINDS = {
    "move": "oleada1/moves_tre.json",
    "ability": "oleada1/abilities_tre.json",
    "item": "oleada1/items_tre.json",
    "nature": "oleada1/natures_tre.json",
}


import json


@lru_cache(maxsize=1)
def manual_map():
    """Decisiones del usuario (data/tre/reconciliacion/boss_manual_map.json). Prioridad sobre todo lo demás."""
    p = S.TRE / "reconciliacion" / "boss_manual_map.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _tokens(text):
    out = []
    for t in re.split(r"[\s.\-/]+", str(text or "")):
        n = S.norm(t)
        if n:
            out.append(n)
    return out


@lru_cache(maxsize=None)
def _catalog(kind):
    names = [r["name"] for r in S._load(KINDS[kind]) if r.get("name")]
    return names, {S.norm(n): n for n in names}, [(n, _tokens(n)) for n in names]


def _abbrev_match(q_tokens, c_tokens):
    if not q_tokens or len(q_tokens) != len(c_tokens):
        return False
    for a, b in zip(q_tokens, c_tokens):
        if not (a.startswith(b) or b.startswith(a)):
            return False
    return True


def split_note(text):
    """'Poder oculto (fuego)' -> ('Poder oculto', 'fuego'). Sin paréntesis -> (texto, None)."""
    m = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", str(text or ""))
    return (m.group(1).strip(), m.group(2).strip()) if m else (str(text or "").strip(), None)


def resolve(kind, text):
    """-> (nivel, nombre_TRE|None, [sugerencias])"""
    raw = str(text or "").strip()
    man = manual_map().get(kind, {}).get(raw)
    if man:
        return "manual", man, []
    text, _note = split_note(text)
    names, by_norm, toks = _catalog(kind)
    n = S.norm(text)
    if n in by_norm:
        return "exact", by_norm[n], []
    qt = _tokens(text)
    # abreviatura inequívoca; también con/sin separadores ("Mineral Evol" ~ "Mineral Evolutivo")
    hits = [name for name, ct in toks if _abbrev_match(qt, ct)]
    if len(hits) == 1:
        return "abbrev", hits[0], []
    # candidato por prefijo del texto completo (Min.Evol -> Mineral Evolutivo)
    pref = [name for name in names if S.norm(name).startswith(n)]
    if len(n) >= 5 and len(pref) == 1:
        return "abbrev", pref[0], []
    sug = difflib.get_close_matches(n, list(by_norm), 3, 0.75)
    sug = [by_norm[s] for s in sug]
    if hits and len(hits) > 1:
        sug = hits[:3] + [s for s in sug if s not in hits]
    return ("fuzzy", None, sug) if sug else ("none", None, [])


def resolve_slash(kind, text):
    """Habilidades 'A/B': devuelve lista de resoluciones por opción."""
    parts = [p.strip() for p in str(text).split("/") if p.strip()]
    return [(p, *resolve(kind, p)) for p in parts]


_REGION = {"alola": "Alola", "galar": "Galar", "hisui": "Hisui", "paldea": "Paldea"}


@lru_cache(maxsize=1)
def _all_species_norm():
    return {S.norm(s["name"]): s["name"] for s in S._load("oleada1/species_tre.json")}


def resolve_species(text):
    """-> (nivel, nombre_resuelto|None, [sugerencias]).
    Niveles extra: 'regional' (patrón '<Especie> Alola|Galar|Hisui|Paldea' -> forma 'X de Región', se acepta)."""
    t = str(text or "").strip()
    man = manual_map().get("species", {}).get(t)
    if man:
        return "manual", man["species"], []
    if t in manual_map().get("sin_registro", {}):
        return "sin_registro", None, []
    if S.resolve_form(t) or S.species(t):
        return "exact", t, []
    parts = re.split(r"[\s\-]+", t)
    if len(parts) >= 2 and S.norm(parts[-1]) in _REGION:
        cand = f"{' '.join(parts[:-1])} de {_REGION[S.norm(parts[-1])]}"
        r = S.resolve_form(cand)
        if r and r["source"] == "nombre_forma_tre":
            return "regional", cand, []
    names = _all_species_norm()
    sug = [names[s] for s in difflib.get_close_matches(S.norm(t), list(names), 3, 0.78)]
    if not sug:
        base = S.norm(parts[0])
        if len(base) >= 4:
            sug = [n for k, n in names.items() if k.startswith(base)][:3]
    return ("fuzzy", None, sug) if sug else ("none", None, [])


def species_form(text):
    """-> {species, form_index, form_name, registro, nota} o None. Solo con certeza (manual/exacto/regional)."""
    t = str(text or "").strip()
    man = manual_map().get("species", {}).get(t)
    if man:
        return {"species": man["species"], "form_index": man["form_index"], "form_name": man.get("form_name"),
                "registro": True, "nota": man.get("nota")}
    if t in manual_map().get("sin_registro", {}):
        return {"species": t, "form_index": None, "form_name": None, "registro": False,
                "nota": manual_map()["sin_registro"][t]}
    lv, nm, _ = resolve_species(t)
    if lv in ("exact", "regional"):
        r = S.resolve_form(nm)
        if r:
            forms = r["species"].get("forms") or []
            i = r["form_index"]
            return {"species": r["species"]["name"], "form_index": i,
                    "form_name": forms[i].get("name") if i < len(forms) else None, "registro": True, "nota": None}
    return None


def normalize_mon(m, battle_id=None):
    """Campos TRE resueltos para un Pokémon de jefe. Solo rellena lo resuelto con certeza
    (manual/exacto/abreviatura/regional); lo demás queda None y se lista en `sin_resolver`."""
    sin = []
    err = manual_map().get("ability_erronea", {})

    def one(kind, val):
        if val in (None, "", "No item"):
            return None
        if kind == "ability" and val in err:
            sin.append(f"ability:{val} (campo erróneo: es un objeto)")
            return None
        lv, nm, _ = resolve(kind, val)
        if lv in ("exact", "abbrev", "manual"):
            return nm
        sin.append(f"{kind}:{val}")
        return None

    sf = species_form(m.get("name"))
    if sf is None:
        sin.append(f"species:{m.get('name')}")
    elif not sf["registro"]:
        sin.append(f"species:{m.get('name')} (sin registro en TREGuia)")
    ov = (manual_map().get("mon_overrides", {}).get(battle_id or "", {}) or {}).get(m.get("name"), {})
    if ov.get("ability"):
        ab_opts = [ov["ability"]]
        sin = [x for x in sin if not x.startswith("ability:")]
    else:
        ab_opts = [one("ability", p.strip()) for p in str(m.get("ability") or "").split("/") if p.strip()]
    return {
        "name_tre": (sf["form_name"] or sf["species"]) if sf else None,
        "species_tre": sf["species"] if sf else None,
        "form_index": sf["form_index"] if sf else None,
        "ability_tre": ab_opts if len(ab_opts) > 1 else (ab_opts[0] if ab_opts else None),
        "item_tre": one("item", m.get("item")),
        "moves_tre": [one("move", x) for x in m.get("moves", [])],
        "sin_resolver": sin,
    }
