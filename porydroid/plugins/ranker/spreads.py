"""Recommended spreads / roles / coverage (Fase 4)."""

from core.type_chart import effectiveness, normalize_type, TYPES

SPREADS = [
    # Offense
    {"id": "phys_sweep", "name": "Físico Sweeper", "name_en": "Physical Sweeper",
     "role": "sweeper", "evs": {"h": 6, "a": 252, "d": 0, "sa": 0, "sd": 0, "s": 252},
     "natures": ["Alegre", "Firme", "Pícara"], "desc": "252 Atk / 252 Spe"},
    {"id": "spec_sweep", "name": "Especial Sweeper", "name_en": "Special Sweeper",
     "role": "sweeper", "evs": {"h": 6, "a": 0, "d": 0, "sa": 252, "sd": 0, "s": 252},
     "natures": ["Miedosa", "Modesta", "Alocada"], "desc": "252 SpA / 252 Spe"},
    {"id": "wallbreaker_phys", "name": "Rompe-muros Físico", "name_en": "Physical Wallbreaker",
     "role": "breaker", "evs": {"h": 6, "a": 252, "d": 0, "sa": 0, "sd": 0, "s": 252},
     "natures": ["Firme", "Pícara", "Alegre"], "desc": "252 Atk / 252 Spe / 6 HP"},
    {"id": "wallbreaker_spec", "name": "Rompe-muros Especial", "name_en": "Special Wallbreaker",
     "role": "breaker", "evs": {"h": 6, "a": 0, "d": 0, "sa": 252, "sd": 0, "s": 252},
     "natures": ["Modesta", "Alocada", "Miedosa"], "desc": "252 SpA / 252 Spe / 6 HP"},
    {"id": "dual_phase", "name": "Atacante Mixto", "name_en": "Mixed Attacker",
     "role": "mixed", "evs": {"h": 6, "a": 252, "d": 0, "sa": 252, "sd": 0, "s": 0},
     "natures": ["Seria", "Firme", "Modesta"], "desc": "252 Atk / 252 SpA"},
    {"id": "mixed_fast", "name": "Mixto Rápido", "name_en": "Fast Mixed",
     "role": "mixed", "evs": {"h": 6, "a": 126, "d": 0, "sa": 126, "sd": 0, "s": 252},
     "natures": ["Alegre", "Miedosa", "Seria"], "desc": "128 Atk / 128 SpA / 252 Spe"},
    # Bulk
    {"id": "phys_tank", "name": "Tank Físico", "name_en": "Physical Tank",
     "role": "tank", "evs": {"h": 252, "a": 0, "d": 252, "sa": 0, "sd": 0, "s": 6},
     "natures": ["Osada", "Impasible", "Plácida"], "desc": "252 HP / 252 Def"},
    {"id": "spec_tank", "name": "Tank Especial", "name_en": "Special Tank",
     "role": "tank", "evs": {"h": 252, "a": 0, "d": 0, "sa": 0, "sd": 252, "s": 6},
     "natures": ["Cauta", "Serena", "Amable"], "desc": "252 HP / 252 SpD"},
    {"id": "bulky_attack", "name": "Atacante Bulk", "name_en": "Bulky Attacker",
     "role": "tank-attacker", "evs": {"h": 252, "a": 252, "d": 0, "sa": 0, "sd": 0, "s": 6},
     "natures": ["Firme", "Pícara", "Agitada"], "desc": "252 HP / 252 Atk"},
    {"id": "bulky_spa", "name": "Especial Bulk", "name_en": "Bulky Special",
     "role": "tank-attacker", "evs": {"h": 252, "a": 0, "d": 0, "sa": 252, "sd": 0, "s": 6},
     "natures": ["Modesta", "Mansa", "Afable"], "desc": "252 HP / 252 SpA"},
    {"id": "mixed_wall", "name": "Muro Mixto", "name_en": "Mixed Wall",
     "role": "tank", "evs": {"h": 252, "a": 0, "d": 130, "sa": 0, "sd": 128, "s": 0},
     "natures": ["Serena", "Osada", "Cauta"], "desc": "252 HP / 130 Def / 128 SpD"},
    # Utility / speed
    {"id": "fast_support", "name": "Soporte Rápido", "name_en": "Fast Support",
     "role": "support", "evs": {"h": 252, "a": 0, "d": 0, "sa": 0, "sd": 6, "s": 252},
     "natures": ["Alegre", "Miedosa", "Activa"], "desc": "252 HP / 252 Spe"},
    {"id": "pivot", "name": "Pivot / U-turn", "name_en": "Pivot",
     "role": "pivot", "evs": {"h": 252, "a": 0, "d": 6, "sa": 0, "sd": 0, "s": 252},
     "natures": ["Alegre", "Miedosa", "Activa"], "desc": "252 HP / 252 Spe (pivot)"},
    {"id": "spe_creeper", "name": "Speed Creep", "name_en": "Speed Creep",
     "role": "sweeper", "evs": {"h": 6, "a": 252, "d": 0, "sa": 0, "sd": 0, "s": 252},
     "natures": ["Alegre", "Miedosa"], "desc": "252 Spe prioritaria + ofensiva"},
    {"id": "trickroom", "name": "Trick Room", "name_en": "Trick Room",
     "role": "trickroom", "evs": {"h": 252, "a": 252, "d": 0, "sa": 0, "sd": 6, "s": 0},
     "natures": ["Agitada", "Firme", "Mansa"], "desc": "252 HP / 252 Atk / 0 Spe"},
    {"id": "trickroom_spa", "name": "Trick Room Especial", "name_en": "Special Trick Room",
     "role": "trickroom", "evs": {"h": 252, "a": 0, "d": 0, "sa": 252, "sd": 6, "s": 0},
     "natures": ["Mansa", "Modesta", "Serena"], "desc": "252 HP / 252 SpA / 0 Spe"},
    # HO / specific
    {"id": "glass_cannon", "name": "Cañón de Cristal", "name_en": "Glass Cannon",
     "role": "sweeper", "evs": {"h": 6, "a": 252, "d": 0, "sa": 0, "sd": 0, "s": 252},
     "natures": ["Alegre", "Firme"], "desc": "6 HP / 252 Atk / 252 Spe"},
    {"id": "assault_vest", "name": "Chaleco Asalto", "name_en": "Assault Vest",
     "role": "tank-attacker", "evs": {"h": 252, "a": 252, "d": 0, "sa": 0, "sd": 6, "s": 0},
     "natures": ["Firme", "Pícara", "Osada"], "desc": "252 HP / 252 Atk / 6 SpD"},
    {"id": "choice_scarf", "name": "Pañuelo Elegido", "name_en": "Choice Scarf",
     "role": "sweeper", "evs": {"h": 6, "a": 252, "d": 0, "sa": 0, "sd": 0, "s": 252},
     "natures": ["Alegre", "Firme"], "desc": "252 Atk / 252 Spe / 6 HP"},
    {"id": "choice_specs", "name": "Gafas Elegidas", "name_en": "Choice Specs",
     "role": "breaker", "evs": {"h": 6, "a": 0, "d": 0, "sa": 252, "sd": 0, "s": 252},
     "natures": ["Modesta", "Miedosa"], "desc": "252 SpA / 252 Spe / 6 HP"},
]


