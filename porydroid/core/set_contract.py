"""
Contrato unificado de sets (Plan Fase A1).

Formato JSON estándar de intercambio entre Porydroid y PoryBattle:
  {species, species_id, form, level, item, item_id, ability, nature,
   moves[4], evs{hp..spe}, ivs{hp..spe}}

Reglas TRE 3.1 aplicadas:
  - nivel 1..150
  - EVs 0..252 por stat, total <= 510
  - IVs 0..31
  - naturaleza del catálogo natures_tre.json
  - habilidad de la especie/forma (store TREGuia)
  - objeto existente en objetos_tre.json (o ninguno)
  - movimientos aprendibles por la especie hasta el nivel del set (store TREGuia)
Todo error bloquea; todo aviso no bloquea. No se inventa ningún dato.
"""
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import tre_store as S  # noqa: E402
from core import showdown as SD  # noqa: E402

STATS = ["hp", "atk", "def", "spa", "spd", "spe"]
MAX_LEVEL = 150
EV_MAX, EV_TOTAL, IV_MAX = 252, 510, 31


def _natures():
    return json.loads((S.TRE / "oleada1" / "natures_tre.json").read_text(encoding="utf-8"))


def _items():
    return json.loads((ROOT / "data" / "tre" / "objetos" / "objetos_tre.json").read_text(encoding="utf-8"))


def _nature_by_name(name):
    return next((n for n in _natures() if S.norm(n["name"]) == S.norm(name)), None)


def _stat_block(src, default):
    out = {}
    for k in STATS:
        v = (src or {}).get(k, default)
        out[k] = v
    return out


def validate(c: dict) -> dict:
    """Valida un set en formato contrato. Devuelve {ok, errors[], warnings[], normalized{}}."""
    errors, warnings = [], []
    species = (c.get("species") or "").strip()
    form = (c.get("form") or "").strip()
    level = c.get("level", 100)
    evs = _stat_block(c.get("evs"), 0)
    ivs = _stat_block(c.get("ivs"), 31)
    moves = [m for m in (c.get("moves") or []) if m]
    ability = (c.get("ability") or "").strip()
    nature = (c.get("nature") or "").strip()
    item = (c.get("item") or "").strip()

    # especie / forma
    card = S.form_card(f"{species} {form}") if form else S.form_card(species)
    if not card:
        etiqueta = f"{species} {form}".strip()
        errors.append(f"especie o forma no existe en TREGuia: '{etiqueta}'")
    if not isinstance(level, int) or not (1 <= level <= MAX_LEVEL):
        errors.append(f"nivel fuera de rango 1..{MAX_LEVEL}: {level}")

    # naturaleza
    nat = _nature_by_name(nature) if nature else None
    if not nat:
        errors.append(f"naturaleza desconocida: '{nature}'")

    # habilidad (solo si la especie existe)
    if card:
        ab_names = [a["name"] for a in card["abilities"]]
        if not ability:
            errors.append("falta la habilidad")
        elif S.norm(ability) not in {S.norm(a) for a in ab_names}:
            errors.append(f"'{ability}' no es habilidad de {card['form_name'] or card['species']} ({', '.join(ab_names)})")

    # objeto
    item_id = None
    if item:
        it = next((i for i in _items() if S.norm(i["name"]) == S.norm(item)), None)
        if not it:
            errors.append(f"objeto desconocido: '{item}'")
        else:
            item_id = it["id"]

    # EVs / IVs
    for k in STATS:
        if not isinstance(evs[k], int) or not (0 <= evs[k] <= EV_MAX):
            errors.append(f"EV {k} fuera de 0..{EV_MAX}: {evs[k]}")
        if not isinstance(ivs[k], int) or not (0 <= ivs[k] <= IV_MAX):
            errors.append(f"IV {k} fuera de 0..{IV_MAX}: {ivs[k]}")
    ev_total = sum(v for v in evs.values() if isinstance(v, int))
    if ev_total > EV_TOTAL:
        errors.append(f"EVs totales {ev_total} superan {EV_TOTAL}")

    # movimientos
    if len(moves) > 4:
        errors.append(f"más de 4 movimientos: {len(moves)}")
    if len({S.norm(m) for m in moves}) != len(moves):
        errors.append("movimientos repetidos")
    if card and moves:
        val = S.validate_moves(card["species"], moves, level=level if isinstance(level, int) else 100)
        for m in val["illegal"]:
            errors.append(f"'{m}' no es aprendible por {card['species']} hasta el nivel {level}")
        for m in val["unverified"]:
            warnings.append(f"'{m}' figura solo con nivel 0 en los datos: verificar en la guía")

    normalized = {
        "species": card["species"] if card else species,
        "species_id": card["species_id"] if card else None,
        "form": card["form_name"] if card and form else "",
        "form_index": card["form_index"] if card and form else None,
        "level": level,
        "item": item,
        "item_id": item_id,
        "ability": ability,
        "nature": nat["name"] if nat else nature,
        "moves": moves,
        "evs": evs,
        "ivs": ivs,
    }
    return {"ok": not errors, "errors": errors, "warnings": warnings, "normalized": normalized,
            "ev_total": ev_total}


def to_showdown(c: dict) -> dict:
    """Contrato -> texto Showdown (incluye IVs si no son todas 31)."""
    v = validate(c)
    n = v["normalized"]
    res = SD.export_set({"species": n["species"], "item": n["item"], "ability": n["ability"],
                         "level": n["level"], "nature": n["nature"], "evs": n["evs"], "moves": n["moves"]})
    lines = res["text"].split("\n")
    if any(n["ivs"][k] != 31 for k in STATS):
        iv = " / ".join(f"{n['ivs'][k]} {SD.STAT_SHOW[i]}" for i, k in enumerate(STATS) if n["ivs"][k] != 31)
        # IVs después de EVs (orden de Showdown)
        idx = next((i for i, l in enumerate(lines) if l.startswith("EVs:")), len(lines) - 1)
        lines.insert(idx + 1, f"IVs: {iv}")
    return {"text": "\n".join(lines), "unmapped": res["unmapped"], "validation": v}


def from_showdown(text: str) -> dict:
    """Texto Showdown -> contrato (sin validar). Devuelve {contract, unmapped, warnings}."""
    imp = SD.import_set(text)
    s = imp["set"] or {}
    # naturaleza EN -> ES
    nat_es = s.get("nature")
    if nat_es:
        t = SD._tables()["natures"]
        hit = next((k for k, v in t.items() if S.norm(v["en"]) == S.norm(nat_es)), None)
        nat_es = hit or nat_es
    contract = {
        "species": s.get("species") or "", "form": "", "level": s.get("level", 100),
        "item": s.get("item") or "", "ability": s.get("ability") or "", "nature": nat_es or "",
        "moves": s.get("moves") or [], "evs": s.get("evs") or {}, "ivs": s.get("ivs") or {},
    }
    return {"contract": contract, "unmapped": imp["unmapped"], "warnings": imp["warnings"]}


STAT_LABEL = {"atk": "Atk", "def": "Def", "spa": "SpA", "spd": "SpD", "spe": "Spe"}


def natures_public() -> list:
    """Naturalezas TRE para la interfaz: nombre, descripción (+/-) y stats afectados."""
    out = []
    for n in _natures():
        plus, minus = n.get("plus"), n.get("minus")
        if plus and minus:
            desc = f"+{STAT_LABEL[plus]} / -{STAT_LABEL[minus]}"
        else:
            desc = "neutra"
        out.append({"name": n["name"], "desc": desc, "plus": plus, "minus": minus})
    return out
