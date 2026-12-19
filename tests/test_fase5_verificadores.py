#!/usr/bin/env python3
"""Fase 5 — comprobadores: nada sin respaldo al usuario."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "porydroid" / "plugins" / "ranker"))
sys.path.insert(0, str(ROOT / "porydroid"))

from perfil import perfil_set, perfil_caso_referencia  # noqa: E402
from razonador import analizar  # noqa: E402
from verificadores import (  # noqa: E402
    verificar_afirmacion,
    verificar_analisis,
    verificar_evaluacion,
    analizar_verificado,
    publicar,
    R_EXP_1,
    R_MOT_1,
)
from casos_referencia import cargar_casos  # noqa: E402

FALLOS = []
def check(n, c, d=""):
    print(("PASA " if c else "FALLA ") + n + ("" if c else f"  -> {d}"))
    if not c:
        FALLOS.append(n)

# Afirmación sin ref
r = verificar_afirmacion({"texto": "hace mucho daño"})
check("sin ref se rechaza", any(R_EXP_1 in x for x in r), str(r))

# Afirmación con ref ok
r = verificar_afirmacion({"texto": "lleva Ida y Vuelta", "ref": {"fuente": "perfil.moves", "fecha": "2026-12-17"}})
check("con ref se acepta", r == [])

# Daño % sin motor
p = perfil_set({"species": "Zapdos", "moves": ["Aerochorro"], "ability": "Llovizna", "item": "Roca Lluvia"})
r = verificar_afirmacion(
    {"texto": "hace 80% de PS de daño", "ref": {"fuente": "inventado", "fecha": "2026-12-17"}},
    perfil=p,
)
check("rechaza % daño sin motor", any(R_MOT_1 in x for x in r), str(r))

# Analisis bueno publicable
a = analizar(p)
pub = publicar(p, analisis=a)
check("Zapdos publicable", pub["publicable"] is True, str(pub.get("rechazos_totales")))
check("texto_usuario tiene plan", bool((pub.get("texto_usuario") or {}).get("plan")))

# Analisis malo no publicable
malo = dict(a)
malo["conciencia"] = dict(a.get("conciencia") or {}, afirma_dano=True)
pub2 = publicar(p, analisis=malo)
check("con afirma_dano no publicable", pub2["publicable"] is False)

# Evaluación con afirmación sin ref se limpia
ev = {
    "criterios": [{
        "id": "rol",
        "afirmaciones": [
            {"texto": "ok con ref", "ref": {"fuente": "test", "fecha": "2026-12-17"}},
            {"texto": "sin ref no debe pasar"},
        ],
    }]
}
ev2 = verificar_evaluacion(ev, perfil=p)
check("evaluacion no ok por sin ref", ev2["verificacion"]["ok"] is False)
check("solo queda afirmacion con ref", len(ev2["criterios"][0]["afirmaciones"]) == 1)

# Casos referencia
casos = cargar_casos(Path(__file__).parent / "casos_referencia", solo_aprobados=True)
check("casos >= 3", len(casos) >= 3)
for c in casos:
    pr = perfil_caso_referencia(c)
    an = analizar_verificado(pr)
    pub = publicar(pr, analisis=an)
    check(f"{c['id']} publicable", pub["publicable"] is True, str(pub.get("rechazos_totales")))
    check(f"{c['id']} verificacion fase 5", an.get("verificacion", {}).get("fase") == 5)

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
