#!/usr/bin/env python3
"""Fase 6 — medición ORDEN §5 en dos corridas."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "porydroid" / "plugins" / "ranker"))
sys.path.insert(0, str(ROOT / "porydroid"))

from casos_referencia import cargar_casos  # noqa: E402
from medicion import corrida_completa  # noqa: E402

FALLOS = []
def check(n, c, d=""):
    print(("PASA " if c else "FALLA ") + n + ("" if c else f"  -> {d}"))
    if not c:
        FALLOS.append(n)

DIR = Path(__file__).parent / "casos_referencia"
reserva = cargar_casos(DIR, solo_aprobados=True, particion="reserva")
ajuste = cargar_casos(DIR, solo_aprobados=True, particion="ajuste")
print(f"   reserva={len(reserva)} ajuste={len(ajuste)}")

rep = corrida_completa(reserva, ajuste)
# guardar reporte
out = Path(__file__).parent / "salida_fase6.json"
out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: rep[k] for k in ("particion", "cumple", "puerta_fase6")}, ensure_ascii=False, indent=2))
print("plan% c1/c2", rep["corrida_1"]["plan_inferido_pct"], rep["corrida_2"]["plan_inferido_pct"])
print("evid% c1/c2", rep["corrida_1"]["evidencia_pct"], rep["corrida_2"]["evidencia_pct"])
print("estab%", rep["estabilidad"]["estabilidad_plan_pct"])
print("sabotaje", rep["sabotaje"]["senalo_problema"], rep["sabotaje"]["sabotaje_contradicciones"])

check("hay casos para medir", rep["corrida_1"]["n"] >= 3)
check("evidencia 100% en ambas corridas", rep["cumple"]["evidencia"])
check("honestidad 100%", rep["cumple"]["honestidad"])
check("estabilidad 100%", rep["cumple"]["estabilidad"])
check("sabotaje señalado", rep["cumple"]["sabotaje"])
check("plan_inferido umbral 80%", rep["cumple"]["plan_inferido"],
      f"c1={rep['corrida_1']['plan_inferido_pct']} c2={rep['corrida_2']['plan_inferido_pct']}")
check("puerta fase 6", rep["puerta_fase6"], str(rep["cumple"]))

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
