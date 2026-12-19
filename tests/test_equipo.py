"""Pruebas de la evaluación de equipo (R3). Casos conocidos con valores calculados a mano."""
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "porydroid"
sys.path.insert(0, str(R / "plugins" / "ranker")); sys.path.insert(0, str(R))
import equipo as Q  # noqa: E402
import datos_tre as D  # noqa: E402

FALLOS = []
def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA ") + nombre + ("" if cond else f"  -> {detalle}"))
    if not cond: FALLOS.append(nombre)
def crit(ev, id_): return next(c for c in ev["criterios"] if c["id"] == id_)
def tipos(*ts): return {"n": "+".join(ts), "t1": ts[0], "t2": ts[1] if len(ts) > 1 else None}

MOVS = {
    "Terremoto": {"type": "Ground", "category": "physical", "power": 100},
    "Lanzallamas": {"type": "Fire", "category": "special", "power": 90},
    "Surf": {"type": "Water", "category": "special", "power": 90},
    "Onda Certera": {"type": "Fighting", "category": "special", "power": 80},
    "Rayo Hielo": {"type": "Ice", "category": "special", "power": 90},
    "Bola Sombra": {"type": "Ghost", "category": "special", "power": 80},
    "Pulso Dragón": {"type": "Dragon", "category": "special", "power": 85},
}
class Datos:
    def move(self, n): return MOVS.get(n)
    def nature(self, n): return None

# ---- Caso A: tipos (Water×3, Fire×2, Grass). Cálculo a mano en el PLAN de pruebas:
# Electric w3, Grass w3, Rock w2/r0 -> problema; Ground w2/r1, Water w2/r4 -> a vigilar.
A = [tipos("Water")] * 3 + [tipos("Fire")] * 2 + [tipos("Grass")]
ev = Q.evaluar_equipo([{"species": f"M{i}", "moves": []} for i in range(6)], dex_list=A)
c = crit(ev, "debilidades_compartidas")
check("A: tipos problemáticos = Electric, Grass, Rock", sorted(c["datos"]["problema"]) == ["Electric", "Grass", "Rock"], c["datos"]["problema"])
check("A: tipos a vigilar = Ground, Water", sorted(c["datos"]["atencion"]) == ["Ground", "Water"], c["datos"]["atencion"])
check("A: Electric 3 débiles y 1 resiste", c["datos"]["por_tipo"]["Electric"] == {"debiles": 3, "resisten": 1}, c["datos"]["por_tipo"]["Electric"])
check("A: Rock 2 débiles y 0 resisten", c["datos"]["por_tipo"]["Rock"] == {"debiles": 2, "resisten": 0})
check("A: estado problema, puntuación 0 (10-9-2 < 0)", (c["estado"], c["puntuacion"]) == ("problema", 0), c)
s = crit(ev, "sin_resistencia")
check("A: 9 tipos sin resistencia", sorted(s["datos"]["sin_resistencia"]) == sorted(["Normal", "Fighting", "Poison", "Flying", "Rock", "Psychic", "Ghost", "Dragon", "Dark"]), s["datos"])
check("A: sin_resistencia problema, puntuación 1", (s["estado"], s["puntuacion"]) == ("problema", 1), s)

# ---- Caso B: debilidades disjuntas (Normal, Water, Fire, Ghost, Dragon) -> ok; sin resistencia: Ground, Flying, Psychic, Rock, Dragon
B = [tipos("Normal"), tipos("Water"), tipos("Fire"), tipos("Ghost"), tipos("Dragon")]
ev = Q.evaluar_equipo([{"species": f"M{i}", "moves": []} for i in range(5)], dex_list=B)
c = crit(ev, "debilidades_compartidas")
check("B: sin debilidades compartidas -> ok, 10", (c["estado"], c["puntuacion"]) == ("ok", 10), c)
s = crit(ev, "sin_resistencia")
# Siniestro golpea súper eficaz a Fantasma: ningún miembro lo resiste (6 tipos -> problema, 10-6 = 4)
check("B: sin resistencia = Ground, Flying, Psychic, Rock, Dragon, Dark (problema, 4)",
      sorted(s["datos"]["sin_resistencia"]) == ["Dark", "Dragon", "Flying", "Ground", "Psychic", "Rock"] and (s["estado"], s["puntuacion"]) == ("problema", 4), s)