def recommend_spreads(dex_entry, lang="es", top_n=5):
    """Return ordered list of recommended spreads for this mon."""
    if not dex_entry:
        return SPREADS[:top_n]
    a = dex_entry.get("a", 50)
    sa = dex_entry.get("sa", 50)
    s = dex_entry.get("s", 50)
    d = dex_entry.get("d", 50)
    sd = dex_entry.get("sd", 50)
    h = dex_entry.get("h", 50)
    scores = []
    for sp in SPREADS:
        sid = sp["id"]
        score = 0
        if sid in ("phys_sweep", "wallbreaker_phys", "glass_cannon", "choice_scarf", "spe_creeper"):
            score = a * 1.25 + s * 1.1 - (0 if a >= sa else 40)
        elif sid in ("spec_sweep", "wallbreaker_spec", "choice_specs"):
            score = sa * 1.25 + s * 1.1 - (0 if sa >= a else 40)
        elif sid == "phys_tank":
            score = h * 0.85 + d * 1.35 + (12 if d >= sd else 0)
        elif sid == "spec_tank":
            score = h * 0.85 + sd * 1.35 + (12 if sd >= d else 0)
        elif sid == "mixed_wall":
            score = h * 0.9 + (d + sd) * 0.7
        elif sid == "bulky_attack":
            score = h * 0.75 + a * 1.15
        elif sid == "bulky_spa":
            score = h * 0.75 + sa * 1.15
        elif sid == "assault_vest":
            score = h * 0.7 + a * 1.1 + sd * 0.3
        elif sid == "fast_support":
            score = s * 1.05 + h * 0.65
        elif sid == "pivot":
            score = s * 1.15 + h * 0.85
        elif sid in ("mixed", "dual_phase", "mixed_fast"):
            score = (a + sa) * 0.6 + s * 0.85 - abs(a - sa) * 0.25
        elif sid == "trickroom":
            score = a * 1.05 + h * 0.55 - s * 0.9
        elif sid == "trickroom_spa":
            score = sa * 1.05 + h * 0.55 - s * 0.9
        scores.append((score, sp))
    scores.sort(key=lambda x: -x[0])
    return [sp for _, sp in scores[:top_n]]



