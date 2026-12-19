#!/usr/bin/env python3
"""Fase 3 — perfil del set desde datos TRE (sin inventar)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "porydroid" / "plugins" / "ranker"))
sys.path.insert(0, str(ROOT / "porydroid"))

from perfil import perfil_set, perfil_caso_referencia, PERFIL_VERSION  # noqa: E402
from casos_referencia import cargar_casos  # noqa: E402

FALLOS = []
def check(n, c, d=""):
    print(("PASA " if c else "FALLA ") + n + ("" if c else f"  -> {d}"))
    if not c:
        FALLOS.append(n)

check("version", PERFIL_VERSION.startswith("ranker.perfil_set"))

# Especie inexistente
p = perfil_set({"species": "Noexistemon", "moves": ["Terremoto"]})
check("especie desconocida ficha no disponible", p["ficha"]["disponible"] is False)
check("no inventa tipos", p["tipos_y_bases"]["disponible"] is False)
check("capacidades_py no usado", p["capacidades_py"]["usado"] is False)

# Terremoto conocido
p = perfil_set({"species": "Zapdos", "ability": "Llovizna", "item": "Roca Lluvia",
                "moves": ["Terremoto", "MovimientoFalsoXYZ"], "level": 150,
                "evs": {"spe": 252}})
check("Zapdos ficha ok", p["ficha"]["disponible"] is True)
check("tipos Eléctrico/Volador", p["tipos_y_bases"]["types"] == ["Eléctrico", "Volador"], str(p["tipos_y_bases"]))
ter = next(m for m in p["moves"] if m["name"] == "Terremoto")
check("Terremoto power 100", ter.get("disponible") and ter.get("power") == 100, str(ter))
check("Terremoto priority desde raw", ter.get("priority") == 0)
check("movimiento falso sin inventar", any(m["name"] == "MovimientoFalsoXYZ" and not m["disponible"] for m in p["moves"]))
check("item Roca Lluvia en catálogo", p["item"]["disponible"] is True and p["item"]["name"] == "Roca Lluvia")
check("efecto item con dato fuente", p["item"]["efecto"]["disponible"] is True and "8 turnos" in p["item"]["efecto"]["texto"] and p["item"]["efecto"]["ref"]["fuente"] == "pokemon_tre_items", str(p["item"]["efecto"]))
check("stats motor sin datos", p["motor"]["stats"]["disponible"] is False)
check("sin_datos lista no vacía (motor/item efecto)", len(p["sin_datos"]) >= 1)

# Casos de referencia aprobados
casos = cargar_casos(Path(__file__).parent / "casos_referencia", solo_aprobados=True)
check("≥3 casos fase1", len(casos) >= 3)
for c in casos:
    pr = perfil_caso_referencia(c)
    check(f"{c['id']} perfil version", pr["version"] == PERFIL_VERSION)
    check(f"{c['id']} no usa capacidades_py", pr["capacidades_py"]["usado"] is False)
    # al menos un move del set debe resolverse si está en TRE
    dispon = [m for m in pr["moves"] if m.get("disponible")]
    check(f"{c['id']} algún move con datos TRE", len(dispon) >= 1, str([m['name'] for m in pr['moves']]))
    # no debe afirmar daño inventado
    check(f"{c['id']} sin daño inventado", pr["motor"]["stats"]["disponible"] is False)

# Relicanth-P Rompecoraza description from data
p = perfil_set({"species": "Relicanth-P", "ability": "Robustez", "item": "Botas Gruesas",
                "moves": ["Rompecoraza", "Terremoto", "Branquiboca", "Avalancha"]})
check("Relicanth-P ficha", p["ficha"]["disponible"] is True)
rc = next(m for m in p["moves"] if m["name"] == "Rompecoraza")
check("Rompecoraza status y descripción TRE", rc.get("category") == "status" and bool(rc.get("description")), str(rc))

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
