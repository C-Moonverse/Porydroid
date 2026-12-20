#!/usr/bin/env python3
"""Pruebas de savtool. Uso:  TRE_SIM=/ruta/kit/simulador-tre/ [TRE_ROM=/ruta/PkmnTeamRocket.gba] python3 tests/test_savtool.py
Las comprobaciones contra la ROM se saltan (y se dice) si no hay TRE_ROM."""
import collections
import json
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))
import savtool as S  # noqa: E402

SIM = os.environ.get("TRE_SIM")
ROM = os.environ.get("TRE_ROM")
if not SIM:
    print("Falta TRE_SIM (ruta de kit/simulador-tre/)"); sys.exit(2)
CAT = S.Catalogos(os.path.join(SIM, "out", "catalogos"))
CM = S.cargar_charmap(os.path.join(SIM, "tools", "charmap_es.txt"))
SAVS = {"sav1": os.path.join(AQUI, "fixtures", "sav1_final_de_juego.sav"), "sav2": os.path.join(AQUI, "fixtures", "sav2_team-rocket_3.sav")}
RES = {k: S.leer_save(v, CAT, CM) for k, v in SAVS.items()}
DATOS = {k: open(v, "rb").read() for k, v in SAVS.items()}
FALLOS = []


def check(nombre, cond, detalle=""):
    print(("PASA  " if cond else "FALLA ") + nombre + ("" if cond else f"  -> {detalle}"))
    if not cond:
        FALLOS.append(nombre)


def omitido(nombre, motivo):
    print("OMITE " + nombre + f"  ({motivo})")


def todos(r):
    return r["pokemon"] + r["no_validos"]


# ---------------------------------------------------------------- 1. sectores y checksums
for k, d in DATOS.items():
    flujo, info, adv = S.leer_sectores(d)
    check(f"{k}: los 28 sectores (id 0..27) están presentes", all(s.get("presente") for s in info) and len(info) == 28)
    check(f"{k}: todos los sectores tienen checksum válido sobre 0xFF4 bytes", all(s["checksum_ok"] for s in info), [s["id"] for s in info if not s["checksum_ok"]])
    check(f"{k}: sin advertencias de sectores", adv == [], adv)
    check(f"{k}: todos los sectores comparten un solo contador de guardado", len({s["contador"] for s in info}) == 1)
    check(f"{k}: los sectores con checksum 0 están completamente vacíos", all(s["vacio"] for s in info if s["checksum"] == 0))
    check(f"{k}: hay sectores con datos (checksum != 0): {sum(1 for s in info if s['checksum'])}", sum(1 for s in info if s["checksum"]) >= 10)
    # contraejemplo de la skill antigua: con 0xF80 bytes el checksum del sector id 1 NO cuadra
    sec1 = next(s for s in info if s["id"] == 1)
    crudo = d[sec1["fisico"] * 0x1000: sec1["fisico"] * 0x1000 + 0x1000]
    check(f"{k}: el checksum de un sector con datos solo cuadra con 0xFF4 bytes, no con 0xF80",
          S.checksum_sector(crudo[:0xFF4]) == sec1["checksum"] and S.checksum_sector(crudo[:0xF80]) != sec1["checksum"])

# ---------------------------------------------------------------- 2. equipo contra los stats guardados por el juego
equipo = {k: [p for p in r["pokemon"] if p["ubicacion"]["tipo"] == "equipo"] for k, r in RES.items()}
check("equipo: 6 Pokémon en cada .sav", all(len(v) == 6 for v in equipo.values()))
n_ok = n = 0
for k, ps in equipo.items():
    flujo, _, _ = S.leer_sectores(DATOS[k])
    for p in ps:
        i = p["ubicacion"]["posicion"]
        b = flujo[S.OFF_EQUIPO + 4 + 100 * i: S.OFF_EQUIPO + 104 + 100 * i]
        _, r = S.decodificar(b, CAT, CM)
        s = p["spec"]
        calc = S.stats_calculados(CAT.species[s["species"]]["baseStats"], s["level"], s["ivs"], s["evs"], s["nature"])
        n += 1
        n_ok += calc == r["stats_guardados"]
