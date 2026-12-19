"""Contrato Ranker ↔ motor de cálculo (E2 / ROM).

Confirmado por el dueño (2026-12-17): E2 **expondrá** cálculo de daño y hechos
asociados. Esta instancia no implementa el motor; solo el contrato y un stub
que responde «sin datos».

Campos que Ranker necesita (ORDEN § Fase 2):
- stats finales (nivel, EVs, IVs, naturaleza)
- daño de un movimiento de A contra B (rango min–máx) con objeto y habilidad
- golpes para derribar
- quién va primero (velocidad final, prioridad, Pañuelo / Cinta Xperto, etc.)
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Optional, Protocol, runtime_checkable

CONTRATO_VERSION = "ranker.motor_calculo/1"


class SinDatos(Exception):
    """El motor no puede responder aún (E2 no conectado o dato ausente)."""

    def __init__(self, motivo: str = "motor de cálculo no disponible"):
        super().__init__(motivo)
        self.motivo = motivo


@dataclass
class MonSpec:
    """Especificación mínima de un Pokémon para el motor (alineable a sets Ranker / Showdown)."""
    species: str
    level: int = 100
    item: Optional[str] = None
    ability: Optional[str] = None
    nature: Optional[str] = None
    evs: dict[str, int] = field(default_factory=lambda: {
        "hp": 0, "atk": 0, "def": 0, "spa": 0, "spd": 0, "spe": 0
    })
    ivs: dict[str, int] = field(default_factory=lambda: {
        "hp": 31, "atk": 31, "def": 31, "spa": 31, "spd": 31, "spe": 31
    })
    moves: list[str] = field(default_factory=list)
    # opcionales TRE
    gender: Optional[str] = None
    shiny: bool = False

    @classmethod
    def from_entrada(cls, entrada: dict[str, Any]) -> "MonSpec":
        """Desde el campo `entrada` de un caso de referencia o set Ranker."""
        evs = dict(entrada.get("evs") or {})
        ivs = dict(entrada.get("ivs") or {})
        for k in ("hp", "atk", "def", "spa", "spd", "spe"):
            evs.setdefault(k, 0)
            ivs.setdefault(k, 31)
        return cls(
            species=entrada["species"],
            level=int(entrada.get("level") or 100),
            item=entrada.get("item") or None,
            ability=entrada.get("ability") or None,
            nature=entrada.get("nature") or None,
            evs=evs,
            ivs=ivs,
            moves=list(entrada.get("moves") or []),
        )


@dataclass
class StatsResult:
    disponible: bool
    hp: Optional[int] = None
    atk: Optional[int] = None
    defense: Optional[int] = None  # def
    spa: Optional[int] = None
    spd: Optional[int] = None
    spe: Optional[int] = None
    motivo: Optional[str] = None  # si no disponible

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DamageQuery:
    attacker: MonSpec
    defender: MonSpec
    move: str
    # contexto opcional
    weather: Optional[str] = None
    terrain: Optional[str] = None
    screens: bool = False


@dataclass
class DamageResult:
    disponible: bool
    move: str
    damage_min: Optional[int] = None
    damage_max: Optional[int] = None
    defender_max_hp: Optional[int] = None
    hits_to_ko_min: Optional[int] = None  # golpes para derribar (mejor caso atacante)
    hits_to_ko_max: Optional[int] = None  # peor caso atacante
    percent_min: Optional[float] = None
    percent_max: Optional[float] = None
    motivo: Optional[str] = None
    ref: Optional[dict[str, str]] = None  # fuente cuando haya motor

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SpeedQuery:
    mon_a: MonSpec
    mon_b: MonSpec
    move_a: Optional[str] = None  # para prioridad
    move_b: Optional[str] = None
    trick_room: bool = False


@dataclass
class SpeedResult:
    disponible: bool
    spe_a: Optional[int] = None
    spe_b: Optional[int] = None
    first: Optional[str] = None  # "a" | "b" | "tie" | None
    reason: Optional[str] = None  # speed puro, prioridad, item…
    motivo: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@runtime_checkable
class MotorCalculo(Protocol):
    """Lo que E2 (u otro adaptador) debe implementar."""

    def stats(self, mon: MonSpec) -> StatsResult: ...
    def damage(self, q: DamageQuery) -> DamageResult: ...
    def speed_order(self, q: SpeedQuery) -> SpeedResult: ...


class MotorSinDatos:
    """Stub por defecto: todo «sin datos» hasta conectar E2."""

    def __init__(self, motivo: str = "E2 aún no conectado; contrato ranker.motor_calculo/1"):
        self.motivo = motivo

    def stats(self, mon: MonSpec) -> StatsResult:
        return StatsResult(disponible=False, motivo=self.motivo)

    def damage(self, q: DamageQuery) -> DamageResult:
        return DamageResult(disponible=False, move=q.move, motivo=self.motivo)

    def speed_order(self, q: SpeedQuery) -> SpeedResult:
        return SpeedResult(disponible=False, motivo=self.motivo)


_motor: MotorCalculo = MotorSinDatos()


def get_motor() -> MotorCalculo:
    return _motor


def set_motor(motor: MotorCalculo) -> None:
    """El dueño/adaptador E2 registra aquí la implementación real."""
    global _motor
    _motor = motor


def hechos_para_set(entrada: dict[str, Any]) -> dict[str, Any]:
    """Resumen para Ranker: stats del set; daño/speed requieren rival (quedan sin datos)."""
    mon = MonSpec.from_entrada(entrada)
    m = get_motor()
    st = m.stats(mon)
    return {
        "contrato": CONTRATO_VERSION,
        "species": mon.species,
        "stats": st.to_dict(),
        "damage_vs_rivales": {"disponible": False, "motivo": "requiere rival concreto y motor E2"},
        "speed_vs_rivales": {"disponible": False, "motivo": "requiere rival concreto y motor E2"},
    }
