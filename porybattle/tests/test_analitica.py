"""Pruebas del lector de analítica de PoryBattle (sin host: se prueba el paquete aislado)."""
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
import _bootstrap  # noqa: F401,E402
from analitica import AnalyticsReader  # noqa: E402
from core.plugins.schema import validate_event  # noqa: E402

res = []
def ok(n, c):
    print("PASA " if c else "FALLA", n); res.append(bool(c))

r = AnalyticsReader()
b = "b1"
evs = [
    {"type": "battle_start", "battle_id": b, "user_team": ["Garchomp"], "enemy_team": ["Blastoise"]},
    {"type": "turn", "battle_id": b, "turn": 1, "actor": "user", "move": "Terremoto", "damage": 80, "target_hp_pct": 60, "ko": False},
    {"type": "turn", "battle_id": b, "turn": 1, "actor": "enemy", "move": "Hidrobomba", "damage": 30, "target_hp_pct": 85, "ko": False},
    {"type": "turn", "battle_id": b, "turn": 2, "actor": "user", "move": "Terremoto", "damage": 90, "target_hp_pct": 0, "ko": True},
    {"type": "battle_end", "battle_id": b, "winner": "user"},
]
for e in evs:
    if e["type"] != "battle_start":
        assert validate_event(e) == [], validate_event(e)
    r.on_event(e)
st = r.stats()["battles"][b]
ok("turnos contados (2)", st["turns"] == 2)
ok("movimientos del usuario (Terremoto x2)", st["moves"]["user"].get("Terremoto") == 2)
ok("daño acumulado del usuario (170)", st["damage"]["user"] == 170)
ok("KO del usuario contado (1)", st["ko"]["user"] == 1)
ok("ganador registrado", st["winner"] == "user")
ok("evento con actor inválido se rechaza", validate_event({"type": "turn", "battle_id": "x", "turn": 1, "actor": "mago", "move": "m", "damage": 1, "target_hp_pct": 1}) != [])
ok("evento de tipo desconocido se rechaza", validate_event({"type": "hack"}) != [])
print(f"\n{sum(res)}/{len(res)} OK")
sys.exit(0 if all(res) else 1)