def best_role_for_mon(dex_entry):
    """
    Rol de identidad del mon (independiente del reparto de EVs).
    Orden: tanques puros → rompe-muros → sweepers → glass → pivot/TR.
    """
    if not dex_entry:
        return {"id": "mixed", "name": "Mixto", "reason": "Sin datos de stats."}
    a = float(dex_entry.get("a", 50))
    sa = float(dex_entry.get("sa", 50))
    s = float(dex_entry.get("s", 50))
    d = float(dex_entry.get("d", 50))
    sd = float(dex_entry.get("sd", 50))
    h = float(dex_entry.get("h", 50))
    phys = a >= sa
    off = a if phys else sa
    def_stat = d if phys else sd
    bulk_score = h * 0.4 + max(d, sd) * 0.6
    atk_ratio = off / max(1, bulk_score)
    spe_ratio = s / max(1, bulk_score)

    # Tank puro: bulk alto y ofensiva no prioritaria
    if bulk_score >= 100 and off < 100:
        if sd >= d + 15:
            return {"id": "spec_tank", "name": "Tank Especial",
                    "reason": "SpD/HP prioritarios; ofensiva secundaria."}
        if d >= sd + 15:
            return {"id": "phys_tank", "name": "Tank Físico",
                    "reason": "Def/HP prioritarios; ofensiva secundaria."}
        if sd >= d:
            return {"id": "spec_tank", "name": "Tank Especial",
                    "reason": "Bulk especial destacado."}
        return {"id": "phys_tank", "name": "Tank Físico",
                "reason": "Bulk físico destacado."}

    # Rompe-muros: ofensiva alta + bulk suficiente para no ser glass
    if off >= 110 and bulk_score >= 85 and s < 100:
        if phys:
            return {"id": "wallbreaker_phys", "name": "Rompe-muros Físico",
                    "reason": "Atk alto con defensas para presionar y aguantar."}
        return {"id": "wallbreaker_spec", "name": "Rompe-muros Especial",
                "reason": "SpA alto con bulk para atrición."}

    if off >= 120 and bulk_score >= 90:
        if phys:
            return {"id": "wallbreaker_phys", "name": "Rompe-muros Físico",
                    "reason": "Poder físico de elite con cuerpo resistente."}
        return {"id": "wallbreaker_spec", "name": "Rompe-muros Especial",
                "reason": "Poder especial de elite con cuerpo resistente."}

    # Glass: frágil + rápido + fuerte
    if off >= 110 and s >= 95 and bulk_score < 85:
        return {"id": "glass_cannon", "name": "Cañón de Cristal",
                "reason": "Frágil y ofensivo: maximiza daño y velocidad."}

    # Sweeper rápido
    if s >= 100 and off >= 100:
        if phys:
            return {"id": "phys_sweep", "name": "Físico Sweeper",
                    "reason": "Velocidad + ataque para limpiar bandos."}
        return {"id": "spec_sweep", "name": "Especial Sweeper",
                "reason": "Velocidad + SpA para limpiar bandos."}

    # Trick Room
    if s <= 55 and off >= 100:
        if phys:
            return {"id": "trickroom", "name": "Trick Room Físico",
                    "reason": "Lento y fuerte: encaja bajo TR."}
        return {"id": "trickroom_spa", "name": "Trick Room Especial",
                "reason": "Lento y fuerte en especial: encaja bajo TR."}

    # Pivot / soporte
    if s >= 90 and off < 100:
        return {"id": "pivot", "name": "Pivot / Soporte",
                "reason": "Veloz con ofensiva moderada; útil pivotando."}

    # Bulk attack
    if off >= 95 and bulk_score >= 90:
        if phys:
            return {"id": "bulky_attack", "name": "Atacante Bulk",
                    "reason": "Ofensiva y HP para combates largos."}
        return {"id": "bulky_spa", "name": "Especial Bulk",
                "reason": "SpA y HP para combates largos."}

    if phys:
        return {"id": "bulky_attack", "name": "Atacante Bulk",
                "reason": "Perfil físico equilibrado."}
    return {"id": "bulky_spa", "name": "Especial Bulk",
            "reason": "Perfil especial equilibrado."}


