"""
Instala los plugins PoryBattle y Maestro-& dentro de un Porydroid:
  porydroid/plugins/porybattle/  <- porybattle/
  porydroid/plugins/maestro/     <- maestro/
  porydroid/plugins/analisis/    <- analisis/   (cuando exista en el workspace)
  porydroid/plugins/ranker/      <- ranker/     (cuando exista en el workspace)
Uso: python3 integracion/instalar.py [ruta_porydroid]   (por defecto ../porydroid)
"""
import shutil
import sys
from pathlib import Path

WS = Path(__file__).resolve().parent.parent
DEST_DEF = WS / "porydroid"
EXCL = {"tests", "__pycache__"}


SISTEMA = ("gerente",)  # Gerente-Z es parte del sistema: se copia, no se instala como plugin de usuario


def instalar(porydroid: Path) -> list:
    plugins = porydroid / "plugins"
    instalados = []
    for pkg in SISTEMA:
        src = WS / pkg
        if src.exists():
            dst = plugins / pkg
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*EXCL))
            instalados.append(str(dst))
    for pkg in ("porybattle", "maestro", "analisis", "ranker"):
        src = WS / pkg
        if not src.exists():
            print("omitido (no está en este workspace):", pkg)
            continue
        dst = plugins / pkg
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*EXCL))
        instalados.append(str(dst))
    return instalados


if __name__ == "__main__":
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else DEST_DEF
    for d in instalar(destino):
        print("instalado:", d)
