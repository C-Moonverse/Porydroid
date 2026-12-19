"""
Esquema v1 del resultado de Maestro-& (contrato M1, congelado).

Qué devuelve `evaluate_log` / `evaluate_sandboxed`:
  - éxito: un objeto con EXACTAMENTE los campos de CAMPOS_RESULTADO.
  - fallo: un objeto con EXACTAMENTE un campo, {"error": "<texto>"} (solo `evaluate_sandboxed`;
           `evaluate_log` lanza ValueError). Nunca hay un resultado a medias sin `parcial`.

`validar_resultado(obj)` devuelve la lista de problemas (vacía = válido). No lanza excepciones.
Ejemplo canónico: tests/fixtures/resultado_v1.json (generado desde tests/fixtures/log_ejemplo_v1.json).

Cambiar un campo, su tipo o una de las reglas de coherencia es un cambio de contrato (MAJOR);
añadir campos opcionales no lo es, pero este validador exige el conjunto exacto de campos para que
cualquier cambio se note en las pruebas.
"""
import math

ESQUEMA_VERSION = 1


def _es_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _es_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _es_txt(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


# campo -> (comprobación, descripción)
CAMPOS_DECISION = {
    "turno": (lambda v: _es_int(v) and v >= 1, "entero >= 1"),
    "elegida": (_es_txt, "texto no vacío"),
    "mejor": (_es_txt, "texto no vacío"),
    "precision": (lambda v: _es_num(v) and 0 <= v <= 100, "número en [0, 100]"),
    "valor_elegida": (lambda v: _es_num(v) and -1 <= v <= 1, "número en [-1, 1]"),
    "valor_mejor": (lambda v: _es_num(v) and -1 <= v <= 1, "número en [-1, 1]"),
}
CAMPOS_CLAVE = {**CAMPOS_DECISION, "motivo": (_es_txt, "texto no vacío")}
CAMPOS_RESULTADO = {
    "esquema": (lambda v: _es_int(v) and v == ESQUEMA_VERSION, f"entero == {ESQUEMA_VERSION}"),
    "perfil": (_es_txt, "texto no vacío"),
    "horizonte": (lambda v: _es_int(v) and 1 <= v <= 4, "entero entre 1 y 4 (rondas simuladas por acción)"),
    "precision_media": (lambda v: v is None or (_es_num(v) and 0 <= v <= 100), "null o número en [0, 100]"),
    "decisiones": (lambda v: _es_int(v) and v >= 0, "entero >= 0"),
    "turnos_totales": (lambda v: _es_int(v) and v >= 0, "entero >= 0"),
    "turnos_clave": (lambda v: isinstance(v, list), "lista"),
    "detalle": (lambda v: isinstance(v, list), "lista"),
    "nodos_usados": (lambda v: _es_int(v) and v >= 0, "entero >= 0"),
    "presupuesto_nodos": (lambda v: _es_int(v) and v >= 1, "entero >= 1"),
    "parcial": (lambda v: isinstance(v, bool), "booleano"),
    "alcance": (_es_txt, "texto no vacío"),
}


def _comprobar_campos(obj, campos: dict, ruta: str) -> list:
    if not isinstance(obj, dict):
        return [f"{ruta}: debe ser un objeto"]
    errs = []
    for faltan in sorted(set(campos) - set(obj)):
        errs.append(f"{ruta}: falta el campo {faltan!r}")
    for sobran in sorted(set(obj) - set(campos)):
        errs.append(f"{ruta}: campo no previsto {sobran!r}")
    for k, (ok, desc) in campos.items():
        if k in obj and not ok(obj[k]):
            errs.append(f"{ruta}.{k}: se espera {desc}, llegó {obj[k]!r}")
    return errs


def validar_resultado(r) -> list:
    """Problemas del objeto frente al esquema v1; lista vacía = válido."""
    if not isinstance(r, dict):
        return ["el resultado debe ser un objeto"]
    if "error" in r:
        if set(r) != {"error"} or not _es_txt(r["error"]):
            return ["una respuesta de error debe ser exactamente {\"error\": <texto no vacío>}"]
        return []
    errs = _comprobar_campos(r, CAMPOS_RESULTADO, "resultado")
    if errs:
        return errs   # sin estructura fiable no se comprueban las reglas de coherencia

    detalle, claves = r["detalle"], r["turnos_clave"]
    for i, d in enumerate(detalle):
        errs += _comprobar_campos(d, CAMPOS_DECISION, f"detalle[{i}]")
    for i, d in enumerate(claves):
        errs += _comprobar_campos(d, CAMPOS_CLAVE, f"turnos_clave[{i}]")
    if errs:
        return errs

    # coherencia entre campos
    if r["decisiones"] != len(detalle):
        errs.append(f"decisiones ({r['decisiones']}) != len(detalle) ({len(detalle)})")
    turnos = [d["turno"] for d in detalle]
    if turnos != sorted(set(turnos)):
        errs.append("detalle debe estar ordenado por turno, sin repetidos")
    for i, d in enumerate(detalle):
        if d["valor_mejor"] < d["valor_elegida"]:
            errs.append(f"detalle[{i}]: valor_mejor < valor_elegida (la mejor no puede valer menos que la elegida)")
    if detalle:
        media = sum(d["precision"] for d in detalle) / len(detalle)
        if r["precision_media"] is None or abs(r["precision_media"] - media) > 0.011:
            errs.append(f"precision_media ({r['precision_media']!r}) no coincide con la media del detalle ({media:.2f})")
    elif r["precision_media"] is not None:
        errs.append("precision_media debe ser null cuando no hay decisiones")
    if r["parcial"]:
        if r["decisiones"] >= r["turnos_totales"]:
            errs.append("un resultado parcial debe tener menos decisiones que turnos_totales")
    elif r["decisiones"] != r["turnos_totales"]:
        errs.append(f"un resultado no parcial debe cubrir todos los turnos ({r['decisiones']} de {r['turnos_totales']})")
    if r["nodos_usados"] > r["presupuesto_nodos"]:
        errs.append("nodos_usados supera presupuesto_nodos")
    por_turno = {d["turno"]: d for d in detalle}
    for i, k in enumerate(claves):
        base = {c: k[c] for c in CAMPOS_DECISION}
        if por_turno.get(k["turno"]) != base:
            errs.append(f"turnos_clave[{i}] no coincide con la decisión del turno {k['turno']} en detalle")
    if [k["turno"] for k in claves] != sorted({k["turno"] for k in claves}):
        errs.append("turnos_clave debe estar ordenado por turno, sin repetidos")
    return errs
