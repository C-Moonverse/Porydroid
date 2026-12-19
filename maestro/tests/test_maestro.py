"""Pruebas del motor con equipos + análisis post-combate de Maestro-&. python3 tools/test_maestro.py"""
import sys
from pathlib import Path
PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
import _bootstrap  # noqa: F401  (Porydroid + PoryBattle)
from porybattle_engine import Battle, replay, position_value
from maestro_analysis import evaluate_log, evaluate_sandboxed
from core import tre_store as S

U = {"species": "Garchomp", "level": 100, "ability": "Piel Tosca", "nature": "Firme",
     "moves": ["Terremoto", "Garra dragón", "Guillotina", "Roca afilada"], "evs": {"atk": 252, "spe": 252}, "ivs": {}}
E = {"species": "Blastoise", "level": 100, "ability": "Torrente", "nature": "Osada",
     "moves": ["Hidropulso", "Rayo hielo", "Surf", "Cabezazo"], "evs": {"hp": 252, "spa": 252}, "ivs": {}}
B = {**E, "species": "Blastoise"}
res = []
def ok(n, c):
    print("PASA " if c else "FALLA", n); res.append(bool(c))

def _rej(bt):
    try:
        bt.apply({"kind": "move", "name": "Terremoto"}); return False
    except ValueError:
        return True

def fresh():
    return Battle("m", U, E, seed=1, user_team=[U, B], enemy_team=[E, U])

b = fresh()
acts = b.legal_actions("user")
ok("las acciones legales incluyen cambios cuando hay equipo", any(a["kind"] == "switch" for a in acts))
ok("las acciones legales incluyen los 4 movimientos", sum(a["kind"] == "move" for a in acts) == 4)
c = b.clone(); c.apply({"kind": "move", "name": "Terremoto"})
ok("clonar aísla el estado (la original no cambia)", b.turn == 0 and b.enemy.hp == b.enemy.max_hp)
ok("un cambio se ejecuta y mueve el activo", (lambda x: (x.apply({"kind": "switch", "index": 1}), x.user_idx == 1)[1])(fresh()))

b.apply({"kind": "move", "name": "Terremoto"})
log = b.log()
r1 = evaluate_log(log, 5000); r2 = evaluate_log(replay(log).log(), 5000)
ok("reproducir el log da el mismo análisis (determinista)", r1["precision_media"] == r2["precision_media"])
ok("el análisis evalúa las acciones legales (nodos > 0)", r1["nodos_usados"] > 0)
ok("precisión dentro de [0,100]", r1["precision_media"] is None or 0 <= r1["precision_media"] <= 100)
ok("presupuesto agotado marca el análisis como parcial", evaluate_log(log, 1)["parcial"] is True)
ok("análisis en sandbox = análisis local", evaluate_sandboxed(log, 5000, 60)["precision_media"] == r1["precision_media"])

# una decisión mala (cambiar a un activo que no existe en el equipo) se rechaza, no se finge
try:
    fresh().apply({"kind": "switch", "index": 9}); ok("cambio a índice inexistente se rechaza", False)
except (IndexError, ValueError, KeyError):
    ok("cambio a índice inexistente se rechaza", True)

v0 = position_value(Battle("v", U, E, seed=1, user_team=[U, B], enemy_team=[E]))
ok("valor de posición inicial dentro de [-1, 1] y equilibrado (equipo 2 vs 1)", -1.0 <= v0 <= 1.0 and v0 > 0)
try:
    Battle("x", U, E, user_team=[U] * 7)
    ok("equipos de más de 6 se rechazan", False)
except ValueError:
    ok("equipos de más de 6 se rechazan", True)

# reemplazo obligatorio tras KO: el movimiento se rechaza, el cambio se acepta y queda registrado
kb = Battle("ko", U, E, seed=1, user_team=[U, B], enemy_team=[B])
kb.apply({"kind": "move", "name": "Roca afilada"})
ok("tras el KO del activo, un movimiento se rechaza", (not kb.user.alive) and _rej(kb))
kb.apply({"kind": "switch", "index": 1})
ok("el reemplazo elegido queda registrado en el log", kb.log()["actions"][-1]["user"] == {"kind": "switch", "index": 1})
try:
    Battle("sw", U, E, seed=1, user_team=[U, B]).apply({"kind": "switch", "index": 0})
    ok("cambiar al Pokémon que ya está activo se rechaza", False)
except ValueError:
    ok("cambiar al Pokémon que ya está activo se rechaza", True)


