"""
Importar/exportar sets de Pokémon Showdown (formato de texto).

Principio: los nombres visibles del proyecto son en español. Showdown usa inglés.
- Movimientos y habilidades: equivalencia real desde TREGuia (name_en).
- Especies: se usa el nombre TRE si coincide; no hay name_en en TREGuia.
- Objetos: TREGuia no trae name_en. Se marcan como NO_MAPEADO en vez de inventar.
Cada llamada devuelve también `unmapped`: lo que no se pudo traducir con certeza.
"""
import json
import re
from functools import lru_cache
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import tre_store as S  # noqa: E402

STAT_SHOW = ["HP", "Atk", "Def", "SpA", "SpD", "Spe"]
STAT_KEY = {"HP": "hp", "Atk": "atk", "Def": "def", "SpA": "spa", "SpD": "spd", "Spe": "spe"}


@lru_cache(maxsize=1)
def _moves_en_to_es():
    rows = S._load("oleada1/moves_tre.json")
    return {S.norm(r["name_en"]): r["name"] for r in rows if r.get("name_en")}


@lru_cache(maxsize=1)
def _abilities_en_to_es():
    p = S.TRE / "oleada1" / "abilities_tre.json"
    rows = json.loads(p.read_text(encoding="utf-8"))
    return {S.norm(r["name_en"]): r["name"] for r in rows if r.get("name_en")}


@lru_cache(maxsize=1)
def _moves_en_names():
    """norm(ES) -> nombre original en inglés (para exportar con la capitalización de Showdown)."""
    rows = S._load("oleada1/moves_tre.json")
    return {S.norm(r["name"]): r["name_en"] for r in rows if r.get("name_en")}


@lru_cache(maxsize=1)
def _abilities_en_names():
    p = S.TRE / "oleada1" / "abilities_tre.json"
    rows = json.loads(p.read_text(encoding="utf-8"))
    return {S.norm(r["name"]): r["name_en"] for r in rows if r.get("name_en")}


@lru_cache(maxsize=1)
def _tables():
    """Tablas ES<->EN generadas por tools/build_showdown_tables.py (validadas contra Showdown)."""
    p = S.TRE / "showdown" / "showdown_tables.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"items": {}, "species": {}, "natures": {}, "forms": {}, "moves_extra": {}}


@lru_cache(maxsize=1)
def _rev():
    t = _tables()
    return {
        "items": {S.norm(v["en"]): k for k, v in t["items"].items()},
        "natures": {S.norm(v["en"]): k for k, v in t["natures"].items()},
        "species": {S.norm(v["en"]): (k, 0) for k, v in t["species"].items()},
        "forms": {S.norm(v["en"]): (k.split("|")[0], int(k.split("|")[1])) for k, v in t["forms"].items()},
        "moves_extra": {S.norm(v): k for k, v in t.get("moves_extra", {}).items()},
    }


def species_en(name):
    """Nombre TRE (especie o forma) -> nombre Showdown, o None si no hay equivalencia segura."""
    r = S.resolve_form(name)
    if not r:
        return None
    sp = r["species"]["name"]; i = r["form_index"]
    t = _tables()
    if i == 0:
        v = t["species"].get(sp)
    else:
        v = t["forms"].get(f"{sp}|{i}")
    return v["en"] if v else None


def species_en_by_index(species, form_index):
    """(especie TRE, índice de forma) -> nombre Showdown, o None. No pasa por nombres, así que no hay ambigüedad."""
    sp = S.species(species)
    if not sp:
        return None
    try:
        i = int(form_index)
    except (TypeError, ValueError):
        return None
    t = _tables()
    v = t["species"].get(sp["name"]) if i == 0 else t["forms"].get(f"{sp['name']}|{i}")
    return v["en"] if v else None


def species_es(name_en):
    """Nombre Showdown -> nombre TRE (nombre de la forma si es forma), o None."""
    k = S.norm(name_en)
    rv = _rev()
    hit = rv["forms"].get(k) or rv["species"].get(k)
    if not hit:
        return None
    sp, i = hit
    s = S.species(sp)
    if not s:
        return None
    return s["name"] if i == 0 else (s["forms"][i].get("name") or s["name"])


def _es_to_en_moves():
    return _moves_en_names()


