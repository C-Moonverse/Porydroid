#!/usr/bin/env python3
"""Fase 1 — formato y cargador de casos de referencia (no exige aprobación del dueño para pasar)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "porydroid" / "plugins" / "ranker"))
sys.path.insert(0, str(ROOT / "porydroid"))

from casos_referencia import (  # noqa: E402
    validar_forma,
    es_aprobado,
    cargar_casos,
    cargar_archivo,
    ErrorCasoReferencia,
    SCHEMA_VERSION,
)

DIR = Path(__file__).resolve().parent / "casos_referencia"
FALLOS = []

def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA ") + nombre + ("" if cond else f"  -> {detalle}"))
    if not cond:
        FALLOS.append(nombre)

check("SCHEMA_VERSION", SCHEMA_VERSION.startswith("casos_referencia/"))

# Forma mínima válida
bueno = {
    "id": "t1",
    "tipo": "set",
    "entrada": {"species": "Mew"},
    "plan_esperado": "ejemplo",
    "veredicto_esperado": "ok",
    "razones": ["r1"],
    "particion": "ajuste",
}
check("forma mínima válida", validar_forma(bueno) == [])

malo = {"id": "x", "tipo": "set"}
check("forma incompleta reporta errores", len(validar_forma(malo)) >= 3)

check("sin aprobado_por no es_aprobado", not es_aprobado(bueno))
check(
    "con aprobado_por y fecha sí es_aprobado",
    es_aprobado({**bueno, "aprobado_por": "dueño", "fecha": "2026-12-17"}),
)

# Semillas en disco
semillas = ["ref-zapdos-lluvia.json", "ref-tapu-lele-campo.json", "ref-relicanth-p-cierre.json"]
for nombre in semillas:
    p = DIR / nombre
    check(f"existe {nombre}", p.is_file())
    caso = cargar_archivo(p)
    check(f"{nombre} forma OK", validar_forma(caso) == [], str(validar_forma(caso)))
    check(f"{nombre} está aprobado", es_aprobado(caso))
    check(f"{nombre} particion ajuste", caso["particion"] == "ajuste")
    check(f"{nombre} tipo set", caso["tipo"] == "set")

# Cargador: solo_aprobados no incluye borradores
aprobados = cargar_casos(DIR, solo_aprobados=True)
check("cargar solo_aprobados → ≥3 firmados", len(aprobados) >= 3, str([c["id"] for c in aprobados]))
check("todos los cargados son es_aprobado", all(es_aprobado(c) for c in aprobados))

todos = cargar_casos(DIR, solo_aprobados=False)
check("cargar todos → ≥3 semillas", len(todos) >= 3, str([c["id"] for c in todos]))
ids = {c["id"] for c in todos}
base = {"ref-zapdos-lluvia", "ref-tapu-lele-campo", "ref-relicanth-p-cierre"}
check("ids semilla ORDEN presentes", base <= ids, str(ids))

# Rechazo de archivo inválido
bad_path = DIR / "_tmp_bad.json"
bad_path.write_text(json.dumps({"id": "bad"}), encoding="utf-8")
try:
    cargar_archivo(bad_path)
    check("archivo inválido lanza ErrorCasoReferencia", False)
except ErrorCasoReferencia:
    check("archivo inválido lanza ErrorCasoReferencia", True)
finally:
    bad_path.unlink(missing_ok=True)

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