# ===========================================================================================
# Maestro-& 0.3.0 — M1 (contrato del resultado), M2 (robustez del sandbox), M3 (alcance),
# M5 (explicación de decisiones) y perfiles.
# ===========================================================================================
import copy
import json
import math
import multiprocessing as mp
import os
import shutil
import subprocess
import tempfile
import time
import maestro_analysis as MA
import perfil as PF
import calibrar as CAL
from esquema import validar_resultado

FIX = PKG / "tests" / "fixtures"
LOG_FIX = json.loads((FIX / "log_ejemplo_v1.json").read_text(encoding="utf-8"))
RES_FIX = json.loads((FIX / "resultado_v1.json").read_text(encoding="utf-8"))

def lanza(fn, exc=ValueError, contiene=None):
    try:
        fn()
    except exc as e:
        return contiene is None or contiene in str(e)
    return False

def solo_error(r, contiene=None):
    return isinstance(r, dict) and set(r) == {"error"} and (contiene is None or contiene in r["error"])

b200 = Battle("m200", U, E, seed=1, user_team=[U, B], enemy_team=[E, U]); b200.autoplay("best")
LOG200 = b200.log()
FULL = evaluate_log(LOG200, 5000)

# ---- M1: contrato del resultado ----------------------------------------------------------
ok("M1 el ejemplo congelado cumple el esquema v1", validar_resultado(RES_FIX) == [])
ok("M1 el ejemplo tiene una decisión clave (si no, las pruebas de 'motivo' serían vacías)", len(RES_FIX["turnos_clave"]) >= 1)
vivo = evaluate_log(LOG_FIX, 5000)
ok("M1 el resultado real cumple el esquema v1", validar_resultado(vivo) == [])
ok("M1 el resultado real tiene los mismos campos y tipos que el ejemplo congelado",
   set(vivo) == set(RES_FIX) and all(type(vivo[k]) is type(RES_FIX[k]) for k in RES_FIX)
   and all(set(a) == set(b) for a, b in zip(vivo["detalle"], RES_FIX["detalle"]))
   and all(set(a) == set(b) for a, b in zip(vivo["turnos_clave"], RES_FIX["turnos_clave"])))

def mut(f):
    r = copy.deepcopy(RES_FIX); f(r); return r
mutaciones = {
    "falta un campo": lambda r: r.pop("perfil"),
    "campo no previsto": lambda r: r.update(extra=1),
    "precision_media como texto": lambda r: r.update(precision_media="87.96"),
    "decisiones como booleano": lambda r: r.update(decisiones=True),
    "decisiones != len(detalle)": lambda r: r.update(decisiones=r["decisiones"] + 1),
    "precisión > 100": lambda r: r["detalle"][0].update(precision=101),
    "valor fuera de [-1, 1]": lambda r: r["detalle"][0].update(valor_elegida=1.5),
    "valor NaN": lambda r: r["detalle"][0].update(valor_elegida=float("nan")),
    "parcial con todos los turnos": lambda r: r.update(parcial=True),
    "no parcial con turnos sin cubrir": lambda r: r.update(turnos_totales=r["turnos_totales"] + 3),
    "nodos por encima del presupuesto": lambda r: r.update(nodos_usados=r["presupuesto_nodos"] + 1),
    "clave sin motivo": lambda r: r["turnos_clave"][0].pop("motivo"),
    "clave que no está en el detalle": lambda r: r["turnos_clave"][0].update(precision=10.0),
    "detalle desordenado": lambda r: r["detalle"].reverse(),
    "media que no cuadra": lambda r: r.update(precision_media=50.0),
    "media null con decisiones": lambda r: r.update(precision_media=None),
    "mejor vale menos que la elegida": lambda r: r["detalle"][0].update(valor_mejor=-0.9),
    "esquema de otra versión": lambda r: r.update(esquema=2),
}
rechazadas = {n: validar_resultado(mut(f)) for n, f in mutaciones.items()}
ok("M1 el validador rechaza cada una de las %d mutaciones del ejemplo" % len(mutaciones),
   all(rechazadas.values()))
if not all(rechazadas.values()):
    print("   NO rechazadas:", [n for n, e in rechazadas.items() if not e])
ok("M1 la respuesta de error es exactamente {'error': texto}",
   validar_resultado({"error": "x"}) == [] and validar_resultado({"error": ""}) != []
   and validar_resultado({"error": "x", "a": 1}) != [] and validar_resultado("x") != [])

# ---- M2: robustez del sandbox -------------------------------------------------------------
ok("M2 log de 200 turnos: análisis completo, una decisión por turno, esquema válido",
   len(LOG200["actions"]) == 200 and FULL["decisiones"] == 200 and not FULL["parcial"] and validar_resultado(FULL) == [])
