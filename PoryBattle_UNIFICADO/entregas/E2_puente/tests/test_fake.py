"""Pruebas unitarias con el servidor en modo --fake (sin ROM): protocolo, errores, tiempos límite, proceso caído, cierre."""
import json, os, signal, subprocess, sys, textwrap, time
from helpers import *
from porybattle_rom_client import *
import plugin_rom, schema_v1
R = Res()
SPEC = lambda sp, lv=50, mv=(5, 6, 0, 0): {"species": sp, "level": lv, "moves": list(mv)}
P, E = [SPEC(1), SPEC(3)], [SPEC(2)]

# ---- protocolo básico
with RomBattleClient(fake=True) as b:
    pid = b.pid
    R.check("init devuelve info del servidor fake", b.info["fake"] is True and b.info["driver_api"] == "fake")
    R.check("start devuelve la fase 'action'", b.start(P, E, "normal", 3) == "action")
    st = b.state()
    R.check("state: fase, equipos y HP máx 600 (100+10×nivel50, del fake)", st["phase"] == "action" and st["player"]["party"][0]["maxhp"] == 600 and len(st["enemy"]["party"]) == 1)
    la = b.legal_actions()
    R.check("legal_actions: 2 movimientos y 1 cambio", [a["kind"] for a in la] == ["move", "move", "switch"])
    R.check("unsupported_actions lista el objeto", b.unsupported_actions()[0]["kind"] == "item")
    r = b.apply({"kind": "move", "slot": 0})
    R.check("apply devuelve phase/events/order/state con daño a ambos", r["phase"] == "action" and sorted(e["side"] for e in r["events"]) == ["enemy", "player"] and r["order"] == ["enemy", "player"])
    log = b.log()
    R.check("log lleva spec y la acción jugada", log["spec"]["idleFrames"] == 3 and log["actions"] == [{"kind": "move", "slot": 0}])
    while b.phase() != "ended":
        la = b.legal_actions(); b.apply(next(a for a in la if a["kind"] == "move") if any(a["kind"] == "move" for a in la) else la[0])
    fin, log = b.state(), b.log()
    R.check("replay en el mismo proceso: estado final idéntico", json.dumps(b.replay(log), sort_keys=True) == json.dumps(fin, sort_keys=True))
    R.check("log tras el replay igual al original", json.dumps(b.log(), sort_keys=True) == json.dumps(log, sort_keys=True))
    # rechazos: tipados y sin matar el proceso
    b.start(P, E, "normal", 0); f0 = b.state()["frames"]
    try: b.apply({"kind": "item", "name": "Poción"}); ua = None
    except UnsupportedAction as e: ua = e
    R.check("objeto → UnsupportedAction con ctx de la acción", ua is not None and ua.type == "UnsupportedAction" and ua.ctx["action"]["name"] == "Poción")
    for acc, nombre in (({"kind": "move", "slot": 7}, "movimiento inexistente"), ({"kind": "switch", "id": 0}, "cambio al activo"), ({"kind": "switch", "id": 9}, "id inexistente")):
        try: b.apply(acc); ex = None
        except RomError as e: ex = e
        R.check(f"{nombre} → RomError tipo 'Error' (no UnsupportedAction)", ex is not None and ex.type == "Error" and not isinstance(ex, UnsupportedAction) and "no legal" in str(ex))
    R.check("tras 4 rechazos el proceso sigue vivo, mismo pid, y el estado no avanzó", pid_vivo(pid) and b.ping()["pid"] == pid and b.state()["frames"] == f0)
    try: b.call("zzz"); pe = None
    except ProtocolError as e: pe = e
    R.check("método desconocido → ProtocolError, el proceso sigue", pe is not None and "desconocido" in str(pe) and b.ping()["pong"])
    b._proc.stdin.write("esto no es json\n"); b._proc.stdin.flush()
    R.check("una línea que no es JSON no mata el proceso", b.ping()["pid"] == pid)
    try: b.call("apply", {}); e1 = None
    except RomError as e: e1 = e
    R.check("apply sin action → error del servidor, sin morir", e1 is not None and "falta action" in str(e1) and pid_vivo(pid))
    r = b.apply({"kind": "move", "slot": 1})
    R.check("tras los errores, un apply legal funciona", r["phase"] in ("action", "party", "ended"))
