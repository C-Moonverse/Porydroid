#!/usr/bin/env python3
"""B1 — validador schema v1.1 y compatibilidad v1."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "vendor"))
import schema_v1_1 as S
import schema_v1 as V1

ok = fail = 0
def check(n, c, e=""):
    global ok, fail
    if c: ok += 1; print(f"PASA  {n}")
    else: fail += 1; print(f"FALLA {n}" + (f" — {e}" if e else ""))

# v1 mínimos
bs = {"type": "battle_start", "battle_id": "x", "user_team": [], "enemy_team": []}
turn = {"type": "turn", "battle_id": "x", "turn": 1, "actor": "user", "move": "Placaje", "damage": 10, "target_hp_pct": 50}
be = {"type": "battle_end", "battle_id": "x", "winner": "user"}
check("v1 battle_start", S.validate_event(bs) == [])
check("v1 turn", S.validate_event(turn) == [])
check("v1 battle_end", S.validate_event(be) == [])
check("v1 validador antiguo acepta battle_start", V1.validate_event(bs) == [])
check("v1 validador antiguo acepta turn", V1.validate_event(turn) == [])

# v1.1 nuevos
sw = {"type": "switch", "battle_id": "x", "turn": 2, "actor": "user", "to": "Mew"}
heal = {"type": "heal", "battle_id": "x", "turn": 2, "actor": "user", "amount": 20}
faint = {"type": "faint", "battle_id": "x", "turn": 3, "actor": "enemy"}
check("v1.1 switch", S.validate_event(sw) == [])
check("v1.1 heal", S.validate_event(heal) == [])
check("v1.1 faint", S.validate_event(faint) == [])
check("v1 estricto rechaza switch", V1.validate_event(sw) != [] or S.validate_event(sw, version="1.0") != [])
check("version 1.0 rechaza switch", S.validate_event(sw, version="1.0") != [])

# dobles campos opcionales
turn2 = {**turn, "battler": 0, "target": 1, "slot": 0, "move_source": "player_action", "ko": False}
check("turn con battler/target", S.validate_event(turn2) == [])
check("battler inválido", S.validate_event({**turn, "battler": 9}) != [])
check("actor inválido en switch", S.validate_event({**sw, "actor": "rival"}) != [])
check("falta to en switch", S.validate_event({"type": "switch", "battle_id": "x", "turn": 1, "actor": "user"}) != [])
check("daño negativo", S.validate_event({**turn, "damage": -1}) != [])
check("SCHEMA_VERSION", S.SCHEMA_VERSION.startswith("1.1"))

print(f"\n{ok}/{ok+fail} OK")
raise SystemExit(0 if fail == 0 else 1)
