"""Adaptador de cálculo para Ranker (enganche E2 / datos TRE).

TRE ES se basa en pokeemerald_expansion → mecánicas **Gen 5+** (split físico/especial,
tabla de tipos moderna, STAB 1.5, crítico 1.5, etc.), no el combate Gen 3 “vanilla”.

E2 (puente ROM) conduce combates; aún no exporta `damage()` como API pura.
Este adaptador implementa el contrato `MotorCalculo` con:

- **stats / speed**: fórmula estándar post-Gen3 (igual estructura en Gen 5+) sobre
  bases TRE + EVs/IVs/naturaleza/nivel (mismos inputs que el bridge al codificar).
- **damage**: núcleo Gen 5+ `((2*L/5+2)*Pwr*A/D)/50+2`, random 0.85–1.00, STAB 1.5,
  tipos TRE. Sin traza ROM; sin modificadores finos de objeto/habilidad todavía.

Uso:
    from motor.motor_e2 import enganchar
    enganchar()   # set_motor(MotorE2())
"""
from __future__ import annotations

from typing import Optional

from .interfaz import (
    MonSpec,
    StatsResult,
    DamageQuery,
    DamageResult,
    SpeedQuery,
    SpeedResult,
    set_motor,
)

REF = {"fuente": "motor_e2/tre_gen5plus_expansion", "fecha": "2026-12-17", "tipo": "dato"}


def _nature_mods(nombre: Optional[str]) -> dict[str, float]:
    mods = {k: 1.0 for k in ("atk", "def", "spa", "spd", "spe")}
    if not nombre:
        return mods
    try:
        from core import set_contract as SC
        n = SC._nature_by_name(nombre)
    except Exception:
        n = None
    if not n or n.get("is_neutral"):
        return mods
    if n.get("plus") in mods:
        mods[n["plus"]] = 1.1
    if n.get("minus") in mods:
        mods[n["minus"]] = 0.9
    return mods


def _base_stats(species: str) -> Optional[dict]:
    try:
        from datos_tre import resolver_ficha
        card = resolver_ficha(species, "")
        if not card:
            from core import tre_store as S
            card = S.form_card(species)
        if not card:
            return None
        return dict(card.get("base_stats") or {})
    except Exception:
        return None


