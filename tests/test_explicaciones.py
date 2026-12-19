"""Pruebas de las explicaciones (R4): trazabilidad, lenguaje, sin metagame y sugerencias calculadas a mano."""
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "porydroid"
sys.path.insert(0, str(R / "plugins" / "ranker")); sys.path.insert(0, str(R))
import evaluacion as E  # noqa: E402
import equipo as Q  # noqa: E402
import explicaciones as X  # noqa: E402

FALLOS = []
def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA ") + nombre + ("" if cond else f"  -> {detalle}"))
    if not cond: FALLOS.append(nombre)

doc = (R / "plugins" / "ranker" / "docs" / "ESQUEMA_EVALUACION.md").read_text(encoding="utf-8")
reglas_doc = set(re.findall(r"`(R-[A-Z]+-\d)`", doc))
PROHIBIDAS = re.compile(r"\b(tiers?|smogon|banead[oa]s?|bans?|metagame|popular(es)?|usad[oa]s?)\b", re.I)
TIPOS_EN = re.compile(r"\b(Fire|Water|Electric|Grass|Ice|Fighting|Poison|Ground|Flying|Psychic|Bug|Rock|Ghost|Dragon|Dark|Steel|Fairy)\b")

# ---- Sugerencias calculadas a mano (tabla de tipos)
# Tras solo Tierra, quedan sin cobertura 13 tipos. Hielo alcanza 4 (Planta, Tierra, Volador, Dragón);
# Fuego 3 (Planta, Hielo, Bicho) y Lucha 3 (Normal, Hielo, Siniestro) ganan el empate por orden de tabla.
sin_cub = [t for t in E.TYPES if t not in ("Fire", "Electric", "Poison", "Rock", "Steel")]
check("R-SUG-1: top 3 = Ice(4), Fire(3), Fighting(3)", X.tipos_para_cobertura(sin_cub) == [("Ice", 4), ("Fire", 3), ("Fighting", 3)], X.tipos_para_cobertura(sin_cub))
check("R-SUG-2: resisten Eléctrico = Ground(inm), Electric, Grass, Dragon",
      X.tipos_que_resisten("Electric") == [("Ground", True), ("Electric", False), ("Grass", False), ("Dragon", False)], X.tipos_que_resisten("Electric"))
check("R-SUG-2: resisten Roca = Fighting, Ground, Steel", X.tipos_que_resisten("Rock") == [("Fighting", False), ("Ground", False), ("Steel", False)])
# Sin resistencia: Dark, Dragon, Flying, Ground, Psychic, Rock -> Acero resiste 4; Lucha y Siniestro 2 (orden de tabla)
check("R-SUG-8: top 3 = Steel(4), Fighting(2), Dark(2)",
      X.tipos_defensivos_para(["Dark", "Dragon", "Flying", "Ground", "Psychic", "Rock"]) == [("Steel", 4), ("Fighting", 2), ("Dark", 2)],
      X.tipos_defensivos_para(["Dark", "Dragon", "Flying", "Ground", "Psychic", "Rock"]))

# ---- Explicación individual con datos reales
ev = E.evaluar_set({"species": "Charizard", "moves": ["Terremoto", "Lanzallamas"], "nature": "Modesta",
                    "evs": {"hp": 6, "atk": 0, "spa": 0, "spe": 252}})
x = X.explicar(ev)
check("Individual: ninguna línea descartada", x["lineas_descartadas"] == 0)
check("Individual: toda línea con ref (tipo, fuente, fecha)", len(x["lineas"]) >= 15 and all(
    l["ref"]["tipo"] in ("dato", "regla") and l["ref"]["fuente"] and l["ref"]["fecha"] for l in x["lineas"]), len(x["lineas"]))
check("Individual: toda regla citada existe en el esquema",
      {l["ref"]["id"] for l in x["lineas"] if l["ref"]["tipo"] == "regla"} <= reglas_doc,
      {l["ref"]["id"] for l in x["lineas"] if l["ref"]["tipo"] == "regla"} - reglas_doc)
check("Individual: texto en español (sin tipos en inglés)", not TIPOS_EN.search(x["texto"]), TIPOS_EN.search(x["texto"]))
check("Individual: sin lenguaje de metagame", not PROHIBIDAS.search(x["texto"]), PROHIBIDAS.search(x["texto"]))
check("Individual: recomienda cubrir la debilidad a Roca (Lucha, Tierra, Acero)",
      "debilidad a Roca, acompáñalo con compañeros de tipo: Lucha, Tierra, Acero." in x["texto"])
check("Individual: recomienda subir EVs de SpA", "Sube los EVs de SpA hasta al menos 100." in x["texto"])
check("Individual: texto = líneas unidas", x["texto"] == "\n".join(l["texto"] for l in x["lineas"]))

# Cada recomendación apunta a la regla que la origina
rec = [l for l in x["lineas"] if l["seccion"] == "recomendaciones" and l["texto"].startswith("•")]
check("Recomendaciones citan R-SUG-*", len(rec) >= 3 and all(l["ref"]["id"].startswith("R-SUG-") for l in rec), [l["ref"]["id"] for l in rec])

