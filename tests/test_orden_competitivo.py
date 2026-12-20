"""Pruebas de la ORDEN de Ranker-X (modelo competitivo): criterios de aceptación §6."""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "porydroid"
sys.path.insert(0, str(R / "plugins" / "ranker")); sys.path.insert(0, str(R))
import capacidades as C  # noqa: E402
import datos_tre as D  # noqa: E402
import equipo as Q  # noqa: E402
import plugin as P  # noqa: E402
from core import tre_store as S  # noqa: E402

FALLOS = []
def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA ") + nombre + ("" if cond else f"  -> {detalle}"))
    if not cond: FALLOS.append(nombre)

def roles(texto):
    sets, avisos = P._sets_desde_texto(texto)
    ev = Q.evaluar_equipo(sets)
    return {m["especie"]: (m["rol"], m["rol_nombre"]) for m in ev["miembros"]}, avisos, ev

# --- Casos de §2.2 (rol por función del set completo)
r, _, _ = roles("Zapdos\nAbility: Drizzle\n- Thunder Wave\n- Defog\n- Hurricane\n- U-turn")
check("Zapdos (lluvia, Onda Trueno, Despejar, Ida y Vuelta) = pivot de lluvia", r["Zapdos"] == ("pivot", "Pivot de lluvia"), r)
r, _, _ = roles("Tapu Lele\nAbility: Psychic Surge\n- Psychic\n- Sucker Punch\n- Moonblast")
check("Tapu Lele (Psicogénesis + prioridad) = switcher de campo", r["Tapu Lele"][0] == "setter_campo" and r["Tapu Lele"][1].startswith("Switcher de campo"), r)
r, _, _ = roles("Relicanth-P\nAbility: Rock Head\n- Shell Smash\n- Toxic\n- Stealth Rock\n- Waterfall")
check("Relicanth-P (Rompecoraza + desgaste) = atacante de cierre con desgaste, no tanque", r["Relicanth-P"] == ("cierre", "Atacante de cierre con desgaste"), r)
r, _, _ = roles("Garchomp\n- Earthquake")
check("Set sin señales funcionales: cae al rol de identidad (stats)", r["Garchomp"][0] not in C.ROLES_FUNCIONALES, r)

# --- Avisos de movepool (§4.3) y resolución de formas (§4.1)
_, av, _ = roles("Zapdos\nAbility: Drizzle\n- Thunder Wave\n- Mortal Spin")
check("Movimiento fuera del movepool: aviso con el nombre exacto y nada más",
      av == ["«Giro Mortífero» no figura en el movepool TRE de Zapdos."], av)
_, av, _ = roles("Mega Golisopod\n- Swords Dance\n- Shell Smash")
check("Mega Golisopod: sin aviso falso de especie ni de movimientos", av == [], av)
card = D.resolver_ficha("Mega Golisopod")
check("Mega Golisopod se resuelve como forma Mega (Bicho/Acero) desde form_card", card and card["form_name"] == "Mega Golisopod" and card["types"] == ["Bicho", "Acero"], card and card["form_name"])
check("Mega Golisopod conserva species_id y usa form_id", card and card["species_id"] == 768 and card["form_id"] == 1687,
      card and (card["species_id"], card["form_id"]))
garchomp_mega = S.form_card("Mega Garchomp")
check("Mega Garchomp con una habilidad no repite la habilidad tres veces",
      garchomp_mega and [a["name"] for a in garchomp_mega["abilities"]] == ["Cortante"],
      garchomp_mega and [a["name"] for a in garchomp_mega["abilities"]])
mega_garchomp = P._ranker_pokemon({"set": {
    "species": "Mega Garchomp", "item": "Garchompita",
    "moves": ["Terremoto"], "evs": {},
}})
mega_criterios = {c["id"]: c for c in mega_garchomp["evaluacion"]["criterios"]}
check("Mega Garchomp reconoce su Megapiedra propia",
      mega_criterios["objeto"]["datos"]["familia"] == "mega_stone",
      mega_criterios["objeto"])
