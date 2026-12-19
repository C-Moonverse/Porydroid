"""Rutas de Ranker-X expuestas a Porydroid (plugin.ROUTES). Cubre el mapeo de EVs y los errores de entrada."""
import sys, importlib.util
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "porydroid"
sys.path.insert(0, str(RAIZ))
spec = importlib.util.spec_from_file_location("rk_plugin", RAIZ / "plugins" / "ranker" / "plugin.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)

fallos = []
def check(nombre, cond, detalle=""):
    print(("PASA " if cond else "FALLA"), nombre, detalle)
    if not cond: fallos.append(nombre)

GARCHOMP = """Garchomp @ Choice Band
Ability: Rough Skin
EVs: 252 Atk / 252 Spe / 4 HP
Adamant Nature
- Earthquake
- Dragon Claw"""

# 1. El texto Showdown conserva los EVs (bug real: se perdían al mapear claves).
r = P.ROUTES["/api/ranker/pokemon"][1]({"text": GARCHOMP})
crit = {c["id"]: c for c in r["evaluacion"]["criterios"]}
check("EVs de texto Showdown llegan al criterio evs", crit["evs"]["estado"] == "ok",
      crit["evs"]["afirmaciones"][0]["texto"])
check("total de EVs correcto (252+252+4=508)", "total 508" in crit["evs"]["afirmaciones"][0]["texto"])

# 2. Set en contrato Porydroid y texto Showdown dan el mismo resultado.
r2 = P.ROUTES["/api/ranker/pokemon"][1]({"set": {"species": "Garchomp", "evs": {"atk": 252, "spe": 252, "hp": 4},
                                                 "moves": ["Terremoto", "Garra Dragón"], "nature": "Firme",
                                                 "ability": "Piel Tosca", "item": "Cinta Elegida"}})
check("contrato y texto dan el mismo criterio evs",
      {c["id"]: c["estado"] for c in r2["evaluacion"]["criterios"]} == {c["id"]: c["estado"] for c in r["evaluacion"]["criterios"]})

# 3. Equipo desde texto: 3 miembros, sin error.
EQUIPO = GARCHOMP + "\n\nScizor @ Choice Band\nAbility: Technician\nEVs: 252 Atk / 4 SpD / 252 Spe\nJolly Nature\n- Bullet Punch\n- U-turn"
re_ = P.ROUTES["/api/ranker/equipo"][1]({"text": EQUIPO})
check("equipo desde texto evalúa 2 miembros", "error" not in re_ and len(re_["evaluacion"]["sujeto"]["especies"]) == 2,
      str(re_.get("evaluacion", {}).get("sujeto", {}).get("especies")))

# 4. Entradas inválidas devuelven error legible, no excepción.
check("equipo vacío -> sin_equipo", P.ROUTES["/api/ranker/equipo"][1]({"text": ""}).get("error") == "sin_equipo")
check("7 miembros -> demasiados", P.ROUTES["/api/ranker/equipo"][1]({"sets": [{"species": "Garchomp"}] * 7}).get("error") == "demasiados")
check("pokemon sin especie -> sin_especie", P.ROUTES["/api/ranker/pokemon"][1]({"set": {}}).get("error") == "sin_especie")

# 5. El selector usa el nombre completo de la forma como especie y deja form vacío.
r3 = P.ROUTES["/api/ranker/pokemon"][1]({"set": {"species": "Mega Charizard X", "form": "",
                                                 "moves": ["Lanzallamas"], "evs": {}}})
check("forma completa seleccionada se resuelve", "error" not in r3 and
      r3["evaluacion"]["sujeto"]["especie"] == "Mega Charizard X",
      str(r3.get("avisos")) + " / " + str(r3.get("evaluacion", {}).get("sujeto")))

print()
print("RUTAS OK" if not fallos else f"FALLOS: {fallos}")
sys.exit(1 if fallos else 0)
