"""
Plugin Maestro-& (paquete maestro, versión en VERSION).

Expone la API de análisis post-combate. No corre durante la batalla: se llama con un log.
  - evaluate_log(log, budget_nodes, perfil="base"): análisis en el proceso actual (lanza ValueError si la entrada no vale).
  - evaluate_sandboxed(log, budget_nodes, timeout_s, perfil="base"): análisis aislado (recomendado);
    devuelve {"error": ...} en vez de lanzar.
  - validar_resultado(obj): comprueba un resultado frente al esquema v1 (esquema.py).
  - perfil / calibrar: configuración y medición (ver perfil.py y calibrar.py).
"""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from maestro_analysis import evaluate_log, evaluate_sandboxed  # noqa: E402,F401
from esquema import validar_resultado  # noqa: E402,F401


def register(host):
    # Maestro-& no tiene lector en vivo: el análisis es post-combate.
    return None