def suggest_item_for_mon(dex_entry, role_id, season=None, mon_name=None):
    """
    Ideal item: 1) exclusivos del mon 2) sin residual si es bulky
    3) choice/scarf según rol. Nunca priorizar Vidasfera sobre un
    exclusivo que sube Atk+Def (ej. Revest. Metálico en Scizor).
    """
    try:
        from core.availability import item_available
    except Exception:
        def item_available(n, s):
            return True
    try:
        from core.pokemon import find_exclusive_items_for_pokemon
    except Exception:
        find_exclusive_items_for_pokemon = lambda n: []

    name = mon_name or (dex_entry or {}).get("n") or (dex_entry or {}).get("name")
    exclusives = find_exclusive_items_for_pokemon(name) if name else []
    # Prefer exclusive that boosts offense/defense without HP tax
    for it in exclusives:
        nom = it.get("nombre") or it.get("name")
        if nom and (season is None or item_available(nom, season)):
            return nom

    a = (dex_entry or {}).get("a", 50)
    sa = (dex_entry or {}).get("sa", 50)
    s = (dex_entry or {}).get("s", 50)
    h = (dex_entry or {}).get("h", 50)
    d = (dex_entry or {}).get("d", 50)
    sd = (dex_entry or {}).get("sd", 50)
    bulk = h * 0.35 + max(d, sd) * 0.65
    is_bulky = bulk >= 95 or (h >= 80 and max(d, sd) >= 90)

    # Role-based candidates — Life Orb only if frail glass
    if role_id in ("glass_cannon",) or (not is_bulky and s >= 100):
        candidates = ["Vidasfera", "Cinta Elegida", "Pañuelo Elegido", "Banda Focus"]
    elif role_id in ("phys_sweep", "wallbreaker_phys", "choice_scarf", "spe_creeper"):
        if is_bulky:
            candidates = ["Cinta Elegida", "Chaleco Asalto", "Casco Dentado", "Restos", "Vidasfera"]
        else:
            candidates = ["Cinta Elegida", "Pañuelo Elegido", "Vidasfera", "Banda Focus"]
    elif role_id in ("spec_sweep", "wallbreaker_spec", "choice_specs"):
        if is_bulky:
            candidates = ["Gafas Elegidas", "Chaleco Asalto", "Restos", "Vidasfera"]
        else:
            candidates = ["Gafas Elegidas", "Pañuelo Elegido", "Vidasfera"]
    elif role_id in ("phys_tank", "spec_tank", "mixed_wall"):
        candidates = ["Restos", "Chaleco Asalto", "Banda Focus", "Casco Dentado"]
    elif role_id in ("bulky_attack", "assault_vest"):
        candidates = ["Chaleco Asalto", "Restos", "Casco Dentado", "Cinta Elegida"]
    elif role_id in ("bulky_spa",):
        candidates = ["Chaleco Asalto", "Restos", "Gafas Elegidas"]
    elif role_id in ("pivot", "fast_support"):
        candidates = ["Restos", "Pañuelo Elegido", "Botas Gruesas"]
    elif role_id in ("trickroom", "trickroom_spa"):
        candidates = ["Restos", "Chaleco Asalto", "Vidasfera"]
    else:
        candidates = ["Restos", "Chaleco Asalto", "Cinta Elegida", "Vidasfera"]

    for it in candidates:
        if season is None or item_available(it, season):
            return it
    return "Ninguno"



