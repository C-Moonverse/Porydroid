"""Cobertura por tipo de Analista-Y (copia propia, sin depender de spreads/Ranker-X).
Decisión 1 de PLAN_GENERAL abierta: si el coordinador la mueve a la base, basta cambiar el import en team_builder."""
from core.type_chart import effectiveness, normalize_type, TYPES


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