def _es_to_en_abilities():
    return _abilities_en_names()


def export_set(s: dict):
    """
    s = {species, item, ability, level, nature, evs{hp..spe}, ivs{...}, moves[ES]}
    Devuelve {text, unmapped}.
    """
    un = []
    lines = []
    species = s.get("species") or s.get("especie") or ""
    item = s.get("item") or ""
    fi = s.get("form_index")
    if fi is not None and species:
        # con form_index la especie es la especie base y el índice decide la forma
        sp_en = species_en_by_index(species, fi)
        if not sp_en:
            sp_obj = S.species(species)
            sp_label = f"{sp_obj['name']} (forma {fi})" if sp_obj else species
            species = sp_label
    else:
        sp_en = species_en(species) if species else None
    if species and not sp_en:
        un.append({"campo": "species", "valor": species, "motivo": "sin equivalencia segura en Showdown (forma/especie propia de TRE)"})
    head = sp_en or species
    if item:
        it_en = (_tables()["items"].get(item) or {}).get("en")
        if not it_en:  # puede venir con otra grafía: resolver por nombre normalizado
            it_en = next((v["en"] for k, v in _tables()["items"].items() if S.norm(k) == S.norm(item)), None)
        head += f" @ {it_en or item}"
        if not it_en:
            un.append({"campo": "item", "valor": item, "motivo": "objeto sin equivalencia en Showdown"})
    lines.append(head)
    ab = s.get("ability")
    warnings = []
    if isinstance(ab, (list, tuple)):
        opts = [a for a in ab if a]
        if len(opts) > 1:
            warnings.append(f"varias habilidades posibles ({', '.join(opts)}): se exporta '{opts[0]}'")
        ab = opts[0] if opts else None
    if ab:
        en = _es_to_en_abilities().get(S.norm(ab))
        if en:
            lines.append(f"Ability: {en}")
        else:
            lines.append(f"Ability: {ab}")
            un.append({"campo": "ability", "valor": ab, "motivo": "sin name_en en TREGuia"})
    lines.append(f"Level: {int(s.get('level') or 100)}")
    evs = s.get("evs") or {}
    ev_parts = [f"{evs[STAT_KEY[k]]} {k}" for k in STAT_SHOW if evs.get(STAT_KEY[k])]
    if ev_parts:
        lines.append("EVs: " + " / ".join(ev_parts))
    nat = s.get("nature")
    if nat:
        nat_en = next((v["en"] for k, v in _tables()["natures"].items() if S.norm(k) == S.norm(nat)), None)
        lines.append(f"{nat_en or nat} Nature")
        if not nat_en:
            un.append({"campo": "nature", "valor": nat, "motivo": "naturaleza sin equivalencia"})
    for m in s.get("moves") or []:
        if not m:
            continue
        en = _es_to_en_moves().get(S.norm(m)) or next((v for k, v in _tables().get("moves_extra", {}).items() if S.norm(k) == S.norm(m)), None)
        if en:
            lines.append(f"- {en}")
        else:
            lines.append(f"- {m}")
            un.append({"campo": "move", "valor": m, "motivo": "sin name_en en TREGuia"})
    res = {"text": "\n".join(lines), "unmapped": un}
    if warnings:
        res["warnings"] = warnings
    return res



@lru_cache(maxsize=1)
def _nombres_es():
    """Nombres canónicos TRE (español) para aceptar exportaciones que ya vienen en español."""
    def _load(path, campo):
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            return {S.norm(r[campo]) for r in rows if isinstance(r, dict) and r.get(campo)}
        except Exception:
            return set()
    return {
        "items": _load(S.TRE / "objetos" / "objetos_tre.json", "name"),
        "abilities": _load(S.TRE / "oleada1" / "abilities_tre.json", "name"),
    }


def _mov_es(texto):
    """Movimiento TRE: acepta el nombre en español (canónico) o en inglés (Showdown)."""
    mv = S.move(texto)
    if mv and mv.get("name"):
        return mv["name"]
    return _moves_en_to_es().get(S.norm(texto)) or _rev()["moves_extra"].get(S.norm(texto))


def _item_es(texto):
    """Objeto TRE: nombre en español canónico, o inglés vía tabla de Showdown."""
    if S.norm(texto) in _nombres_es()["items"]:
        return _nombre_canonico_item(texto)
    return _rev()["items"].get(S.norm(texto))


