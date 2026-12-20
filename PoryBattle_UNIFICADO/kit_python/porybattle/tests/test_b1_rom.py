"""B1: el motor contra la ROM de TRE ES 3.1 (SHA-1 32d9e438…). No necesita la ROM: usa los fixtures
generados con el simulador (tests/fixtures/b1_*.json). python3 tests/test_b1_rom.py

Tolerancias documentadas:
- Stats: exactas (0 de diferencia).
- Daño: el valor observado debe caer en [mín − TOL_HP, máx + TOL_HP] del motor (TOL_HP = 3 HP: el motor no redondea
  paso a paso como la ROM), o en el mismo rango ×1,5 si hubo golpe crítico (6 muestras por par; el crítico no se observa directo).
- Diferencias conocidas y explicadas (se declaran abajo; una diferencia nueva hace fallar la prueba).
"""
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
import _bootstrap  # noqa: F401
import porybattle_engine as PE
from core import tre_store as S
from core import type_chart as TC
from core import set_contract as SC

FX = Path(__file__).resolve().parent / "fixtures"
TOL_HP = 3.0
INTIMIDAR = 22                              # id de habilidad en la ROM
MOVS_STORE_DISTINTO = {"Anillo Ígneo", "Hidrocañón", "Planta Feroz"}   # store 105/95, ROM 100/100

res = []
def ok(name, cond):
    print("PASA " if cond else "FALLA", name); res.append(bool(cond))

# --- 1) stats: el motor (recalculado ahora) == stats leídos de la RAM tras iniciar el combate ---
st = json.loads((FX / "b1_stats_motor_vs_ram.json").read_text(encoding="utf-8"))
nat = {x["id"]: x for x in SC._natures()}
malos = []
for r in st["detalle"]:
    card = S.form_card(r["especie"])
    exp = PE.calc_stats(card["base_stats"], r["nivel"], r["ivs"], r["evs"], nat[r["naturaleza"]])
    if exp != r["ram"]:
        malos.append((r["especie"], r["nivel"], r["cfg"], exp, r["ram"]))
ok(f"stats: {len(st['detalle'])} casos (20 especies × nivel 50/100 × 3 configuraciones), 0 diferencias", len(st["detalle"]) == 120 and not malos)

# --- 2) daño ---
dm = json.loads((FX / "b1_dano_rom_vs_motor.json").read_text(encoding="utf-8"))["detalle"]

def rango_motor(r):
    mv = S.move(r["mov"])
    types_a = [PE._type_key(t) for t in S.form_card(r["att"])["types"] if PE._type_key(t)]
    types_d = [PE._type_key(t) for t in S.form_card(r["dfn"])["types"] if PE._type_key(t)]
    special = mv["category"] == "special"
    A = PE.Combatant("a", r["nivel_att"], types_a, {"hp": 100, "atk": r["stats_att"], "def": 100, "spa": r["stats_att"], "spd": 100, "spe": 100}, [])
    D = PE.Combatant("d", r["nivel_dfn"], types_d, {"hp": 100, "atk": 100, "def": r["stats_dfn"], "spa": 100, "spd": r["stats_dfn"], "spe": 100}, [])
    out = []
    for f in (0.85, 1.0):
        PE.RANDOM_AVG = f
        out.append(PE.expected_damage(A, D, mv))
    PE.RANDOM_AVG = 0.925
    return out

fuera, inm_mal, intim = [], [], []
for r in dm:
    lo, hi = rango_motor(r)
    o = r["observado"]
    if r["efectividad"] == 0:
        if o != 0 or hi != 0: inm_mal.append((r["idx"], r["muestra"]))
        continue
    dentro = lo - TOL_HP <= o <= hi + TOL_HP or 1.5 * lo - TOL_HP <= o <= 1.5 * hi + TOL_HP
    if not dentro:
        (intim if r["habilidades"][1] == INTIMIDAR else fuera).append((r["idx"], r["muestra"], r["mov"], o, round(lo, 1), round(hi, 1)))
ok(f"inmunidades: {sum(1 for r in dm if r['efectividad'] == 0)} muestras, la ROM da 0 y el motor da 0", not inm_mal)
ok(f"daño: {len(dm)} muestras / {len(set(r['idx'] for r in dm))} pares; fuera de tolerancia salvo Intimidar = 0", not fuera)
# diferencia conocida: el motor no modela habilidades (Intimidar del defensor baja el Ataque)
ok(f"diferencia conocida: Intimidar del defensor reduce el daño físico y el motor no lo modela ({len(intim)} muestras fuera)",
   len(intim) > 0 and all(S.move(m)["category"] == "physical" for _, _, m, *_ in intim))

# --- 3) movimientos: el store solo puede diferir de la ROM en los 3 casos conocidos ---
mv = json.loads((FX / "b1_movs_store_vs_rom.json").read_text(encoding="utf-8"))
nuevos = {d["name"] for d in mv["diferencias"]} - MOVS_STORE_DISTINTO
ok(f"movimientos: {mv['comparados']} comparados con la ROM (tipo, categoría, potencia, precisión); sin diferencias nuevas", not nuevos)

print(f"\n{sum(res)}/{len(res)} OK")
sys.exit(0 if all(res) else 1)
