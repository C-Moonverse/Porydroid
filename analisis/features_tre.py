"""
features_tre — vector de equipo inspirado en FutureSightML (team_to_engineered).

Sin pesos ni training: features deterministas alimentadas por Dex TRE + miembros del builder.
Uso:
  eng = team_to_engineered(members)
  eng["vector"]  -> list[float] compacto (~100 dims conceptuales)
  eng["summary"] -> dict legible para Ranker-X / Gerente-Z

Diseñado para ampliarse cuando existan labels TRE (hard winrate / Online).
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from core.type_chart import TYPES, TYPE_CHART, effectiveness, normalize_type

try:
    from core.data_loader import DataLoader
except Exception:
    DataLoader = None  # type: ignore

NUM_TYPES = len(TYPES)
TEAM_SIZE = 6

# Move type hints for coverage when we only have type names (no full move dex required)
STATUS_MARKERS = ("status", "estado", "non-damaging")


def _loader():
    if DataLoader is None:
        return None
    try:
        return DataLoader()
    except Exception:
        return None


def _num(x, default=0.0) -> float:
    try:
        if x is None:
            return default
        return float(x)
    except (TypeError, ValueError):
        return default


def _mon_dex(name: str, loader=None) -> Dict[str, Any]:
    loader = loader or _loader()
    if not loader or not name:
        return {}
    try:
        return loader.get_pokemon(name) or {}
    except Exception:
        return {}


def _types_of(m: Dict[str, Any], loader=None) -> Tuple[Optional[str], Optional[str]]:
    t1 = normalize_type(m.get("t1") or m.get("type1"))
    t2 = normalize_type(m.get("t2") or m.get("type2"))
    if t1:
        return t1, t2
    d = _mon_dex(m.get("name") or "", loader)
    return normalize_type(d.get("t1")), normalize_type(d.get("t2"))


def _base_stats(m: Dict[str, Any], loader=None) -> Dict[str, int]:
    d = _mon_dex(m.get("name") or "", loader)
    keys = (
        ("hp", "h", "HP"),
        ("atk", "a", "Atk"),
        ("def", "b", "Def"),
        ("spa", "c", "SpA"),
        ("spd", "d", "SpD"),
        ("spe", "s", "Spe"),
    )
    out = {}
    for canon, *alts in keys:
        v = None
        for k in (canon, *alts):
            if m.get(k) is not None:
                v = m.get(k)
                break
            if d.get(k) is not None:
                v = d.get(k)
                break
        out[canon] = int(_num(v, 0))
    return out


def _moves_list(m: Dict[str, Any]) -> List[str]:
    moves = m.get("moves") or m.get("coverage") or []
    if isinstance(moves, str):
        moves = [x.strip() for x in moves.split(",") if x.strip()]
    out = []
    for x in moves:
        if isinstance(x, dict):
            out.append(str(x.get("name") or x.get("type") or "").strip())
        else:
            out.append(str(x).strip())
    return [x for x in out if x]


def _move_types(m: Dict[str, Any], loader=None) -> List[str]:
    """Best-effort move types: explicit type fields, else STAB types of the mon."""
    types = []
    for x in m.get("moves") or []:
        if isinstance(x, dict):
            t = normalize_type(x.get("type") or x.get("t"))
            if t:
                types.append(t)
    # coverage list often is type names in Porydroid
    for x in m.get("coverage") or []:
        t = normalize_type(x if not isinstance(x, dict) else x.get("type"))
        if t:
            types.append(t)
    if not types:
        t1, t2 = _types_of(m, loader)
        for t in (t1, t2):
            if t:
                types.append(t)
    return types


def _spe_estimate(m: Dict[str, Any], loader=None) -> float:
    spe = _num(m.get("spe") or m.get("speed"))
    if spe:
        return spe
    base = _base_stats(m, loader).get("spe", 0)
    lvl = int(_num(m.get("level"), 50) or 50)
    # simplified in-game Spe at neutral nature, 0 EV / 31 IV approx mid
    return base * 2 * lvl / 100.0 + 5


def _classify_role_flags(m: Dict[str, Any], stats: Dict[str, int]) -> Dict[str, float]:
    role = m.get("role")
    if isinstance(role, dict):
        role = role.get("name") or role.get("id") or ""
    rl = str(role or "").lower()
    atk, spa = stats.get("atk", 0), stats.get("spa", 0)
    deff, spd = stats.get("def", 0), stats.get("spd", 0)
    spe = stats.get("spe", 0)
    flags = {
        "physical_attacker": 0.0,
        "special_attacker": 0.0,
        "physical_wall": 0.0,
        "special_wall": 0.0,
        "speed_control": 0.0,
        "support": 0.0,
    }
    if any(k in rl for k in ("rompe", "sweeper", "breaker", "cañón", "canon", "scarf", "mixed", "priority")):
        if spa > atk + 10:
            flags["special_attacker"] = 1.0
        else:
            flags["physical_attacker"] = 1.0
    elif any(k in rl for k in ("tank", "muro", "wall", "vest", "cleric")):
        if deff >= spd:
            flags["physical_wall"] = 1.0
        else:
            flags["special_wall"] = 1.0
    elif any(k in rl for k in ("pivot", "lead", "utility", "support", "hazards")):
        flags["support"] = 1.0
    else:
        # stats heuristic
        if atk >= 100 or spa >= 100:
            if spa > atk:
                flags["special_attacker"] = 1.0
            else:
                flags["physical_attacker"] = 1.0
        if deff >= 100 or spd >= 100:
            if deff >= spd:
                flags["physical_wall"] = 0.7
            else:
                flags["special_wall"] = 0.7
        if spe >= 100:
            flags["speed_control"] = 0.5
    if spe >= 110:
        flags["speed_control"] = max(flags["speed_control"], 1.0)
    return flags


def _utility_flags(m: Dict[str, Any]) -> Dict[str, float]:
    item = str(m.get("item") or "").lower()
    ability = str(m.get("ability") or "").lower()
    moves = " ".join(_moves_list(m)).lower()
    role = str(m.get("role") or "").lower()
    blob = f"{item} {ability} {moves} {role}"
    return {
        "has_hazards": 1.0 if any(k in blob for k in ("stealth", "spikes", "toxic spikes", "trampas", "púas", "puas")) else 0.0,
        "has_hazard_removal": 1.0 if any(k in blob for k in ("defog", "rapid spin", "court change", "despejar", "giro rápido")) else 0.0,
        "has_priority": 1.0 if any(k in blob for k in ("priority", "extremespeed", "aqua jet", "bullet punch", "mach punch", "sucker", "prioridad")) else 0.0,
        "has_status_move": 1.0 if any(k in blob for k in ("thunder wave", "will-o", "toxic", "nuzzle", "parab", "tox")) else 0.0,
        "has_recovery": 1.0 if any(k in blob for k in ("recover", "roost", "soft-boiled", "synthesis", "moonlight", "restos", "leftovers", "regenerator")) else 0.0,
        "has_pivot": 1.0 if any(k in blob for k in ("u-turn", "volt switch", "flip turn", "parting", "teleport", "pivot")) else 0.0,
        "has_setup": 1.0 if any(k in blob for k in ("swords dance", "nasty plot", "dragon dance", "calm mind", "shift gear", "bulk up", "setup")) else 0.0,
        "has_choice_item": 1.0 if any(k in item for k in ("choice", "elec.", "elegid", "band", "scarf", "specs")) else 0.0,
    }


def team_to_engineered(members: List[Dict[str, Any]], season: Any = None) -> Dict[str, Any]:
    """
    Extrae features de equipo estilo FutureSight (compactas + summary).
    members: lista de dicts con name, item, ability, moves/coverage, role, level, types opcional.
    """
    loader = _loader()
    team = [m for m in (members or []) if m and m.get("name")][:TEAM_SIZE]
    n = len(team)

    type_counts = [0.0] * NUM_TYPES
    off_coverage = [0.0] * NUM_TYPES
    def_coverage = [4.0] * NUM_TYPES  # best (lowest) effectiveness taken by team
    stats_rows: List[List[float]] = []
    speeds: List[float] = []
    role_acc = Counter()
    util_acc = Counter()
    empty_items: List[str] = []
    empty_abilities: List[str] = []
    empty_moves: List[str] = []
    names: List[str] = []
    set_completeness = []  # 0-1 per mon

    for m in team:
        name = str(m.get("name"))
        names.append(name)
        t1, t2 = _types_of(m, loader)
        for t in (t1, t2):
            if t and t in TYPES:
                type_counts[TYPES.index(t)] += 1.0

        # offensive coverage from moves/coverage or STAB
        for mt in _move_types(m, loader):
            if mt not in TYPE_CHART:
                continue
            for i, def_t in enumerate(TYPES):
                try:
                    if TYPE_CHART[mt].get(def_t, 1.0) >= 2.0:
                        off_coverage[i] = 1.0
                except Exception:
                    pass

        # defensive best resist
        for i, atk in enumerate(TYPES):
            try:
                eff = effectiveness(atk, t1, t2)
                if eff < def_coverage[i]:
                    def_coverage[i] = eff
            except Exception:
                pass

        st = _base_stats(m, loader)
        stats_rows.append([
            st["hp"] / 255.0,
            st["atk"] / 255.0,
            st["def"] / 255.0,
            st["spa"] / 255.0,
            st["spd"] / 255.0,
            st["spe"] / 255.0,
        ])
        speeds.append(_spe_estimate(m, loader))

        for k, v in _classify_role_flags(m, st).items():
            role_acc[k] += v
        for k, v in _utility_flags(m).items():
            util_acc[k] += v

        item = (m.get("item") or "").strip()
        ability = (m.get("ability") or "").strip()
        moves = _moves_list(m)
        if not item:
            empty_items.append(name)
        if not ability:
            empty_abilities.append(name)
        if len(moves) < 2 and not m.get("coverage"):
            empty_moves.append(name)
        # completeness: name + item + ability + (>=1 move or coverage)
        bits = [
            1.0,
            1.0 if item else 0.0,
            1.0 if ability else 0.0,
            1.0 if (moves or m.get("coverage")) else 0.0,
        ]
        set_completeness.append(sum(bits) / 4.0)

    # pad empty team
    if not stats_rows:
        stats_rows = [[0.0] * 6]

    # aggregates mean/std/min/max per stat
    import math

    def _agg(col: List[float]) -> List[float]:
        if not col:
            return [0.0, 0.0, 0.0, 0.0]
        mu = sum(col) / len(col)
        var = sum((x - mu) ** 2 for x in col) / max(len(col), 1)
        return [mu, math.sqrt(var), min(col), max(col)]

    stat_feats: List[float] = []
    for j in range(6):
        col = [row[j] for row in stats_rows]
        stat_feats.extend(_agg(col))

    # speed brackets (base-ish / estimated)
    brackets = [0, 60, 80, 100, 120]
    spe_dist = []
    for i, lo in enumerate(brackets):
        hi = brackets[i + 1] if i + 1 < len(brackets) else 999
        spe_dist.append(sum(1 for s in speeds if lo <= s < hi) / max(n, 1))

    bsts = [sum(row) for row in stats_rows]
    if bsts:
        bst_feats = [sum(bsts) / len(bsts), min(bsts), max(bsts)]
    else:
        bst_feats = [0.0, 0.0, 0.0]

    role_order = [
        "physical_attacker",
        "special_attacker",
        "physical_wall",
        "special_wall",
        "speed_control",
        "support",
    ]
    role_feats = [float(role_acc.get(k, 0.0)) / max(n, 1) for k in role_order]

    util_order = [
        "has_hazards",
        "has_hazard_removal",
        "has_priority",
        "has_status_move",
        "has_recovery",
        "has_pivot",
        "has_setup",
        "has_choice_item",
    ]
    util_feats = [1.0 if util_acc.get(k, 0) > 0 else 0.0 for k in util_order]

    mean_complete = sum(set_completeness) / max(len(set_completeness), 1)

    # TRE soft context (not FutureSight): season index if numeric
    season_feat = 0.0
    try:
        if season not in (None, "ALL", "all", 0, "0"):
            season_feat = min(1.0, float(season) / 5.0)
    except Exception:
        season_feat = 0.0

    vector: List[float] = []
    vector.extend(type_counts)          # 18
    vector.extend(off_coverage)         # 18
    vector.extend(def_coverage)         # 18
    vector.extend(stat_feats)           # 24
    vector.extend(spe_dist)             # 5
    vector.extend(bst_feats)            # 3
    vector.extend(role_feats)           # 6
    vector.extend(util_feats)           # 8
    vector.append(mean_complete)        # 1
    vector.append(float(n) / TEAM_SIZE) # 1
    vector.append(season_feat)          # 1
    # total ~ 103

    shared_weak = []
    weak_counts = Counter()
    for m in team:
        t1, t2 = _types_of(m, loader)
        for atk in TYPES:
            try:
                if effectiveness(atk, t1, t2) >= 2.0:
                    weak_counts[atk] += 1
            except Exception:
                pass
    shared_weak = [t for t, c in weak_counts.items() if c >= 3]

    coverage_gaps = [TYPES[i] for i, v in enumerate(off_coverage) if v < 0.5]
    max_spe = max(speeds) if speeds else 0.0

    summary = {
        "n_members": n,
        "names": names,
        "type_counts": {TYPES[i]: type_counts[i] for i in range(NUM_TYPES) if type_counts[i]},
        "offensive_coverage_count": int(sum(off_coverage)),
        "coverage_gaps": coverage_gaps[:8],
        "shared_weaknesses": shared_weak,
        "weak_counts": dict(weak_counts),
        "max_spe": max_spe,
        "speed_list": [{"name": names[i], "spe": speeds[i]} for i in range(n)],
        "roles": {k: role_acc[k] for k in role_order if role_acc.get(k)},
        "utility": {k: bool(util_acc.get(k)) for k in util_order if util_acc.get(k)},
        "empty_items": empty_items,
        "empty_abilities": empty_abilities,
        "empty_moves": empty_moves,
        "set_completeness": round(mean_complete, 3),
        "vector_dim": len(vector),
    }
    return {"vector": vector, "summary": summary}


def structural_score_from_engineered(eng: Dict[str, Any], intent: Optional[str] = None) -> Dict[str, float]:
    """Convierte summary engineered → ejes 0-100 (sin ML)."""
    s = (eng or {}).get("summary") or {}
    n = max(int(s.get("n_members") or 0), 1)
    share = s.get("shared_weaknesses") or []
    gaps = s.get("coverage_gaps") or []
    off_n = int(s.get("offensive_coverage_count") or 0)
    max_spe = float(s.get("max_spe") or 0)
    empty_items = s.get("empty_items") or []
    empty_moves = s.get("empty_moves") or []
    empty_ab = s.get("empty_abilities") or []
    roles = s.get("roles") or {}
    util = s.get("utility") or {}
    complete = float(s.get("set_completeness") or 0)

    def_score = 84.0 - min(24, len(share) * 7)
    if n >= 4 and not share:
        def_score += 6

    cov_score = 38 + off_n * 3.0 - min(20, len(gaps) * 2.2)

    off_r = float(roles.get("physical_attacker", 0)) + float(roles.get("special_attacker", 0))
    bulk_r = float(roles.get("physical_wall", 0)) + float(roles.get("special_wall", 0))
    sup_r = float(roles.get("support", 0))
    role_score = 68.0
    if off_r >= 4 and bulk_r < 0.5 and intent != "hyper_offense":
        role_score -= 12
    if off_r >= 1 and bulk_r >= 1:
        role_score += 8
    if sup_r >= 1 or util.get("has_pivot"):
        role_score += 4

    spe_score = 40.0
    if max_spe >= 110:
        spe_score = 88
    elif max_spe >= 90:
        spe_score = 75
    elif max_spe >= 70:
        spe_score = 62
    if intent == "trick_room":
        spe_score = 78 if max_spe < 90 else 32

    set_score = 40 + complete * 55
    set_score -= min(20, len(empty_items) * 5)
    set_score -= min(12, len(empty_moves) * 4)
    set_score -= min(8, len(empty_ab) * 3)

    util_score = 55.0
    for k in ("has_priority", "has_pivot", "has_recovery", "has_hazards"):
        if util.get(k):
            util_score += 6
    if util.get("has_hazard_removal"):
        util_score += 5

    intent_score = 70.0
    if intent == "hyper_offense" and off_r >= 3:
        intent_score = 86
    elif intent == "hyper_offense" and bulk_r >= 3:
        intent_score = 42
    elif intent == "trick_room" and max_spe >= 110:
        intent_score = 28
    elif intent == "balance" and off_r and bulk_r:
        intent_score = 82

    axes = {
        "synergy_defensiva": max(15, min(100, def_score)),
        "cobertura_ofensiva": max(15, min(100, cov_score)),
        "roles_y_plan": max(15, min(100, role_score)),
        "tempo_velocidad": max(15, min(100, spe_score)),
        "sets_completos": max(15, min(100, set_score)),
        "utility_tools": max(15, min(100, util_score)),
        "intencion": max(15, min(100, intent_score)),
    }
    return axes