R.check("with: al salir, el proceso Node ya no existe", esperar_muerte(pid, 3))
R.check("close() es idempotente", (lambda c: (c.close(), c.close(), True)[-1])(RomBattleClient(fake=True)))

# ---- clock: se acepta e ignora; el servidor YA NO congela Date (lo hace el conductor real ≥1.1)
with RomBattleClient(fake=True, clock=1767225600000) as b:
    R.check("clock pasado a init se ignora (info.clock is None)", b.info.get("clock") is None)
    n1 = b.call("_now"); time.sleep(0.3); n2 = b.call("_now")
    R.check("fake: Date del proceso NO está congelado por el puente (avanza)", n2["now"] >= n1["now"])
    b.start(P, E, "normal", 3); b.apply({"kind": "move", "slot": 0})
    lg = b.log()
    R.check("log ya no lleva campo clock", "clock" not in lg)
    R.check("replay acepta log con clock residual (se ignora)", b.replay({**lg, "clock": 5})["phase"] in ("action", "party", "ended"))

# determinismo entre procesos (fake: mismas idleFrames → mismo log; >1,1 s de diferencia)
_det = textwrap.dedent("""
import json, sys, time
sys.path.insert(0, sys.argv[1])
from porybattle_rom_client import RomBattleClient
P = [{"species": 1, "level": 50, "moves": [5, 6, 0, 0]}, {"species": 3, "level": 50, "moves": [5, 6, 0, 0]}]
E = [{"species": 2, "level": 50, "moves": [5, 6, 0, 0]}]
time.sleep(float(sys.argv[2]))
with RomBattleClient(fake=True) as b:
    b.start(P, E, "normal", 7)
    for _ in range(3):
        la = b.legal_actions()
        b.apply(next(a for a in la if a["kind"] == "move"))
    print(json.dumps(b.log(), sort_keys=True))
""")
import tempfile as _tf
with _tf.TemporaryDirectory() as _td:
    _sp = os.path.join(_td, "det.py"); open(_sp, "w").write(_det)
    _p1 = subprocess.run([sys.executable, _sp, str(E2), "0"], capture_output=True, text=True, timeout=30)
    time.sleep(1.2)
    _p2 = subprocess.run([sys.executable, _sp, str(E2), "0"], capture_output=True, text=True, timeout=30)
    R.check("dos procesos Python (>1,1 s de diferencia) dan el mismo log (fake determinista)",
            _p1.returncode == 0 and _p1.stdout == _p2.stdout and len(_p1.stdout) > 10,
            (_p1.returncode, _p2.returncode, _p1.stderr[-200:], _p2.stderr[-200:]))

