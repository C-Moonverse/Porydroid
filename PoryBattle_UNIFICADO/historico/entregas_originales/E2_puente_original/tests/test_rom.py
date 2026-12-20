"""Integración con la ROM real. Uso: TRE_ROM=<.gba> TRE_SIM=<simulador-tre/> python3 test_rom.py   (varios minutos)"""
import json, os, subprocess, sys, tempfile, time
from helpers import *
from porybattle_rom_client import *
import plugin_rom, schema_v1
if not (os.environ.get("TRE_ROM") and os.environ.get("TRE_SIM")):
    print("Faltan TRE_ROM y TRE_SIM"); sys.exit(2)
SIM = os.environ["TRE_SIM"]; R = Res()
cat = lambda n: json.load(open(os.path.join(SIM, "out", "catalogos", n + ".json")))
sid = {x["name"]: x["id"] for x in reversed(cat("species"))}; mid = {x["name"]: x["id"] for x in cat("moves")}
IV = {k: 31 for k in ("hp", "atk", "def", "spe", "spa", "spd")}; EV0 = {k: 0 for k in IV}
team = json.load(open(E2 / "tests" / "fixtures" / "equipo_final_sav.json"))
P = [dict(species=c["species"], level=c["level"], item=c["item"], moves=(c["moves"] + [0] * 4)[:4], abilitySlot=c["abilitySlot"], nature=c["nature"], shiny=False,
          gender="", nickname="", friendship=None, ppBonuses=0, seed=i, ivs=c["ivs"], evs=c["evs"]) for i, c in enumerate(team)]
S = lambda sp, mv, seed: dict(species=sid[sp], level=150, item=0, moves=([mid[m] for m in mv] + [0] * 4)[:4], abilitySlot=0, nature=0, shiny=False, gender="", nickname="", friendship=None, ppBonuses=0, seed=seed, ivs=IV, evs=EV0)
ENEMY = [S("Tyranitar", ["Triturar"], 100), S("Metagross", ["Puño Bala"], 101)]
antes = set(servidores_node())

# Combate completo vía puente + adaptador con la hora FIJADA (clock). Con hora fija la ROM es reproducible entre procesos
# (hallazgo: sin clock depende de la hora de pared; ver HANDOFF_E2.md), así que se compara con Node directo arrancado en OTRO momento.
CLOCK = plugin_rom.DEFAULT_CLOCK
tmp = tempfile.mkdtemp(); sp = os.path.join(tmp, "specs.json"); out = os.path.join(tmp, "dir.json")
json.dump(dict(player=P, enemy=ENEMY, difficulty="normal", idleFrames=0, maxTurns=200), open(sp, "w"))
c = RomBattleClient(rom=os.environ["TRE_ROM"], sim=SIM, clock=CLOCK); ev = []; t0 = time.time()
res = plugin_rom.run({"battle_id": "rom1", "user_team": P, "enemy_team": ENEMY, "difficulty": "normal", "idle_frames": 0, "max_turns": 200, "client": c}, ev.append)
t_py = time.time() - t0; fin_py = c.state()
print(f"[vía Python, clock fijo] {len(res['log']['actions'])} acciones, {res['turns']} turnos, ganador={res['winner']}, {t_py:.0f} s, no_simulado={res['no_simulado']}")
time.sleep(2.5)    # otro segundo de pared: sin clock saldría un combate distinto
subprocess.run(["node", str(E2 / "tests" / "directo.js"), sp, out], check=True, env={**os.environ, "DIRECTO_CLOCK": str(CLOCK)})
directo = json.load(open(out)); sin_clock = lambda l: {k: v for k, v in l.items() if k != "clock"}
ident = json.dumps(sin_clock(res["log"]), sort_keys=True) == json.dumps(directo["log"], sort_keys=True)
print(f"[Node directo, clock fijo, 2,5 s después] {directo['aplicados']} acciones, outcome={directo['final']['outcome']} · log idéntico: {ident}")
R.check("el combate completo termina (fase 'ended')", res["terminado"] is True and fin_py["phase"] == "ended")
R.check("log desde Python IDÉNTICO al de Node directo arrancado en otro momento (clock fijo)", ident)
R.check("el log guarda el clock usado", res["log"]["clock"] == CLOCK)
R.check("estado final desde Python idéntico al de Node directo", ident and json.dumps(fin_py, sort_keys=True) == json.dumps(directo["final"], sort_keys=True))
errs = [(e["type"], schema_v1.validate_event(e)) for e in ev if schema_v1.validate_event(e)]
R.check("todos los eventos publicados cumplen el esquema v1", len(ev) > 3 and not errs, errs[:3])
R.check("battle_start/battle_end presentes; ganador == ganador por código de resultado de la ROM", ev[0]["type"] == "battle_start" and ev[-1]["type"] == "battle_end" and ev[-1]["winner"] == res["winner"] and ev[-1]["coherente"] is True, ev[-1])
R.check("el ganador coincide con el outcome de Node directo (1→user, 2→enemy)", ident and {1: "user", 2: "enemy"}.get(directo["final"]["outcome"]) == res["winner"])
R.check("battle_start nombra los 6 del equipo con maxhp > 0", len(ev[0]["user_team"]) == 6 and all(m["maxhp"] > 0 for m in ev[0]["user_team"]), ev[0]["user_team"][:1])
dmg = [e for e in ev if e["type"] == "turn"]
R.check("hay eventos 'turn' con daño > 0 de ambos bandos", {e["actor"] for e in dmg} == {"user", "enemy"} and all(e["damage"] > 0 for e in dmg))
pid = c.pid
f = c.replay(res["log"])
try: c.replay({**res["log"], "clock": CLOCK + 1}); mm = None
except ValueError as e: mm = e
R.check("replay con un log de otro clock → ValueError claro (no reproducible)", mm is not None and "clock" in str(mm))
R.check("replay en el mismo proceso del puente: estado final idéntico al del combate original", json.dumps(f, sort_keys=True) == json.dumps(fin_py, sort_keys=True))
R.check("log tras el replay == log original", json.dumps(c.log(), sort_keys=True) == json.dumps(res["log"], sort_keys=True))
c.close()
R.check("[ROM] tras close(): Node terminado", esperar_muerte(pid, 8))
ev2 = []
res2 = plugin_rom.run({"battle_id": "rom2", "user_team": P, "enemy_team": ENEMY, "max_turns": 200, "clock": res["log"]["clock"]}, ev2.append)
R.check("segundo proceso Python con el mismo clock: log idéntico (reproducible entre procesos)", json.dumps(res2["log"], sort_keys=True) == json.dumps(res["log"], sort_keys=True))

