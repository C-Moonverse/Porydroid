"""Genera paquete.json del conocimiento de Ranker-X a partir de los datos TRE del kit.

Reproducible: mismo dato de entrada -> mismo paquete. Cada entrada: id, tipo, valor, fuente, fecha, version.
`fecha` es la fecha de RECEPCIÓN del dato (2026-12-10): los archivos no traen la fecha en que la Guía los publicó,
y no se inventa. Ver `fecha_tipo` de cada fuente.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

# Busca la raíz de datos: funciona tanto en el kit de Ranker (RAIZ/porydroid/data)
# como integrado en Porydroid (RAIZ/data).
_CAND = Path(__file__).resolve().parents[3]
RAIZ = _CAND if (_CAND / "data" / "tre").exists() else _CAND / "porydroid"
TRE = RAIZ / "data" / "tre"
SALIDA = Path(__file__).resolve().parent / "paquete.json"
VERSION = "0.2.0"   # 0.2.0 (2026-12-16): se quita `amenaza_hard` (aventura); Ranker es competitivo. Ver ORDEN_instancia_Ranker §1
FECHA_RECEPCION = "2026-12-10"


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


FUENTES = {
    "tre-move-changes": {
        "nombre": "Cambios de movimientos de Hackrom (tre_move_changes.json)",
        "archivo": "porydroid/data/tre_move_changes.json",
        "origen": "entregado por Porydroid; la procedencia exacta del archivo no viene en él",
    },
    "tre-stats-hackrom": {
        "nombre": "CAMBIOS_en_STATS (Hackrom), aplicados en la reconciliación de Porydroid",
        "archivo": "porydroid/data/tre/reconciliacion/stats_reconciliacion.json",
        "origen": "campo `fuente` de cada override en el archivo",
    },
}
for f in FUENTES.values():
    f["fecha_tipo"] = "recepcion (la fecha de publicación original no está en los datos)"


def generar():
    E = []
    def add(id_, tipo, valor, fuente):
        E.append({"id": id_, "tipo": tipo, "valor": valor, "fuente": fuente, "fecha": FECHA_RECEPCION, "version": VERSION})

    for nombre, ch in _json(RAIZ / "data" / "tre_move_changes.json").items():
        add(f"cambio_movimiento:{norm(nombre)}", "cambio_movimiento", {"movimiento": nombre, **ch}, "tre-move-changes")
    for forma, ov in _json(TRE / "reconciliacion" / "stats_reconciliacion.json")["overrides_doc"].items():
        add(f"cambio_stats:{norm(forma)}", "cambio_stats", {"forma": forma, "base_stats": ov["valores"], "tre_crudo": ov["tre_crudo"]},
            "tre-stats-hackrom")
    E.sort(key=lambda e: e["id"])
    return {"version": VERSION, "fecha": FECHA_RECEPCION, "fuentes": FUENTES, "entradas": E}


if __name__ == "__main__":
    p = generar()
    SALIDA.write_text(json.dumps(p, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"paquete.json: {len(p['entradas'])} entradas")
