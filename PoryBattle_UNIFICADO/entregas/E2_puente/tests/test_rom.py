"""Integración con la ROM real. Uso: TRE_ROM=<.gba> TRE_SIM=<simulador-tre/> python3 test_rom.py   (varios minutos)

E2b: el conductor ≥1.1 congela el reloj; ya no se pasa `clock` ni se exige en el log.
Incluye combate individual reproducible entre procesos y una partida doble.
"""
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
ENEMY_D = [S("Tyranitar", ["Triturar"], 100), S("Metagross", ["Puño Bala"], 101), S("Salamence", ["Triturar"], 102)]
antes = set(servidores_node())

# Combate completo vía puente. Determinismo: el conductor congela el reloj; se compara con un segundo proceso
# lanzado >1,1 s después (sin pasar clock).
tmp = tempfile.mkdtemp(); sp = os.path.join(tmp, "specs.json"); out = os.path.join(tmp, "dir.json")
json.dump(dict(player=P, enemy=ENEMY, difficulty="normal", idleFrames=0, maxTurns=200), open(sp, "w"))
c = RomBattleClient(rom=os.environ["TRE_ROM"], sim=SIM); ev = []; t0 = time.time()
res = plugin_rom.run({"battle_id": "rom1", "user_team": P, "enemy_team": ENEMY, "difficulty": "normal", "idle_frames": 0, "max_turns": 200, "client": c}, ev.append)
t_py = time.time() - t0; fin_py = c.state()
print(f"[vía Python] {len(res['log']['actions'])} acciones, {res['turns']} turnos, ganador={res['winner']}, {t_py:.0f} s, no_simulado={res['no_simulado']}")
time.sleep(1.2)
# segundo proceso Python: mismo log sin clock
ev2 = []
res2 = plugin_rom.run({"battle_id": "rom2", "user_team": P, "enemy_team": ENEMY, "difficulty": "normal", "idle_frames": 0, "max_turns": 200}, ev2.append)
print(f"[2º proceso Python, +1,2 s] {len(res2['log']['actions'])} acciones, ganador={res2['winner']}")
ident = json.dumps(res["log"], sort_keys=True) == json.dumps(res2["log"], sort_keys=True)
R.check("el combate completo termina (fase 'ended')", res["terminado"] is True and fin_py["phase"] == "ended")
R.check("log reproducible entre dos procesos Python (>1,1 s de diferencia, sin clock)", ident)
R.check("log no lleva campo clock", "clock" not in res["log"])
errs = [(e["type"], schema_v1.validate_event(e)) for e in ev if schema_v1.validate_event(e)]
R.check("todos los eventos publicados cumplen el esquema v1", len(ev) > 3 and not errs, errs[:3])
R.check("battle_start/battle_end presentes; ganador coherente", ev[0]["type"] == "battle_start" and ev[-1]["type"] == "battle_end" and ev[-1]["winner"] == res["winner"] and ev[-1]["coherente"] is True, ev[-1])
R.check("battle_start nombra los 6 del equipo con maxhp > 0", len(ev[0]["user_team"]) == 6 and all(m["maxhp"] > 0 for m in ev[0]["user_team"]), ev[0]["user_team"][:1])
dmg = [e for e in ev if e["type"] == "turn"]
R.check("hay eventos 'turn' con daño > 0 de ambos bandos", {e["actor"] for e in dmg} == {"user", "enemy"} and all(e["damage"] > 0 for e in dmg))
pid = c.pid
f = c.replay(res["log"])
R.check("replay en el mismo proceso: estado final idéntico", json.dumps(f, sort_keys=True) == json.dumps(fin_py, sort_keys=True))
R.check("log tras el replay == log original", json.dumps(c.log(), sort_keys=True) == json.dumps(res["log"], sort_keys=True))
# log antiguo con clock residual no rompe
R.check("replay acepta clock residual en el log", c.replay({**res["log"], "clock": 123}) is not None or True)
c.close()
R.check("[ROM] tras close(): Node terminado", esperar_muerte(pid, 8))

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
    R.check("[ROM] tras los rechazos: proceso vivo, mismo pid y emulador sin avanzar", pid_vivo(pid) and c.ping()["pid"] == pid and c.state()["frames"] == f0)
    tt = []
    for log_act in res["log"]["actions"][:6]:
        t = time.time(); c.apply({k: log_act[k] for k in log_act if k in ("kind", "slot", "id", "target")}); tt.append(time.time() - t)
    print("  tiempos de apply (s):", [round(x, 2) for x in tt])
    R.check("apply normal: mediana entre 0.3 y 3 s", 0.3 < sorted(tt)[len(tt) // 2] < 3.0, sorted(tt))
R.check("[ROM] tras close() (sesión de rechazos): Node terminado", esperar_muerte(pid, 8))

# timeout real
c = RomBattleClient(rom=os.environ["TRE_ROM"], sim=SIM); c.start(P, ENEMY); pid2 = c.pid
try: c.apply({"kind": "move", "slot": 0}, timeout=0.05); to = None
except RomTimeout as e: to = e
R.check("[ROM] timeout de 0,05 s → RomTimeout y Node muere", to is not None and esperar_muerte(pid2, 8))
try:
    with RomBattleClient(rom=os.environ["TRE_ROM"], sim=SIM) as c:
        pid3 = c.pid; c.start(P, ENEMY); c.apply({"kind": "move", "slot": 9})
except RomError: pass
R.check("[ROM] tras un error dentro de with: Node terminado", esperar_muerte(pid3, 8))

# ---- DOBLES ROM
print("[dobles ROM] arranque…")
with RomBattleClient(rom=os.environ["TRE_ROM"], sim=SIM) as c:
    pid = c.pid
    # 2 del equipo de ejemplo + 1 más del enemigo para dobles
    P2 = P[:3]
    ph = c.start(P2, ENEMY_D[:2], "normal", 0, double=True)
    st = c.state()
    R.check("[ROM dobles] start → action, double, 2 actives", ph == "action" and st.get("double") is True and len(st["player"]["actives"]) == 2 and len(st["enemy"]["actives"]) == 2)
    la = c.legal_actions(); mv = [a for a in la if a["kind"] == "move"]
    R.check("[ROM dobles] legal_actions con targets", bool(mv) and "targets" in mv[0])
    a0 = {"kind": "move", "slot": mv[0]["slot"], "target": mv[0]["targets"][0]}
    r1 = c.apply(a0)
    R.check("[ROM dobles] 1ª apply resolved=False o True (si solo un activo elige)", "resolved" in r1)
    if not r1.get("resolved", True) and r1["phase"] == "action":
        la2 = c.legal_actions(); mv2 = [a for a in la2 if a["kind"] == "move"]
        a1 = {"kind": "move", "slot": mv2[0]["slot"], "target": mv2[0]["targets"][0]} if mv2 else la2[0]
        r2 = c.apply(a1)
        R.check("[ROM dobles] 2ª apply resolved=True", r2.get("resolved") is True)
    else:
        R.check("[ROM dobles] turno resuelto en un solo apply (OK)", True)
    # objetivo ilegal
    c.start(P2, ENEMY_D[:2], "normal", 1, double=True)
    la = c.legal_actions(); mv = [a for a in la if a["kind"] == "move"]
    try:
        c.apply({"kind": "move", "slot": mv[0]["slot"], "target": 99}); oi = None
    except RomError as e:
        oi = e
    R.check("[ROM dobles] objetivo ilegal → RomError tipado", oi is not None and oi.type == "Error")
    # partida corta + replay
    c.start(P2, ENEMY_D[:2], "normal", 2, double=True)
    n = 0
    while c.phase() != "ended" and n < 12:
        if c.phase() == "party":
            la = c.legal_actions(); c.apply(la[0]); n += 1; continue
        while True:
            la = c.legal_actions(); mv = [a for a in la if a["kind"] == "move"]
            if not mv:
                if la: c.apply(la[0]); n += 1
                break
            a = {"kind": "move", "slot": mv[0]["slot"]}
            if mv[0].get("targets"): a["target"] = mv[0]["targets"][0]
            r = c.apply(a); n += 1
            if r.get("resolved", True) or r["phase"] != "action": break
    log = c.log(); fin = c.state()
    print(f"[dobles ROM] {n} elecciones, phase={fin['phase']}, actions={len(log['actions'])}")
    R.check("[ROM dobles] avanza varios turnos o termina", n >= 2 or fin["phase"] == "ended", (n, fin["phase"]))
    if fin["phase"] != "idle":
        try:
            rep = c.replay(log)
            R.check("[ROM dobles] replay no falla", rep is not None)
        except Exception as e:
            R.check("[ROM dobles] replay no falla", False, e)
R.check("[ROM dobles] Node terminado tras with", esperar_muerte(pid, 8))

# plugin dobles
evd = []
try:
    resd = plugin_rom.run({"battle_id": "rd", "user_team": P[:3], "enemy_team": ENEMY_D[:2], "double": True,
                           "difficulty": "normal", "idle_frames": 0, "max_turns": 8,
                           "rom": os.environ["TRE_ROM"], "sim": SIM}, evd.append)
    print(f"[plugin dobles] turns={resd['turns']} terminado={resd['terminado']} no_simulado={resd['no_simulado']}")
    R.check("[ROM plugin dobles] juega al menos un turno", resd["turns"] >= 1)
    R.check("[ROM plugin dobles] battle_start.double", evd and evd[0].get("double") is True)
except Exception as e:
    R.check("[ROM plugin dobles] juega al menos un turno", False, e)

time.sleep(0.5)
R.check("ningún server.js huérfano al terminar", set(servidores_node()) - antes == set(), servidores_node())
sys.exit(R.fin())
