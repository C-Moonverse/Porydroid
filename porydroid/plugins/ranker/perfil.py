"""Perfil del set (Fase 3): leído de datos TRE + motor de cálculo; sin inventar.

Fuente primaria: `core.tre_store` y JSON TRE (movimientos, especies, objetos, habilidades).
`capacidades.py` no se usa aquí (respaldo declarado de la evaluación antigua, no del perfil).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from core import tre_store as S

from datos_tre import DatosTRE, resolver_ficha, avisos_movepool
from motor import MonSpec, get_motor, hechos_para_set

PERFIL_VERSION = "ranker.perfil_set/1"


def _ref(fuente: str, tipo: str = "dato") -> dict:
    return {"fuente": fuente, "fecha": "2026-12-17", "tipo": tipo}


def _move_profile(nombre: str) -> dict:
    m = S.move(nombre) if nombre else None
    if not m:
        return {
            "name": nombre,
            "disponible": False,
            "motivo": f"movimiento «{nombre}» no está en moves_tre / tre_store",
            "ref": _ref("tre_store.move"),
        }
    raw = m.get("raw") or []
    priority = int(raw[6]) if len(raw) > 6 else None
    return {
        "name": m.get("name") or nombre,
        "disponible": True,
        "type": m.get("type"),
        "category": m.get("category"),
        "power": m.get("power"),
        "accuracy": m.get("accuracy"),
        "pp": m.get("pp"),
        "priority": priority,
        "description": m.get("description") or None,
        "ref": _ref("tre_store.move / moves_tre.json"),
    }



def _ability_profile(nombre, card):
    if not nombre:
        return {"name": None, "disponible": False, "motivo": "set sin habilidad indicada", "ref": _ref("entrada")}
    desc = ""
    fuente_desc = ""
    # 1) abilities_es.json (descripciones por nombre ES)
    try:
        from pathlib import Path
        import json
        root = Path(__file__).resolve().parents[2] / "data" / "abilities_es.json"
        if root.is_file():
            ab = json.loads(root.read_text(encoding="utf-8"))
            by_es = {v.get("name"): v for v in ab.values() if isinstance(v, dict) and v.get("name")}
            hit = by_es.get(nombre)
            if not hit:
                # casefold match
                for k, v in by_es.items():
                    if k and k.casefold() == nombre.casefold():
                        hit = v
                        break
            if hit and hit.get("description"):
                desc = hit["description"]
                fuente_desc = "abilities_es.json"
    except Exception:
        pass
    # 2) form_card
    if not desc and card:
        for a in card.get("abilities") or []:
            if (a.get("name") or "").casefold() == nombre.casefold():
                desc = a.get("description") or ""
                fuente_desc = a.get("description_source") or "form_card.abilities"
                break
    # 3) tre_store.ability_description
    if not desc:
        try:
            from core import tre_store as S
            ad = S.ability_description(nombre)
            if isinstance(ad, dict):
                desc = ad.get("descripcion") or ""
                fuente_desc = ad.get("fuente") or "tre_store.ability_description"
            elif isinstance(ad, str):
                desc = ad
        except Exception:
            pass
    # 4) reconciliacion/habilidades_descripciones.json
    if not desc:
        try:
            from pathlib import Path
            import json
            root = Path(__file__).resolve().parents[2] / "data" / "tre" / "reconciliacion" / "habilidades_descripciones.json"
            if root.is_file():
                data = json.loads(root.read_text(encoding="utf-8"))
                dmap = data.get("descripciones") or {}
                hit = dmap.get(nombre)
                if hit and hit.get("descripcion"):
                    desc = hit["descripcion"]
                    fuente_desc = hit.get("fuente") or "habilidades_descripciones.json"
        except Exception:
            pass
    out = {
        "name": nombre,
        "disponible": True,
        "description": desc or None,
        "ref": _ref(fuente_desc or "abilities_es/tre"),
    }
    if not desc:
        out["efecto"] = {"disponible": False, "motivo": "descripción de habilidad no encontrada en abilities_es ni TRE", "ref": _ref(fuente_desc or "abilities")}
    else:
        out["efecto"] = {"disponible": True, "texto": desc, "ref": _ref(fuente_desc)}
    return out


def _item_profile(nombre):
    if not nombre:
        return {"name": None, "disponible": False, "motivo": "set sin objeto", "ref": _ref("entrada")}
    item = None
    efecto = None
    fuente_ef = ""
    try:
        from pathlib import Path
        import json
        # Prefer objetos_tre.json (con campo efecto)
        roots = [
            Path(__file__).resolve().parents[2] / "data" / "tre" / "objetos" / "objetos_tre.json",
            Path(__file__).resolve().parents[2] / "data" / "tre" / "oleada1" / "items_tre.json",
        ]
        for root in roots:
            if not root.is_file():
                continue
            for it in json.loads(root.read_text(encoding="utf-8")):
                if (it.get("name") or "").casefold() == nombre.casefold():
                    item = it
                    if it.get("efecto"):
                        efecto = it["efecto"]
                        fuente_ef = it.get("efecto_fuente") or root.name
                    break
            if item:
                break
        # efectos_confirmados.json
        if not efecto:
            ef_path = Path(__file__).resolve().parents[2] / "data" / "tre" / "objetos" / "efectos_confirmados.json"
            if ef_path.is_file():
                ef = json.loads(ef_path.read_text(encoding="utf-8"))
                hit = ef.get(nombre)
                if not hit:
                    for k, v in ef.items():
                        if k.casefold() == nombre.casefold():
                            hit = v
                            break
                if isinstance(hit, dict) and hit.get("efecto"):
                    efecto = hit["efecto"]
                    fuente_ef = hit.get("fuente") or "efectos_confirmados.json"
                elif isinstance(hit, str):
                    efecto = hit
                    fuente_ef = "efectos_confirmados.json"
    except Exception:
        item = item
    if not item and not efecto:
        return {
            "name": nombre,
            "disponible": False,
            "motivo": f"objeto «{nombre}» no está en catálogo TRE de objetos",
            "ref": _ref("objetos_tre.json"),
        }
    out = {
        "name": (item or {}).get("name") or nombre,
        "disponible": True,
        "id": (item or {}).get("id"),
        "code": (item or {}).get("code"),
        "category": (item or {}).get("category"),
        "ref": _ref("objetos_tre.json"),
    }
    if efecto:
        out["efecto"] = {"disponible": True, "texto": efecto, "ref": _ref(fuente_ef or "objetos_tre")}
    else:
        out["efecto"] = {
            "disponible": False,
            "motivo": "objeto en catálogo sin texto de efecto",
            "ref": _ref("objetos_tre.json"),
        }
    return out


def _base_stats_profile(card: Optional[dict]) -> dict:
    if not card:
        return {"disponible": False, "motivo": "especie/forma no encontrada en TRE"}
    return {
        "disponible": True,
        "base_stats": dict(card.get("base_stats") or {}),
        "types": list(card.get("types") or []),
        "ref": _ref("tre_store.form_card"),
    }


def perfil_set(entrada: dict, *, incluir_motor: bool = True) -> dict:
    """Construye el perfil de un set a partir de datos TRE (+ motor si hay)."""
    species = (entrada.get("species") or "").strip()
    forma = (entrada.get("forma") or entrada.get("form") or "").strip()
    card = resolver_ficha(species, forma)
    moves_in = [m for m in (entrada.get("moves") or []) if m]

    moves_prof = [_move_profile(m) for m in moves_in]
    sin_dato_moves = [m["name"] for m in moves_prof if not m.get("disponible")]

    nivel = int(entrada.get("level") or 100)
    avisos = avisos_movepool(card, moves_in, nivel)

    # movepool resumen (nombres) si hay card
    movepool: dict[str, Any] = {"disponible": bool(card and card.get("learnset", {}).get("found"))}
    if movepool["disponible"]:
        ls = card["learnset"]
        movepool["level_up"] = [x["name"] for x in (ls.get("level_up") or [])]
        movepool["tm"] = list(ls.get("tm") or [])
        movepool["ref"] = _ref("tre_store.form_card.learnset")
    else:
        movepool["motivo"] = "sin learnset TRE para esta ficha" if card else "sin ficha de especie"
        movepool["ref"] = _ref("tre_store")

    motor_block: dict[str, Any]
    if incluir_motor:
        motor_block = hechos_para_set(entrada)
    else:
        motor_block = {"disponible": False, "motivo": "motor no solicitado"}

    perfil = {
        "version": PERFIL_VERSION,
        "species": species,
        "forma": forma or None,
        "ficha": {
            "disponible": card is not None,
            "form_name": (card or {}).get("form_name"),
            "species_id": (card or {}).get("species_id"),
            "motivo": None if card else f"«{species}» no resuelta en tre_store.form_card",
            "ref": _ref("tre_store.form_card"),
        },
        "tipos_y_bases": _base_stats_profile(card),
        "ability": _ability_profile(entrada.get("ability"), card),
        "item": _item_profile(entrada.get("item")),
        "nature": entrada.get("nature"),
        "level": nivel,
        "evs": dict(entrada.get("evs") or {}),
        "ivs": dict(entrada.get("ivs") or {}),
        "moves": moves_prof,
        "movepool": movepool,
        "avisos_movepool": avisos,
        "motor": motor_block,
        "sin_datos": [],
        "capacidades_py": {
            "usado": False,
            "nota": "capacidades.py es respaldo de la evaluación por reglas; el perfil no lo usa como fuente",
        },
    }

    # inventario de huecos
    sd = perfil["sin_datos"]
    if not card:
        sd.append({"campo": "ficha", "motivo": perfil["ficha"]["motivo"]})
    if perfil["ability"].get("efecto", {}).get("disponible") is False:
        sd.append({"campo": "ability.efecto", "motivo": perfil["ability"]["efecto"].get("motivo")})
    if perfil["item"].get("efecto", {}).get("disponible") is False and entrada.get("item"):
        sd.append({"campo": "item.efecto", "motivo": perfil["item"]["efecto"].get("motivo")})
    for n in sin_dato_moves:
        sd.append({"campo": "move", "nombre": n, "motivo": "no en catálogo TRE"})
    if not movepool.get("disponible"):
        sd.append({"campo": "movepool", "motivo": movepool.get("motivo")})
    if not (motor_block.get("stats") or {}).get("disponible"):
        sd.append({"campo": "stats_finales", "motivo": (motor_block.get("stats") or {}).get("motivo") or "motor E2 no conectado"})

    return perfil


def perfil_caso_referencia(caso: dict) -> dict:
    """Perfil + metadatos del caso de referencia."""
    p = perfil_set(caso.get("entrada") or {})
    p["caso_id"] = caso.get("id")
    p["plan_esperado"] = caso.get("plan_esperado")
    return p
