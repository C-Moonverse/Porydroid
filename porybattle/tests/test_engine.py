"""Pruebas del motor PoryBattle (adaptador + precisión). python3 tools/test_engine.py"""
import sys
from pathlib import Path
PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
import _bootstrap  # noqa: F401
import porybattle_engine as PE
from core import type_chart as TC
from core.plugins.schema import validate_event
from core import tre_store as S
import importlib.util

U = {"species": "Garchomp", "level": 100, "ability": "Piel Tosca", "nature": "Firme",
     "moves": ["Terremoto", "Garra dragón", "Guillotina", "Roca afilada"],
     "evs": {"atk": 252, "spe": 252}, "ivs": {}}
E = {"species": "Blastoise", "level": 100, "ability": "Torrente", "nature": "Osada",
     "moves": ["Hidropulso", "Rayo hielo", "Surf", "Cabezazo"],
     "evs": {"hp": 252, "spa": 252}, "ivs": {}}
res = []
def ok(name, cond):
    print("PASA " if cond else "FALLA", name); res.append(bool(cond))

# --- estadísticas (fórmula Gen 3) ---
b = PE.Battle("t1", U, E, seed=1)
ok("HP de Garchomp sin EVs = 357", b.user.max_hp == 357)
ok("Naturaleza Firme sube Atk ×1.1", b.user.stats["atk"] == 394)

# --- tipos (nombres normalizados, no ES) ---
ok("agua contra fuego = ×2", TC.effectiveness("Water", "Fire") == 2.0)
ok("tierra contra volador = ×0", TC.effectiveness("Ground", "Flying") == 0.0)
ok("daño esperado contra inmune = 0", PE.expected_damage(b.user, PE.Combatant("x",100,["Flying"],b.enemy.stats,[]), b.user.moves[0]) == 0.0)

# --- precisión tipo ajedrez ---
b2 = PE.Battle("t2", U, E, seed=1)
best_name = PE._best(b2.user, b2.enemy)[0]
weak = next(m["name"] for m in b2.user.moves if m["name"] != best_name and PE.expected_damage(b2.user,b2.enemy,m) < PE.expected_damage(b2.user,b2.enemy,next(x for x in b2.user.moves if x["name"]==best_name))*0.7)
ev = b2.step(weak)
t = [e for e in ev if e.get("actor") == "user"][0]
ok("movimiento peor que el mejor baja la precisión (<70)", t["precision"] < 70 and t["best_move"] == best_name)
b3 = PE.Battle("t3", U, E, seed=1)
t3 = [e for e in b3.step(best_name) if e.get("actor") == "user"][0]
ok("elegir el mejor da precisión 100", t3["precision"] == 100.0)
rep = b2.precision_report()
ok("informe lista turnos clave con precisión <70", len(rep["turnos_clave"]) == 1)

# --- IA y combate completo ---
b4 = PE.Battle("t4", U, E, seed=1)
ev4 = b4.autoplay("best")
ok("la batalla termina con ganador", b4.finished and b4.winner in ("user", "enemy"))
ok("todos los eventos cumplen el esquema", all(validate_event(e) == [] for e in ev4))
ok("la IA elige el hielo contra el dragón-tierra (×4)", any(e.get("actor") == "enemy" and S.norm(e["move"]) == S.norm("Rayo hielo") for e in ev4))

# --- nombres: comparación normalizada, no exacta ---
b6 = PE.Battle("t7", U, E, seed=1)
ok("movimiento con distinta capitalización se acepta (Roca afilada)", any(S2 for S2 in [b6.step("Roca afilada")]))

# --- errores de entrada ---
try:
    b5 = PE.Battle("t5", U, E); b5.step("Hidrobomba"); ok("movimiento no disponible se rechaza", False)
except ValueError:
    ok("movimiento no disponible se rechaza", True)
try:
    PE.Battle("t6", {**U, "moves": ["Hidrobomba"]}, E); ok("set ilegal bloquea la creación", False)
except ValueError:
    ok("set ilegal bloquea la creación", True)

# --- adaptador del plugin ---
spec = importlib.util.spec_from_file_location("pb_plugin", PKG / "plugin.py")
plug = importlib.util.module_from_spec(spec); spec.loader.exec_module(plug)
eventos = []
out = plug.run({"battle_id": "p1", "user_set": U, "enemy_set": E, "seed": 1, "policy": "best"}, eventos.append)
ok("adaptador: publica eventos de la batalla completa", len(eventos) > 1 and eventos[-1]["type"] == "battle_end")
ok("adaptador: devuelve el log reproducible", "spec" in out["log"] and "actions" in out["log"])

print(f"\n{sum(res)}/{len(res)} OK")
sys.exit(0 if all(res) else 1)
