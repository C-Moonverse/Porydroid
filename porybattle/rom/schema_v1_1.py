"""Esquema de eventos de batalla v1.1 — extensión compatible con v1.

v1: battle_start | turn | battle_end
v1.1 añade: switch | heal | faint
y campos opcionales en turn: battler, target, slot, move_source

Compatibilidad: todo evento v1 válido sigue siendo válido.
Los lectores v1 pueden ignorar tipos y campos nuevos.
"""
from __future__ import annotations

# Reexport / base v1
EVENT_TYPES_V1 = {"battle_start", "turn", "battle_end"}
EVENT_TYPES = EVENT_TYPES_V1 | {"switch", "heal", "faint"}

REQUIRED = {
    "battle_start": {"battle_id", "user_team", "enemy_team"},
    "turn": {"battle_id", "turn", "actor", "move", "damage", "target_hp_pct"},
    "battle_end": {"battle_id", "winner"},
    # v1.1
    "switch": {"battle_id", "turn", "actor", "to"},
    "heal": {"battle_id", "turn", "actor", "amount"},
    "faint": {"battle_id", "turn", "actor"},  # actor = bando del Pokémon que cae
}
ACTORS = {"user", "enemy"}
SCHEMA_VERSION = "1.1"

# Campos opcionales documentados (no obligatorios en el validador)
OPTIONAL = {
    "turn": {"ko", "orden_fiable", "fuente", "battler", "target", "slot", "move_source", "order_battlers"},
    "switch": {"forced", "slot", "battler", "fuente"},
    "heal": {"hp", "target_hp_pct", "battler", "slot", "fuente", "id"},
    "faint": {"battler", "slot", "id", "fuente", "from_damage"},
}


def validate_event(ev: dict, *, version: str = "1.1") -> list:
    """Devuelve lista de errores; vacía = evento válido."""
    errs = []
    t = ev.get("type")
    allowed = EVENT_TYPES if version in ("1.1", "1.1.0") else EVENT_TYPES_V1
    if t not in allowed:
        return [f"tipo de evento desconocido: {t!r} (schema {version})"]
    missing = REQUIRED[t] - set(ev)
    if missing:
        errs.append(f"faltan campos en {t}: {sorted(missing)}")
    if t in ("turn", "switch", "heal", "faint") and ev.get("actor") not in ACTORS:
        errs.append(f"actor inválido: {ev.get('actor')!r}")
    if t == "turn" and isinstance(ev.get("damage"), (int, float)) and ev["damage"] < 0:
        errs.append("daño negativo")
    if t == "heal" and isinstance(ev.get("amount"), (int, float)) and ev["amount"] < 0:
        errs.append("curación negativa")
    if "battler" in ev and ev["battler"] is not None:
        if not isinstance(ev["battler"], int) or not (0 <= ev["battler"] <= 3):
            errs.append(f"battler fuera de 0..3: {ev.get('battler')!r}")
    if "target" in ev and ev["target"] is not None:
        if not isinstance(ev["target"], int) or not (0 <= ev["target"] <= 3):
            errs.append(f"target fuera de 0..3: {ev.get('target')!r}")
    return errs


def validate_event_v1(ev: dict) -> list:
    """Solo tipos v1 (útil para comprobar que no rompemos lectores antiguos)."""
    return validate_event(ev, version="1.0")
