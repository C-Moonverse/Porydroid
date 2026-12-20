"""
Plugin PoryBattle (paquete porybattle, versión en VERSION).

Expone:
  - register(host): registra el motor 'porybattle' y el lector 'analitica'.
  - Battle, replay, position_value: API del motor (la usa el servidor y Maestro-&).
  - run(battle_input, publish): adaptador para ejecutar una batalla completa.
"""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import porybattle_engine as engine  # noqa: E402
from porybattle_engine import Battle, replay, position_value, UnsupportedFeature, CAPABILITIES  # noqa: E402,F401
from analitica import AnalyticsReader  # noqa: E402


def run(battle_input: dict, publish):
    """Juega una batalla completa y publica sus eventos.
    battle_input = {battle_id, user_set|user_team, enemy_set|enemy_team, difficulty, seed,
                    policy: 'best'|'manual', moves: [...], weather|terrain: se rechazan (UnsupportedFeature),
                    strict_sets: True rechaza objetos equipados}"""
    b = Battle(battle_input["battle_id"],
               battle_input.get("user_set") or battle_input["user_team"][0],
               battle_input.get("enemy_set") or battle_input["enemy_team"][0],
               difficulty=battle_input.get("difficulty", "normal"), seed=battle_input.get("seed", 0),
               user_team=battle_input.get("user_team"), enemy_team=battle_input.get("enemy_team"),
               weather=battle_input.get("weather"), terrain=battle_input.get("terrain"),
               strict_sets=bool(battle_input.get("strict_sets", False)))
    for ev in b.events:
        publish(ev)
    if battle_input.get("policy", "best") == "manual":
        for mv in battle_input.get("moves", []):
            for ev in b.step(mv):
                publish(ev)
            if b.finished:
                break
    else:
        for ev in b.autoplay("best"):
            publish(ev)
    return {"winner": b.winner, "turns": b.turn, "precision": b.precision_report(), "log": b.log(),
            "no_simulado": b.unsupported_in_sets()}


def register(host):
    host.register_engine("porybattle", run)
    host.register_reader("analitica", AnalyticsReader())
