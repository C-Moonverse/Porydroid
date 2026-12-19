#!/usr/bin/env python3
"""Fase 4 — razonador consciente + verificadores (no responder mal)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "porydroid" / "plugins" / "ranker"))
sys.path.insert(0, str(ROOT / "porydroid"))

from perfil import perfil_set, perfil_caso_referencia  # noqa: E402
from razonador import analizar, ANALISIS_VERSION  # noqa: E402
from verificadores import verificar_analisis, analizar_verificado  # noqa: E402
from casos_referencia import cargar_casos  # noqa: E402

FALLOS = []
def check(n, c, d=""):
    print(("PASA " if c else "FALLA ") + n + ("" if c else f"  -> {d}"))
    if not c:
        FALLOS.append(n)

# Zapdos pivot lluvia
p = perfil_set({
    "species": "Zapdos", "item": "Roca Lluvia", "ability": "Llovizna",
    "nature": "Miedosa", "level": 150,
    "evs": {"hp": 252, "spe": 252},
    "moves": ["Ida y Vuelta", "Viento Afín", "Onda Trueno", "Aerochorro"],
})
a = analizar(p)
check("version analisis", a["version"] == ANALISIS_VERSION)
check("Zapdos roles incluyen clima o pivot",
      any(x in " ".join(a["roles_inferidos"]) for x in ("clima", "pivot")),
      str(a["roles_inferidos"]))
check("no afirma daño", a["conciencia"]["afirma_dano"] is False)
check("evidencias con ref", all(e.get("ref", {}).get("fuente") for e in a["evidencias"]))
v = verificar_analisis(p, a)
check("Zapdos verificacion ok", v["ok"], str(v["rechazos"]))

# Relicanth cierre
p2 = perfil_set({
    "species": "Relicanth-P", "item": "Botas Gruesas", "ability": "Robustez",
    "nature": "Alegre", "level": 150,
    "evs": {"atk": 252, "spe": 252},
    "moves": ["Branquiboca", "Terremoto", "Avalancha", "Rompecoraza"],
})
a2 = analizar_verificado(p2)
check("Relicanth setup/cierre",
      any("setup" in r or "cierre" in r for r in a2["roles_inferidos"]),
      str(a2["roles_inferidos"]))
check("Relicanth verificado", a2["verificacion"]["ok"], str(a2["verificacion"]))

# Especie falsa → sin_datos
p3 = perfil_set({"species": "Noexistemon", "moves": ["Terremoto"]})
a3 = analizar_verificado(p3)
check("especie desconocida veredicto sin_datos", a3["veredicto_sugerido"] == "sin_datos")

# Verificador pilla afirmación de daño falsa
fake = dict(a)
fake["conciencia"] = dict(a["conciencia"], afirma_dano=True)
vbad = verificar_analisis(p, fake)
check("rechaza afirma_dano sin motor", not vbad["ok"] and any("daño" in r for r in vbad["rechazos"]))

# Casos de referencia: plan no vacío y verificado
casos = cargar_casos(Path(__file__).parent / "casos_referencia", solo_aprobados=True)
check("casos cargados", len(casos) >= 3)
for c in casos:
    pr = perfil_caso_referencia(c)
    an = analizar_verificado(pr)
    check(f"{c['id']} plan no vacío", bool(an.get("plan")))
    check(f"{c['id']} verificacion ok", an["verificacion"]["ok"], str(an.get("verificacion")))
    check(f"{c['id']} sin metajuego flag", an["conciencia"]["afirma_metajuego"] is False)

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