sb200 = evaluate_sandboxed(LOG200, 5000, 60)
ok("M2 log de 200 turnos: el sandbox da exactamente el mismo resultado que el análisis local", sb200 == FULL)

barrido = {b: evaluate_log(LOG200, b) for b in range(1, 41)}
ok("M2 con presupuestos 1..40 el resultado cumple el esquema y marca parcial",
   all(validar_resultado(r) == [] and r["parcial"] for r in barrido.values()))
ok("M2 con presupuesto parcial, cada decisión devuelta es idéntica a la del análisis completo (no se puntúa un turno a medias)",
   all(r["detalle"] == FULL["detalle"][:r["decisiones"]] for r in barrido.values()))
ok("M2 un presupuesto que corta a mitad de turno (3 de 5 acciones) no puntúa ese turno",
   barrido[3]["decisiones"] == 0 and barrido[3]["precision_media"] is None and barrido[3]["nodos_usados"] == 3)
ok("M2 presupuesto = nodos necesarios: completo, no parcial",
   not evaluate_log(LOG200, FULL["nodos_usados"])["parcial"])
ok("M2 presupuesto = nodos necesarios - 1: parcial y con menos decisiones",
   (lambda r: r["parcial"] and r["decisiones"] < 200)(evaluate_log(LOG200, FULL["nodos_usados"] - 1)))
ok("M2 presupuesto 1 con el sandbox: parcial, sin decisiones, sin inventar precisión",
   (lambda r: r["parcial"] and r["decisiones"] == 0 and r["precision_media"] is None and validar_resultado(r) == [])
   (evaluate_sandboxed(LOG200, 1, 60)))

malos_presupuestos = [0, -1, True, "5", 1.5]
ok("M2 presupuestos no válidos lanzan ValueError (0 ya no se convierte en silencio en el valor por defecto)",
   all(lanza(lambda b=b: evaluate_log(LOG_FIX, b), ValueError, "presupuesto") for b in malos_presupuestos))
ok("M2 presupuestos no válidos en el sandbox devuelven solo {'error': ...}",
   all(solo_error(evaluate_sandboxed(LOG_FIX, b, 60), "presupuesto") for b in malos_presupuestos))
ok("M2 tiempos límite no válidos devuelven solo {'error': ...}",
   all(solo_error(evaluate_sandboxed(LOG_FIX, 100, t), "tiempo") for t in (0, -1, True, "x")))

def con(f):
    l = copy.deepcopy(LOG_FIX); f(l); return l
logs_rotos = {
    "sin spec": lambda l: l.pop("spec"),
    "spec sin seed": lambda l: l["spec"].pop("seed"),
    "equipo vacío": lambda l: l["spec"].update(user_team=[]),
    "actions no es lista": lambda l: l.update(actions="x"),
    "acción desconocida": lambda l: l["actions"][0]["user"].update(kind="volar"),
    "cambio sin índice": lambda l: l["actions"][0].update(user={"kind": "switch"}),
    "cambio a un índice que no existe": lambda l: l["actions"][0].update(user={"kind": "switch", "index": 9}),
    "movimiento que el Pokémon no tiene": lambda l: l["actions"][0].update(user={"kind": "move", "name": "Hiperrayo"}),
}
rot_local = {n: lanza(lambda f=f: evaluate_log(con(f), 100), ValueError, "log inválido") for n, f in logs_rotos.items()}
ok("M2 un log mal formado o imposible lanza ValueError('log inválido: ...'), nunca un resultado",
   all(rot_local.values()))
if not all(rot_local.values()):
    print("   sin error claro:", [n for n, v in rot_local.items() if not v])
ok("M2 el sandbox convierte esos mismos logs en {'error': 'log inválido: ...'}",
   all(solo_error(evaluate_sandboxed(con(f), 100, 60), "log inválido") for f in logs_rotos.values()))
ok("M2 log sin acciones: resultado válido, sin decisiones y no parcial",
   (lambda r: validar_resultado(r) == [] and r["decisiones"] == 0 and not r["parcial"] and r["precision_media"] is None)
   (evaluate_log({"spec": LOG_FIX["spec"], "actions": []}, 10)))

