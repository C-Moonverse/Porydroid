#!/usr/bin/env python3
"""B1/B2 — mapeo events_for_apply desde resultados sintéticos del conductor."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor"))
from plugin_rom import events_for_apply
import schema_v1_1 as S

ok = fail = 0
def check(n, c, e=""):
    global ok, fail
    if c: ok += 1; print(f"PASA  {n}")
    else: fail += 1; print(f"FALLA {n}" + (f" — {e}" if e else ""))

def st_party(hp, maxhp=100, species="Mew", id_=1):
    return {"id": id_, "hp": hp, "maxhp": maxhp, "species": species, "level": 50}

# --- daño + KO + faint
result = {
    "state": {
        "player": {"party": [st_party(100)], "actives": [st_party(100)]},
        "enemy": {"party": [st_party(0, id_=2, species="Magikarp")], "actives": [st_party(0, id_=2, species="Magikarp")]},
        "double": False,
    },
    "events": [{"type": "damage", "side": "enemy", "id": 2, "amount": 100, "hp": 0}],
    "order": ["enemy"],
    "orderBattlers": [1],
    "phase": "ended",
}
action = {"kind": "move", "slot": 0, "name": "Psíquico"}
evs = events_for_apply("b1", 1, action, result)
types = [e["type"] for e in evs]
check("emite turn", "turn" in types)
check("emite faint por KO", "faint" in types)
turn = next(e for e in evs if e["type"] == "turn")
check("turn actor user (daño a enemy)", turn["actor"] == "user")
check("turn move del jugador", turn["move"] == "Psíquico")
check("turn ko True", turn["ko"] is True)
check("turn battler del dañado", turn.get("battler") == 1)
check("todos válidos v1.1", all(S.validate_event(e) == [] for e in evs), str([S.validate_event(e) for e in evs]))

# --- daño del rival: move None
result2 = {
    "state": {
        "player": {"party": [st_party(50)], "actives": [st_party(50)]},
        "enemy": {"party": [st_party(80, id_=2)], "actives": [st_party(80, id_=2)]},
        "double": False,
    },
    "events": [{"type": "damage", "side": "player", "id": 1, "amount": 50, "hp": 50}],
    "order": ["enemy"],
    "orderBattlers": [1],
    "phase": "action",
}
evs2 = events_for_apply("b1", 2, {"kind": "move", "slot": 0, "name": "Placaje"}, result2)
t2 = next(e for e in evs2 if e["type"] == "turn")
check("daño rival → actor enemy", t2["actor"] == "enemy")
check("move rival desconocido", t2["move"] is None and t2["move_source"] == "unknown_enemy")

# --- switch
result3 = {
    "state": {
        "player": {"party": [st_party(10), st_party(100, id_=3, species="Mew")], "actives": [st_party(100, id_=3, species="Mew")]},
        "enemy": {"party": [st_party(80, id_=2)], "actives": [st_party(80, id_=2)]},
        "double": False, "phase": "action",
    },
    "events": [{"type": "switch", "side": "player", "slot": 0, "to": "Mew"}],
    "order": [],
    "orderBattlers": [],
    "phase": "action",
}
evs3 = events_for_apply("b1", 3, {"kind": "switch", "id": 3}, result3)
sw = [e for e in evs3 if e["type"] == "switch"]
check("emite switch", len(sw) == 1 and sw[0]["to"] == "Mew" and sw[0]["actor"] == "user")
check("switch válido", S.validate_event(sw[0]) == [])

# --- heal
result4 = {
    "state": {
        "player": {"party": [st_party(80)], "actives": [st_party(80)]},
        "enemy": {"party": [st_party(100, id_=2)], "actives": [st_party(100, id_=2)]},
        "double": False,
    },
    "events": [{"type": "heal", "side": "player", "id": 1, "amount": 20, "hp": 80}],
    "order": [], "orderBattlers": [], "phase": "action",
}
evs4 = events_for_apply("b1", 4, {"kind": "move", "slot": 0, "name": "Restos"}, result4)
h = [e for e in evs4 if e["type"] == "heal"]
check("emite heal", len(h) == 1 and h[0]["amount"] == 20)
check("heal válido", S.validate_event(h[0]) == [])

# --- dobles target
result5 = {
    "state": {
        "player": {"party": [st_party(100, id_=1), st_party(100, id_=3)], "actives": [st_party(100, id_=1), st_party(100, id_=3)]},
        "enemy": {"party": [st_party(40, id_=2), st_party(100, id_=4)], "actives": [st_party(40, id_=2), st_party(100, id_=4)]},
        "double": True,
    },
    "events": [{"type": "damage", "side": "enemy", "id": 2, "amount": 60, "hp": 40}],
    "order": ["enemy"],
    "orderBattlers": [1],
    "phase": "action",
}
evs5 = events_for_apply("b1", 5, {"kind": "move", "slot": 0, "name": "Surf", "target": 1}, result5)
t5 = next(e for e in evs5 if e["type"] == "turn")
check("dobles: target desde action", t5.get("target") == 1)
check("dobles: battler desde orderBattlers", t5.get("battler") == 1)

# schema 1.0 no emite switch/heal/faint
evs_old = events_for_apply("b1", 1, action, result, schema_version="1.0", emit_switch=False, emit_heal=False, emit_faint=False)
check("v1.0 solo turn", [e["type"] for e in evs_old] == ["turn"])

print(f"\n{ok}/{ok+fail} OK")
raise SystemExit(0 if fail == 0 else 1)
