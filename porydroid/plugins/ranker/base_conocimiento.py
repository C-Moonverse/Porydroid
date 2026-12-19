"""Lectura y validación del paquete de conocimiento de Ranker-X (R5).

Sin fuente y fecha, una entrada no entra: `validar` lo exige. Ranker-X solo afirma
de metagame lo que esté en `conocimiento/paquete.json`.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

RUTA = Path(__file__).resolve().parent / "conocimiento" / "paquete.json"
_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CAMPOS = ("id", "tipo", "valor", "fuente", "fecha", "version")


def validar(paquete: Dict[str, Any]) -> List[str]:
    """Lista de errores (vacía si el paquete es válido)."""
    err: List[str] = []
    fuentes, ids = paquete.get("fuentes") or {}, set()
    if not paquete.get("version"):
        err.append("paquete sin versión")
    for e in paquete.get("entradas", []):
        i = e.get("id", "?")
        for c in CAMPOS:
            if e.get(c) in (None, "", {}, []):
                err.append(f"{i}: falta {c}")
        if e.get("fuente") not in fuentes:
            err.append(f"{i}: la fuente {e.get('fuente')!r} no está en `fuentes`")
        if not _FECHA.match(str(e.get("fecha", ""))):
            err.append(f"{i}: fecha inválida {e.get('fecha')!r}")
        if i in ids:
            err.append(f"{i}: id repetido")
        ids.add(i)
    for k, f in fuentes.items():
        for c in ("nombre", "archivo", "origen", "fecha_tipo"):
            if not f.get(c):
                err.append(f"fuente {k}: falta {c}")
    return err


@lru_cache(maxsize=1)
def cargar() -> Optional[Dict[str, Any]]:
    """Paquete cargado, o None si no existe el archivo."""
    if not RUTA.exists():
        return None
    return json.loads(RUTA.read_text(encoding="utf-8"))


def entrada(id_: str) -> Optional[Dict[str, Any]]:
    p = cargar()
    return next((e for e in p["entradas"] if e["id"] == id_), None) if p else None


def entradas(tipo: str) -> List[Dict[str, Any]]:
    p = cargar()
    return [e for e in p["entradas"] if e["tipo"] == tipo] if p else []