# --- Coverage recommendations ---
# Offensive types that hit common defensive cores hard
_COVERAGE_PRIORITY = [
    "Ground", "Ice", "Fighting", "Electric", "Rock", "Fire",
    "Grass", "Water", "Dark", "Ghost", "Fairy", "Steel",
    "Psychic", "Bug", "Dragon", "Flying", "Poison", "Normal",
]


def _stab_types(dex):
    t1 = normalize_type((dex or {}).get("t1"))
    t2 = normalize_type((dex or {}).get("t2"))
    return [t for t in (t1, t2) if t]


def recommend_coverage(dex_entry, max_types=4, include_stab=True):
    """
    Suggest coverage types for a mon.
    Returns dict: stab, recommended, notes.
    Logic: keep STAB; add types that expand SE hit count the most
    against a neutral reference set of types (avoid overlapping SE).
    """
    stab = _stab_types(dex_entry)
    # Reference defensive archetypes (common walls / cores)
    targets = [
        ("Normal", None), ("Water", "Ground"), ("Water", "Dragon"),
        ("Steel", "Fairy"), ("Steel", "Psychic"), ("Steel", "Flying"),
        ("Fairy", "Flying"), ("Dragon", "Flying"), ("Ghost", "Poison"),
        ("Ghost", "Dark"), ("Rock", "Ground"), ("Rock", "Water"),
        ("Grass", "Poison"), ("Grass", "Dark"), ("Fire", "Ground"),
        ("Electric", "Steel"), ("Fighting", "Steel"), ("Ice", "Water"),
        ("Bug", "Steel"), ("Poison", "Dark"), ("Ground", "Flying"),
        ("Psychic", "Fairy"), ("Dark", "Fire"), ("Fairy", "Steel"),
    ]

    def se_count(atk_types):
        n = 0
        for d1, d2 in targets:
            best = 0
            for at in atk_types:
                if not at:
                    continue
                best = max(best, effectiveness(at, d1, d2))
            if best >= 2.0:
                n += 1
        return n

    base = list(stab) if include_stab else []
    current = se_count(base)
    chosen = list(base)
    notes = []
    if stab:
        notes.append("STAB: " + " / ".join(stab))

    candidates = [t for t in _COVERAGE_PRIORITY if t not in chosen]
    while len(chosen) < max_types and candidates:
        best_t, best_gain = None, 0
        for t in candidates:
            gain = se_count(chosen + [t]) - current
            if gain > best_gain:
                best_gain, best_t = gain, t
        if best_t is None or best_gain <= 0:
            break
        chosen.append(best_t)
        current += best_gain
        notes.append(f"+{best_t} (amplía SE en núcleos comunes)")
        candidates.remove(best_t)

    extra = [t for t in chosen if t not in stab]
    return {
        "stab": stab,
        "recommended": chosen,
        "coverage_only": extra,
        "notes": notes,
        "as_input": " ".join(chosen),
    }