@lru_cache(maxsize=1)
def _mapa_items():
    try:
        rows = json.loads((S.TRE / "objetos" / "objetos_tre.json").read_text(encoding="utf-8"))
        return {S.norm(r["name"]): r["name"] for r in rows if isinstance(r, dict) and r.get("name")}
    except Exception:
        return {}


def _nombre_canonico_item(texto):
    return _mapa_items().get(S.norm(texto), texto)


def _ability_es(texto):
    """Habilidad TRE: nombre en español canónico, o inglés vía tabla."""
    if S.norm(texto) in _nombres_es()["abilities"]:
        return texto
    return _abilities_en_to_es().get(S.norm(texto))


def import_set(text: str):
    """Parsea un set de Showdown y lo traduce al proyecto. Devuelve {set, unmapped, warnings}."""
    un, warn = [], []
    out = {"species": None, "item": None, "ability": None, "level": 100, "nature": None,
           "evs": {}, "ivs": {}, "moves": []}
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    if not lines:
        return {"set": None, "unmapped": un, "warnings": ["texto vacío"]}
    head = lines[0]
    name_part, _, item_part = head.partition(" @ ")
    m = re.match(r"^(.*?)\s*\((.*?)\)\s*$", name_part.strip())
    species = m.group(2).strip() if m else name_part.strip()
    sp_es = species_es(species)
    out["species"] = sp_es or species
    _hit = _rev()["forms"].get(S.norm(species)) or _rev()["species"].get(S.norm(species))
    if _hit:  # sin ambigüedad: especie base TRE + índice de forma (se puede reenviar a export_set)
        out["species_base"], out["form_index"] = _hit[0], _hit[1]
    if not sp_es and S.species(species) is None:
        warn.append(f"especie '{species}' no existe en TREGuia")
        un.append({"campo": "species", "valor": species, "motivo": "sin equivalencia en TRE"})
    if item_part:
        it_es = _item_es(item_part.strip())
        out["item"] = it_es or item_part.strip()
        if not it_es:
            un.append({"campo": "item", "valor": out["item"], "motivo": "objeto sin correspondencia en TRE"})
    for l in lines[1:]:
        if l.startswith("Ability:"):
            en = l.split(":", 1)[1].strip()
            es = _ability_es(en)
            if es:
                out["ability"] = es
            else:
                out["ability"] = en
                un.append({"campo": "ability", "valor": en, "motivo": "sin equivalencia en TREGuia"})
        elif l.startswith("Level:"):
            out["level"] = int(re.findall(r"\d+", l)[0])
        elif l.startswith("EVs:"):
            for part in l.split(":", 1)[1].split("/"):
                mm = re.match(r"\s*(\d+)\s+(\w+)", part)
                if mm and mm.group(2) in STAT_KEY:
                    out["evs"][STAT_KEY[mm.group(2)]] = int(mm.group(1))
        elif l.startswith("IVs:"):
            for part in l.split(":", 1)[1].split("/"):
                mm = re.match(r"\s*(\d+)\s+(\w+)", part)
                if mm and mm.group(2) in STAT_KEY:
                    out["ivs"][STAT_KEY[mm.group(2)]] = int(mm.group(1))
        elif l.endswith("Nature"):
            n_en = l.replace("Nature", "").strip()
            out["nature"] = _rev()["natures"].get(S.norm(n_en)) or n_en
            if S.norm(n_en) not in _rev()["natures"]:
                un.append({"campo": "nature", "valor": n_en, "motivo": "naturaleza sin equivalencia"})
        elif l.startswith("- "):
            en = l[2:].strip()
            es = _mov_es(en)
            if es:
                out["moves"].append(es)
            else:
                out["moves"].append(en)
                un.append({"campo": "move", "valor": en, "motivo": "sin equivalencia en TREGuia"})
    if out["species"] and out["moves"] and S.species(out["species"]):
        val = S.validate_moves(out["species"], out["moves"], level=out["level"])
        out["moves_validation"] = val
        if val["illegal"]:
            warn.append(f"movimientos no aprendibles por {out['species']}: {', '.join(val['illegal'])}")
    return {"set": out, "unmapped": un, "warnings": warn}