# ---- Un set sin problemas: no inventa recomendaciones
SANO = {"n": "S", "t1": "Normal", "h": 100, "a": 60, "d": 130, "sa": 50, "sd": 80, "s": 40}   # Normal: 1 debilidad; phys_tank
ev = E.evaluar_pokemon({"moves": ["Terremoto", "Lanzallamas", "Surf", "Onda Certera"], "evs": {"hp": 252, "def": 252}},
                       SANO, type("D", (), {"move": lambda s, n: {"Terremoto": {"type": "Ground", "category": "physical", "power": 100},
                                                                 "Lanzallamas": {"type": "Fire", "category": "special", "power": 90},
                                                                 "Surf": {"type": "Water", "category": "special", "power": 90},
                                                                 "Onda Certera": {"type": "Fighting", "category": "special", "power": 80}}.get(n),
                                          "nature": lambda s, n: None})())
x = X.explicar(ev)
check("Set correcto: veredicto atención/ok sin recomendaciones inventadas",
      ev["veredicto"]["nivel"] in ("ok", "atencion") and not any(l["texto"].startswith("•") and "debilidad" in l["texto"] for l in x["lineas"]), ev["veredicto"])

# ---- Explicación de equipo
nombres = ["Blastoise", "Vaporeon", "Feraligatr", "Arcanine", "Flareon", "Leafeon"]
eq = Q.evaluar_equipo([{"species": n, "moves": ["Terremoto"]} for n in nombres])
x = X.explicar(eq)
check("Equipo: refs de tipo dato/regla/conocimiento", {l["ref"]["tipo"] for l in x["lineas"]} <= {"dato", "regla", "conocimiento"})
check("Equipo: ninguna línea descartada y toda con ref", x["lineas_descartadas"] == 0 and all(l["ref"]["fuente"] and l["ref"]["fecha"] for l in x["lineas"]))
check("Equipo: toda regla citada existe en el esquema",
      {l["ref"]["id"] for l in x["lineas"] if l["ref"]["tipo"] == "regla"} <= reglas_doc,
      {l["ref"]["id"] for l in x["lineas"] if l["ref"]["tipo"] == "regla"} - reglas_doc)
check("Equipo: español y sin metagame", not TIPOS_EN.search(x["texto"]) and not PROHIBIDAS.search(x["texto"]))
check("Equipo: nombra la debilidad compartida a Eléctrico con sus 3 miembros",
      "Eléctrico: miembros débiles: 3 (Blastoise, Vaporeon, Feraligatr)" in x["texto"], x["texto"][:400])
check("Equipo: recomienda un tipo que resista Eléctrico (Tierra inmune primero)",
      "debilidad compartida a Eléctrico, añade un miembro de tipo: Tierra (inmune), Eléctrico, Planta, Dragón." in x["texto"])
check("Equipo: recomienda respuesta defensiva con Acero (resiste 6 de los 9)", "Acero (resiste 6 de los 9)" in x["texto"])
check("Equipo: recomienda cambiar el rol repetido", "Cambia uno de los miembros de rol Rompe-muros Físico" in x["texto"])
# R-SUG-9 (nuevo, ORDEN §2.3): sugerencia por arquetipo de capacidad sin respuesta
check("Equipo: sugiere respuesta a un arquetipo de capacidad sin respuesta (R-SUG-9)",
      "Sin respuesta a «" in x["texto"], [l["texto"] for l in x["lineas"] if "Sin respuesta" in l["texto"]])
check("Equipo: ninguna línea cita amenazas hard del paquete", not any(l["ref"]["id"].startswith("amenaza_hard") for l in x["lineas"]))
check("Equipo: lista cada miembro", all(f"{n}: rol" in x["texto"] for n in nombres))

# ---- Datos faltantes: se dice, no se inventa
ev = E.evaluar_set({"species": "Noexistemon", "moves": ["Terremoto"]})
x = X.explicar(ev)
check("Especie desconocida: explica que no hay datos", "sin datos" in x["texto"] and x["lineas_descartadas"] == 0 and
      all(l["ref"]["fuente"] for l in x["lineas"]), x["texto"][:300])
# La cobertura del movimiento conocido (Terremoto) sí se evalúa sin la especie; lo que depende de la especie, no.
recs = [l for l in x["lineas"] if l["seccion"] == "recomendaciones" and l["texto"].startswith("•")]
check("Especie desconocida: solo recomienda cobertura (R-SUG-1), nada que dependa de la especie",
      len(recs) == 1 and recs[0]["ref"]["id"] == "R-SUG-1", [l["texto"] for l in recs])
x = X.explicar(Q.evaluar_equipo([]))
check("Equipo vacío: explicación válida sin recomendaciones", x["lineas_descartadas"] == 0 and "sin datos" in x["texto"])

# ---- R-EXP-1: una línea sin ref no se emite
T = X._Texto(); T.add("s", "sin fuente", {}); T.add("s", "con fuente", E._regla("R-VER-1"))
check("R-EXP-1: línea sin ref se descarta y se cuenta", len(T.lineas) == 1 and T.descartadas == 1)

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
