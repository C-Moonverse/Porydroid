"""Ranker-X — explicaciones (R4). Reglas R-EXP-* y R-SUG-* en docs/ESQUEMA_EVALUACION.md.

`explicar(evaluacion)` arma un texto SOLO con lo que ya está en la evaluación
(afirmaciones y `datos` de cada criterio) y con la tabla de tipos. Cada línea lleva
`ref`; una línea sin `ref` no se emite (R-EXP-1). No habla de metagame (R-EXP-2).
"""
from __future__ import annotations

from typing import Any, Dict, List

from core.type_chart import TYPES, effectiveness

import evaluacion as E

NIVEL_TXT = {"ok": "sin problemas", "atencion": "con puntos a revisar",
             "problema": "con problemas", "sin_datos": "sin datos suficientes"}
ESTADO_TXT = {"ok": "correcto", "atencion": "a revisar", "problema": "problema", "sin_datos": "sin datos"}

# Regla que respalda el estado de cada criterio.
REGLA_CRITERIO = {
    "rol": "R-ROL-1", "defensa_tipos": "R-DEF-2", "ofensiva_coherencia": "R-OFE-2", "cobertura": "R-COB-2",
    "evs": "R-EVS-2", "tamano": "R-EQ-1", "roles": "R-EQ-2", "debilidades_compartidas": "R-EQ-5",
    "sin_resistencia": "R-EQ-6", "cobertura_equipo": "R-EQ-7", "amenazas_capacidad": "R-AME-2", "amenazas_metajuego": "R-AME-3", "velocidad": "R-VEL-1",
}
MAX_TIPOS_SUGERIDOS = 3


# ------------------------------------------------------------ sugerencias calculadas con la tabla de tipos

def tipos_para_cobertura(no_cubiertos: List[str], top: int = MAX_TIPOS_SUGERIDOS) -> List[tuple]:
    """R-SUG-1: tipos atacantes que golpean SE a más tipos de `no_cubiertos`. [(tipo, n)]."""
    pts = []
    for a in TYPES:
        n = sum(1 for d in no_cubiertos if effectiveness(a, d) >= 2)
        if n:
            pts.append((a, n))
    pts.sort(key=lambda x: -x[1])          # sort estable: empate -> orden de TYPES
    return pts[:top]


def tipos_que_resisten(atacante: str) -> List[tuple]:
    """R-SUG-2: tipos defensivos (únicos) que resisten o son inmunes a `atacante`; inmunes primero."""
    inm = [(d, True) for d in TYPES if effectiveness(atacante, d) == 0]
    res = [(d, False) for d in TYPES if 0 < effectiveness(atacante, d) < 1]
    return inm + res


def tipos_defensivos_para(sin_resistencia: List[str], top: int = MAX_TIPOS_SUGERIDOS) -> List[tuple]:
    """R-SUG-8: tipo defensivo que resiste/es inmune a más tipos de `sin_resistencia`. [(tipo, n)]."""
    pts = []
    for d in TYPES:
        n = sum(1 for a in sin_resistencia if effectiveness(a, d) < 1)
        if n:
            pts.append((d, n))
    pts.sort(key=lambda x: -x[1])
    return pts[:top]


# ------------------------------------------------------------ construcción

class _Texto:
    def __init__(self):
        self.lineas: List[Dict[str, Any]] = []
        self.descartadas = 0

    def add(self, seccion: str, texto: str, ref: Dict[str, str]):
        if not ref or not ref.get("fuente") or not ref.get("fecha"):
            self.descartadas += 1          # R-EXP-1
            return
        self.lineas.append({"seccion": seccion, "texto": texto, "ref": ref})


