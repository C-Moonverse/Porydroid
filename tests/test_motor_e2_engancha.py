#!/usr/bin/env python3
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "porydroid" / "plugins" / "ranker"))
sys.path.insert(0, str(ROOT / "porydroid"))

from motor import get_motor, MonSpec, DamageQuery, SpeedQuery, MotorSinDatos  # noqa
from motor.motor_e2 import enganchar, MotorE2, calcular_stats_finales  # noqa
from pipeline import analizar_set  # noqa

FALLOS = []
def check(n, c, d=""):
    print(("PASA " if c else "FALLA ") + n + ("" if c else f"  -> {d}"))
    if not c: FALLOS.append(n)

m = enganchar()
check("motor es MotorE2", isinstance(get_motor(), MotorE2))

zap = MonSpec.from_entrada({
    "species": "Zapdos", "level": 150, "nature": "Miedosa",
    "evs": {"hp": 252, "spe": 252}, "ivs": {k: 31 for k in "hp atk def spa spd spe".split()},
    "moves": ["Rayo"], "item": "Roca Lluvia", "ability": "Llovizna",
})
st = m.stats(zap)
check("stats disponibles", st.disponible is True, str(st))
check("spe > 0", (st.spe or 0) > 0, str(st.spe))
check("hp > 0", (st.hp or 0) > 100, str(st.hp))

garchomp_bases = {"hp": 108, "atk": 130, "def": 95, "spa": 80, "spd": 85, "spe": 102}
garchomp_1 = calcular_stats_finales(
    garchomp_bases, level=1, evs={"hp": 252, "spe": 252}, nature="Alegre")
garchomp_50 = calcular_stats_finales(
    garchomp_bases, level=50, evs={"hp": 252, "spe": 252}, nature="Alegre")
garchomp_150 = calcular_stats_finales(
    garchomp_bases, level=150, evs={"hp": 252, "spe": 252}, nature="Alegre")
check("fórmula stats nivel 1", garchomp_1["spe"] == 7 and garchomp_1["hp"] == 14,
      str(garchomp_1))
check("fórmula stats nivel 50", garchomp_50["spe"] == 169 and garchomp_50["hp"] == 215,
      str(garchomp_50))
check("fórmula stats nivel 150", garchomp_150["spe"] == 497 and garchomp_150["hp"] == 625,
      str(garchomp_150))

# Miedosa: +spe -atk → spe boosted
zap_neutral = MonSpec.from_entrada({"species": "Zapdos", "level": 150, "nature": "Seria",
    "evs": {"spe": 252}, "ivs": {k: 31 for k in "hp atk def spa spd spe".split()}})
st2 = m.stats(zap_neutral)
check("Miedosa spe >= Seria spe", (st.spe or 0) >= (st2.spe or 0), f"{st.spe} vs {st2.spe}")

rel = MonSpec.from_entrada({
    "species": "Relicanth-P", "level": 150, "nature": "Alegre",
    "evs": {"atk": 252, "spe": 252}, "ivs": {k: 31 for k in "hp atk def spa spd spe".split()},
})
dmg = m.damage(DamageQuery(attacker=zap, defender=rel, move="Rayo"))
check("damage disponible", dmg.disponible is True, str(dmg))
check("damage max >= min", (dmg.damage_max or 0) >= (dmg.damage_min or 0))
check("percent reportado", dmg.percent_max is not None and dmg.percent_max > 0, str(dmg.percent_max))

spd = m.speed_order(SpeedQuery(mon_a=zap, mon_b=rel, move_a="Rayo", move_b="Terremoto"))
check("speed disponible", spd.disponible is True, str(spd))
check("first a|b|tie", spd.first in ("a", "b", "tie"), str(spd.first))

# pipeline ve motor
r = analizar_set({
    "species": "Zapdos", "level": 150, "nature": "Miedosa", "item": "Roca Lluvia",
    "ability": "Llovizna", "evs": {"hp": 252, "spe": 252},
    "moves": ["Ida y Vuelta", "Aerochorro", "Onda Trueno", "Viento Afín"],
})
check("perfil motor stats disponibles", r["perfil"]["motor"]["stats"]["disponible"] is True,
      str(r["perfil"]["motor"]["stats"]))
check("sigue publicable", r["publicable"] is True)

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
