"""Pruebas del contrato de sets (Plan A1). Ejecutar: python3 tools/test_set_contract.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import set_contract as C

BASE = {"species": "Garchomp", "level": 150, "item": "", "ability": "Piel Tosca", "nature": "Firme",
        "moves": ["Terremoto", "Guillotina"], "evs": {"atk": 252, "spe": 252}, "ivs": {}}

def case(name, patch, expect_ok, needle=None):
    c = {**BASE, **patch}
    r = C.validate(c)
    ok = r["ok"] == expect_ok and (needle is None or any(needle in e for e in r["errors"]))
    print(("PASA " if ok else "FALLA"), name, r["errors"][:2] or "")
    return ok

results = [
    case("set válido nivel 150", {}, True),
    case("nivel 151 bloquea", {"level": 151}, False, "nivel fuera de rango"),
    case("nivel 0 bloquea", {"level": 0}, False, "nivel fuera de rango"),
    case("EV por stat > 252", {"evs": {"atk": 253}}, False, "EV atk"),
    case("EVs totales > 510", {"evs": {"atk": 252, "spe": 252, "hp": 7}}, False, "superan 510"),
    case("IV > 31", {"ivs": {"hp": 32}}, False, "IV hp"),
    case("movimiento ilegal", {"moves": ["Hidrobomba"]}, False, "no es aprendible"),
    case("más de 4 movimientos", {"moves": ["Terremoto", "Guillotina", "Triturar", "Garra dragón", "Roca afilada"]}, False, "más de 4"),
    case("naturaleza inexistente", {"nature": "Inventada"}, False, "naturaleza desconocida"),
    case("habilidad que no tiene la especie", {"ability": "Foco Interno"}, False, "no es habilidad"),
    case("objeto inexistente", {"item": "Objeto Falso"}, False, "objeto desconocido"),
    case("especie inexistente", {"species": "Xyzmon"}, False, "no existe"),
]

u = C.validate({"species": "Ursaluna", "form": "Luna Carmesí", "level": 100,
                "item": "", "ability": "Ojo Mental", "nature": "Firme", "moves": [],
                "evs": {}, "ivs": {}})
ok = (u["ok"] and u["normalized"]["form_index"] == 1
      and u["normalized"]["form"] == "Ursaluna Luna Carmesí")
print(("PASA " if ok else "FALLA"), "forma alternativa conserva form_index")
results.append(ok)

# Ida y vuelta Showdown: el set debe sobrevivir sin perder nivel, EVs ni movimientos
c = {**BASE, "ivs": {"spa": 0}}
sd = C.to_showdown(c)
back = C.from_showdown(sd["text"])["contract"]
rt = (back["level"] == 150 and back["moves"] == ["Terremoto", "Guillotina"]
      and back["evs"].get("atk") == 252 and back["nature"] == "Firme" and "IVs:" in sd["text"])
print(("PASA " if rt else "FALLA"), "ida y vuelta Showdown (nivel, EVs, IVs, movimientos, naturaleza)")
results.append(rt)

print(f"\n{sum(results)}/{len(results)} + ida/vuelta: {'OK' if all(results) else 'REVISAR'}")
sys.exit(0 if all(results) else 1)