# B + Acero: Acero resiste Flying, Psychic, Rock, Dragon -> quedan Ground y Dark (2 -> ok, puntuación 8)
e = Q.evaluar_equipo([{"species": "x", "moves": []}] * 6, dex_list=B + [tipos("Steel")])
s = crit(e, "sin_resistencia")
check("B+Acero: sin resistencia = Dark, Ground (ok, 8)", sorted(s["datos"]["sin_resistencia"]) == ["Dark", "Ground"] and (s["estado"], s["puntuacion"]) == ("ok", 8), s)
# B + Hada: Hada resiste Dark (.5) y es inmune a Dragon -> quedan Flying, Ground, Psychic, Rock (4 -> atención, 6)
e = Q.evaluar_equipo([{"species": "x", "moves": []}] * 6, dex_list=B + [tipos("Fairy")])
s = crit(e, "sin_resistencia")
check("B+Hada: sin resistencia = Flying, Ground, Psychic, Rock (atención, 6)",
      sorted(s["datos"]["sin_resistencia"]) == ["Flying", "Ground", "Psychic", "Rock"] and (s["estado"], s["puntuacion"]) == ("atencion", 6), s)
check("B: 5 miembros -> tamaño atención, 8", (crit(ev, "tamano")["estado"], crit(ev, "tamano")["puntuacion"]) == ("atencion", 8))

# ---- Tamaño
for n, esp in ((6, ("ok", 10)), (7, ("problema", 0)), (1, ("atencion", 2))):
    e = Q.evaluar_equipo([{"species": "x", "moves": []}] * n, dex_list=[tipos("Normal")] * n)
    check(f"Tamaño {n}: {esp}", (crit(e, "tamano")["estado"], crit(e, "tamano")["puntuacion"]) == esp, crit(e, "tamano"))
e = Q.evaluar_equipo([])
check("Equipo vacío: todo sin_datos", e["veredicto"]["nivel"] == "sin_datos" and all(c["estado"] == "sin_datos" for c in e["criterios"]), e["veredicto"])

# ---- Roles (stats sintéticos; rol calculado a mano con los umbrales de spreads.best_role_for_mon)
GC = {"n": "GC", "t1": "Normal", "h": 70, "a": 130, "d": 60, "sa": 60, "sd": 60, "s": 100}      # glass_cannon (físico)
PT = {"n": "PT", "t1": "Normal", "h": 100, "a": 60, "d": 130, "sa": 50, "sd": 80, "s": 40}      # phys_tank
ST = {"n": "ST", "t1": "Normal", "h": 100, "a": 50, "d": 80, "sa": 60, "sd": 130, "s": 40}      # spec_tank
WB = {"n": "WB", "t1": "Normal", "h": 90, "a": 120, "d": 90, "sa": 50, "sd": 90, "s": 60}       # wallbreaker_phys
PV = {"n": "PV", "t1": "Normal", "h": 70, "a": 60, "d": 60, "sa": 50, "sd": 60, "s": 100}       # pivot
SS = {"n": "SS", "t1": "Normal", "h": 70, "a": 60, "d": 60, "sa": 105, "sd": 60, "s": 100}      # spec_sweep
sets6 = [{"species": "x", "moves": []}] * 6
e = Q.evaluar_equipo(sets6, dex_list=[GC, PT, ST, WB, PV, SS])
check("Roles de los miembros = esperados", [m["rol"] for m in e["miembros"]] ==
      ["glass_cannon", "phys_tank", "spec_tank", "wallbreaker_phys", "pivot", "spec_sweep"], [m["rol"] for m in e["miembros"]])
