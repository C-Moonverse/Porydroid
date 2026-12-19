#!/usr/bin/env python3
"""Fase 2 — contrato del motor de cálculo (stub sin datos)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "porydroid" / "plugins" / "ranker"))

from motor import (  # noqa: E402
    CONTRATO_VERSION,
    MonSpec,
    DamageQuery,
    SpeedQuery,
    MotorSinDatos,
    get_motor,
    set_motor,
    hechos_para_set,
)
from motor.interfaz import StatsResult, DamageResult  # noqa: E402

FALLOS = []
def check(n, c, d=""):
    print(("PASA " if c else "FALLA ") + n + ("" if c else f"  -> {d}"))
    if not c:
        FALLOS.append(n)

check("contrato version", CONTRATO_VERSION == "ranker.motor_calculo/1")

# Default motor is sin datos
m = get_motor()
check("motor por defecto es stub", isinstance(m, MotorSinDatos))

zap = MonSpec.from_entrada({
    "species": "Zapdos",
    "level": 150,
    "item": "Roca Lluvia",
    "ability": "Llovizna",
    "nature": "Miedosa",
    "evs": {"hp": 252, "spe": 252},
    "moves": ["Ida y Vuelta", "Aerochorro"],
})
check("MonSpec species", zap.species == "Zapdos" and zap.level == 150)
check("MonSpec evs spe", zap.evs.get("spe") == 252)

st = m.stats(zap)
check("stats no disponible", st.disponible is False and st.motivo)
check("stats to_dict", st.to_dict()["disponible"] is False)

rel = MonSpec.from_entrada({
    "species": "Relicanth-P", "level": 150, "nature": "Alegre",
    "evs": {"atk": 252, "spe": 252}, "moves": ["Terremoto"],
})
dmg = m.damage(DamageQuery(attacker=zap, defender=rel, move="Aerochorro"))
check("damage no disponible", dmg.disponible is False and dmg.move == "Aerochorro")

spd = m.speed_order(SpeedQuery(mon_a=zap, mon_b=rel, move_a="Ida y Vuelta", move_b="Terremoto"))
check("speed no disponible", spd.disponible is False)

h = hechos_para_set({"species": "Zapdos", "level": 150, "evs": {"spe": 252}})
check("hechos_para_set contrato", h["contrato"] == CONTRATO_VERSION)
check("hechos stats sin datos", h["stats"]["disponible"] is False)

# set_motor injection
class FakeMotor:
    def stats(self, mon):
        return StatsResult(disponible=True, hp=300, atk=100, defense=100, spa=120, spd=100, spe=200)
    def damage(self, q):
        return DamageResult(disponible=True, move=q.move, damage_min=50, damage_max=60,
                            defender_max_hp=200, hits_to_ko_min=4, hits_to_ko_max=4)
    def speed_order(self, q):
        from motor.interfaz import SpeedResult
        return SpeedResult(disponible=True, spe_a=200, spe_b=100, first="a", reason="speed")

set_motor(FakeMotor())
check("tras set_motor stats disponible", get_motor().stats(zap).disponible is True)
check("tras set_motor spe", get_motor().stats(zap).spe == 200)
set_motor(MotorSinDatos())  # restaurar
check("restaurado stub", get_motor().stats(zap).disponible is False)

# Casos de referencia cargan y piden hechos sin romper
from casos_referencia import cargar_casos  # noqa: E402
DIR = Path(__file__).resolve().parent / "casos_referencia"
casos = cargar_casos(DIR, solo_aprobados=True)
check("hay casos aprobados de fase 1", len(casos) >= 3, str(len(casos)))
for c in casos:
    h = hechos_para_set(c["entrada"])
    check(f"hechos {c['id']} sin inventar daño", h["stats"]["disponible"] is False)

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