# spawn = lo que usa Windows. Se prueba aquí en un proceso nuevo y con la protección __main__ que Windows exige.
tmp_sp = Path(tempfile.mkdtemp(prefix="maestro_spawn_"))
try:
    (tmp_sp / "corre_spawn.py").write_text(
        "import json, sys\n"
        f"sys.path.insert(0, {str(PKG)!r})\n"
        "import maestro_analysis as M\n"
        "if __name__ == '__main__':\n"
        f"    log = json.load(open({str(FIX / 'log_ejemplo_v1.json')!r}, encoding='utf-8'))\n"
        "    print(json.dumps(M.evaluate_sandboxed(log, 5000, 60)))\n", encoding="utf-8")
    env = {**os.environ, "MAESTRO_MP_CONTEXT": "spawn"}
    rs = subprocess.run([sys.executable, str(tmp_sp / "corre_spawn.py")], capture_output=True, text=True, env=env,
                        cwd=str(tmp_sp), timeout=120)
    ok("M2 el sandbox con contexto 'spawn' (como Windows) funciona y da el mismo resultado que el local",
       rs.returncode == 0 and json.loads(rs.stdout.strip().splitlines()[-1]) == vivo)
    if rs.returncode != 0:
        print(rs.stderr[-600:])
finally:
    shutil.rmtree(tmp_sp, ignore_errors=True)
os.environ["MAESTRO_MP_CONTEXT"] = "volar"
ok("M2 un contexto de multiprocessing no válido da un error explícito",
   solo_error(evaluate_sandboxed(LOG_FIX, 100, 60), "MAESTRO_MP_CONTEXT"))
del os.environ["MAESTRO_MP_CONTEXT"]

_orig_eval = MA.evaluate_log
try:
    MA.evaluate_log = lambda *a, **k: time.sleep(30)
    t0 = time.monotonic(); r_to = evaluate_sandboxed(LOG_FIX, 100, 0.5); dt = time.monotonic() - t0
    ok("M2 proceso colgado: error por tiempo límite, sin resultado parcial y sin esperar de más",
       solo_error(r_to, "no terminó") and dt < 5)
    ok("M2 tras el tiempo límite no queda ningún proceso hijo vivo", mp.active_children() == [])
    MA.evaluate_log = lambda *a, **k: os._exit(3)
    t0 = time.monotonic(); r_cr = evaluate_sandboxed(LOG_FIX, 100, 30); dt = time.monotonic() - t0
    ok("M2 proceso que muere: error explícito con el código de salida, sin esperar al tiempo límite",
       solo_error(r_cr, "terminó sin resultado") and "3" in r_cr["error"] and dt < 5)
    def _boom(*a, **k): raise RuntimeError("boom")
    MA.evaluate_log = _boom
    ok("M2 excepción inesperada en el análisis: error con tipo y mensaje",
       solo_error(evaluate_sandboxed(LOG_FIX, 100, 30), "RuntimeError: boom"))
finally:
    MA.evaluate_log = _orig_eval

# ---- M3: alcance declarado ---------------------------------------------------------------
ok("M3 el resultado declara qué no evalúa (objetos, estados, clima y terreno)",
   all(w in vivo["alcance"] for w in ("objetos", "estados", "clima", "terreno")) and vivo["alcance"] == RES_FIX["alcance"])

# ---- M5: explicación de decisiones -----------------------------------------------------
ok("M5 cada decisión clave trae un motivo con la elegida, la mejor y los valores ya calculados",
   all(k["elegida"] in k["motivo"] and k["mejor"] in k["motivo"]
       and f"{k['valor_elegida']:+.3f}".replace(".", ",") in k["motivo"]
       and f"{k['valor_mejor']:+.3f}".replace(".", ",") in k["motivo"]
       and f"{k['precision']:.1f}".replace(".", ",") in k["motivo"]
       for k in vivo["turnos_clave"]) and len(vivo["turnos_clave"]) >= 1)
_B, _PV = MA.Battle, MA.position_value
try:
    def _no(*a, **k): raise AssertionError("explicar no debe simular")
    MA.Battle, MA.position_value = _no, _no
    ok("M5 explicar() solo usa valores ya calculados: funciona sin motor ni simulaciones",
       all(MA.explicar({c: k[c] for c in k if c != "motivo"}, 2.0) == k["motivo"] for k in vivo["turnos_clave"]))
finally:
    MA.Battle, MA.position_value = _B, _PV
v_est = evaluate_log(LOG_FIX, 5000, "estricto")
ok("M5 con más decisiones clave (perfil estricto) hay más motivos y NO hay más nodos simulados",
   len(v_est["turnos_clave"]) > len(vivo["turnos_clave"]) and v_est["nodos_usados"] == vivo["nodos_usados"]
   and all(k["motivo"] for k in v_est["turnos_clave"]) and validar_resultado(v_est) == [])

