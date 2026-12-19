"""Interfaz del motor de cálculo (Fase 2) + enganche E2/TRE."""
from .interfaz import (
    CONTRATO_VERSION,
    MonSpec,
    DamageQuery,
    DamageResult,
    SpeedQuery,
    SpeedResult,
    StatsResult,
    SinDatos,
    MotorCalculo,
    MotorSinDatos,
    get_motor,
    set_motor,
    hechos_para_set,
)


def enganchar_e2():
    """Engancha el adaptador de cálculo TRE/E2 (stats, daño Gen3, speed)."""
    from .motor_e2 import enganchar
    return enganchar()


__all__ = [
    "CONTRATO_VERSION",
    "MonSpec",
    "DamageQuery",
    "DamageResult",
    "SpeedQuery",
    "SpeedResult",
    "StatsResult",
    "SinDatos",
    "MotorCalculo",
    "MotorSinDatos",
    "get_motor",
    "set_motor",
    "hechos_para_set",
    "enganchar_e2",
]