check("Mega Garchomp conserva el rol de la forma base",
      mega_criterios["rol"]["datos"]["forma_base"]["mismo_rol"],
      mega_criterios["rol"]["datos"])
check("Velocidad de Mega compara Spe con la forma base",
      mega_criterios["velocidad"]["datos"]["forma_base"]["delta_spe"] == -20,
      mega_criterios["velocidad"]["datos"])
mega_z = P._ranker_pokemon({"set": {
    "species": "Mega Garchomp Z", "item": "Garchompita Z",
    "moves": ["Terremoto"], "evs": {},
}})
mega_z_criterios = {c["id"]: c for c in mega_z["evaluacion"]["criterios"]}
check("Mega Garchomp Z reconoce su Megapiedra propia",
      mega_z_criterios["objeto"]["datos"]["familia"] == "mega_stone",
      mega_z_criterios["objeto"])
check("Mega Garchomp Z compara su Spe con la forma base",
      mega_z_criterios["velocidad"]["datos"]["forma_base"]["delta_spe"] == 98,
      mega_z_criterios["velocidad"]["datos"])
garchomp_final = P._ranker_pokemon({"set": {
    "species": "Garchomp", "level": 150, "nature": "Alegre",
    "evs": {"hp": 252, "spe": 252}, "ivs": {"spe": 31},
    "moves": ["Terremoto"],
}})
garchomp_final_criterios = {c["id"]: c for c in garchomp_final["evaluacion"]["criterios"]}
check("Ranker calcula stats finales completos a nivel 150",
      garchomp_final_criterios["evs"]["datos"]["stats_finales"]["spe"] == 497 and
      garchomp_final_criterios["evs"]["datos"]["stats_finales"]["hp"] == 625,
      garchomp_final_criterios["evs"]["datos"])
check("Ranker conserva IVs del contrato",
      P._a_ranker({"species": "Garchomp", "ivs": {"spe": 0}})["ivs"]["spe"] == 0)
check("Dex Ranker expone form_id sin perder species_id", card and card["species_id"] == 768 and
      D.dex_de_especie("Mega Golisopod").get("form_id") == 1687)
check("Contrato {species: Golisopod, form: Mega} resuelve igual", D.dex_de_especie("Golisopod", "Mega") == D.dex_de_especie("Mega Golisopod") and D.dex_de_especie("Golisopod", "Mega"))
check("Mega Charizard X por contrato {Charizard, Mega X}", (D.resolver_ficha("Charizard", "Mega X") or {}).get("form_name") == "Mega Charizard X")
check("Forma inexistente no se sustituye por la especie base", D.resolver_ficha("Golisopod", "Inventada") is None)
idx = json.loads((R / "data" / "tre" / "oleada2" / "forms_index_tre.json").read_text(encoding="utf-8"))
check("forms_index_tre.json contiene la forma 1687", "1687" in json.dumps(idx))
_, av, _ = roles("Noexistemon\n- Tackle")
check("Especie inexistente sí avisa", any("no existe en TREGuia" in w for w in av), av)
# Camino contrato
ev = P._ranker_pokemon({"set": {"species": "Zapdos", "moves": ["Onda Trueno", "Giro Mortífero"]}})
check("Camino contrato también avisa por movepool", ev["avisos"] == ["«Giro Mortífero» no figura en el movepool TRE de Zapdos."], ev["avisos"])