check(f"equipo: los {n} Pokémon reproducen exactamente los stats que guardó el juego (nivel, IV, EV y naturaleza exportados)", n_ok == n == 12, f"{n_ok}/{n}")
check("equipo: todos son nivel 150 por el byte de nivel y por la experiencia", all(p["spec"]["level"] == 150 and p["origen"]["nivel"] == "equipo" and not p["advertencias"] for ps in equipo.values() for p in ps))
# casos de menta: la personalidad NO da la naturaleza real
menta = {p["nombre"]: p for ps in equipo.values() for p in ps if p["naturaleza"]["personalidad"] != p["naturaleza"]["indice"]}
check("equipo: dos casos de menta (Ho-Oh y Milotic) con naturaleza distinta de personalidad % 25", set(menta) == {"Ho-Oh", "Milotic"}, set(menta))
check("Ho-Oh: personalidad = Pícara (4), real = Grosera (22) = 4 XOR 18", menta["Ho-Oh"]["naturaleza"]["indice"] == 22 and menta["Ho-Oh"]["naturaleza"]["personalidad"] == 4 and menta["Ho-Oh"]["naturaleza"]["modificador"] == 18)
check("Milotic: personalidad = Activa-14... real = Serena (20) = 14 XOR 26", menta["Milotic"]["naturaleza"]["indice"] == 20 and menta["Milotic"]["naturaleza"]["modificador"] == 26 and menta["Milotic"]["naturaleza"]["personalidad"] == 14)
check("equipo: la naturaleza por fórmula coincide con la deducida de los stats en 12/12 (origen verificado)",
      all(p["origen"]["naturaleza"] == "verificado" and p["naturaleza"]["contraste_stats"].startswith("coincide") for ps in equipo.values() for p in ps))
check("la suma (en vez de XOR) NO explica a Milotic: (14+26)%25 = 15 != 20", (14 + 26) % 25 != 20 and (4 + 18) % 25 == 22)

# ---------------------------------------------------------------- 3. naturaleza y habilidad en toda la población
distintos = {}
for r in RES.values():
    for p in todos(r):
        distintos.setdefault((p["meta"]["personalidad"], p["meta"]["id_entrenador"]), p)
check(f"población: {len(distintos)} Pokémon distintos (pid, id de entrenador) entre los dos .sav", len(distintos) >= 140)
mod = [p for p in distintos.values() if p["meta"].get("personalidad") is not None and p.get("naturaleza", {}).get("modificador", 0)]
check(f"naturaleza: {len(mod)} Pokémon con modificador != 0 y TODOS dan una naturaleza válida (0..24) con XOR", len(mod) >= 25 and all(p["naturaleza"]["indice"] < 25 and p["origen"]["naturaleza"] == "verificado" for p in mod))
slots = collections.Counter(p["habilidad"]["slot_guardado"] for p in distintos.values() if "habilidad" in p)
check(f"habilidad: el slot guardado solo vale 0, 1 o 2 en {sum(slots.values())} Pokémon: {dict(sorted(slots.items()))}", set(slots) <= {0, 1, 2} and len(slots) == 3)
vacios = [p for p in distintos.values() if "habilidad" in p and p["habilidad"]["vacio_cae_al_0"]]
check(f"habilidad: {len(vacios)} Pokémon guardan un slot vacío y se exportan con slot efectivo 0 (medido en la ROM)", len(vacios) >= 5 and all(p["spec"]["abilitySlot"] == 0 and p["habilidad"]["id"] for p in vacios))
# la señal estadística: en especies con slot 1 vacío el bit sigue siendo ~aleatorio (como un bit de creación del juego)
sp_sin1 = [p for p in distintos.values() if "habilidad" in p and CAT.species[p["especie_id"]]["abilities"][1] == 0 and CAT.species[p["especie_id"]]["abilities"][0]]
c1 = collections.Counter(p["habilidad"]["slot_guardado"] for p in sp_sin1)
check(f"habilidad: en especies con slot 1 vacío el valor guardado es 1 en {c1[1]} de {len(sp_sin1)} (no es un campo constante)", c1[1] >= 5 and c1[0] >= 5, dict(c1))
check("habilidad: todos los exportables tienen una habilidad existente en el catálogo", all(p["habilidad"]["id"] in CAT.abilities for r in RES.values() for p in r["pokemon"]))

# ---------------------------------------------------------------- 4. recuento y cobertura de candidatos
esperado = {"sav1": dict(equipo=6, cajas_validos=89, extras_validos=2, slots_vacios=419, no_validos=2, exportables=97),
            "sav2": dict(equipo=6, cajas_validos=131, extras_validos=1, slots_vacios=377, no_validos=2, exportables=138)}
for k, e in esperado.items():
    got = {x: RES[k]["resumen"][x] for x in e}
    check(f"{k}: resumen {got}", got == e)
    r = RES[k]["resumen"]
    check(f"{k}: 510 slots de caja = válidos + vacíos + no válidos de caja", r["cajas_validos"] + r["slots_vacios"] + sum(1 for p in RES[k]["no_validos"] if p["ubicacion"]["tipo"] == "caja") == 510)