def _sugerencias(c: Dict[str, Any], objetivo: str) -> List[tuple]:
    """[(texto, ref)] para un criterio, calculadas desde c['datos'] y la tabla de tipos."""
    d, out = c.get("datos") or {}, []
    cid, est = c["id"], c["estado"]
    if est in ("ok", "sin_datos"):
        return out
    if cid in ("cobertura", "cobertura_equipo") and d.get("no_cubiertos"):
        sug = tipos_para_cobertura(d["no_cubiertos"])
        if sug:
            partes = ", ".join(f"{E.es(t)} (alcanza a {n} de los {len(d['no_cubiertos'])} tipos sin cobertura)" for t, n in sug)
            out.append((f"Para ampliar la cobertura, suma movimientos ofensivos de tipo: {partes}.", E._regla("R-SUG-1")))
    if cid == "defensa_tipos" and d.get("debilidades"):
        for a in sorted(d["debilidades"], key=lambda x: TYPES.index(x))[:MAX_TIPOS_SUGERIDOS]:
            r = tipos_que_resisten(a)
            lista = ", ".join(f"{E.es(t)}{' (inmune)' if inm else ''}" for t, inm in r)
            out.append((f"Para cubrir su debilidad a {E.es(a)}, acompáñalo con compañeros de tipo: {lista}.", E._regla("R-SUG-2")))
    if cid == "debilidades_compartidas":
        for a in d.get("problema", [])[:MAX_TIPOS_SUGERIDOS]:
            r = tipos_que_resisten(a)
            lista = ", ".join(f"{E.es(t)}{' (inmune)' if inm else ''}" for t, inm in r)
            out.append((f"Para cubrir la debilidad compartida a {E.es(a)}, añade un miembro de tipo: {lista}.", E._regla("R-SUG-2")))
    if cid == "sin_resistencia" and d.get("sin_resistencia"):
        sug = tipos_defensivos_para(d["sin_resistencia"])
        if sug:
            partes = ", ".join(f"{E.es(t)} (resiste {n} de los {len(d['sin_resistencia'])})" for t, n in sug)
            out.append((f"Para dar respuesta defensiva, añade un miembro de tipo: {partes}.", E._regla("R-SUG-8")))
    if cid == "amenazas_capacidad":
        sug = {"prioridad": "suma un movimiento de prioridad (p. ej. Golpe Bajo, Vel. Extrema) o un objeto como Banda Focus",
               "desgaste": "suma control de peligros (Despejar, Giro Rápido), recuperación o Botas Gruesas",
               "control_campo": "suma un setter de campo (clima o terreno) o Mofa",
               "tanque_recuperacion": "suma un movimiento de estado (Tóxico…), forzar cambio (Remolino, Cola Dragón) o Mofa"}
        for k in d.get("sin_respuesta", [])[:MAX_TIPOS_SUGERIDOS]:
            out.append((f"Sin respuesta a «{k.replace('_', ' ')}»: {sug.get(k, '')}.", E._regla("R-SUG-9")))
    if cid == "roles":
        nombres = d.get("nombres", {})
        rep = [nombres[k] for k in d.get("repetidos3", []) + d.get("repetidos2", [])]
        if rep:
            out.append((f"Cambia uno de los miembros de rol {', '.join(rep)} por un rol distinto.", E._regla("R-SUG-3")))
        if d.get("sin_bulk"):
            out.append(("Añade un miembro de rol Tank (físico, especial o mixto).", E._regla("R-SUG-4")))
        if d.get("desbalance"):
            falta = "especial" if d["desbalance"] == "physical" else "físico"
            out.append((f"Añade un atacante {falta} para equilibrar las categorías.", E._regla("R-SUG-5")))
    if cid == "evs" and d.get("faltante"):
        out.append((f"Sube los EVs de {d['faltante']} hasta al menos 100.", E._regla("R-SUG-6")))
    if cid == "ofensiva_coherencia":
        cat = "físicos" if d.get("principal") == "physical" else "especiales"
        if "sin_ofensivos" in d.get("razones", []):
            out.append(("Agrega al menos un movimiento ofensivo con poder.", E._regla("R-SUG-7")))
        if "categoria_menor" in d.get("razones", []):
            out.append((f"Usa movimientos {cat}, la categoría de su stat ofensivo principal.", E._regla("R-SUG-7")))
        if "naturaleza_reduce" in d.get("razones", []):
            out.append((f"Cambia a una naturaleza que no reduzca {E.STAT_ES[d['stat_principal']]}.", E._regla("R-SUG-7")))
    return out