# --- Datos de movimientos (§2.3 ⚠️): Fito Impulso = «Fitoimpulso», prioridad condicional
fi = S.move("Fitoimpulso")
check("«Fitoimpulso» existe en moves_tre.json con raw[6]=0 y descripción de Campo de Hierba", fi and fi["raw"][6] == 0 and "Campo de Hierba" in fi["description"], fi)
check("Prioridad leída del dato: Vel. Extrema +2, Golpe Bajo +1, At. Rápido +1", [C._prioridad(S.move(n)) for n in ("Vel. Extrema", "Golpe Bajo", "At. Rápido")] == [2, 1, 1])
check("«Fito Impulso» (escrito como la ORDEN) se normaliza a «Fitoimpulso»", "prioridad_condicional" in C.funciones_movimiento({"name": "Fito Impulso", "category": "physical", "power": 60}))

# --- Amenaza por capacidad (§2.3) sin datos de aventura
cap = C.capacidades_especie("Rillaboom")
ids = {c["capacidad"] for c in cap["capacidades"]}
check("Rillaboom: prioridad condicional (Fitoimpulso) + campo de hierba + prioridad + muy resistente",
      {"prioridad_condicional", "control_campo", "prioridad"} <= ids and ids & {"tanque", "tanque_recuperacion"}, ids)
check("Capacidades con fuente (movepool/moves) en cada línea", all(c["fuente"] for c in cap["capacidades"]))
cap2 = C.capacidades_especie("Rillaboom", moves=["Fitoimpulso", "Giro Mortífero"])
check("Con un set concreto solo cuentan los movimientos legales del movepool", [c for c in cap2["capacidades"] if c["capacidad"] == "prioridad_condicional"] and not [c for c in cap2["capacidades"] if c["capacidad"] == "desgaste"], cap2["capacidades"])
_, _, ev = roles("Garchomp\n- Earthquake")
ev2 = Q.evaluar_equipo([{"species": "Garchomp", "moves": ["Terremoto"]}], rivales=[{"species": "Rillaboom"}])
c = next(c for c in ev2["criterios"] if c["id"] == "amenazas_capacidad")
check("El equipo evalúa un rival aportado: Rillaboom aparece con sus capacidades", any(f["especie"] == "Rillaboom" and "prioridad_condicional" in f["capacidades"] for f in c["datos"]["rivales"]), c["datos"]["rivales"])

# --- Velocidad: sin amenazas de aventura
e1 = P._ranker_pokemon({"set": {"species": "Scizor", "moves": ["Respiro"]}})["evaluacion"]
v = next(c for c in e1["criterios"] if c["id"] == "velocidad")
check("Velocidad sin rivales: sin_datos con la razón y Spe propia informada", v["estado"] == "sin_datos" and "rivales concretos" in v["justificacion"] and v["datos"]["spe"], v)
e2 = P._ranker_pokemon({"set": {"species": "Scizor", "moves": ["Respiro"]}, "rivales": [{"species": "Garchomp"}, {"species": "Rillaboom"}]})["evaluacion"]
v = next(c for c in e2["criterios"] if c["id"] == "velocidad")
check("Velocidad con rivales concretos: compara con su Spe TRE", v["estado"] in ("ok", "atencion") and v["datos"]["comparadas"] == 2, v["datos"])

# --- Nada de aventura en ninguna salida
txt = json.dumps([e1, e2, ev, ev2], ensure_ascii=False).lower()
check("Ninguna evaluación cita combates hard, entrenadores, jefes ni corpus", not any(w in txt for w in ("hard", "entrenador", "jefe", "corpus", "trainers")), [w for w in ("hard", "entrenador", "jefe", "corpus") if w in txt])
import re
fuentes = "".join(p.read_text(encoding="utf-8") for p in (R / "plugins" / "ranker").glob("*.py"))
check("El código de Ranker no abre ni importa los archivos de aventura",
      not [l.strip() for l in fuentes.splitlines() if re.search(r"trainers_hard|jefes_hard|corpus_threats", l) and not l.strip().startswith(("#", '"""'))
           and "ORDEN" not in l and "No usa" not in l],
      [l.strip() for l in fuentes.splitlines() if re.search(r"trainers_hard|jefes_hard|corpus_threats", l)])

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