# ---- perfiles ----------------------------------------------------------------------------
ok("el resultado dice qué perfil se usó", vivo["perfil"] == "base" and v_est["perfil"] == "estricto")
ok("empate con la mejor: 'mejor' es la elegida y la precisión es 100",
   all(d["mejor"] == d["elegida"] for d in FULL["detalle"] if d["precision"] == 100.0)
   and any(d["precision"] == 100.0 for d in FULL["detalle"]))
ok("perfil desconocido o con nombre peligroso: ValueError y, en el sandbox, {'error': ...}",
   lanza(lambda: evaluate_log(LOG_FIX, 100, "nope"), ValueError, "desconocido")
   and lanza(lambda: evaluate_log(LOG_FIX, 100, "../config"), ValueError, "no válido")
   and solo_error(evaluate_sandboxed(LOG_FIX, 100, 60, "nope"), "desconocido"))

tmp_pf = Path(tempfile.mkdtemp(prefix="maestro_perfiles_"))
_DIR = PF.DIR
try:
    shutil.copy(_DIR / "config.json", tmp_pf / "config.json")
    (tmp_pf / "perfiles").mkdir()
    def perfil_tmp(nombre, sobre):
        (tmp_pf / "perfiles" / f"{nombre}.json").write_text(json.dumps({"nombre": nombre, "sobre": sobre}), encoding="utf-8")
    PF.DIR = tmp_pf
    perfil_tmp("base", {})
    perfil_tmp("ancho", {"valor_rango": 4.0})
    anc = evaluate_log(LOG_FIX, 5000, "ancho")
    ok("un perfil con otro valor_rango cambia las precisiones (todas >= las de base, alguna mayor)",
       validar_resultado(anc) == [] and all(a["precision"] >= b["precision"] for a, b in zip(anc["detalle"], vivo["detalle"]))
       and any(a["precision"] > b["precision"] for a, b in zip(anc["detalle"], vivo["detalle"])))
    ok("calibrar.medir usa el perfil pedido (no solo su umbral)",
       CAL.medir([LOG_FIX], "ancho")["media"] > CAL.medir([LOG_FIX], "base")["media"])
    ok("calibrar.medir cuenta las partidas con análisis parcial",
       (lambda m: m["parciales"] == 1 and m["decisiones"] == 0)(CAL.medir([LOG200], "base", presupuesto_nodos=3))
       and CAL.medir([LOG_FIX], "base")["parciales"] == 0)
    invalidos = {"valor_rango": 0, "umbral_clave": 150, "presupuesto_nodos": True, "timeout_s": -5, "nice": 99, "inventada": 1}
    res_inv = {}
    for k, v in invalidos.items():
        perfil_tmp("malo", {k: v})
        res_inv[k] = lanza(lambda: PF.cargar("malo"), ValueError)
    ok("un perfil con un valor fuera de rango o una clave inventada falla al cargar", all(res_inv.values()))
finally:
    PF.DIR = _DIR
    shutil.rmtree(tmp_pf, ignore_errors=True)

ok("VERSION coincide con plugin.json",
   (PKG / "VERSION").read_text(encoding="utf-8").strip() == json.loads((PKG / "plugin.json").read_text(encoding="utf-8"))["version"])


# ===========================================================================================
# Maestro-& 0.4.0 — horizonte de varias rondas y criterios de estrategia (valoracion.py)
# ===========================================================================================
import valoracion as VAL
import porybattle_engine as PBE

def mk(sp, hab, nat, mv, evs): return {"species": sp, "level": 100, "ability": hab, "nature": nat, "moves": mv, "evs": evs, "ivs": {}}
PG = mk("Garchomp", "Piel Tosca", "Firme", ["Terremoto", "Garra dragón", "Guillotina", "Roca afilada"], {"atk": 252, "spe": 252})
PB = mk("Blastoise", "Torrente", "Osada", ["Hidropulso", "Rayo hielo", "Surf", "Cabezazo"], {"hp": 252, "spa": 252})
PC = mk("Charizard", "Mar Llamas", "Modesta", ["Lanzallamas", "Pulso dragón", "Terremoto", "Vuelo"], {"spa": 252, "spe": 252})
PV = mk("Venusaur", "Espesura", "Modesta", ["Energibola", "Bomba lodo", "Rayo solar", "Terremoto"], {"spa": 252, "hp": 252})

def duelo(user_team, enemy_team, seed=3):
    return Battle("t", user_team[0], enemy_team[0], seed=seed, user_team=user_team, enemy_team=enemy_team)

def jugador_simple(bt):
    """Regla del jugador de la proyección (independiente de Maestro): primer movimiento; cambia si baja del 35 %."""
    sw = [a for a in bt.legal_actions("user") if a["kind"] == "switch"]
    if not bt.user.alive or (bt.user.hp_pct < 35 and sw):
        return sw[0]
    return {"kind": "move", "name": bt.user.moves[0]["name"]}

