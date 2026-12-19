"""Localiza Porydroid (núcleo) sin rutas fijas: variable PORYDROID_HOME, subcarpeta
'porydroid' de la raíz del workspace, o el propio Porydroid si este paquete está instalado
en porydroid/plugins/maestro."""
import os
import sys
from pathlib import Path


def porydroid_root() -> Path:
    env = os.environ.get("PORYDROID_HOME")
    if env and (Path(env) / "core" / "tre_store.py").exists():
        return Path(env)
    here = Path(__file__).resolve()
    for p in [here.parent, *here.parents]:
        if (p / "core" / "tre_store.py").exists():
            return p
        if (p / "porydroid" / "core" / "tre_store.py").exists():
            return p / "porydroid"
    raise RuntimeError("No encuentro Porydroid. Define PORYDROID_HOME o instala el paquete en porydroid/plugins/.")


PORYDROID = porydroid_root()
if str(PORYDROID) not in sys.path:
    sys.path.insert(0, str(PORYDROID))


def porybattle_dir() -> Path:
    """El motor PoryBattle: hermano de este paquete (workspace o plugins/)."""
    env = os.environ.get("PORYBATTLE_HOME")
    if env and (Path(env) / "porybattle_engine.py").exists():
        return Path(env)
    here = Path(__file__).resolve().parent
    cand = here.parent / "porybattle"
    if (cand / "porybattle_engine.py").exists():
        return cand
    raise RuntimeError("No encuentro PoryBattle. Define PORYBATTLE_HOME o instala ambos en porydroid/plugins/.")


PORYBATTLE = porybattle_dir()
if str(PORYBATTLE) not in sys.path:
    sys.path.insert(0, str(PORYBATTLE))