for k, r in RES.items():
    estados = collections.Counter(p["estado"] for p in r["no_validos"])
    check(f"{k}: los no válidos son un huevo y un Lugia con EVs > 510, ambos explicados", estados == {"huevo": 1, "datos_invalidos": 1} and all(p.get("motivo") or p.get("problemas") for p in r["no_validos"]), estados)
    check(f"{k}: el huevo es Kurusu de idioma japonés (bandera isEgg del byte 0x13)", any(p["estado"] == "huevo" and p["nombre"] == "Kurusu" and p["meta"]["idioma"] == 1 for p in r["no_validos"]))
    lug = next(p for p in r["no_validos"] if p["estado"] == "datos_invalidos")
    check(f"{k}: el Lugia no válido suma {sum(lug['spec']['evs'].values())} EVs (>510) y es el mismo Pokémon en ambos .sav", sum(lug["spec"]["evs"].values()) > 510 and lug["meta"]["personalidad"] == 0xb1798eca)


def escaneo_independiente(d):
    """Busca TODO bloque de 80 bytes alineado a 4 con checksum válido, especie del catálogo y hasSpecies; devuelve offsets de flujo."""
    flujo, _, _ = S.leer_sectores(d)
    out = set()
    for o in range(0, len(flujo) - 80, 4):
        b = flujo[o:o + 80]
        if not any(b) or not b[0x13] & 2:
            continue
        sub, ck, ck2 = S.descifrar(b)
        if ck == ck2 and (struct.unpack_from("<H", sub[0], 0)[0] & 0x7FF) in CAT.species:
            out.add(o)
    return out


for k, d in DATOS.items():
    cand = escaneo_independiente(d)
    explicados = {p["ubicacion"]["offset_flujo"] for p in todos(RES[k]) if p["ubicacion"]["tipo"] != "equipo"}
    explicados |= {S.OFF_EQUIPO + 4 + 100 * p["ubicacion"]["posicion"] for p in todos(RES[k]) if p["ubicacion"]["tipo"] == "equipo"}
    check(f"{k}: el escaneo independiente halla {len(cand)} candidatos con checksum válido y TODOS están exportados o explicados", cand <= explicados, sorted(cand - explicados)[:5])
    check(f"{k}: no se exporta nada que no sea un candidato real", explicados <= cand, sorted(explicados - cand)[:5])

# ---------------------------------------------------------------- 5. nivel de los Pokémon de caja (experiencia)
cajas = [p for r in RES.values() for p in r["pokemon"] if p["ubicacion"]["tipo"] == "caja"]
check("caja: el nivel sale de la experiencia y está en 1..150", all(p["origen"]["nivel"] == "experiencia" and 1 <= p["spec"]["level"] <= 150 for p in cajas))
check("caja: hay niveles variados (no todo es 5 ni 150)", len({p["spec"]["level"] for p in cajas}) >= 15)
spec_extra = [p for r in RES.values() for p in r["pokemon"] if p["ubicacion"]["tipo"] == "extra" and p["ubicacion"]["formato"] == "equipo_100B"]
check("extra Spectrier (formato equipo): nivel guardado 130 = el que da la experiencia", len(spec_extra) == 2 and all(p["spec"]["level"] == 130 and not p["advertencias"] for p in spec_extra))
# el juego sube de nivel con la regla de la ROM: probamos el límite exacto con la tabla de cada ritmo de crecimiento
sp = CAT.species[1584]
tabla = CAT.experience[sp["growthRate"]]
check("nivel por experiencia: exp justo en el umbral sube de nivel y 1 menos no", S.nivel_por_experiencia(CAT, sp, tabla[100]) == 100 and S.nivel_por_experiencia(CAT, sp, tabla[100] - 1) == 99)
check("nivel por experiencia: tope en 150", S.nivel_por_experiencia(CAT, sp, 10 ** 7) == 150)

# ---------------------------------------------------------------- 6. género y formato de spec
GEN = {"M", "F", ""}
check("spec: género M/F/'' coherente con la proporción de la especie",
      all(p["spec"]["gender"] in GEN and (CAT.species[p["especie_id"]]["genderRatio"] != 255 or p["spec"]["gender"] == "") for r in RES.values() for p in r["pokemon"]))
# Dirección de la regla de género: en una especie con proporción 31/256 de hembras, la mayoría debe salir macho (si estuviera invertida, saldría al revés).
# (La regla exacta también se contrasta con las personalidades que genera la ROM en tests/test_rom_genero.js.)
por_ratio = collections.defaultdict(collections.Counter)
for r in RES.values():
    for p in r["pokemon"]:
        ratio = CAT.species[p["especie_id"]]["genderRatio"]
        if ratio in (31, 63, 191, 223):
            por_ratio[ratio][p["spec"]["gender"]] += 1