c = crit(e, "roles")
check("Equipo equilibrado: roles ok, 10", (c["estado"], c["puntuacion"]) == ("ok", 10), c)
e = Q.evaluar_equipo(sets6, dex_list=[GC, GC, GC, PT, ST, ST])
c = crit(e, "roles")
# 10 - 3 (GC×3) - 1 (ST×2) - 1 (los 3 ofensivos son físicos, R-EQ-3) = 5
check("GC×3 + ST×2: problema, puntuación 5", (c["estado"], c["puntuacion"]) == ("problema", 5), c)
e = Q.evaluar_equipo(sets6, dex_list=[GC, GC, PT, ST, PV, SS])
c = crit(e, "roles")
check("GC×2: atención, puntuación 9", (c["estado"], c["puntuacion"]) == ("atencion", 9), c)
e = Q.evaluar_equipo(sets6, dex_list=[GC, WB, PV, SS, GC, WB])
c = crit(e, "roles")
check("6 sin Tank: atención por R-EQ-4", c["datos"]["sin_bulk"] is True and c["estado"] == "atencion", c)
e = Q.evaluar_equipo([{"species": "x", "moves": []}] * 4, dex_list=[GC, WB, PT, ST])
check("Solo 2 ofensivos físicos: no hay desbalance (mínimo 3)", crit(e, "roles")["datos"]["desbalance"] is None)
e = Q.evaluar_equipo([{"species": "x", "moves": []}] * 5, dex_list=[GC, WB, GC, PT, ST])
check("3 ofensivos todos físicos: desbalance physical", crit(e, "roles")["datos"]["desbalance"] == "physical")

# ---- Cobertura del equipo (unión de tipos SE por miembro)
def eq(*movlists):
    s = [{"species": "x", "moves": ml} for ml in movlists]
    return Q.evaluar_equipo(s, datos=Datos(), dex_list=[tipos("Normal")] * len(s))
c = crit(eq(["Terremoto"], ["Lanzallamas", "Surf"]), "cobertura_equipo")
check("Cobertura 9/18 -> problema, 5", (len(c["datos"]["cubiertos"]), c["estado"], c["puntuacion"]) == (9, "problema", 5), c)
c = crit(eq(["Terremoto"], ["Lanzallamas", "Surf"], ["Onda Certera"]), "cobertura_equipo")
check("Cobertura 11/18 -> atención", (len(c["datos"]["cubiertos"]), c["estado"]) == (11, "atencion"), c["datos"])
c = crit(eq(["Terremoto"], ["Lanzallamas", "Surf"], ["Onda Certera"], ["Rayo Hielo"]), "cobertura_equipo")
check("Cobertura 13/18 -> atención", (len(c["datos"]["cubiertos"]), c["estado"]) == (13, "atencion"), c["datos"])
c = crit(eq(["Terremoto"], ["Lanzallamas", "Surf"], ["Onda Certera"], ["Rayo Hielo"], ["Bola Sombra"]), "cobertura_equipo")
check("Cobertura 15/18 -> ok, 8", (len(c["datos"]["cubiertos"]), c["estado"], c["puntuacion"]) == (15, "ok", 8), c)
c = crit(Q.evaluar_equipo([{"species": "x", "moves": ["Terremoto"]}], dex_list=[tipos("Normal")]), "cobertura_equipo")
check("Sin datos de movimientos -> sin_datos", c["estado"] == "sin_datos" and c["puntuacion"] is None)

# ---- Equipo real TRE (Blastoise, Vaporeon, Feraligatr / Arcanine, Flareon / Leafeon): mismo cálculo que el caso A
nombres = ["Blastoise", "Vaporeon", "Feraligatr", "Arcanine", "Flareon", "Leafeon"]
esperado = ["Agua"] * 3 + ["Fuego"] * 2 + ["Planta"]
check("Datos TRE: las 6 especies son monotipo esperado", [(D.dex_de_especie(n) or {}).get("t1") for n in nombres] == esperado and
      all((D.dex_de_especie(n) or {}).get("t2") is None for n in nombres))
