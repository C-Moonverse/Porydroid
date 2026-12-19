"""
Medición de la precisión de Maestro-& sobre un conjunto de logs.

NO entrena pesos: mide cómo se distribuye la precisión de las decisiones y cuántas quedarían
marcadas como clave con cada umbral. Sirve para elegir umbrales con datos, no a ciegas.
Entrenar valores (pesos de la evaluación) requiere logs etiquetados por revisión humana o
validados contra la ROM; eso aún no existe.
"""
import json
import statistics
import sys
from pathlib import Path

from maestro_analysis import evaluate_log
from perfil import cargar

PERCENTILES = (10, 25, 50, 75, 90)


def medir(logs: list, perfil: str = "base", presupuesto_nodos: int = None) -> dict:
    """Distribución de la precisión con el PERFIL pedido (rango de valor, umbral y presupuesto incluidos).

    `parciales` cuenta las partidas cuyo análisis se quedó sin presupuesto: sus decisiones
    completas entran en la medición, pero conviene subir el presupuesto si no es 0.
    """
    cfg = cargar(perfil)
    presupuesto_nodos = presupuesto_nodos or cfg["presupuesto_nodos"]
    precisiones = []
    partidas = 0
    parciales = 0
    for log in logs:
        r = evaluate_log(log, presupuesto_nodos, perfil)
        partidas += 1
        parciales += 1 if r["parcial"] else 0
        precisiones += [d["precision"] for d in r["detalle"]]
    if not precisiones:
        return {"perfil": perfil, "partidas": partidas, "parciales": parciales, "decisiones": 0}
    cortes = statistics.quantiles(precisiones, n=100, method="inclusive") if len(precisiones) > 1 else [precisiones[0]] * 99
    por_percentil = {f"p{p}": round(cortes[p - 1], 2) for p in PERCENTILES}
    marcadas = sum(1 for x in precisiones if x < cfg["umbral_clave"])
    return {
        "perfil": perfil, "horizonte": cfg["horizonte"], "umbral": cfg["umbral_clave"], "partidas": partidas, "parciales": parciales,
        "decisiones": len(precisiones), "media": round(statistics.fmean(precisiones), 2),
        "percentiles": por_percentil, "marcadas_clave": marcadas,
        "fraccion_marcada": round(marcadas / len(precisiones), 3),
    }


if __name__ == "__main__":
    perfil = "base"
    args = sys.argv[1:]
    if args and args[0].startswith("--perfil="):
        perfil = args.pop(0).split("=", 1)[1]
    logs = [json.loads(Path(a).read_text(encoding="utf-8")) for a in args]
    print(json.dumps(medir(logs, perfil), ensure_ascii=False, indent=2))