def explicar(ev: Dict[str, Any]) -> Dict[str, Any]:
    """Explicación en español de una evaluación (individual o de equipo)."""
    T = _Texto()
    es_equipo = ev.get("objetivo") == "equipo"
    suj = ev.get("sujeto", {})
    fuente_suj = E._dato("sujeto", E.FUENTE_ENTRADA)
    if es_equipo:
        T.add("titulo", f"Evaluación del equipo ({suj.get('tamano', 0)} miembros): {', '.join(suj.get('especies', []))}.", fuente_suj)
    else:
        T.add("titulo", f"Evaluación de {suj.get('especie') or 'un Pokémon sin especie identificada'}.", fuente_suj)
    v = ev["veredicto"]
    T.add("veredicto", f"Veredicto: {NIVEL_TXT[v['nivel']]}. {v['resumen']}", E._regla("R-VER-1"))

    if es_equipo:
        for m, evm in zip(ev.get("miembros", []), ev.get("_evaluaciones_miembros", [])):
            if m.get("rol_nombre"):
                T.add("miembros", f"{m['especie']}: rol {m['rol_nombre']}.", E._regla("R-ROL-1"))
            else:
                T.add("miembros", f"{m['especie']}: sin datos para determinar su rol.", E._dato("falta:stats", E.FUENTE_ENTRADA))
            malos = [c["nombre"] for c in evm["criterios"] if c["estado"] == "problema"]
            if malos:
                T.add("miembros", f"{m['especie']} tiene problemas individuales en: {', '.join(malos)}.", E._regla("R-VER-1"))

    sugerencias = []
    for c in ev["criterios"]:
        regla = E._regla(REGLA_CRITERIO.get(c["id"], "R-VER-1"))
        ref = c["afirmaciones"][0]["ref"] if c["estado"] == "sin_datos" and c["afirmaciones"] else regla
        punt = f" ({c['puntuacion']}/10)" if c.get("puntuacion") is not None else ""
        if c["id"] == "rol":      # el rol es informativo: no tiene estado propio
            T.add(c["id"], f"{c['nombre']} (informativo).", regla)
        else:
            T.add(c["id"], f"{c['nombre']}: {ESTADO_TXT[c['estado']]}{punt}.", ref)
        for a in c["afirmaciones"]:
            T.add(c["id"], a["texto"], a["ref"])
        sugerencias += _sugerencias(c, ev.get("objetivo"))

    if sugerencias:
        T.add("recomendaciones", "Qué le falta o conviene mejorar:", E._regla("R-VER-1"))
        for texto, ref in sugerencias:
            T.add("recomendaciones", "• " + texto, ref)
    elif v["nivel"] == "ok":
        T.add("recomendaciones", "No hay mejoras que sugerir con los criterios evaluados.", E._regla("R-VER-1"))

    lim = [p for p in v.get("pendientes", []) if p in E.LIMITES_DECLARADOS]
    if lim:
        T.add("no_evaluado", "No se evaluó: " + "; ".join(lim) + ".", E._dato("limites_declarados", "plugins/ranker/evaluacion.py"))
    otros = [p for p in v.get("pendientes", []) if p not in E.LIMITES_DECLARADOS]
    for p in otros:
        T.add("no_evaluado", f"Pendiente: {p}.", E._dato("falta:datos", E.FUENTE_ENTRADA))

    texto = "\n".join(l["texto"] for l in T.lineas)
    return {"esquema": "ranker.explicacion/1", "objetivo": ev.get("objetivo"), "lineas": T.lineas,
            "texto": texto, "lineas_descartadas": T.descartadas}
