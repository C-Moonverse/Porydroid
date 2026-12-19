"""Esquema de eventos de batalla. Contrato entre motores (plugins) y lectores (analítica)."""

EVENT_TYPES = {"battle_start", "turn", "battle_end"}
REQUIRED = {
    "battle_start": {"battle_id", "user_team", "enemy_team"},
    "turn": {"battle_id", "turn", "actor", "move", "damage", "target_hp_pct"},
    "battle_end": {"battle_id", "winner"},
}
ACTORS = {"user", "enemy"}


def validate_event(ev: dict) -> list:
    """Devuelve lista de errores; vacía = evento válido."""
    errs = []
    t = ev.get("type")
    if t not in EVENT_TYPES:
        return [f"tipo de evento desconocido: {t!r}"]
    missing = REQUIRED[t] - set(ev)
    if missing:
        errs.append(f"faltan campos en {t}: {sorted(missing)}")
    if t == "turn" and ev.get("actor") not in ACTORS:
        errs.append(f"actor inválido: {ev.get('actor')!r}")
    if t == "turn" and isinstance(ev.get("damage"), (int, float)) and ev["damage"] < 0:
        errs.append("daño negativo")
    return errs
