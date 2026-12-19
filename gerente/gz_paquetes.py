"""Gerente-Z — lectura y extracción segura de paquetes de plugin (.zip).
Formato: un zip con UNA carpeta raíz <id>/ que contiene plugin.json (y el resto del plugin)."""
import json
import os
import stat
import zipfile
from pathlib import PurePosixPath

from gz_manifiesto import validar_manifiesto

MAX_ARCHIVOS = 5000
MAX_BYTES = 200 * 1024 * 1024        # descomprimido
MAX_RATIO = 200                       # descomprimido / comprimido por archivo (anti bomba)


class PaqueteInvalido(Exception):
    def __init__(self, errores):
        self.errores = list(errores)
        super().__init__("; ".join(self.errores))


def _entradas(zf):
    errs, raiz = [], set()
    infos = zf.infolist()
    if not infos:
        return ["paquete vacío"], None
    if len(infos) > MAX_ARCHIVOS:
        errs.append(f"demasiados archivos ({len(infos)} > {MAX_ARCHIVOS})")
    total = 0
    for i in infos:
        n = i.filename.replace("\\", "/")
        p = PurePosixPath(n)
        if n.startswith("/") or (len(n) > 1 and n[1] == ":") or ".." in p.parts:
            errs.append(f"ruta peligrosa: {i.filename!r}"); continue
        if stat.S_ISLNK(i.external_attr >> 16):
            errs.append(f"enlace simbólico no permitido: {i.filename!r}"); continue
        if "__pycache__" in p.parts or n.startswith("__MACOSX/"):
            continue
        raiz.add(p.parts[0])
        total += i.file_size
        if i.compress_size and i.file_size / max(i.compress_size, 1) > MAX_RATIO and i.file_size > 1_000_000:
            errs.append(f"ratio de compresión sospechoso: {i.filename!r}")
    if total > MAX_BYTES:
        errs.append(f"tamaño descomprimido excesivo ({total} > {MAX_BYTES})")
    if len(raiz) != 1:
        errs.append(f"el paquete debe tener una única carpeta raíz, tiene {sorted(raiz)}")
        return errs, None
    return errs, next(iter(raiz))


def leer_paquete(ruta):
    """(manifiesto, raiz). Lanza PaqueteInvalido con todos los errores encontrados. No extrae nada."""
    try:
        zf = zipfile.ZipFile(ruta)
    except (zipfile.BadZipFile, OSError) as e:
        raise PaqueteInvalido([f"no es un zip legible: {e}"])
    with zf:
        errs, raiz = _entradas(zf)
        if raiz is None:
            raise PaqueteInvalido(errs)
        mf = f"{raiz}/plugin.json"
        try:
            m = json.loads(zf.read(mf).decode("utf-8"))
        except KeyError:
            raise PaqueteInvalido(errs + [f"falta {mf}"])
        except (ValueError, UnicodeDecodeError) as e:
            raise PaqueteInvalido(errs + [f"{mf} no es JSON válido: {e}"])
        errs += validar_manifiesto(m)
        if isinstance(m, dict):
            if m.get("id") != raiz:
                errs.append(f"la carpeta raíz {raiz!r} no coincide con el id {m.get('id')!r}")
            entry = m.get("entry", "plugin.py") if isinstance(m.get("entry", "plugin.py"), str) else "plugin.py"
            if f"{raiz}/{entry}" not in zf.namelist():
                errs.append(f"falta el punto de entrada {raiz}/{entry}")
        if errs:
            raise PaqueteInvalido(errs)
        return m, raiz


def extraer(ruta, destino_padre):
    """Extrae la carpeta raíz del paquete dentro de `destino_padre` (debe existir). Devuelve la ruta extraída.
    Verifica antes con leer_paquete; nunca escribe fuera de `destino_padre`."""
    m, raiz = leer_paquete(ruta)
    base = os.path.realpath(destino_padre)
    with zipfile.ZipFile(ruta) as zf:
        for i in zf.infolist():
            n = i.filename.replace("\\", "/")
            if "__pycache__" in n.split("/") or n.startswith("__MACOSX/"):
                continue
            objetivo = os.path.realpath(os.path.join(base, n))
            if os.path.commonpath([base, objetivo]) != base:
                raise PaqueteInvalido([f"ruta fuera del destino: {i.filename!r}"])
            if i.is_dir():
                os.makedirs(objetivo, exist_ok=True)
            else:
                os.makedirs(os.path.dirname(objetivo), exist_ok=True)
                with zf.open(i) as src, open(objetivo, "wb") as dst:
                    dst.write(src.read())
    return os.path.join(base, raiz), m
