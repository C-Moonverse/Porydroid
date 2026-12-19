"""Pruebas del paquete de conocimiento (R5): validez, reproducibilidad y contraste con fuentes independientes."""
import copy
import json
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "porydroid"
sys.path.insert(0, str(R / "plugins" / "ranker")); sys.path.insert(0, str(R / "plugins" / "ranker" / "conocimiento")); sys.path.insert(0, str(R))
import base_conocimiento as K  # noqa: E402
import generar as G  # noqa: E402

TRE = R / "data" / "tre"
FALLOS = []
def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA ") + nombre + ("" if cond else f"  -> {detalle}"))
    if not cond: FALLOS.append(nombre)

p = K.cargar()
check("El paquete existe y es válido (valor, fuente, fecha, versión en cada entrada)", p is not None and K.validar(p) == [], K.validar(p)[:3] if p else "no existe")
check("Reproducible: regenerar desde los datos da el mismo paquete", G.generar() == p)
# Las fuentes se guardan como "porydroid/data/..." (kit de Ranker). Integrado en Porydroid, la raíz ya es porydroid/.
def _existe(rel):
    return (R / rel).exists() or (R / rel.replace("porydroid/", "", 1)).exists()
check("Todas las fuentes apuntan a archivos que existen en el kit", all(_existe(f["archivo"]) for f in p["fuentes"].values()), [f["archivo"] for f in p["fuentes"].values()])
check("Cada fuente declara que su fecha es de recepción", all("recepcion" in f["fecha_tipo"] for f in p["fuentes"].values()))

# --- ORDEN §0/§1: el paquete NO contiene datos de aventura (combates hard, entrenadores, jefes)
tipos = {e["tipo"] for e in p["entradas"]}
check("Sin entradas de amenazas hard (ORDEN §1)", "amenaza_hard" not in tipos and not K.entradas("amenaza_hard"), tipos)
check("Ninguna fuente es de aventura (trainers/jefes/corpus_threats)", not any(
    any(x in f["archivo"] for x in ("trainers_hard", "jefes_hard", "corpus_threats")) for f in p["fuentes"].values()), [f["archivo"] for f in p["fuentes"].values()])
check("base_conocimiento ya no expone amenazas_top", not hasattr(K, "amenazas_top"))

cm = json.loads((R / "data" / "tre_move_changes.json").read_text(encoding="utf-8"))
check("47 cambios de movimiento = archivo crudo", len(K.entradas("cambio_movimiento")) == len(cm) == 47)
g = K.entrada("cambio_movimiento:guillotina")
check("Guillotina: poder 170, precisión 90, tipo siniestro (valor del archivo)", g and (g["valor"]["power"], g["valor"]["accuracy"], g["valor"]["type_es"]) == (170, 90, "siniestro"), g)
inf = (TRE / "reconciliacion" / "INFORME.md").read_text(encoding="utf-8")
ma = K.entrada("cambio_stats:megaabsol")
check("3 cambios de stats; Mega Absol 65/150/90/135/90/115 como en INFORME.md",
      len(K.entradas("cambio_stats")) == 3 and ma and [ma["valor"]["base_stats"][k] for k in ("hp", "atk", "def", "spa", "spd", "spe")] == [65, 150, 90, 135, 90, 115] and "65/150/90/135/90/115" in inf, ma)

# --- Validador: no deja entrar entradas sin fuente o fecha
def con(mod):
    q = copy.deepcopy(p); mod(q["entradas"][0]); return K.validar(q)
check("Rechaza entrada sin fuente", any("fuente" in e for e in con(lambda e: e.pop("fuente"))))
check("Rechaza fuente que no está en `fuentes`", any("no está" in e for e in con(lambda e: e.update(fuente="inventada"))))
check("Rechaza entrada sin fecha", any("fecha" in e for e in con(lambda e: e.pop("fecha"))))
check("Rechaza fecha mal formada", any("fecha inválida" in e for e in con(lambda e: e.update(fecha="ayer"))))
check("Rechaza entrada sin valor", any("valor" in e for e in con(lambda e: e.update(valor={}))))
q = copy.deepcopy(p); q["entradas"].append(copy.deepcopy(q["entradas"][0]))
check("Rechaza ids repetidos", any("repetido" in e for e in K.validar(q)))
check("Entrada inexistente -> None (no se inventa)", K.entrada("cambio_movimiento:inexistente") is None)
check("El paquete no trae tiers ni bans", not {e["tipo"] for e in p["entradas"]} & {"tier", "ban"})

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