def team_coverage_gaps(member_coverages, member_types):
    """
    member_coverages: list of list of types
    member_types: list of (t1, t2)
    Returns types the team hits SE poorly and suggested fills.
    """
    targets = [
        ("Normal", None), ("Water", "Ground"), ("Steel", "Fairy"),
        ("Dragon", "Flying"), ("Ghost", "Poison"), ("Rock", "Water"),
        ("Grass", "Dark"), ("Fire", "Dragon"), ("Electric", "Steel"),
        ("Fairy", "Flying"), ("Ground", "Flying"), ("Dark", "Ghost"),
        ("Ice", "Water"), ("Fighting", "Steel"), ("Psychic", "Steel"),
        ("Bug", "Fairy"), ("Poison", "Dark"), ("Flying", "Water"),
    ]
    # How many members can SE each target
    weak_targets = []
    for d1, d2 in targets:
        handlers = 0
        for cov in member_coverages:
            best = max((effectiveness(at, d1, d2) for at in (cov or []) if at), default=0)
            if best >= 2.0:
                handlers += 1
        if handlers == 0:
            weak_targets.append((d1, d2, handlers))

    # Types that would patch most holes
    patch_scores = {}
    for at in TYPES:
        score = 0
        for d1, d2, _ in weak_targets:
            if effectiveness(at, d1, d2) >= 2.0:
                score += 1
        if score:
            patch_scores[at] = score
    suggested = sorted(patch_scores.items(), key=lambda x: -x[1])[:6]
    return {
        "uncovered": [{"t1": a, "t2": b} for a, b, _ in weak_targets[:10]],
        "suggested_types": [t for t, _ in suggested],
        "notes": (
            [f"Sin SE fiable vs {a}" + (f"/{b}" if b else "") for a, b, _ in weak_targets[:5]]
            + ([f"Añadir cobertura: {', '.join(t for t,_ in suggested[:4])}"] if suggested else [])
        ),
    }


def suggest_items_for_mon(dex_entry, role_id, season=None, mon_name=None, top_n=4):
    """Lista corta de objetos candidatos (exclusivos primero)."""
    primary = suggest_item_for_mon(dex_entry, role_id, season=season, mon_name=mon_name)
    # Rebuild candidate pool similar to suggest_item_for_mon
    from core.pokemon import find_exclusive_items_for_pokemon
    try:
        from core.availability import item_available
    except Exception:
        def item_available(n, s):
            return True
    out = []
    seen = set()
    name = mon_name or (dex_entry or {}).get("n")
    exclusives = find_exclusive_items_for_pokemon(name) if name else []
    for it in exclusives:
        nom = it.get("nombre") or it.get("name")
        if nom and nom not in seen and (season is None or item_available(nom, season)):
            out.append({"name": nom, "reason": "Objeto exclusivo"})
            seen.add(nom)
    if primary and primary not in seen and primary != "Ninguno":
        out.append({"name": primary, "reason": "Mejor ajuste al rol / CLEAN esperado"})
        seen.add(primary)
    role_pool = {
        "phys_sweep": ["Cinta Elegida", "Pañuelo Elegido", "Vidasfera", "Banda Focus", "Casco Dentado"],
        "wallbreaker_phys": ["Cinta Elegida", "Chaleco Asalto", "Vidasfera", "Casco Dentado"],
        "spec_sweep": ["Gafas Elegidas", "Pañuelo Elegido", "Vidasfera", "Banda Focus"],
        "wallbreaker_spec": ["Gafas Elegidas", "Chaleco Asalto", "Vidasfera"],
        "phys_tank": ["Restos", "Chaleco Asalto", "Banda Focus", "Casco Dentado"],
        "spec_tank": ["Restos", "Chaleco Asalto", "Banda Focus"],
        "pivot": ["Restos", "Botas Gruesas", "Pañuelo Elegido"],
        "glass_cannon": ["Vidasfera", "Cinta Elegida", "Pañuelo Elegido", "Banda Focus"],
    }
    for it in role_pool.get(role_id, ["Restos", "Chaleco Asalto", "Cinta Elegida", "Vidasfera", "Banda Focus"]):
        if it not in seen and (season is None or item_available(it, season)):
            out.append({"name": it, "reason": "Alternativa de rol"})
            seen.add(it)
        if len(out) >= top_n:
            break
    return out[:top_n]
