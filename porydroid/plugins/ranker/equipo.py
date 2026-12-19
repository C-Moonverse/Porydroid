"""Ranker-X — evaluación de equipo (R3). Reglas R-EQ-* en docs/ESQUEMA_EVALUACION.md.

Un equipo es una lista de sets (formato contrato). Los miembros se evalúan con
`evaluacion.evaluar_pokemon`; aquí se evalúa el conjunto. Sin datos no se inventa.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import spreads as _sp
from core.type_chart import TYPES, normalize_type

import evaluacion as E
import capacidades as C

_ORDEN = E._ORDEN
MAX_EQUIPO = 6


def _miembro(set_, dex, datos):
    ev = E.evaluar_pokemon(set_, dex, datos)
    st = E._stats(dex)
    ident = _sp.best_role_for_mon(dex) if st else None
    movs, _ = E._resolver_movs(set_, datos)
    # ORDEN §2.2: el rol sale de la función del set completo; si el set no da señales, rol de identidad (stats).
    rf = C.rol_por_funcion(set_, movs, dex) if st else None
    rol = {"id": rf["id"], "name": rf["nombre"]} if rf else ident
    return {
        "especie": (dex or {}).get("n") or set_.get("species") or "?",
        "dex": dex or {}, "movs": movs, "evaluacion": ev, "set": set_,
        "rol_funcional": rf, "rol_identidad": ident["id"] if ident else None,
        "rol_id": rol["id"] if rol else None, "rol_nombre": rol["name"] if rol else None,
        "principal": ("physical" if dex["a"] >= dex["sa"] else "special") if st else None,
        "tipos": [t for t in (normalize_type((dex or {}).get("t1")), normalize_type((dex or {}).get("t2"))) if t],
    }


def _sin(id_, nombre, falta):
    return E._sin_datos(id_, nombre, falta)


# ------------------------------------------------------------ criterios

def _c_tamano(n) -> Dict[str, Any]:
    if n == 0:
        return _sin("tamano", "Tamaño del equipo", "miembros del equipo")
    if n > MAX_EQUIPO:
        estado, punt = "problema", 0
    elif n == MAX_EQUIPO:
        estado, punt = "ok", 10
    else:
        estado, punt = "atencion", round(10 * n / MAX_EQUIPO)
    return E._criterio("tamano", "Tamaño del equipo", estado, punt,
                       [E._af(f"El equipo tiene {n} miembros de {MAX_EQUIPO} → estado {E.estado_es(estado)}.", E._regla("R-EQ-1"))],
                       {"n": n})


def _c_roles(ms) -> Dict[str, Any]:
    con_rol = [m for m in ms if m["rol_id"]]
    if not con_rol:
        return _sin("roles", "Roles", "stats base de los miembros")
    cuenta: Dict[str, List[str]] = {}
    for m in con_rol:
        cuenta.setdefault(m["rol_id"], []).append(m)
    nombres = {k: v[0]["rol_nombre"] for k, v in cuenta.items()}
    rep3 = sorted(k for k, v in cuenta.items() if len(v) >= 3)
    rep2 = sorted(k for k, v in cuenta.items() if len(v) == 2)
    af = [E._af("Roles del equipo: " + "; ".join(f"{nombres[k]} ×{len(v)}" for k, v in sorted(cuenta.items())) + ".",
                E._regla("R-ROL-1"))]
    estado = "ok"
    if rep3:
        estado = "problema"
        af.append(E._af("Rol repetido 3 o más veces: " + ", ".join(nombres[k] for k in rep3) + ".", E._regla("R-EQ-2")))
    if rep2:
        estado = max(estado, "atencion", key=_ORDEN.get)
        af.append(E._af("Rol repetido 2 veces: " + ", ".join(nombres[k] for k in rep2) + ".", E._regla("R-EQ-2")))
    ofens = [m for m in con_rol if m["rol_id"] in E.ROLES_OFENSIVOS or m["rol_id"] in C.ROLES_FUNC_OFENSIVOS]
    cats = {m["principal"] for m in ofens}
    desbalance = None
    if len(ofens) >= 3 and len(cats) == 1:
        desbalance = next(iter(cats))
        estado = max(estado, "atencion", key=_ORDEN.get)
        af.append(E._af(f"Los {len(ofens)} miembros ofensivos son todos {'físicos' if desbalance == 'physical' else 'especiales'}.",
                        E._regla("R-EQ-3")))
    sin_bulk = len(con_rol) == MAX_EQUIPO and not any(m["rol_id"] in E.ROLES_TANK or m["rol_id"] in C.ROLES_FUNC_TANK for m in con_rol)
    if sin_bulk:
        estado = max(estado, "atencion", key=_ORDEN.get)
        af.append(E._af("Equipo completo sin ningún miembro de rol Tank.", E._regla("R-EQ-4")))
    punt = max(0, 10 - 3 * len(rep3) - len(rep2) - (1 if desbalance else 0) - (1 if sin_bulk else 0))
    return E._criterio("roles", "Roles", estado, punt, af, {
        "repetidos3": rep3, "repetidos2": rep2, "desbalance": desbalance, "sin_bulk": sin_bulk,
        "cuenta": {k: len(v) for k, v in cuenta.items()}, "nombres": nombres})


def _tabla_defensiva(ms):
    tabla = {a: {"debiles": [], "resisten": []} for a in TYPES}
    for m in ms:
        mult = E.defensa_tipos(*(m["tipos"] + [None])[:2])
        for a, v in mult.items():
            if v >= 2:
                tabla[a]["debiles"].append(m["especie"])
            elif v < 1:
                tabla[a]["resisten"].append(m["especie"])
    return tabla


def _c_debilidades(ms_tipos, tabla) -> Dict[str, Any]:
    if not ms_tipos:
        return _sin("debilidades_compartidas", "Debilidades compartidas", "tipos de los miembros")
    prob = [a for a in TYPES if len(tabla[a]["debiles"]) >= 3
            or (len(tabla[a]["debiles"]) >= 2 and not tabla[a]["resisten"])]
    aten = [a for a in TYPES if a not in prob and len(tabla[a]["debiles"]) >= 2]
    estado = "problema" if prob else ("atencion" if aten else "ok")
    af = []
    for a in prob + aten:
        d, r = tabla[a]["debiles"], tabla[a]["resisten"]
        af.append(E._af(f"{E.es(a)}: miembros débiles: {len(d)} ({', '.join(d)}); miembros que lo resisten: {len(r)}.",
                        E._dato(f"tipos:{a}", E.FUENTE_TIPOS)))
    if not af:
        af.append(E._af("Ningún tipo golpea súper eficaz a 2 o más miembros.", E._regla("R-EQ-5")))
    else:
        af.append(E._af(f"{len(prob)} tipos problemáticos y {len(aten)} a vigilar → estado {E.estado_es(estado)}.", E._regla("R-EQ-5")))
    punt = max(0, 10 - 3 * len(prob) - len(aten))
    return E._criterio("debilidades_compartidas", "Debilidades compartidas", estado, punt, af,
                       {"problema": prob, "atencion": aten,
                        "por_tipo": {a: {"debiles": len(tabla[a]["debiles"]), "resisten": len(tabla[a]["resisten"])} for a in TYPES}})


def _c_sin_resistencia(ms_tipos, tabla) -> Dict[str, Any]:
    if not ms_tipos:
        return _sin("sin_resistencia", "Respuesta defensiva", "tipos de los miembros")
    sin = [a for a in TYPES if not tabla[a]["resisten"]]
    estado = "ok" if len(sin) <= 2 else ("atencion" if len(sin) <= 5 else "problema")
    af = [E._af(f"Ningún miembro resiste ni es inmune a {len(sin)} tipos: {E.lista_es(sin)} → estado {E.estado_es(estado)}.",
                E._regla("R-EQ-6"))]
    return E._criterio("sin_resistencia", "Respuesta defensiva", estado, max(0, 10 - len(sin)), af, {"sin_resistencia": sin})


def _c_cobertura_equipo(ms) -> Dict[str, Any]:
    con = [m for m in ms if m["movs"]]
    if not con:
        return _sin("cobertura_equipo", "Cobertura ofensiva del equipo", "datos de movimientos")
    cub = set()
    for m in con:
        cub |= set(E.cobertura_set(m["movs"])["cubiertos"])
    cubiertos = [t for t in TYPES if t in cub]
    no_cub = [t for t in TYPES if t not in cub]
    n = len(cubiertos)
    estado = "ok" if n >= 14 else ("atencion" if n >= 10 else "problema")
    af = [E._af(f"Entre todos los movimientos, el equipo golpea súper eficaz a {n} de {len(TYPES)} tipos.", E._regla("R-EQ-7")),
          E._af(f"Sin súper eficaz contra: {E.lista_es(no_cub)} → estado {E.estado_es(estado)}.", E._regla("R-EQ-7"))]
    if len(con) < len(ms):
        af.append(E._af(f"Solo se consideraron {len(con)} de {len(ms)} miembros: el resto no tiene datos de movimientos.",
                        E._dato("falta:movimientos", E.FUENTE_ENTRADA)))
    return E._criterio("cobertura_equipo", "Cobertura ofensiva del equipo", estado, round(10 * n / len(TYPES)), af,
                       {"cubiertos": cubiertos, "no_cubiertos": no_cub})


def _c_amenazas_capacidad(ms, rivales=None) -> Dict[str, Any]:
    """R-AME-1/2: respuesta del equipo a amenazas por CAPACIDAD (ORDEN §2.3). Sin datos de aventura.

    Arquetipos: prioridad que deja a 1 PS, desgaste, control de campo, tanque con recuperación.
    La respuesta se calcula solo con movimientos, habilidades y objetos del propio equipo.
    `rivales` (opcional): [{species, form, moves?}] rivales concretos aportados por el llamante.
    """
    if not any(m["movs"] for m in ms):
        return _sin("amenazas_capacidad", "Amenazas por capacidad", "datos de movimientos")
    resp = C.respuestas_equipo(ms)
    af, sin_resp = [], []
    for k, desc in C.ARQUETIPOS.items():
        quien = resp[k]
        if not quien:
            sin_resp.append(k)
        af.append(E._af(f"{desc}: " + (f"el equipo tiene respuesta ({', '.join(quien)})." if quien else "el equipo no tiene respuesta clara."),
                        E._ref("regla", "R-AME-1", E.VERSION_REGLAS)))
    filas = []
    for r in (rivales or []):
        cap = C.capacidades_especie(r.get("species", ""), r.get("form", ""), r.get("moves"))
        if not cap["encontrada"]:
            af.append(E._af(f"{r.get('species')}: no existe en los datos TRE, no se evalúa.", E._dato("falta:especie", E.FUENTE_ENTRADA)))
            continue
        txt = "; ".join(f"{c['capacidad']}: {c['detalle']}" for c in cap["capacidades"]) or "sin capacidades relevantes detectadas"
        af.append(E._af(f"Rival {cap['especie']}: {txt}.", E._ref("dato", f"capacidades:{cap['especie']}", C.FUENTE_POOL + " + " + C.FUENTE_MOVES, C.FECHA)))
        filas.append({"especie": cap["especie"], "capacidades": [c["capacidad"] for c in cap["capacidades"]],
                      "sin_respuesta": [c["capacidad"] for c in cap["capacidades"] if c["capacidad"] in sin_resp]})
    n = len(sin_resp)
    estado = "ok" if n == 0 else ("atencion" if n <= 2 else "problema")
    af.append(E._af(f"{n} de {len(C.ARQUETIPOS)} arquetipos sin respuesta"
                    f"{': ' + ', '.join(C.ARQUETIPOS[k].split(' (')[0].lower() for k in sin_resp) if sin_resp else ''}"
                    f" → estado {E.estado_es(estado)}.", E._regla("R-AME-2")))
    return E._criterio("amenazas_capacidad", "Amenazas por capacidad", estado, max(0, round(10 - 2.5 * n)), af,
                       {"respuestas": resp, "sin_respuesta": sin_resp, "rivales": filas})


def _c_amenazas_metajuego() -> Dict[str, Any]:
    """R-AME-3: amenazas del metajuego competitivo. Sin fuente competitiva para TRE → sin datos (ORDEN §2.4)."""
    return E._criterio("amenazas_metajuego", "Amenazas del metajuego", "sin_datos", None, [E._af(
        "No evaluable: no hay fuente competitiva de metajuego para TRE (decisión pendiente del dueño, ORDEN §2.4). "
        "No se rellena con datos de aventura.", E._ref("regla", "R-AME-3", E.VERSION_REGLAS))])


# ------------------------------------------------------------ API

def evaluar_equipo(sets: List[dict], datos=None, dex_list: Optional[List[dict]] = None, rivales: Optional[List[dict]] = None) -> Dict[str, Any]:
    """Evalúa un equipo. `dex_list` (opcional) da la ficha de cada set; si no, se resuelve con datos TRE."""
    datos = datos or E.DatosVacios()
    if dex_list is None:
        import datos_tre
        if isinstance(datos, E.DatosVacios):
            datos = datos_tre.DatosTRE()
        dex_list = [datos_tre.dex_de_especie(s.get("species", ""), s.get("form", "")) or {} for s in sets]
    ms = [_miembro(s, d, datos) for s, d in zip(sets, dex_list)]
    ms_tipos = [m for m in ms if m["tipos"]]
    tabla = _tabla_defensiva(ms_tipos) if ms_tipos else None
    criterios = [
        _c_tamano(len(sets)),
        _c_roles(ms),
        _c_debilidades(ms_tipos, tabla),
        _c_sin_resistencia(ms_tipos, tabla),
        _c_cobertura_equipo(ms),
        _c_amenazas_capacidad(ms, rivales),
        _c_amenazas_metajuego(),
    ]
    con_datos = [c for c in criterios if c["estado"] in _ORDEN]
    nivel = max((c["estado"] for c in con_datos), key=_ORDEN.get) if con_datos else "sin_datos"
    prob = [c["nombre"] for c in criterios if c["estado"] == "problema"]
    aten = [c["nombre"] for c in criterios if c["estado"] == "atencion"]
    resumen = {"problema": f"Problemas en: {', '.join(prob)}.", "atencion": f"Puntos a revisar: {', '.join(aten)}.",
               "ok": "Sin problemas en los criterios evaluados.", "sin_datos": "No hay datos suficientes para evaluar."}[nivel]
    pend = [f"criterio sin datos: {c['id']}" for c in criterios if c["estado"] == "sin_datos"]
    pend += [f"miembro sin datos de especie: {m['especie']}" for m in ms if not m["tipos"] or not m["rol_id"]]
    pend += E.LIMITES_DECLARADOS
    return {
        "esquema": E.ESQUEMA, "objetivo": "equipo",
        "sujeto": {"tamano": len(sets), "especies": [m["especie"] for m in ms]},
        "miembros": [{"especie": m["especie"], "rol": m["rol_id"], "rol_nombre": m["rol_nombre"],
                      "nivel": m["evaluacion"]["veredicto"]["nivel"]} for m in ms],
        "criterios": criterios,
        "veredicto": {"nivel": nivel, "resumen": resumen, "pendientes": pend,
                      "miembros_con_problemas": [m["especie"] for m in ms if m["evaluacion"]["veredicto"]["nivel"] == "problema"]},
        "conocimiento_usado": sorted({a["ref"]["id"] for c in criterios for a in c["afirmaciones"] if a["ref"]["tipo"] == "conocimiento"}),
        "_evaluaciones_miembros": [m["evaluacion"] for m in ms],
    }