bp = duelo([PC, PV, PG], [PB, PG, PC])
while not bp.finished and bp.turn < 40:
    bp.apply(jugador_simple(bp))
LOG_PROY = bp.log()

def referencia_una_ronda(log):
    """Implementación aparte del análisis de 0.3.0 (una ronda, solo vida), para comprobar que `base` no cambió."""
    sp = log["spec"]
    real = Battle(sp["battle_id"], sp["user_team"][0], sp["enemy_team"][0], difficulty=sp["difficulty"], seed=sp["seed"],
                  user_team=sp["user_team"], enemy_team=sp["enemy_team"])
    salida, nodos = [], 0
    for rec in log["actions"]:
        st = real.clone(); vals = {}
        for a in st.legal_actions("user"):
            c = st.clone()
            try: c.apply(a)
            except ValueError: continue
            nodos += 1; vals[json.dumps(a, sort_keys=True)] = PBE.position_value(c)
        ch = vals[json.dumps(rec["user"], sort_keys=True)]
        mejor = max(vals.values())
        salida.append((rec["turn"], round(100 * (1 - max(0.0, mejor - ch) / 2.0), 2), round(ch, 3), round(mejor if mejor > ch else ch, 3)))
        real.apply(rec["user"], rec["enemy"])
    return salida, nodos

for nombre_log, lg_ in (("el ejemplo congelado", LOG_FIX), ("el log de 200 turnos", LOG200), ("la proyección 3v3", LOG_PROY)):
    r_ = evaluate_log(lg_, 5000)
    ref_, nodos_ref = referencia_una_ronda(lg_)
    ok(f"0.4 compatibilidad: el perfil base da lo mismo que 0.3.0 en {nombre_log} (precisión, valores y nodos)",
       [(d["turno"], d["precision"], d["valor_elegida"], d["valor_mejor"]) for d in r_["detalle"]] == ref_
       and r_["nodos_usados"] == nodos_ref and r_["horizonte"] == 1)

# ---- los cuatro criterios, uno a uno ----------------------------------------------------------
estados_prueba = []
rr_ = duelo(LOG_PROY["spec"]["user_team"], LOG_PROY["spec"]["enemy_team"])
for rec in LOG_PROY["actions"]:
    estados_prueba.append(rr_.clone()); rr_.apply(rec["user"], rec["enemy"])
estados_prueba.append(rr_)   # incluye el estado final (partida terminada)
PESOS_MIX = {"vivos": 0.1, "matchup": 0.15, "velocidad": 0.05, "reserva": 0.1}
ok("criterios: sin pesos, el valor es EXACTAMENTE el de PoryBattle en todos los estados de la partida",
   all(VAL.valor(e_, {}) == PBE.position_value(e_) for e_ in estados_prueba))
ok("criterios: todos los criterios y el valor mezclado quedan en [-1, 1] en todos los estados",
   all(-1 <= t_ <= 1 for e_ in estados_prueba for t_ in VAL.terminos(e_).values())
   and all(-1 <= VAL.valor(e_, PESOS_MIX) <= 1 for e_ in estados_prueba))
ok("criterios: con pesos, el valor es (1 - suma) * vida + suma(peso * criterio), calculado aparte",
   all(abs(VAL.valor(e_, PESOS_MIX) - ((1 - sum(PESOS_MIX.values())) * PBE.position_value(e_)
        + sum(w_ * VAL.terminos(e_)[k_] for k_, w_ in PESOS_MIX.items()))) < 1e-12
       for e_ in estados_prueba if not e_.finished))
ok("criterios: al terminar la partida, el valor es +1 o -1 aunque haya pesos",
   estados_prueba[-1].finished and VAL.valor(estados_prueba[-1], PESOS_MIX) == PBE.position_value(estados_prueba[-1]) == -1.0)

gc = duelo([PG, PV], [PC, PB])        # tu Garchomp contra su Charizard
cg = duelo([PC, PV], [PG, PB])        # al revés
t_gc, t_cg = VAL.terminos(gc), VAL.terminos(cg)
ok("matchup: Garchomp (Roca Afilada, 4x) contra Charizard es favorable y el cara a cara es antisimétrico",
   t_gc["matchup"] > 0 and abs(t_gc["matchup"] + t_cg["matchup"]) < 1e-12)
