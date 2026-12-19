"""Casos de referencia para el remodelado analista de Ranker-X (Fase 1).

Formato propuesto (ORDEN 2026-12-17). El dueño debe confirmar el schema.
Los casos sin `aprobado_por` y `fecha` no cuentan como aprobados para ajuste/medición.
"""
from .cargador import (
    SCHEMA_VERSION,
    validar_forma,
    es_aprobado,
    cargar_casos,
    cargar_archivo,
    ErrorCasoReferencia,
)

__all__ = [
    "SCHEMA_VERSION",
    "validar_forma",
    "es_aprobado",
    "cargar_casos",
    "cargar_archivo",
    "ErrorCasoReferencia",
]