with RomBattleClient(rom=os.environ["TRE_ROM"], sim=SIM) as c:
    pid = c.pid
    c.start(P, ENEMY, "normal", 0)
    la = c.legal_actions(); f0 = c.state()["frames"]
    try: c.apply({"kind": "item", "name": "Poción"}); ua = None
    except UnsupportedAction as e: ua = e
    R.check("[ROM] objeto → UnsupportedAction tipada", ua is not None and ua.type == "UnsupportedAction")
    try: c.apply({"kind": "move", "slot": 9}); ie = None
    except RomError as e: ie = e
    R.check("[ROM] acción ilegal → RomError 'Error' tipada", ie is not None and ie.type == "Error" and not isinstance(ie, UnsupportedAction))
    R.check("[ROM] tras los rechazos: proceso vivo, mismo pid y emulador sin avanzar (frames iguales)", pid_vivo(pid) and c.ping()["pid"] == pid and c.state()["frames"] == f0)
    tt = []
    for log_act in res["log"]["actions"][:6]:
        t = time.time(); c.apply({k: log_act[k] for k in log_act if k in ("kind", "slot", "id")}); tt.append(time.time() - t)
    print("  tiempos de apply (s):", [round(x, 2) for x in tt])
    R.check("apply normal: mediana entre 0.3 y 3 s (objetivo ~1–2 s)", 0.3 < sorted(tt)[len(tt) // 2] < 3.0, sorted(tt))
R.check("[ROM] tras close() (sesión de rechazos): Node terminado", esperar_muerte(pid, 8))
# timeout real sobre un apply lento → RomTimeout y proceso muerto
c = RomBattleClient(rom=os.environ["TRE_ROM"], sim=SIM); c.start(P, ENEMY); pid2 = c.pid
try: c.apply({"kind": "move", "slot": 0}, timeout=0.05); to = None
except RomTimeout as e: to = e
R.check("[ROM] timeout de 0,05 s en un apply real → RomTimeout y el proceso Node muere", to is not None and esperar_muerte(pid2, 8))
try:
    with RomBattleClient(rom=os.environ["TRE_ROM"], sim=SIM) as c:
        pid3 = c.pid; c.start(P, ENEMY); c.apply({"kind": "move", "slot": 9})
except RomError: pass
R.check("[ROM] tras un error dentro de with: Node terminado", esperar_muerte(pid3, 8))
time.sleep(0.5)
R.check("ningún server.js huérfano al terminar", set(servidores_node()) - antes == set(), servidores_node())
sys.exit(R.fin())
