"""
Perfiles de Maestro-&: parámetros de análisis configurables sin tocar el código.
Un perfil = config.json + las claves de perfiles/<nombre>.json (sobrescriben).

Los valores se validan al cargar: un perfil mal escrito falla con un error explícito
en lugar de producir un análisis sin sentido (p. ej. un rango de valor 0).
"""
import json
import math
import re
from pathlib import Path

DIR = Path(__file__).resolve().parent
CLAVES = {"valor_rango", "umbral_clave", "presupuesto_nodos", "timeout_s", "nice", "horizonte", "pesos"}
# criterios estratégicos que admite `pesos` (ver valoracion.py)
TERMINOS = ("vivos", "matchup", "velocidad", "reserva")
_NOMBRE = re.compile(r"[A-Za-z0-9_-]+")


def _es_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _es_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _pesos_ok(v) -> bool:
    """Objeto {criterio: peso}: criterios conocidos, pesos en [0, 1] y suma <= 1 (el resto es el peso de la vida)."""
    return (isinstance(v, dict) and set(v) <= set(TERMINOS)
            and all(_es_num(w) and 0 <= w <= 1 for w in v.values())
            and sum(v.values()) <= 1 + 1e-9)


# clave -> (comprobación, descripción del valor admitido)
_REGLAS = {
    "valor_rango": (lambda v: _es_num(v) and v > 0, "un número mayor que 0"),
    "umbral_clave": (lambda v: _es_num(v) and 0 <= v <= 100, "un número entre 0 y 100"),
    "presupuesto_nodos": (lambda v: _es_int(v) and v >= 1, "un entero mayor o igual que 1"),
    "timeout_s": (lambda v: _es_num(v) and v > 0, "un número mayor que 0"),
    "nice": (lambda v: _es_int(v) and 0 <= v <= 19, "un entero entre 0 y 19"),
    "horizonte": (lambda v: _es_int(v) and 1 <= v <= 4, "un entero entre 1 y 4 (rondas que se simulan por acción)"),
    "pesos": (_pesos_ok, f"un objeto con claves de {list(TERMINOS)}, pesos en [0, 1] y suma <= 1"),
}


def cargar(nombre: str = "base") -> dict:
    if not isinstance(nombre, str) or not _NOMBRE.fullmatch(nombre):
        raise ValueError(f"nombre de perfil no válido: {nombre!r}")
    cfg = json.loads((DIR / "config.json").read_text(encoding="utf-8"))
    f = DIR / "perfiles" / f"{nombre}.json"
    if not f.exists():
        raise ValueError(f"perfil desconocido: {nombre!r}")
    sobre = json.loads(f.read_text(encoding="utf-8")).get("sobre", {})
    if not isinstance(sobre, dict):
        raise ValueError(f"'sobre' del perfil {nombre!r} debe ser un objeto")
    desconocidas = set(sobre) - CLAVES
    if desconocidas:
        raise ValueError(f"claves no válidas en perfil {nombre!r}: {sorted(desconocidas)}")
    cfg.update(sobre)
    for clave, (ok, esperado) in _REGLAS.items():
        if clave not in cfg:
            raise ValueError(f"falta {clave!r} en la configuración del perfil {nombre!r}")
        if not ok(cfg[clave]):
            raise ValueError(f"valor no válido en perfil {nombre!r}: {clave}={cfg[clave]!r} (se espera {esperado})")
    return cfg


def listar() -> list:
    return sorted(p.stem for p in (DIR / "perfiles").glob("*.json"))
