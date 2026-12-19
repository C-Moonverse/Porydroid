"""Lector de analítica de PoryBattle: estadísticas por partida a partir de eventos."""
import threading
from collections import defaultdict


class AnalyticsReader:
    def __init__(self):
        self._lock = threading.Lock()
        self.battles = {}
        self.totals = defaultdict(int)

    def _battle(self, bid):
        return self.battles.setdefault(bid, {
            "turns": 0, "winner": None,
            "moves": {"user": defaultdict(int), "enemy": defaultdict(int)},
            "damage": {"user": 0, "enemy": 0},
            "ko": {"user": 0, "enemy": 0},
        })

    def on_event(self, ev: dict):
        with self._lock:
            b = self._battle(ev["battle_id"])
            t = ev["type"]
            if t == "turn":
                b["turns"] = max(b["turns"], ev["turn"])
                b["moves"][ev["actor"]][ev["move"]] += 1
                b["damage"][ev["actor"]] += ev["damage"]
                if ev.get("ko"):
                    b["ko"][ev["actor"]] += 1
                self.totals["turns"] += 1
            elif t == "battle_end":
                b["winner"] = ev["winner"]
                self.totals["battles"] += 1
                self.totals[f"wins_{ev['winner']}"] += 1

    def stats(self) -> dict:
        with self._lock:
            return {
                "totals": dict(self.totals),
                "battles": {
                    bid: {"turns": b["turns"], "winner": b["winner"],
                          "moves": {a: dict(m) for a, m in b["moves"].items()},
                          "damage": dict(b["damage"]), "ko": dict(b["ko"])}
                    for bid, b in self.battles.items()
                },
            }
