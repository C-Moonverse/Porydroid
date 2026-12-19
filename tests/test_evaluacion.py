"""Pruebas de la evaluación individual (R2). Valores calculados a mano con la tabla de tipos."""
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "porydroid"
sys.path.insert(0, str(R / "plugins" / "ranker")); sys.path.insert(0, str(R))
import evaluacion as E  # noqa: E402

MOVS = {
    "Lanzallamas": {"type": "Fire", "category": "special", "power": 90},
    "Surf": {"type": "Water", "category": "special", "power": 90},
    "Terremoto": {"type": "Ground", "category": "physical", "power": 100},
    "Golpe Roca": {"type": "Rock", "category": "physical", "power": 75},
    "Onda Certera": {"type": "Fighting", "category": "special", "power": 80},
    "Danza Espada": {"type": "Normal", "category": "status", "power": 0},
}
NAT = {"Firme": {"plus": "atk", "minus": "spa"}, "Modesta": {"plus": "spa", "minus": "atk"}}


class Datos:
    def move(self, n): return MOVS.get(n)
    def nature(self, n): return NAT.get(n)


def crit(ev, id_): return next(c for c in ev["criterios"] if c["id"] == id_)


FALLOS = []
def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA ") + nombre + ("" if cond else f"  -> {detalle}"))
    if not cond: FALLOS.append(nombre)


# --- Defensa por tipos (R-DEF-2 recalibrada 2026-12-15)
# Fire/Flying: débil Rock 4x, Water, Electric; inmune Ground; resiste 6
m = E.defensa_tipos("Fire", "Flying")
check("Fire/Flying: Rock 4x", m["Rock"] == 4.0, m["Rock"])
check("Fire/Flying: Ground inmune", m["Ground"] == 0.0)
check("Fire/Flying: Grass y Bug 0.25", m["Grass"] == 0.25 and m["Bug"] == 0.25)
ev = E.evaluar_pokemon({"moves": []}, {"n": "Charizard", "t1": "Fire", "t2": "Flying"})
c = crit(ev, "defensa_tipos")
# 2×2 + 1×4x → penalty 5.5; +6 res +1 imm → bonus ~2.3 → ~7, atención (ya no problema)
check("Fire/Flying: estado atencion, puntuación 7", (c["estado"], c["puntuacion"]) == ("atencion", 7), c)
check("Fire/Flying: texto cita 3 debilidades y 6 resistencias",
      "Agua, Eléctrico, Roca" in c["justificacion"] and "(4x: Roca)" in c["justificacion"], c["justificacion"])
check("Fire/Flying: resiste 6", "Resiste 6 tipos" in c["justificacion"], c["justificacion"])
c = crit(E.evaluar_pokemon({"moves": []}, {"t1": "Water"}), "defensa_tipos")
# 2 debilidades 2x, ~4 res → ~8, ok
check("Water: 2 debilidades -> ok, 8", (c["estado"], c["puntuacion"]) == ("ok", 8), c)
c = crit(E.evaluar_pokemon({"moves": []}, {"t1": "Normal"}), "defensa_tipos")
# 1 debilidad → ok por regla de ≤1 debilidad (score ~8-9)
check("Normal: 1 debilidad -> ok", c["estado"] == "ok" and c["puntuacion"] >= 8, c)
check("Defensa acepta tipos en español", E.defensa_tipos("Fuego", "Volador")["Rock"] == 4.0)
# Bicho/Acero (Scizor): 1 debilidad 4x, ~8 res, 1 imm → debe ser ok y alto
c = crit(E.evaluar_pokemon({"moves": []}, {"t1": "Bug", "t2": "Steel"}), "defensa_tipos")
check("Bug/Steel: ok y ≥ 8 (recalibración)", c["estado"] == "ok" and c["puntuacion"] >= 8, c)