vel_gc = 1.0 if gc.user.stats["spe"] >= gc.enemy.stats["spe"] else -1.0
ok("velocidad: +1 si tu activo actúa antes (empate: tú) y -1 si no, igual que el orden real del motor",
   t_gc["velocidad"] == vel_gc and (t_cg["velocidad"] == -vel_gc or gc.user.stats["spe"] == gc.enemy.stats["spe"])
   and gc.user.stats["spe"] != gc.enemy.stats["spe"])
caido = duelo([PC, PV, PG], [PB, PG, PC]); caido.user_team[1].hp = 0
ok("vivos: 2 de 3 contra 3 de 3 vale -1/3", abs(VAL.terminos(caido)["vivos"] + 1 / 3) < 1e-12)
con_buena_reserva = duelo([PV, PG], [PC])    # Venusaur al frente y Garchomp (buena respuesta a Charizard) en el banquillo
con_mala_reserva = duelo([PV, PV], [PC])
ok("reserva: tener en el banquillo una buena respuesta al activo rival puntúa más que no tenerla",
   VAL.terminos(con_buena_reserva)["reserva"] > VAL.terminos(con_mala_reserva)["reserva"]
   and VAL.terminos(con_buena_reserva)["reserva"] > 0)
sin_activo = duelo([PC, PV, PG], [PB, PG, PC]); sin_activo.user.hp = 0
tt = VAL.terminos(sin_activo)
ok("sin activo (reemplazo pendiente) matchup, velocidad y reserva valen 0: no se inventa el cara a cara",
   tt["matchup"] == 0.0 and tt["velocidad"] == 0.0 and tt["reserva"] == 0.0)

# ---- perfiles: horizonte y pesos ----------------------------------------------------------------
tmp_h = Path(tempfile.mkdtemp(prefix="maestro_hz_"))
_DIR2 = PF.DIR
try:
    shutil.copy(_DIR2 / "config.json", tmp_h / "config.json"); (tmp_h / "perfiles").mkdir()
    PF.DIR = tmp_h
    def perfil_h(sobre):
        (tmp_h / "perfiles" / "x.json").write_text(json.dumps({"sobre": sobre}), encoding="utf-8")
    invalidos_h = [{"horizonte": 0}, {"horizonte": 5}, {"horizonte": True}, {"horizonte": 1.5}, {"horizonte": "3"},
                   {"pesos": {"inventado": 0.1}}, {"pesos": {"vivos": -0.1}}, {"pesos": {"vivos": 1.2}},
                   {"pesos": {"vivos": 0.7, "matchup": 0.5}}, {"pesos": [0.1]}, {"pesos": {"vivos": True}}]
    rech = []
    for sobre_ in invalidos_h:
        perfil_h(sobre_); rech.append(lanza(lambda: PF.cargar("x"), ValueError))
    ok("perfiles: horizonte o pesos fuera de rango, de otro tipo o con criterios inventados fallan al cargar", all(rech))
    perfil_h({"horizonte": 4, "pesos": {"vivos": 0.5, "matchup": 0.5}})
    ok("perfiles: un horizonte y unos pesos válidos (suma exactamente 1) cargan", PF.cargar("x")["horizonte"] == 4)
finally:
    PF.DIR = _DIR2
    shutil.rmtree(tmp_h, ignore_errors=True)
ok("los perfiles incluidos cargan: base (1 ronda, sin pesos), profundo y estrategico (3 rondas)",
   PF.cargar("base")["horizonte"] == 1 and PF.cargar("base")["pesos"] == {}
   and PF.cargar("profundo")["horizonte"] == 3 and PF.cargar("profundo")["pesos"] == {}
   and PF.cargar("estrategico")["horizonte"] == 3 and sum(PF.cargar("estrategico")["pesos"].values()) < 1
   and {"base", "estricto", "profundo", "estrategico"} <= set(PF.listar()))

# ---- horizonte: el caso del turno 5 y el del turno 9 --------------------------------------------
r_base = evaluate_log(LOG_PROY, 20000, "base")
r_prof = evaluate_log(LOG_PROY, 20000, "profundo")
r_estr = evaluate_log(LOG_PROY, 20000, "estrategico")
def turno_(r, n): return next(d for d in r["detalle"] if d["turno"] == n)
ok("horizonte: a 1 ronda, en el turno 5 la mejor es un movimiento y se da 92,4 % a Energibola (como en 0.3.0)",
   turno_(r_base, 5)["mejor"] != "cambio a 2" and turno_(r_base, 5)["elegida"] == "Energibola" and turno_(r_base, 5)["precision"] > 90)
