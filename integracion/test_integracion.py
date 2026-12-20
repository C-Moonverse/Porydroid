"""
Integrador: comprueba que los tres paquetes son compatibles y que encajan de punta a punta.
Uso: python3 integracion/test_integracion.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WS / "integracion"))
from instalar import instalar  # noqa: E402

res = []
def ok(n, c):
    print("PASA " if c else "FALLA", n); res.append(bool(c))


def tupla(v):
    return tuple(int(x) for x in v.split("."))


compat = json.loads((WS / "contratos" / "compat.json").read_text(encoding="utf-8"))

# 1) versiones: VERSION, plugin.json y compat.json deben coincidir
for pkg in ("porydroid", "porybattle", "maestro"):
    v_file = (WS / pkg / "VERSION").read_text(encoding="utf-8").strip()
    v_compat = compat["paquetes"][pkg]["version"]
    ok(f"versión de {pkg}: VERSION == compat ({v_compat})", v_file == v_compat)
    mf = WS / pkg / "plugin.json"
    if mf.exists():
        ok(f"versión de {pkg}: plugin.json == compat", json.loads(mf.read_text(encoding="utf-8"))["version"] == v_compat)

# 2) requisitos cruzados
for pkg, reqs in compat["requiere"].items():
    for dep, rango in reqs.items():
        minimo = rango.replace(">=", "")
        ok(f"{pkg} requiere {dep} {rango}", tupla(compat["paquetes"][dep]["version"]) >= tupla(minimo))

# 3) suites de cada paquete
suites = [
    ("porydroid", WS / "porydroid" / "tools" / "test_set_contract.py"),
    ("porybattle", WS / "porybattle" / "tests" / "test_engine.py"),
    ("porybattle-analitica", WS / "porybattle" / "tests" / "test_analitica.py"),
    ("maestro", WS / "maestro" / "tests" / "test_maestro.py"),
]
for nombre, f in suites:
    if not f.exists():
        print("OMITIDA", nombre, f"({f.name}) no está en este paquete/kit"); continue
    r = subprocess.run([sys.executable, str(f)], capture_output=True, text=True, cwd=str(WS))
    ok(f"suite {nombre} ({f.name})", r.returncode == 0)

# 4) encaje de punta a punta, en una instalación temporal (como en un Porydroid real)
tmp = Path(tempfile.mkdtemp(prefix="pd_int_"))
try:
    raiz_pd = WS / "porydroid"
    def _ignorar(directorio, nombres):
        # solo se excluye la carpeta plugins de PRIMER nivel (core/plugins sí se copia)
        excl = {"__pycache__"}
        if Path(directorio) == raiz_pd:
            excl.add("plugins")
        return [n for n in nombres if n in excl]
    shutil.copytree(raiz_pd, tmp / "porydroid", ignore=_ignorar)
    instalar(tmp / "porydroid")
    ok("instalación: plugins copiados en porydroid/plugins", (tmp / "porydroid" / "plugins" / "porybattle" / "plugin.json").exists()
       and (tmp / "porydroid" / "plugins" / "maestro" / "plugin.json").exists())
    ok("instalación: PoryBattle ROM y vendor copiados",
       (tmp / "porydroid" / "plugins" / "porybattle" / "rom" / "server.js").exists()
       and (tmp / "porydroid" / "plugins" / "porybattle" / "node_extensions" / "snapshot.js").exists()
       and (tmp / "porydroid" / "vendor" / "porybattle_rom" / "driver.js").exists())
    script = r'''
import json, sys
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root))
from core.plugins.host import PluginHost
h = PluginHost(plugins_dir=root / "plugins").discover_and_load()
assert {"porybattle", "maestro"} <= set(h.manifests), h.manifests.keys()  # requeridos; otros plugins pueden estar
pb = h.module("porybattle"); mz = h.module("maestro")
assert "porybattle_rom" in h.engines, h.engines.keys()
U = {"species":"Garchomp","level":100,"ability":"Piel Tosca","nature":"Firme",
     "moves":["Terremoto","Garra dragón","Guillotina","Roca afilada"],"evs":{"atk":252,"spe":252},"ivs":{}}
E = {"species":"Blastoise","level":100,"ability":"Torrente","nature":"Osada",
     "moves":["Hidropulso","Rayo hielo","Surf","Cabezazo"],"evs":{"hp":252,"spa":252},"ivs":{}}
b = pb.Battle("int1", U, E, seed=1, user_team=[U, E], enemy_team=[E])
b.apply({"kind": "move", "name": "Roca afilada"})
if not b.finished and not b.user.alive:
    b.apply({"kind": "switch", "index": 1})
b.autoplay("best")
log = b.log()
an = mz.evaluate_sandboxed(log, budget_nodes=5000, timeout_s=60)
assert "error" not in an, an
from calibrar import medir
cal = medir([log], "base")
print(json.dumps({"ganador": b.winner, "decisiones": an["decisiones"],
                  "precision": an["precision_media"], "calibrado": cal.get("decisiones")}))
'''
    r = subprocess.run([sys.executable, "-c", script, str(tmp / "porydroid")],
                       capture_output=True, text=True, cwd=str(tmp / "porydroid" / "plugins" / "maestro"))
    ok("encaje: host carga ambos plugins, batalla + análisis sandbox + calibración",
       r.returncode == 0 and '"ganador"' in r.stdout)
    if r.returncode != 0:
        print(r.stderr[-800:])
    else:
        print("   ", r.stdout.strip())

    # Ranker-X: debe exponer sus rutas reales (regresión: el esqueleto de 8 líneas no tenía ROUTES)
    ranker_script = '''
import sys, importlib.util
from pathlib import Path
raiz = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("rk", raiz / "plugins" / "ranker" / "plugin.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
rutas = set(getattr(m, "ROUTES", {}))
assert {"/api/ranker/pokemon", "/api/ranker/equipo"} <= rutas, rutas
r = m.ROUTES["/api/ranker/equipo"][1]({"text": "Garchomp @ Choice Band\\nEVs: 252 Atk / 252 Spe / 4 HP\\n- Earthquake"})
assert "error" not in r and r["evaluacion"]["objetivo"] == "equipo", r
print("rutas:", sorted(rutas))
'''
    r2 = subprocess.run([sys.executable, "-c", ranker_script, str(tmp / "porydroid")],
                        capture_output=True, text=True, cwd=str(tmp / "porydroid"))
    ok("encaje: Ranker-X expone /api/ranker/pokemon y /api/ranker/equipo y evalúa un equipo",
       r2.returncode == 0 and "rutas:" in r2.stdout)
    if r2.returncode != 0:
        print(r2.stderr[-800:])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{sum(res)}/{len(res)} OK")
sys.exit(0 if all(res) else 1)