# --- R-DEF-3: habilidades con efecto de tipo
# Garchomp + Levitate: pierde debilidad a Tierra... en realidad Garchomp es Dragón/Tierra,
# Levitate lo hace inmune a Tierra (que ya era inmunidad por tipo Tierra). Mejor: Rotom-like
# Pure Electric + Levitate → inmune a Tierra (que era debilidad)
c = crit(E.evaluar_pokemon({"moves": [], "ability": "Levitate"}, {"t1": "Electric"}), "defensa_tipos")
check("Electric + Levitate: inmune a Tierra y lo dice",
      "Ground" not in c["datos"]["debilidades"] and "Tierra" in c["justificacion"] and c["datos"].get("habilidad_aplicada"), c)
c = crit(E.evaluar_pokemon({"moves": [], "ability": "Levitación"}, {"t1": "Electric"}), "defensa_tipos")
check("Electric + Levitación (ES): misma inmunidad", c["datos"].get("habilidad_aplicada") and "Ground" not in c["datos"]["debilidades"], c)
c = crit(E.evaluar_pokemon({"moves": [], "ability": "Thick Fat"}, {"t1": "Water"}), "defensa_tipos")
check("Water + Thick Fat: aplica resistencia a Fuego/Hielo", c["datos"].get("habilidad_aplicada"), c)
c = crit(E.evaluar_pokemon({"moves": [], "ability": "Technician"}, {"t1": "Bug", "t2": "Steel"}), "defensa_tipos")
check("Bug/Steel + Technician: no modifica tipos (habilidad no de tipo)",
      not c["datos"].get("habilidad_aplicada"), c)
# pendientes ya no listan habilidades de tipo
ev = E.evaluar_pokemon({"moves": [], "ability": "Levitate"}, {"t1": "Electric"})
check("Pendientes no incluyen habilidades de tipo",
      not any("habilidad" in p.lower() for p in ev["veredicto"]["pendientes"]), ev["veredicto"]["pendientes"])

# --- Objeto (R-OBJ-1/2)
c = crit(E.evaluar_pokemon({"moves": [], "item": "Leftovers"},
                           {"t1": "Water", "h": 100, "a": 60, "d": 90, "sa": 70, "sd": 90, "s": 50}), "objeto")
check("Restos en perfil bulk: ok", c["estado"] == "ok" and c["datos"].get("catalogado"), c)
c = crit(E.evaluar_pokemon({
    "moves": [
        {"name": "Roost", "type": "Flying", "category": "status", "power": 0},
        {"name": "Toxic", "type": "Poison", "category": "status", "power": 0},
        {"name": "U-turn", "type": "Bug", "category": "physical", "power": 70},
    ],
    "item": "Choice Band",
}, {"t1": "Bug", "t2": "Steel", "h": 70, "a": 130, "d": 100, "sa": 55, "sd": 80, "s": 65}), "objeto")
check("Choice + 2 status: atencion", c["estado"] == "atencion", c)
c = crit(E.evaluar_pokemon({
    "moves": [{"name": "Toxic", "type": "Poison", "category": "status", "power": 0}],
    "item": "Assault Vest",
}, {"t1": "Normal", "h": 100, "a": 80, "d": 80, "sa": 80, "sd": 80, "s": 50}), "objeto")
check("Chaleco + status: atencion", c["estado"] == "atencion", c)
c = crit(E.evaluar_pokemon({"moves": []}, {"t1": "Normal"}), "objeto")
check("Sin objeto: sin_datos", c["estado"] == "sin_datos", c)
ev = E.evaluar_pokemon({"moves": [], "item": "Leftovers"},
                      {"t1": "Water", "h": 100, "a": 60, "d": 90, "sa": 70, "sd": 90, "s": 50})
check("Pendientes no listan 'objetos no evaluados'",
      not any("objetos no evaluados" in p.lower() for p in ev["veredicto"]["pendientes"]),
      ev["veredicto"]["pendientes"])

# --- Utilidad / clima / estado (R-UTL / R-CLI)
c = crit(E.evaluar_pokemon({
    "moves": [
        {"name": "Stealth Rock", "type": "Rock", "category": "status", "power": 0},
        {"name": "Roost", "type": "Flying", "category": "status", "power": 0},
        {"name": "U-turn", "type": "Bug", "category": "physical", "power": 70},
        {"name": "Toxic", "type": "Poison", "category": "status", "power": 0},
    ],
}, {"t1": "Bug", "t2": "Steel", "h": 70, "a": 130, "d": 100, "sa": 55, "sd": 80, "s": 65}), "utilidad")
check("Hazards+recovery+status: ok alto", c["estado"] == "ok" and c["puntuacion"] >= 8
      and "hazard" in c["datos"]["categorias"] and "recovery" in c["datos"]["categorias"], c)
