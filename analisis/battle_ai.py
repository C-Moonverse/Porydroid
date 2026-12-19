"""
Battle AI heurística (v0.8) — NO es un port del ASM de pokeemerald.

Decide:
- Mejor tipo de ataque (score de acción)
- Si conviene cambiar de mon (desventaja dura)
- Qué mon del banco entra

Usada por el rival y, en Team Builder 6v6, por ambos lados.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from core.type_chart import effectiveness, normalize_type
from core.pokemon import defensive_type_modifier, ability_key
from battle_engine import Fighter, best_move, calc_hit_damage, FieldState


def type_threat(attacker: Fighter, defender: Fighter) -> float:
    """Mejor efectividad ofensiva del attacker vs defender (0..4)."""
    mt, eff, _ = best_move(attacker, defender)
    return float(eff)


def incoming_threat(attacker: Fighter, defender: Fighter) -> float:
    """Qué tan peligroso es attacker pegando a defender."""
    return type_threat(attacker, defender)


def action_score(attacker: Fighter, defender: Fighter, field: Optional[FieldState] = None) -> Dict[str, Any]:
    """
    Puntúa el mejor golpe disponible.
    score alto = buena acción ofensiva.
    """
    field = field or FieldState()
    mt, eff, special = best_move(attacker, defender)
    dmg = calc_hit_damage(attacker, defender, mt, eff, special, field=field)
    hp = max(1, defender.hp)
    ko_ratio = dmg / hp

    score = 0.0
    # Daño relativo
    score += min(ko_ratio, 1.5) * 40
    # Efectividad
    if eff >= 4.0:
        score += 25
    elif eff >= 2.0:
        score += 15
    elif eff <= 0.0:
        score -= 50
    elif eff <= 0.25:
        score -= 25
    elif eff < 1.0:
        score -= 8
    # STAB
    if mt in (attacker.t1, attacker.t2):
        score += 5
    # Puede OHKO / 2HKO
    if dmg >= defender.hp:
        score += 28
    elif dmg * 2 >= defender.hp:
        score += 14
    # prefer finishing low HP targets
    if defender.hp <= defender.max_hp * 0.35 and dmg >= defender.hp * 0.5:
        score += 8
    # Riesgo: si el rival nos puede matar antes
    rival_mt, rival_eff, rival_sp = best_move(defender, attacker)
    rival_dmg = calc_hit_damage(defender, attacker, rival_mt, rival_eff, rival_sp, field=field)
    if rival_dmg >= attacker.hp and attacker.effective_spe() <= defender.effective_spe():
        score -= 18  # nos sacan antes
    elif rival_dmg >= attacker.hp * 0.6:
        score -= 6

    return {
        "score": round(score, 1),
        "move_type": mt,
        "eff": eff,
        "dmg": dmg,
        "special": special,
        "ko_ratio": round(ko_ratio, 2),
    }


def should_switch(active: Fighter, foe: Fighter, bench: List[Fighter],
                  field: Optional[FieldState] = None) -> Tuple[bool, Optional[int], str]:
    """
    Decide si active debe cambiar.
    Devuelve (switch?, índice en bench, razón).
    """
    if not bench or not active.alive:
        return False, None, ""

    # Desventaja dura: 0x o nos OHKO y no OHKOEAMOS
    our = action_score(active, foe, field)
    their = action_score(foe, active, field)

    hard_lose = our["eff"] <= 0.0 or (
        their["dmg"] >= active.hp and our["dmg"] < foe.hp and
        foe.effective_spe() >= active.effective_spe()
    )
    soft_lose = our["eff"] <= 0.5 and their["eff"] >= 2.0

    if not (hard_lose or soft_lose):
        return False, None, ""

    # Buscar el mejor mon del banco
    best_i, best_s = None, -999.0
    for i, mon in enumerate(bench):
        if not mon.alive:
            continue
        sc = action_score(mon, foe, field)["score"]
        # bonus si resiste al rival
        resist = action_score(foe, mon, field)
        if resist["eff"] <= 0.5:
            sc += 12
        if resist["eff"] <= 0.0:
            sc += 20
        if sc > best_s:
            best_s, best_i = sc, i

    if best_i is None:
        return False, None, ""
    # Switch más agresivo: basta mejora moderada, o hard_lose
    margin = 5 if hard_lose else 10
    if best_s > our["score"] + margin or (hard_lose and best_s > our["score"]):
        reason = "desventaja de tipo" if hard_lose else "matchup desfavorable"
        return True, best_i, reason
    return False, None, ""


def choose_action(active: Fighter, foe: Fighter, bench: List[Fighter],
                  field: Optional[FieldState] = None) -> Dict[str, Any]:
    """
    Decisión completa del turno: switch o atacar.
    """
    do_sw, idx, reason = should_switch(active, foe, bench, field)
    if do_sw and idx is not None:
        return {
            "action": "switch",
            "bench_index": idx,
            "reason": reason,
            "incoming": bench[idx].name,
        }
    act = action_score(active, foe, field)
    return {
        "action": "attack",
        "move_type": act["move_type"],
        "eff": act["eff"],
        "dmg": act["dmg"],
        "special": act["special"],
        "score": act["score"],
        "reason": "mejor cobertura",
    }


def pick_lead(team: List[Fighter], enemy_lead: Optional[Fighter] = None) -> int:
    """Elige lead: más Spe útil o mejor matchup vs enemy_lead."""
    alive = [(i, m) for i, m in enumerate(team) if m.alive]
    if not alive:
        return 0
    if enemy_lead is None:
        # más rápido
        return max(alive, key=lambda x: x[1].stats.get("s", 0))[0]
    best_i, best = alive[0][0], -999.0
    for i, m in alive:
        sc = action_score(m, enemy_lead)["score"]
        sc += m.stats.get("s", 0) / 50.0
        if sc > best:
            best, best_i = sc, i
    return best_i


def summarize_ai_threats(user_team: List[Fighter], enemy_team: List[Fighter]) -> List[Dict]:
    """Lista amenazas del equipo enemigo vs el nuestro (para reportes 0.8)."""
    threats = []
    for e in enemy_team:
        if not e.alive and e.hp == 0 and e.max_hp == 0:
            continue
        worst = None
        for u in user_team:
            sc = action_score(e, u)
            if worst is None or sc["score"] > worst["score"]:
                worst = {**sc, "vs": u.name, "enemy": e.name, "enemy_level": e.level}
        if worst and worst["score"] >= 25:
            threats.append(worst)
    threats.sort(key=lambda x: -x["score"])
    return threats[:12]
