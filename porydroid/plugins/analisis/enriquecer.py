"""Enriquecimiento del resultado de simulate_mon para la pantalla de análisis individual:
best_role, effects y ability_es, con el mismo formato que devolvía core/api.analyze_mon.
Sin Ranker-X: el rol sale de roles_tre y la cobertura de cobertura_equipo (copias propias). Las claves de
analyze_mon que dependen de spreads (suggested_item, suggested_items, suggested_item_effect) NO se generan aquí."""
from core.pokemon import NATURES, ability_display_name, describe_ability_effect, get_item_effect, nature_description
from roles_tre import role_of
from cobertura_equipo import recommend_coverage


def best_role(dex):
    """{id, name, reason, desc}. `desc` repite `reason` (la base pide {name, desc}; analyze_mon devolvía reason)."""
    r = dict(role_of(dex))
    r["desc"] = r.get("reason", "")
    return r


def effects_for(item, ability, nature):
    """Lista [{kind, name, text, ...}] idéntica a la de analyze_mon: objeto, habilidad y naturaleza (si vienen)."""
    out = []
    if item:
        out.append({"kind": "item", "name": item, "text": get_item_effect(item) or "Sin efecto modelado"})
    if ability:
        out.append({"kind": "ability", "name": ability_display_name(ability), "name_en": ability,
                    "text": describe_ability_effect(ability) or ""})
    if nature:
        texto = nature_description(nature) if callable(nature_description) else ""
        if nature in NATURES and len(NATURES[nature]) > 2:
            texto = NATURES[nature][2]
        out.append({"kind": "nature", "name": nature, "text": texto})
    return out


def enriquecer_mon(res, config, loader):
    """Añade best_role, effects y ability_es a `res` (dict del simulador). Devuelve el mismo dict."""
    if not isinstance(res, dict) or res.get("error"):
        return res
    name = (config or {}).get("name") or res.get("pokemon")
    dex = loader.get_pokemon(name) if name else None
    item = (config or {}).get("item") or res.get("item")
    ability = (config or {}).get("ability") or res.get("ability")
    nature = (config or {}).get("nature") or res.get("nature")
    res["best_role"] = best_role(dex) if dex else {}
    res["effects"] = effects_for(item, ability, nature)
    res["ability_es"] = ability_display_name(ability) if ability else None
    res["nature_desc"] = NATURES[nature][2] if nature in NATURES and len(NATURES[nature]) > 2 else None
    res["recommended_coverage"] = recommend_coverage(dex, max_types=4) if dex else {}
    return res