c = crit(E.evaluar_pokemon({
    "moves": [{"name": "Earthquake", "type": "Ground", "category": "physical", "power": 100}],
    "ability": "Drought",
}, {"t1": "Fire", "h": 80, "a": 100, "d": 80, "sa": 100, "sd": 80, "s": 80}), "utilidad")
check("Drought detecta clima por habilidad", c["datos"].get("clima_habilidad") == "sol", c)
c = crit(E.evaluar_pokemon({
    "moves": [
        {"name": "Rain Dance", "type": "Water", "category": "status", "power": 0},
        {"name": "Surf", "type": "Water", "category": "special", "power": 90},
    ],
}, {"t1": "Water", "h": 80, "a": 70, "d": 70, "sa": 100, "sd": 70, "s": 70}), "utilidad")
check("Rain Dance detecta clima por movimiento", "weather" in c["datos"]["categorias"], c)
ev = E.evaluar_pokemon({"moves": [{"name": "Earthquake", "type": "Ground", "category": "physical", "power": 100}]},
                       {"t1": "Ground", "h": 80, "a": 100, "d": 80, "sa": 60, "sd": 60, "s": 80})
check("Pendientes ya no listan clima/estado",
      not any("clima" in p.lower() or "estado no evaluad" in p.lower() for p in ev["veredicto"]["pendientes"]),
      ev["veredicto"]["pendientes"])

# --- Rol (glass cannon calculado: off 130, bulk 0.4*70+0.6*60=64, s=100)
dex_g = {"n": "X", "t1": "Normal", "h": 70, "a": 130, "d": 60, "sa": 60, "sd": 60, "s": 100}
ev = E.evaluar_pokemon({"moves": []}, dex_g)
check("Rol glass_cannon", ev["sujeto"]["rol"] == "glass_cannon", ev["sujeto"])

# --- Cobertura
def cob(nombres):
    return E.cobertura_set([{**MOVS[n], "name": n} for n in nombres])
check("Cobertura Ground = 5 tipos", sorted(cob(["Terremoto"])["cubiertos"]) == sorted(["Fire", "Electric", "Poison", "Rock", "Steel"]), cob(["Terremoto"]))
check("Cobertura Fire+Water = 7 tipos", len(cob(["Lanzallamas", "Surf"])["cubiertos"]) == 7, cob(["Lanzallamas", "Surf"]))
check("Movimiento de estado no cuenta", cob(["Danza Espada"])["cubiertos"] == [])
ev = E.evaluar_pokemon({"moves": ["Terremoto"]}, dex_g, Datos())
c = crit(ev, "cobertura")
check("Cobertura 5/18 -> atencion, puntuación 3", (c["estado"], c["puntuacion"]) == ("atencion", 3), c)
ev = E.evaluar_pokemon({"moves": ["Lanzallamas", "Surf"]}, dex_g, Datos())
c = crit(ev, "cobertura")
check("Cobertura 7/18 -> ok, puntuación 4", (c["estado"], c["puntuacion"]) == ("ok", 4), c)

# --- Coherencia ofensiva (a=130 vs sa=60: diferencia 70)
ev = E.evaluar_pokemon({"moves": ["Lanzallamas", "Surf", "Onda Certera", "Terremoto"]}, dex_g, Datos())
check("Mayoría especial con Atk alto -> problema", crit(ev, "ofensiva_coherencia")["estado"] == "problema")
ev = E.evaluar_pokemon({"moves": ["Terremoto", "Golpe Roca", "Lanzallamas"]}, dex_g, Datos())
check("Mayoría física con Atk alto -> ok", crit(ev, "ofensiva_coherencia")["estado"] == "ok")
ev = E.evaluar_pokemon({"moves": ["Terremoto", "Golpe Roca"], "nature": "Modesta"}, dex_g, Datos())
check("Naturaleza que baja Atk -> problema", crit(ev, "ofensiva_coherencia")["estado"] == "problema")
ev = E.evaluar_pokemon({"moves": ["Terremoto", "Golpe Roca"], "nature": "Firme"}, dex_g, Datos())
check("Naturaleza que sube Atk -> ok y lo dice", crit(ev, "ofensiva_coherencia")["estado"] == "ok"
      and "aumenta Atk" in crit(ev, "ofensiva_coherencia")["justificacion"])