ok("horizonte: a 3 rondas, en el turno 5 la mejor es sacar a Garchomp (cambio a 2) y Energibola pasa a decisión clave",
   turno_(r_prof, 5)["mejor"] == "cambio a 2" and turno_(r_prof, 5)["precision"] < 70
   and 5 in [k["turno"] for k in r_prof["turnos_clave"]])
ok("horizonte + criterios: el perfil estratégico también recomienda a Garchomp en el turno 5",
   turno_(r_estr, 5)["mejor"] == "cambio a 2" and turno_(r_estr, 5)["precision"] < turno_(r_base, 5)["precision"])
ok("horizonte: en el turno 9, Roca Afilada gana el combate en 3 rondas (+1) y Terremoto lo pierde (-1): precisión 0",
   (lambda d: d["mejor"] == "Roca Afilada" and d["valor_mejor"] == 1.0 and d["valor_elegida"] == -1.0 and d["precision"] == 0.0)(turno_(r_prof, 9)))
ok("horizonte: el motivo dice a cuántas rondas está el valor; con 1 ronda el texto no cambia",
   all("a 3 rondas" in k["motivo"] for k in r_prof["turnos_clave"]) and len(r_prof["turnos_clave"]) > 0
   and all("rondas" not in k["motivo"] for k in r_base["turnos_clave"]) and len(r_base["turnos_clave"]) > 0)
ok("los tres resultados cumplen el esquema y declaran su perfil y horizonte",
   all(validar_resultado(r) == [] for r in (r_base, r_prof, r_estr))
   and [(r["perfil"], r["horizonte"]) for r in (r_base, r_prof, r_estr)] == [("base", 1), ("profundo", 3), ("estrategico", 3)])
ok("el análisis es determinista (dos ejecuciones iguales) con horizonte y pesos",
   evaluate_log(LOG_PROY, 20000, "estrategico") == r_estr)

# nodos: cada ronda simulada cuenta exactamente uno
llamadas = [0]
_apply_orig = PBE.Battle.apply
def _apply_contado(self, *a, **k):
    r_ = _apply_orig(self, *a, **k); llamadas[0] += 1; return r_
try:
    PBE.Battle.apply = _apply_contado
    r_cont = evaluate_log(LOG_PROY, 20000, "estrategico")
finally:
    PBE.Battle.apply = _apply_orig
ok("nodos_usados es exactamente el número de rondas simuladas (aplicaciones del motor, sin contar la repetición del log)",
   r_cont["nodos_usados"] == llamadas[0] - len(LOG_PROY["actions"]) and r_cont["nodos_usados"] > r_base["nodos_usados"])
ok("a 3 rondas se simula más que a 1 (coste visible en nodos_usados)", r_prof["nodos_usados"] > 3 * r_base["nodos_usados"])

# presupuesto con horizonte: nunca se puntúa un turno a medias
barrido_h = {b_: evaluate_log(LOG_PROY, b_, "estrategico") for b_ in range(1, 120, 3)}
ok("presupuesto con horizonte 3: cada decisión devuelta es idéntica a la del análisis completo y el esquema se cumple",
   all(validar_resultado(r) == [] and r["detalle"] == r_estr["detalle"][:r["decisiones"]] for r in barrido_h.values())
   and any(r["parcial"] for r in barrido_h.values()))
ok("presupuesto con horizonte 3: justo el necesario completa; uno menos queda parcial",
   not evaluate_log(LOG_PROY, r_estr["nodos_usados"], "estrategico")["parcial"]
   and evaluate_log(LOG_PROY, r_estr["nodos_usados"] - 1, "estrategico")["parcial"])
ok("el sandbox con perfil estratégico da el mismo resultado que el análisis local",
   evaluate_sandboxed(LOG_PROY, 20000, 60, "estrategico") == r_estr)
cal_ = CAL.medir([LOG_PROY], "profundo")
ok("calibrar.medir informa del horizonte y mide con el perfil completo (la media baja respecto a base)",
   cal_["horizonte"] == 3 and cal_["media"] < CAL.medir([LOG_PROY], "base")["media"])
rechazo_h = {}
for nombre_m, f_m in {"horizonte 0": lambda r: r.update(horizonte=0), "horizonte 5": lambda r: r.update(horizonte=5),
                      "horizonte como texto": lambda r: r.update(horizonte="3"), "sin horizonte": lambda r: r.pop("horizonte")}.items():
    rechazo_h[nombre_m] = validar_resultado(mut(f_m))
ok("el esquema rechaza un horizonte ausente, fuera de [1, 4] o de otro tipo", all(rechazo_h.values()) and len(rechazo_h) == 4)

print(f"\n{sum(res)}/{len(res)} OK")
sys.exit(0 if all(res) else 1)