def _stat(base: int, iv: int, ev: int, level: int, nat: float, hp: bool) -> int:
    if hp:
        if base == 1:  # Shedinja-like
            return 1
        return (2 * base + iv + ev // 4) * level // 100 + level + 10
    return int((((2 * base + iv + ev // 4) * level // 100) + 5) * nat)


def calcular_stats_finales(
    bases: dict[str, int],
    *,
    level: int = 100,
    evs: Optional[dict[str, int]] = None,
    ivs: Optional[dict[str, int]] = None,
    nature: Optional[str] = None,
) -> dict[str, int]:
    """Calcula stats finales estándar con nivel 1–150, EVs, IVs y naturaleza."""
    evs = evs or {}
    ivs = ivs or {}
    level = max(1, min(int(level or 100), 150))
    nat = _nature_mods(nature)

    def g(k: str, default: int = 31) -> int:
        return int(ivs.get(k, default))

    def e(k: str) -> int:
        return int(evs.get(k, 0))

    return {
        "hp": _stat(int(bases.get("hp", 0)), g("hp"), e("hp"), level, 1.0, True),
        "atk": _stat(int(bases.get("atk", 0)), g("atk"), e("atk"), level, nat["atk"], False),
        "def": _stat(int(bases.get("def", 0)), g("def"), e("def"), level, nat["def"], False),
        "spa": _stat(int(bases.get("spa", 0)), g("spa"), e("spa"), level, nat["spa"], False),
        "spd": _stat(int(bases.get("spd", 0)), g("spd"), e("spd"), level, nat["spd"], False),
        "spe": _stat(int(bases.get("spe", 0)), g("spe"), e("spe"), level, nat["spe"], False),
    }


def calc_stats(mon: MonSpec) -> StatsResult:
    bases = _base_stats(mon.species)
    if not bases:
        return StatsResult(disponible=False, motivo=f"especie «{mon.species}» sin ficha TRE")
    final = calcular_stats_finales(
        bases, level=mon.level, evs=mon.evs, ivs=mon.ivs, nature=mon.nature)
    return StatsResult(
        disponible=True,
        hp=final["hp"],
        atk=final["atk"],
        defense=final["def"],
        spa=final["spa"],
        spd=final["spd"],
        spe=final["spe"],
        motivo=None,
    )


def _type_en(t: str) -> str:
    try:
        from core import tre_store as S
        return (S.TYPE_EN or {}).get(t, t)
    except Exception:
        return t


def _effectiveness(move_type: str, def_types: list[str]) -> float:
    try:
        from core.type_chart import effectiveness
        mult = 1.0
        mt = _type_en(move_type)
        for d in def_types:
            mult *= effectiveness(mt, _type_en(d))
        return mult
    except Exception:
        return 1.0


def _move(nombre: str) -> Optional[dict]:
    try:
        from core import tre_store as S
        return S.move(nombre)
    except Exception:
        return None


def calc_damage(q: DamageQuery) -> DamageResult:
    mv = _move(q.move)
    if not mv:
        return DamageResult(disponible=False, move=q.move, motivo=f"movimiento «{q.move}» no en TRE", ref=REF)
    power = mv.get("power") or 0
    if power <= 0 or mv.get("category") == "status":
        return DamageResult(
            disponible=True, move=q.move, damage_min=0, damage_max=0,
            hits_to_ko_min=None, hits_to_ko_max=None, percent_min=0.0, percent_max=0.0,
            motivo="movimiento de estado o sin poder", ref=REF,
        )
    atk_st = calc_stats(q.attacker)
    def_st = calc_stats(q.defender)
    if not atk_st.disponible or not def_st.disponible:
        return DamageResult(disponible=False, move=q.move, motivo="stats no disponibles", ref=REF)

    cat = (mv.get("category") or "").lower()
    if cat == "physical":
        A, D = atk_st.atk or 1, def_st.defense or 1
    else:
        A, D = atk_st.spa or 1, def_st.spd or 1

    level = max(1, int(q.attacker.level or 100))
    base = ((2 * level // 5 + 2) * int(power) * int(A) // max(int(D), 1)) // 50 + 2

    # STAB
    stab = 1.0
    try:
        from datos_tre import resolver_ficha
        card = resolver_ficha(q.attacker.species, "")
        types = list((card or {}).get("types") or [])
    except Exception:
        types = []
    if mv.get("type") in types:
        stab = 1.5

    try:
        from datos_tre import resolver_ficha
        dcard = resolver_ficha(q.defender.species, "")
        dtypes = list((dcard or {}).get("types") or [])
    except Exception:
        dtypes = []
    type_mult = _effectiveness(mv.get("type") or "Normal", dtypes)

    # Modificadores de objeto/habilidad Gen5+: sin datos finos → 1.0 (no inventar)
    # Crítico Gen5+ sería ×1.5; no se asume crítico aquí.
    core = int(base * stab * type_mult)
    dmin = max(1, int(core * 0.85)) if core > 0 else 0
    dmax = max(1, core) if core > 0 else 0
    max_hp = def_st.hp or 1
    def hits(d):
        if d <= 0:
            return None
        return (max_hp + d - 1) // d
    return DamageResult(
        disponible=True,
        move=q.move,
        damage_min=dmin,
        damage_max=dmax,
        defender_max_hp=max_hp,
        hits_to_ko_min=hits(dmax),
        hits_to_ko_max=hits(dmin) if dmin else None,
        percent_min=round(100.0 * dmin / max_hp, 1),
        percent_max=round(100.0 * dmax / max_hp, 1),
        motivo="fórmula Gen5+ (pokeemerald_expansion) + datos TRE; verificación ROM pendiente si E2 aporta API nativa",
        ref=REF,
    )


def calc_speed(q: SpeedQuery) -> SpeedResult:
    sa = calc_stats(q.mon_a)
    sb = calc_stats(q.mon_b)
    if not sa.disponible or not sb.disponible:
        return SpeedResult(disponible=False, motivo="stats no disponibles")
    spe_a, spe_b = sa.spe or 0, sb.spe or 0
    # prioridad de movimiento
    def prio(name):
        if not name:
            return 0
        m = _move(name)
        if not m:
            return 0
        raw = m.get("raw") or []
        return int(raw[6]) if len(raw) > 6 else 0
    pa, pb = prio(q.move_a), prio(q.move_b)
    if pa != pb:
        first = "a" if pa > pb else "b"
        reason = f"prioridad {pa} vs {pb}"
    else:
        if q.trick_room:
            first = "a" if spe_a < spe_b else ("b" if spe_b < spe_a else "tie")
            reason = "trick room + spe"
        else:
            first = "a" if spe_a > spe_b else ("b" if spe_b > spe_a else "tie")
            reason = "speed"
    return SpeedResult(
        disponible=True, spe_a=spe_a, spe_b=spe_b, first=first, reason=reason, motivo=None
    )


class MotorE2:
    """Implementación MotorCalculo enganchada a datos TRE (capa de cálculo Ranker↔E2)."""

    def stats(self, mon: MonSpec) -> StatsResult:
        return calc_stats(mon)

    def damage(self, q: DamageQuery) -> DamageResult:
        return calc_damage(q)

    def speed_order(self, q: SpeedQuery) -> SpeedResult:
        return calc_speed(q)


def enganchar() -> MotorE2:
    """Registra MotorE2 como motor global de Ranker."""
    m = MotorE2()
    set_motor(m)
    return m
