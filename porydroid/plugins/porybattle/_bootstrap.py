"""Localiza Porydroid (núcleo) sin rutas fijas.

Orden: PORYDROID_HOME → subcarpeta porydroid del workspace →
plugins/porybattle dentro de un árbol Porydroid.

Si no hay núcleo (paquete de integración suelto), no aborta el import:
el motor Python/ROM pueden cargarse; tre_store solo cuando exista.
"""
import os
import sys
from pathlib import Path


def porydroid_root() -> Path | None:
    env = os.environ.get("PORYDROID_HOME")
    if env and (Path(env) / "core" / "tre_store.py").exists():
        return Path(env)
    here = Path(__file__).resolve()
    for p in [here.parent, *here.parents]:
        if (p / "core" / "tre_store.py").exists():
            return p
        if (p / "porydroid" / "core" / "tre_store.py").exists():
            return p / "porydroid"
    return None


PORYDROID = porydroid_root()
if PORYDROID is not None and str(PORYDROID) not in sys.path:
    sys.path.insert(0, str(PORYDROID))
