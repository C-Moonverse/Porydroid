"""Pipeline Ranker analista (Fases 1–6): entrada → perfil → análisis → publicar.

Uso:
    from pipeline import analizar_set
    out = analizar_set({"species": "Zapdos", "item": "Roca Lluvia", ...})
    # out["texto_usuario"] solo si publicable
"""
from __future__ import annotations

from typing import Any, Optional

from perfil import perfil_set, perfil_caso_referencia, PERFIL_VERSION
from razonador import analizar, ANALISIS_VERSION
from verificadores import verificar_analisis, publicar
from motor import get_motor, MotorSinDatos, enganchar_e2


def analizar_set(entrada: dict, *, caso: Optional[dict] = None, motor: str = "e2") -> dict[str, Any]:
    """Análisis completo de un set (o de un caso de referencia).

    motor: "e2" engancha cálculo TRE/Gen3; "stub" deja MotorSinDatos.
    """
    if motor == "e2" and isinstance(get_motor(), MotorSinDatos):
        enganchar_e2()
    if caso is not None:
        perfil = perfil_caso_referencia(caso)
    else:
        perfil = perfil_set(entrada)
    raw = analizar(perfil)
    checked = verificar_analisis(perfil, raw)["analisis"]
    pub = publicar(perfil, analisis=checked)
    return {
        "perfil_version": PERFIL_VERSION,
        "analisis_version": ANALISIS_VERSION,
        "perfil": perfil,
        "analisis": checked,
        "publicacion": pub,
        "texto_usuario": pub.get("texto_usuario"),
        "publicable": pub.get("publicable"),
    }


def analizar_caso(caso: dict) -> dict[str, Any]:
    return analizar_set(caso.get("entrada") or {}, caso=caso)
