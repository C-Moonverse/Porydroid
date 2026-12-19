"""R2 con datos TRE reales. Los esperados se calculan a mano con la tabla de tipos o se leen del JSON crudo."""
import json
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "porydroid"
sys.path.insert(0, str(R / "plugins" / "ranker")); sys.path.insert(0, str(R))
import evaluacion as E  # noqa: E402
import datos_tre as D  # noqa: E402

TRE = R / "data" / "tre"
FALLOS = []
def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA ") + nombre + ("" if cond else f"  -> {detalle}"))
    if not cond: FALLOS.append(nombre)
def crit(ev, id_): return next(c for c in ev["criterios"] if c["id"] == id_)

# --- Adaptador vs JSON crudo (lectura independiente de tre_store)
crudo = next(s for s in json.loads((TRE / "oleada1" / "species_tre.json").read_text(encoding="utf-8")) if s["name"] == "Charizard")
f0 = crudo["forms"][0]
dex = D.dex_de_especie("Charizard")
check("Charizard: stats del adaptador = JSON crudo",
      [dex[k] for k in ("h", "a", "d", "sa", "sd", "s")] == [f0["base_stats"][k] for k in ("hp", "atk", "def", "spa", "spd", "spe")], (dex, f0["base_stats"]))
check("Charizard: tipos = Fuego/Volador", (dex["t1"], dex["t2"]) == tuple(f0["types"]) == ("Fuego", "Volador"), (dex, f0["types"]))
nat_crudo = {n["name"]: n for n in json.loads((TRE / "oleada1" / "natures_tre.json").read_text(encoding="utf-8"))}
check("Naturaleza Modesta = JSON crudo", D.DatosTRE().nature("Modesta") == {"plus": nat_crudo["Modesta"]["plus"], "minus": nat_crudo["Modesta"]["minus"]})
check("Movimiento Terremoto: Tierra/physical/100", (lambda m: (m["type"], m["category"], m["power"]))(D.DatosTRE().move("Terremoto")) == ("Tierra", "physical", 100))
check("Especie inexistente -> None", D.dex_de_especie("Noexistemon") is None)

# --- Set real completo (cálculo a mano en comentarios)
SET = {"species": "Charizard", "moves": ["Lanzallamas", "Tajo Aéreo", "Pulso Dragón", "Onda Certera"],
       "nature": "Modesta", "evs": {"hp": 6, "spa": 252, "spe": 252}}
ev = E.evaluar_set(SET)
check("Rol real = spec_sweep (SpA 109, Spe 100)", ev["sujeto"]["rol"] == "spec_sweep", ev["sujeto"])
c = crit(ev, "defensa_tipos")
# Fire/Flying recalibrado: ~7, atención (ya no problema automático por 4x)
check("Defensa Charizard: atencion, 7", (c["estado"], c["puntuacion"]) == ("atencion", 7), c)
# Fuego(Grass,Ice,Bug,Steel) + Volador(Grass,Fighting,Bug) + Dragón(Dragon) + Lucha(Normal,Ice,Rock,Dark,Steel)
esperado = {"Grass", "Ice", "Bug", "Steel", "Fighting", "Dragon", "Normal", "Rock", "Dark"}
cob = crit(ev, "cobertura")
check("Cobertura = 9 tipos calculados a mano", set(E.cobertura_set([D.DatosTRE().move(n) for n in SET["moves"]])["cubiertos"]) == esperado)
check("Cobertura: ok, puntuación 5", (cob["estado"], cob["puntuacion"]) == ("ok", 5), cob)
o = crit(ev, "ofensiva_coherencia")
check("Ofensiva: ok y naturaleza favorable", o["estado"] == "ok" and "aumenta SpA" in o["justificacion"], o)
check("EVs: ok (510, 252 en SpA)", crit(ev, "evs")["estado"] == "ok")
check("Veredicto = atencion (defensa ya no es problema automático)", ev["veredicto"]["nivel"] == "atencion")

# --- Otras especies reales con cálculo a mano
c = crit(E.evaluar_set({"species": "Vaporeon", "moves": []}), "defensa_tipos")
check("Vaporeon (Agua): 2 debilidades -> ok, 8", (c["estado"], c["puntuacion"]) == ("ok", 8), c)
c = crit(E.evaluar_set({"species": "Garchomp", "moves": []}), "defensa_tipos")
# Dragón/Tierra: Hielo 4x, Dragón 2x, Hada 2x; inmune a Eléctrico
# n2=2, n4=1 → pen 5.5; res~4 + imm 1 → bonus ~1.8 → ~6, atención
check("Garchomp: 3 debilidades con 4x Hielo -> atencion y cita 4x/inmunidad",
      c["estado"] == "atencion" and c["puntuacion"] >= 5
      and "4x: Hielo" in c["justificacion"] and "inmune a Eléctrico" in c["justificacion"], c)
# Bicho/Acero (Scizor): debe salir ok y alto tras la recalibración
c = crit(E.evaluar_set({"species": "Scizor", "moves": []}), "defensa_tipos")
check("Scizor (Bicho/Acero): ok y ≥ 8", c["estado"] == "ok" and c["puntuacion"] >= 8, c)

# --- Datos faltantes: no se inventa
ev = E.evaluar_set({"species": "Charizard", "moves": ["Lanzallamas", "MovimientoFalso"]})
check("Movimiento desconocido listado como sin datos", "MovimientoFalso" in crit(ev, "cobertura")["justificacion"]
      and crit(ev, "cobertura")["estado"] in ("ok", "atencion", "problema"))
ev = E.evaluar_set({"species": "Noexistemon", "moves": ["Terremoto"]})
check("Especie desconocida: defensa y rol sin_datos", crit(ev, "defensa_tipos")["estado"] == "sin_datos" and crit(ev, "rol")["estado"] == "sin_datos")

# --- Trazabilidad con datos reales
doc = (R / "plugins" / "ranker" / "docs" / "ESQUEMA_EVALUACION.md").read_text(encoding="utf-8")
reglas_doc = set(re.findall(r"`(R-[A-Z]+-\d)`", doc))
ev = E.evaluar_set(SET)
afs = [a for c in ev["criterios"] for a in c["afirmaciones"]]
check("Toda afirmación con ref completa", len(afs) >= 8 and all(a["ref"]["fuente"] and a["ref"]["fecha"] and a["ref"]["tipo"] in ("dato", "regla") for a in afs), len(afs))
check("Toda regla citada existe en el esquema", {a["ref"]["id"] for a in afs if a["ref"]["tipo"] == "regla"} <= reglas_doc)
check("Sin conocimiento de metagame", ev["conocimiento_usado"] == [])

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
