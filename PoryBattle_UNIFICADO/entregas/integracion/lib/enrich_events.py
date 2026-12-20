"""Enriquece eventos turn del rival con moveTrace del apply (si existe)."""

def enrich_turn_events_with_trace(events, result):
    """Asigna nombres de movimiento del moveTrace a turns con move_source unknown_enemy.
    Orden: traces en orden temporal; turns enemigo en orden de aparición.
    """
    trace = result.get("moveTrace") or []
    names = [t.get("name") for t in trace if t.get("name")]
    # También movesUsed
    if not names and result.get("movesUsed"):
        names = list(result["movesUsed"])
    if not names:
        return events
    # turns del usuario ya tienen move; los del rival cogen el siguiente nombre de traza no usado por user
    used = set()
    for e in events:
        if e.get("type") != "turn":
            continue
        if e.get("actor") == "user" and e.get("move"):
            used.add(e["move"])
    pool = [n for n in names if n not in used] or list(names)
    pi = 0
    for e in events:
        if e.get("type") != "turn":
            continue
        if e.get("actor") == "enemy" and not e.get("move") and pi < len(pool):
            e["move"] = pool[pi]
            e["move_source"] = "ram_current_move"
            pi += 1
    return events