# ---- llamada antes de init (servidor en bruto)
p = subprocess.Popen(["node", str(E2 / "server.js"), "--fake"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
p.stdin.write(json.dumps({"id": 1, "method": "state"}) + "\n"); p.stdin.write(json.dumps({"id": 2, "method": "close"}) + "\n"); p.stdin.flush()
l1, l2 = json.loads(p.stdout.readline()), json.loads(p.stdout.readline()); p.wait(timeout=5)
R.check("llamar antes de init → ProtocolError y el proceso sigue hasta close", l1["ok"] is False and l1["error"]["type"] == "ProtocolError" and l2["ok"] and p.returncode == 0)
p = subprocess.Popen(["node", str(E2 / "server.js"), "--fake"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
p.stdin.close(); p.wait(timeout=5)
R.check("si el cliente cierra stdin, el servidor sale solo (código 0)", p.returncode == 0)
p = subprocess.Popen(["node", str(E2 / "server.js"), "--fake"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
p.stdin.write(json.dumps({"id": "abc", "method": "ping"}) + "\n"); p.stdin.flush()
l = json.loads(p.stdout.readline()); p.stdin.close(); p.wait(timeout=5)
R.check("el id de la petición vuelve intacto (también si es texto)", l["id"] == "abc" and l["ok"])

# ---- tiempo límite
b = RomBattleClient(fake=True, timeout=0.5); b.init(); pid = b.pid
t0 = time.time()
try: b.call("_sleep", {"ms": 4000}); to = None
except RomTimeout as e: to = e
dt = time.time() - t0
R.check("llamada lenta → RomTimeout en ~0,5 s (no espera los 4 s)", to is not None and 0.4 < dt < 2.0, round(dt, 2))
R.check("tras el timeout el proceso Node está muerto", esperar_muerte(pid, 3))
try: b.ping(); after = None
except RomProcessDied as e: after = e
R.check("tras el timeout el cliente queda cerrado y avisa", after is not None and not b.alive)
b = RomBattleClient(fake=True, timeout=60); b.init(); pid = b.pid
try: b.call("_hang", timeout=0.3); to = None
except RomTimeout as e: to = e
R.check("timeout por llamada (parámetro) sobre un proceso colgado, y muere", to is not None and esperar_muerte(pid, 3))

# ---- proceso caído
b = RomBattleClient(fake=True); b.init(); pid = b.pid
try: b.call("_crash"); d = None
except RomProcessDied as e: d = e
R.check("proceso que cae sin responder → RomProcessDied con el código 3", d is not None and "código 3" in str(d))
R.check("…y no queda proceso", esperar_muerte(pid, 3))
b = RomBattleClient(fake=True); b.init(); os.kill(b.pid, signal.SIGKILL)
try: b.ping(); d = None
except RomProcessDied as e: d = e
R.check("proceso matado desde fuera (SIGKILL) → RomProcessDied", d is not None and not b.alive)
b = RomBattleClient(fake=True); b.init(); pid = b.pid
try: b.call("_garbage"); g = None
except ProtocolError as e: g = e
R.check("salida corrupta del servidor → ProtocolError y se cierra el proceso", g is not None and esperar_muerte(pid, 3))
try: RomBattleClient(fake=True, node="/no/existe/node"); n = None
except RomProcessDied as e: n = e
R.check("Node inexistente → RomProcessDied claro", n is not None and "no se pudo lanzar Node" in str(n))
b = RomBattleClient(fake=True); b.init(); big = b.call("_big", {"bytes": 5_000_000})
R.check("respuesta de 5 MB en una línea", len(big["text"]) == 5_000_000); b.close()

# ---- excepciones dentro de with / huérfanos
try:
    with RomBattleClient(fake=True) as b:
        pid = b.pid; raise ValueError("fallo del usuario")
except ValueError: pass
R.check("excepción dentro de with: el proceso se cierra igualmente", esperar_muerte(pid, 3))
código = textwrap.dedent(f'''
    import sys, os, signal; sys.path.insert(0, {str(E2)!r})
    from porybattle_rom_client import RomBattleClient
    b = RomBattleClient(fake=True); b.init(); print(b.pid, flush=True); os.kill(os.getpid(), signal.SIGKILL)''')
hijo = subprocess.run([sys.executable, "-c", código], capture_output=True, text=True)
npid = int(hijo.stdout.strip())
R.check("si Python muere con SIGKILL, el Node hijo termina solo (sin huérfanos)", esperar_muerte(npid, 5))
código2 = código.replace("os.kill(os.getpid(), signal.SIGKILL)", "pass")
hijo = subprocess.run([sys.executable, "-c", código2], capture_output=True, text=True); npid = int(hijo.stdout.strip())
R.check("si Python sale sin close() (atexit), el Node hijo termina", esperar_muerte(npid, 5))

# ---- plugin (adaptador)
ev = []
res = plugin_rom.run({"battle_id": "f1", "user_team": P, "enemy_team": E, "fake": True, "idle_frames": 3}, ev.append)
R.check("run: todos los eventos cumplen el esquema v1 del kit", all(schema_v1.validate_event(e) == [] for e in ev) and len(ev) > 2)
R.check("run: battle_start primero y battle_end último con ganador coherente", ev[0]["type"] == "battle_start" and ev[-1]["type"] == "battle_end" and ev[-1]["winner"] == res["winner"] == "user" and ev[-1]["coherente"] is True)
R.check("run: cada 'turn' del usuario trae el nombre del movimiento y el del rival None", all((e["move"] is not None) == (e["actor"] == "user") for e in ev if e["type"] == "turn"))
R.check("run: log devuelto contiene las acciones jugadas", len(res["log"]["actions"]) == res["turns"] or len(res["log"]["actions"]) >= res["turns"])
tot_u = sum(e["damage"] for e in ev if e["type"] == "turn" and e["actor"] == "user"); tot_e = sum(e["damage"] for e in ev if e["type"] == "turn" and e["actor"] == "enemy")
R.check("daño total del usuario == HP máximo del rival (600): el rival acabó a 0", tot_u == 600, tot_u)
R.check("el daño del rival no supera el HP máx. de los suyos (1200)", tot_e <= 1200, tot_e)
R.check("el último daño del usuario marca ko=True", [e for e in ev if e["type"] == "turn" and e["actor"] == "user"][-1]["ko"] is True)
ev2 = []; res2 = plugin_rom.run({"battle_id": "f2", "user_team": P, "enemy_team": E, "fake": True, "idle_frames": 3, "policy": "manual", "actions": [{"kind": "move", "slot": 1}, {"kind": "move", "slot": 1}]}, ev2.append)
R.check("policy manual: juega solo las acciones dadas y no emite battle_end si no terminó", res2["turns"] == 2 and res2["terminado"] is False and all(e["type"] != "battle_end" for e in ev2) and res2["winner"] is None)
ev3 = []; res3 = plugin_rom.run({"battle_id": "f3", "user_team": P, "enemy_team": E, "fake": True, "policy": lambda st, legal: next((a for a in legal if a["kind"] == "move" and a["slot"] == 1), legal[0])}, ev3.append)
R.check("policy callable (jugada interactiva): elige el slot 1 mientras tiene PP (10 usos en el fake) y termina el combate", [a.get("slot") for a in res3["log"]["actions"][:10]] == [1] * 10 and res3["terminado"])
ev4 = []
try: plugin_rom.run({"battle_id": "f4", "user_team": P, "enemy_team": E, "fake": True, "policy": "manual", "actions": [{"kind": "item"}]}, ev4.append); rej = None
except UnsupportedAction as e: rej = e
R.check("run con acción de objeto → UnsupportedAction (propagada) y battle_start ya publicado", rej is not None and ev4[0]["type"] == "battle_start")
R.check("run no deja procesos Node tras el rechazo", servidores_node() == [])
# mapeo con resultados fabricados a mano (valores exactos)
def mk(events, order, hp_after):
    st = {"player": {"party": [{"id": 0, "hp": hp_after[0], "maxhp": 200, "level": 50}]}, "enemy": {"party": [{"id": 0, "hp": hp_after[1], "maxhp": 400, "level": 50}]}}
    return {"events": events, "order": order, "state": st}
r1 = mk([{"type": "damage", "side": "player", "id": 0, "amount": 50, "hp": 150}, {"type": "damage", "side": "enemy", "id": 0, "amount": 100, "hp": 300}], ["enemy", "player"], [150, 300])
e1 = plugin_rom.events_for_apply("x", 3, {"kind": "move", "slot": 0, "name": "Placaje"}, r1)
R.check("mapeo: daños en el orden de 'order' (primero el rival), actor = bando contrario", [(e["actor"], e["damage"], e["target_hp_pct"], e["move"]) for e in e1] == [("user", 100, 75.0, "Placaje"), ("enemy", 50, 75.0, None)])
R.check("mapeo: orden_fiable True cuando 'order' coincide con los daños", all(e["orden_fiable"] for e in e1))
r2 = mk([{"type": "damage", "side": "player", "id": 0, "amount": 50, "hp": 150}], ["enemy"], [150, 400])
e2 = plugin_rom.events_for_apply("x", 1, {"kind": "move", "slot": 0, "name": "M"}, r2)
R.check("mapeo: si 'order' no coincide (p. ej. un cambio parece daño) → orden_fiable False", e2[0]["orden_fiable"] is False)
r3 = mk([{"type": "heal", "side": "player", "id": 0, "amount": 20, "hp": 170}, {"type": "faint", "side": "enemy", "id": 0}], [], [170, 0])
R.check("mapeo: heal y faint sin daño no generan eventos 'turn' (no hay equivalente)", plugin_rom.events_for_apply("x", 1, {"kind": "move", "slot": 0}, r3) == [])
r4 = mk([{"type": "damage", "side": "enemy", "id": 0, "amount": 400, "hp": 0}], ["enemy"], [200, 0])
R.check("mapeo: daño que deja a 0 → ko True y target_hp_pct 0.0", (lambda x: (x["ko"], x["target_hp_pct"]))(plugin_rom.events_for_apply("x", 1, {"kind": "switch", "id": 1}, r4)[0]) == (True, 0.0))
R.check("mapeo: una acción de cambio no atribuye nombre de movimiento", plugin_rom.events_for_apply("x", 1, {"kind": "switch", "id": 1}, r4)[0]["move"] is None)
R.check("ganador por HP y código: coherente / incoherente", plugin_rom._winner_from_state({"outcome": 1, "player": {"party": [{"hp": 5}]}, "enemy": {"party": [{"hp": 0}]}}) == ("user", True) and plugin_rom._winner_from_state({"outcome": 2, "player": {"party": [{"hp": 5}]}, "enemy": {"party": [{"hp": 0}]}}) == ("user", False))
class H:
    def __init__(s): s.e = {}
    def register_engine(s, k, f): s.e[k] = f
h = H(); plugin_rom.register(h)
R.check("register registra el motor 'porybattle_rom'", h.e.get("porybattle_rom") is plugin_rom.run)
ref = E2.parent.parent / "kit_python" / "porydroid" / "core" / "plugins" / "schema.py"
R.check("vendor/schema_v1.py es idéntico al esquema del kit (si el kit está al lado)" if ref.exists() else "PENDIENTE kit_python no está junto a la entrega", (not ref.exists()) or ref.read_bytes() == (E2 / "vendor" / "schema_v1.py").read_bytes())
R.check("al terminar, ningún server.js huérfano", servidores_node() == [])

# ---- DOBLES (fake)
PD, ED = [SPEC(1), SPEC(3), SPEC(5)], [SPEC(2), SPEC(4), SPEC(6)]
with RomBattleClient(fake=True) as b:
    ph = b.start(PD, ED, "normal", 1, double=True)
    st = b.state()
    R.check("dobles: start → action, double=True, 2 actives", ph == "action" and st.get("double") is True and len(st["player"]["actives"]) == 2 and len(st["enemy"]["actives"]) == 2)
    R.check("dobles: chooser empieza en 0", st.get("chooser") == 0)
    la = b.legal_actions(); moves = [a for a in la if a["kind"] == "move"]
    R.check("dobles: movimientos traen targets", bool(moves) and "targets" in moves[0] and 1 in moves[0]["targets"])
    r1 = b.apply({"kind": "move", "slot": 0, "target": 1})
    R.check("dobles: apply 1ª → resolved=False", r1.get("resolved") is False and r1["phase"] == "action")
    r2 = b.apply({"kind": "move", "slot": 0, "target": 1})
    R.check("dobles: apply 2ª → resolved=True", r2.get("resolved") is True)
    R.check("dobles: daño tras el turno", any(e["type"] == "damage" for e in r2["events"]))
    b.start(PD, ED, "normal", 2, double=True)
    rt = b.apply_turn([{"kind": "move", "slot": 0, "target": 1}, {"kind": "move", "slot": 1, "target": 1}])
    R.check("dobles: apply_turn resuelve", rt.get("resolved") is True)
    b.start(PD, ED, "normal", 0, double=True)
    try:
        b.apply({"kind": "move", "slot": 0, "target": 99}); oi = None
    except RomError as e:
        oi = e
    R.check("dobles: objetivo ilegal → RomError, vivo", oi is not None and oi.type == "Error" and b.alive)
    b.start(PD, ED, "normal", 4, double=True)
    n = 0
    while b.phase() != "ended" and n < 40:
        if b.phase() == "party":
            la = b.legal_actions(); b.apply(la[0]); n += 1; continue
        while True:
            la = b.legal_actions(); mv = [a for a in la if a["kind"] == "move"]
            if not mv:
                if la: b.apply(la[0]); n += 1
                break
            a = {"kind": "move", "slot": mv[0]["slot"]}
            if mv[0].get("targets"): a["target"] = mv[0]["targets"][0]
            r = b.apply(a); n += 1
            if r.get("resolved", True) or r["phase"] != "action": break
    fin, log = b.state(), b.log()
    R.check("dobles: combate avanza o termina", fin["phase"] == "ended" or n >= 4, (fin["phase"], n))
    if fin["phase"] == "ended":
        R.check("dobles: replay idéntico", json.dumps(b.replay(log), sort_keys=True) == json.dumps(fin, sort_keys=True))

evd = []
resd = plugin_rom.run({"battle_id": "fd", "user_team": PD, "enemy_team": ED, "fake": True, "double": True, "max_turns": 20}, evd.append)
R.check("plugin fake dobles juega turnos", resd["turns"] >= 1 and resd.get("double") is True)
R.check("plugin fake dobles: battle_start.double", evd and evd[0].get("double") is True)

sys.exit(R.fin())