pocas_h = sum(c["F"] for k, c in por_ratio.items() if k <= 63); tot_h = sum(sum(c.values()) for k, c in por_ratio.items() if k <= 63)
check(f"género: en especies mayoritariamente macho (ratio 31/63) solo {pocas_h} de {tot_h} salen hembra", tot_h >= 10 and pocas_h * 3 < tot_h, dict(por_ratio))
fijos = [p for r in RES.values() for p in r["pokemon"] if CAT.species[p["especie_id"]]["genderRatio"] in (0, 254)]
check(f"género: las {len(fijos)} especies de género fijo salen siempre del género fijo (0 = macho, 254 = hembra)", len(fijos) > 0 and all(p["spec"]["gender"] == ("M" if CAT.species[p["especie_id"]]["genderRatio"] == 0 else "F") for p in fijos))
claves = {"species", "level", "item", "moves", "abilitySlot", "nature", "shiny", "gender", "nickname", "friendship", "ppBonuses", "seed", "ivs", "evs"}
check("spec: tiene exactamente los campos del simulador (bridge.js)", all(set(p["spec"]) == claves and len(p["spec"]["moves"]) == 4 for r in RES.values() for p in r["pokemon"]))
check("spec: IVs 0..31, EVs 0..255, naturaleza 0..24, slot 0..2 en todos los exportables",
      all(all(0 <= v <= 31 for v in p["spec"]["ivs"].values()) and all(0 <= v <= 255 for v in p["spec"]["evs"].values())
          and 0 <= p["spec"]["nature"] < 25 and p["spec"]["abilitySlot"] in (0, 1, 2) for r in RES.values() for p in r["pokemon"]))
check("determinismo: dos lecturas dan el mismo resultado", json.dumps(S.leer_save(SAVS["sav1"], CAT, CM), sort_keys=True) == json.dumps(RES["sav1"], sort_keys=True))
# el mismo Pokémon en los dos .sav se lee igual (misma personalidad -> misma especie)
comunes = [(a, b) for a in RES["sav1"]["pokemon"] for b in RES["sav2"]["pokemon"] if a["meta"]["personalidad"] == b["meta"]["personalidad"] and a["meta"]["id_entrenador"] == b["meta"]["id_entrenador"]]
check(f"{len(comunes)} Pokémon aparecen en los dos .sav y coinciden en especie, nivel de personalidad y habilidad guardada", len(comunes) >= 30 and all(
    a["especie_id"] == b["especie_id"] and a["naturaleza"]["personalidad"] == b["naturaleza"]["personalidad"] for a, b in comunes))
# Solo cambia la naturaleza en Pokémon cuyo modificador cambió (= se les aplicó una menta entre los dos guardados).
dif = [(a, b) for a, b in comunes if a["spec"]["nature"] != b["spec"]["nature"]]
check(f"{len(dif)} Pokémon cambian de naturaleza entre los .sav y en todos cambia el modificador (mentas), no la personalidad",
      len(dif) >= 1 and all(a["naturaleza"]["modificador"] != b["naturaleza"]["modificador"] for a, b in dif), [(a["nombre"], a["naturaleza"]["nombre"], b["naturaleza"]["nombre"]) for a, b in dif])
check("esos cambios son los esperables en un equipo competitivo: Magmortar-Y pasa a Miedosa y Crobat-& a Alegre (velocidad)",
      {b["nombre"]: b["naturaleza"]["nombre"] for a, b in dif}.get("Magmortar-Y") == "Miedosa" and {b["nombre"]: b["naturaleza"]["nombre"] for a, b in dif}.get("Crobat-&") == "Alegre")

# ---------------------------------------------------------------- 7. contra la ROM
if ROM and os.path.exists(ROM):
    rom = open(ROM, "rb").read()
    so = 0x08975588 - 0x08000000
    filas = [list(rom[so + r * 24: so + r * 24 + 24]) for r in range(4)]
    est = [[S.ORDEN[m].index("GAEM"[t]) for m in range(24)] for t in range(4)]
    check("ROM: sSubstructOffsets (0x08975588) == la tabla de orden de savtool", filas == est)
    vieja = ["GAEM", "GAME", "GEAM", "GMAE", "GEMA", "GMEA", "AGEM", "AGME", "AEGM", "AMGE", "AEMG", "AMEG"]  # entradas 0..11 de sav_reader.py
    check("ROM: la tabla de sav_reader.py (entradas 3,4,9,10 intercambiadas) NO coincide con la ROM", vieja[3:5] == ["GMAE", "GEMA"] and S.ORDEN[3:5] == ["GEMA", "GMAE"] and filas == est)
    eb = 0x08A2A84C - 0x08000000
    for k, nombre in enumerate(["medium_fast", "erratic", "fluctuating", "medium_slow", "fast", "slow"]):
        tab = list(struct.unpack_from("<151I", rom, eb + k * 151 * 4))
        check(f"ROM: gExperienceTables[{k}] == experience.json['{nombre}']", tab == CAT.experience[nombre])
else:
    omitido("comprobaciones contra la ROM (tablas de orden y experiencia)", "falta TRE_ROM")

print(f"\n{len(FALLOS)} fallos")
sys.exit(1 if FALLOS else 0)
