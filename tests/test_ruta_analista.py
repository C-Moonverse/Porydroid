#!/usr/bin/env python3
"""Ruta POST /api/ranker/analista."""
import sys
import importlib.util
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "porydroid"
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "plugins" / "ranker"))
spec = importlib.util.spec_from_file_location("rk_plugin", RAIZ / "plugins" / "ranker" / "plugin.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

FALLOS = []
def check(n, c, d=""):
    print(("PASA " if c else "FALLA ") + n + ("" if c else f"  -> {d}"))
    if not c:
        FALLOS.append(n)

check("ruta registrada", "/api/ranker/analista" in P.ROUTES)
method, handler = P.ROUTES["/api/ranker/analista"]
check("POST", method == "POST")

r = handler({"set": {
    "species": "Zapdos", "item": "Roca Lluvia", "ability": "Llovizna",
    "nature": "Miedosa", "level": 150,
    "evs": {"hp": 252, "spe": 252},
    "moves": ["Ida y Vuelta", "Viento Afín", "Onda Trueno", "Aerochorro"],
}})
check("sin error", "error" not in r, str(r))
check("publicable", r.get("publicable") is True)
check("texto plan", bool((r.get("texto_usuario") or {}).get("plan")))
check("motor stats", (r.get("perfil_resumen") or {}).get("motor_stats", {}).get("disponible") is True,
      str((r.get("perfil_resumen") or {}).get("motor_stats")))
check("roles en analisis", bool((r.get("analisis") or {}).get("roles_inferidos")))

r2 = handler({"set": {}})
check("sin especie", r2.get("error") == "sin_especie")

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
