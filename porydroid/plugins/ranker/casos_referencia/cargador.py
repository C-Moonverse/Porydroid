"""Cargador y validador de casos de referencia (Fase 1)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "casos_referencia/1"

REQUIRED = {
    "id",
    "tipo",
    "entrada",
    "plan_esperado",
    "veredicto_esperado",
    "razones",
    "particion",
}
TIPOS = {"set", "equipo"}
PARTICIONES = {"ajuste", "reserva"}
# veredicto_esperado: texto libre del dueño o nivel {ok, atencion, problema, sin_datos}
NIVELES = {"ok", "atencion", "problema", "sin_datos"}


class ErrorCasoReferencia(ValueError):
    pass


def validar_forma(caso: dict[str, Any]) -> list[str]:
    """Devuelve lista de errores de forma (vacía = OK estructural)."""
    errs: list[str] = []
    if not isinstance(caso, dict):
        return ["el caso debe ser un objeto JSON"]
    missing = REQUIRED - set(caso)
    if missing:
        errs.append(f"faltan campos: {sorted(missing)}")
    if caso.get("tipo") not in TIPOS:
        errs.append(f"tipo inválido: {caso.get('tipo')!r} (esperado set|equipo)")
    if caso.get("particion") not in PARTICIONES:
        errs.append(f"particion inválida: {caso.get('particion')!r} (esperado ajuste|reserva)")
    if not isinstance(caso.get("id"), str) or not caso.get("id"):
        errs.append("id debe ser string no vacío")
    if not isinstance(caso.get("plan_esperado"), str) or not str(caso.get("plan_esperado")).strip():
        errs.append("plan_esperado debe ser texto no vacío")
    ve = caso.get("veredicto_esperado")
    if not isinstance(ve, str) or not ve.strip():
        errs.append("veredicto_esperado debe ser texto no vacío")
    elif ve in NIVELES:
        pass  # forma corta aceptada
    if not isinstance(caso.get("razones"), list) or not caso.get("razones"):
        errs.append("razones debe ser lista no vacía de strings")
    elif not all(isinstance(r, str) and r.strip() for r in caso["razones"]):
        errs.append("cada razón debe ser string no vacío")
    entrada = caso.get("entrada")
    if not isinstance(entrada, dict):
        errs.append("entrada debe ser un objeto")
    else:
        if caso.get("tipo") == "set" and "species" not in entrada and "showdown" not in entrada:
            errs.append("entrada de set requiere species o showdown")
        if caso.get("tipo") == "equipo" and "members" not in entrada and "showdown" not in entrada:
            errs.append("entrada de equipo requiere members o showdown")
    # campos opcionales documentados
    if "estado" in caso and caso["estado"] not in ("borrador", "aprobado", "rechazado"):
        errs.append(f"estado inválido: {caso.get('estado')!r}")
    return errs


def es_aprobado(caso: dict[str, Any]) -> bool:
    """Aprobado solo si el dueño puso aprobado_por y fecha (no vacío)."""
    ap = caso.get("aprobado_por")
    fe = caso.get("fecha")
    return isinstance(ap, str) and bool(ap.strip()) and isinstance(fe, str) and bool(fe.strip())


def cargar_archivo(path: Path | str) -> dict[str, Any]:
    p = Path(path)
    raw = json.loads(p.read_text(encoding="utf-8"))
    errs = validar_forma(raw)
    if errs:
        raise ErrorCasoReferencia(f"{p.name}: " + "; ".join(errs))
    raw["_archivo"] = p.name
    return raw


def cargar_casos(
    directorio: Path | str,
    *,
    solo_aprobados: bool = True,
    particion: str | None = None,
) -> list[dict[str, Any]]:
    """Carga JSON de un directorio.

    - solo_aprobados=True (default): rechaza (no incluye) casos sin aprobado_por/fecha.
      Si el directorio solo tiene borradores, devuelve lista vacía (no error).
    - solo_aprobados=False: incluye borradores con forma válida (para revisión del dueño).
    """
    d = Path(directorio)
    if not d.is_dir():
        raise ErrorCasoReferencia(f"no existe directorio: {d}")
    out: list[dict[str, Any]] = []
    for p in sorted(d.glob("*.json")):
        caso = cargar_archivo(p)
        if solo_aprobados and not es_aprobado(caso):
            continue
        if particion is not None and caso.get("particion") != particion:
            continue
        out.append(caso)
    return out