ev = E.evaluar_pokemon({"moves": ["Danza Espada"]}, dex_g, Datos())
check("Sin movimientos ofensivos -> problema", crit(ev, "ofensiva_coherencia")["estado"] == "problema")

# --- EVs
ev = E.evaluar_pokemon({"moves": [], "evs": {"hp": 252, "atk": 252, "def": 100}}, dex_g)
check("EVs total 604 -> problema", crit(ev, "evs")["estado"] == "problema")
ev = E.evaluar_pokemon({"moves": [], "evs": {"hp": 252, "spe": 252}}, dex_g)
check("Glass cannon sin EVs en Atk -> atencion", crit(ev, "evs")["estado"] == "atencion", crit(ev, "evs"))
ev = E.evaluar_pokemon({"moves": [], "evs": {"atk": 252, "spe": 252, "hp": 6}}, dex_g)
check("Glass cannon 252 Atk -> ok", crit(ev, "evs")["estado"] == "ok")

# --- Sin datos: nunca se inventa
ev = E.evaluar_pokemon({"moves": ["Terremoto"]}, {"n": "Y"})
estados = {c["id"]: (c["estado"], c["puntuacion"]) for c in ev["criterios"]}
check("Sin stats ni tipos ni datos de movs: todo sin_datos", all(s == ("sin_datos", None) for s in estados.values()), estados)
check("Veredicto sin_datos", ev["veredicto"]["nivel"] == "sin_datos")
check("Pendientes listan criterios sin datos", any("cobertura" in p for p in ev["veredicto"]["pendientes"]))

# --- Veredicto: peor estado (Fire/Flying ya no es problema por defensa; usamos un caso peor)
# Ice puro tiene muchas debilidades → problema
ev = E.evaluar_pokemon({"moves": ["Terremoto"]}, {**dex_g, "t1": "Ice"}, Datos())
check("Veredicto refleja estado peor (Ice tiene muchas debilidades)",
      ev["veredicto"]["nivel"] in ("problema", "atencion"), ev["veredicto"])

# --- Trazabilidad: cada afirmación tiene ref completa y cada regla existe en el esquema
doc = (R / "plugins" / "ranker" / "docs" / "ESQUEMA_EVALUACION.md").read_text(encoding="utf-8")
reglas_doc = set(re.findall(r"`(R-[A-Z]+-\d)`", doc))
ev = E.evaluar_pokemon({"moves": ["Lanzallamas", "Terremoto"], "nature": "Firme",
                        "evs": {"atk": 252, "spe": 252, "hp": 6}},
                       {**dex_g, "t1": "Fire", "t2": "Flying"}, Datos())
afs = [a for c in ev["criterios"] for a in c["afirmaciones"]]
check("Hay afirmaciones que verificar", len(afs) >= 8, len(afs))
check("Toda afirmación con ref (tipo, fuente, fecha)",
      all(a["ref"]["tipo"] in ("dato", "regla") and a["ref"]["fuente"] and a["ref"]["fecha"] for a in afs))
check("Toda regla citada existe en el esquema",
      {a["ref"]["id"] for a in afs if a["ref"]["tipo"] == "regla"} <= reglas_doc,
      {a["ref"]["id"] for a in afs if a["ref"]["tipo"] == "regla"} - reglas_doc)
check("Justificación = texto de afirmaciones",
      all(c["justificacion"] == " ".join(a["texto"] for a in c["afirmaciones"]) for c in ev["criterios"]))
check("No usa conocimiento de metagame (paquete vacío)", ev["conocimiento_usado"] == [])

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