ev = Q.evaluar_equipo([{"species": n, "moves": []} for n in nombres])
c = crit(ev, "debilidades_compartidas")
check("Real: mismos tipos problemáticos que el caso A", sorted(c["datos"]["problema"]) == ["Electric", "Grass", "Rock"], c["datos"])
check("Real: veredicto problema y miembros listados", ev["veredicto"]["nivel"] == "problema" and ev["sujeto"]["especies"] == nombres, ev["veredicto"])
ev = Q.evaluar_equipo([{"species": "Blastoise", "moves": []}, {"species": "Noexistemon", "moves": []}])
check("Miembro desconocido: se declara pendiente, no se inventa",
      any("Noexistemon" in p for p in ev["veredicto"]["pendientes"]) and "Noexistemon" in ev["sujeto"]["especies"], ev["veredicto"]["pendientes"])

# ---- Trazabilidad
import re
doc = (R / "plugins" / "ranker" / "docs" / "ESQUEMA_EVALUACION.md").read_text(encoding="utf-8")
reglas_doc = set(re.findall(r"`(R-[A-Z]+-\d)`", doc))
ev = Q.evaluar_equipo([{"species": "x", "moves": ["Terremoto"]}] * 6, datos=Datos(), dex_list=[GC, PT, ST, WB, PV, SS])
afs = [a for c in ev["criterios"] for a in c["afirmaciones"]]
check("Toda afirmación del equipo con ref completa", len(afs) >= 5 and all(a["ref"]["fuente"] and a["ref"]["fecha"] and a["ref"]["tipo"] in ("dato", "regla", "conocimiento") for a in afs), len(afs))
check("Toda regla citada existe en el esquema", {a["ref"]["id"] for a in afs if a["ref"]["tipo"] == "regla"} <= reglas_doc,
      {a["ref"]["id"] for a in afs if a["ref"]["tipo"] == "regla"} - reglas_doc)
import base_conocimiento as K  # noqa: E402
ids_pack = {e["id"]: e for e in K.cargar()["entradas"]}
refs_k = [a["ref"] for a in afs if a["ref"]["tipo"] == "conocimiento"]
check("Cada ref de conocimiento existe en el paquete con la misma fuente y fecha (ninguna hoy: sin amenazas hard)",
      all(r["id"] in ids_pack and ids_pack[r["id"]]["fuente"] == r["fuente"] and ids_pack[r["id"]]["fecha"] == r["fecha"] for r in refs_k), refs_k[:2])
check("conocimiento_usado = ids citados", ev["conocimiento_usado"] == sorted({r["id"] for r in refs_k}))


# ---- Amenazas por capacidad (ORDEN §2.3): respuesta calculada solo con los sets del propio equipo
def amen(*sets_, dex=None):
    s = [{"species": "x", "moves": ml} for ml in sets_]
    return crit(Q.evaluar_equipo(s, datos=Datos(), dex_list=dex or [tipos("Normal")] * len(s)), "amenazas_capacidad")
c = amen(["Terremoto"])
check("Capacidad: sin prioridad/desgaste/campo/estado -> 4 sin respuesta, problema, 0", (len(c["datos"]["sin_respuesta"]), c["estado"], c["puntuacion"]) == (4, "problema", 0), c["datos"]["sin_respuesta"])
c = Q.evaluar_equipo([{"species": "Garchomp", "moves": ["Terremoto"]}] * 1, datos=D.DatosTRE())
cc = crit(c, "amenazas_capacidad")
check("Capacidad: usa criterios por capacidad, no 'amenazas' de aventura", cc["id"] == "amenazas_capacidad" and "amenazas" not in {x["id"] for x in c["criterios"]})
cm_ = crit(c, "amenazas_metajuego")
check("Metajuego: sin_datos con la razón explícita (ORDEN §2.4)", cm_["estado"] == "sin_datos" and cm_["puntuacion"] is None and "fuente competitiva" in cm_["justificacion"], cm_["justificacion"])
import json as _j
check("Ninguna salida del equipo cita aventura (hard/entrenadores/jefes/corpus)", not any(w in _j.dumps(c, ensure_ascii=False).lower() for w in ("hard", "entrenador", "jefe", "corpus", "trainers")))
c = crit(Q.evaluar_equipo([{"species": n, "moves": []} for n in ["Blastoise", "Vaporeon"]]), "amenazas_capacidad")
check("Capacidad sin datos de movimientos -> sin_datos", c["estado"] == "sin_datos" and c["puntuacion"] is None)

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
