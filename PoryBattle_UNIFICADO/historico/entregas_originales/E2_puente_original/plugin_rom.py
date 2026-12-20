"""Adaptador del modo ROM con la forma del plugin PoryBattle: run(battle_input, publish) y register(host).
La ROM es el motor: aquí solo se traducen los resultados del conductor (vía RomBattleClient) a eventos del esquema v1
(battle_start / turn / battle_end). Ver INFORME.md, sección «Mapeo de eventos», para lo que NO tiene equivalente.

battle_input = {
  battle_id, user_team: [spec del simulador], enemy_team: [spec], difficulty ("normal"), idle_frames (semilla, 0),
  policy: "first_move" (por defecto) | "manual" | callable(state, legal) -> acción,
  actions: [acciones del conductor] (solo policy "manual"), max_turns (60),
  rom, sim (o variables TRE_ROM/TRE_SIM), fake (bool), timeout (s), client (inyectado, para pruebas),
  emit_switch_events (False): emite eventos type="switch" que el esquema v1 NO admite (el host los rechazaría)
}
"""
import json
import os
from pathlib import Path

from porybattle_rom_client import RomBattleClient, RomError, UnsupportedAction  # noqa: F401

SIDE_ACTOR = {"player": "user", "enemy": "enemy"}
OUTCOME = {0: None, 1: "user", 2: "enemy", 3: "draw"}      # tb_outcome (bridge.h): 1 victoria, 2 derrota, 3 empate... (NO VERIFICADO el resto)


def load_names(sim):
    """{species: {id: nombre}, moves: {id: nombre}} desde los catálogos extraídos de la ROM (simulador-tre/out/catalogos)."""
    out = {"species": {}, "moves": {}}
    if not sim:
        return out
    for kind in out:
        p = Path(sim) / "out" / "catalogos" / f"{kind}.json"
        if p.exists():
            out[kind] = {r["id"]: r["name"] for r in json.loads(p.read_text(encoding="utf-8"))}
    return out


def _winner_from_state(st):
    """Ganador a partir de los HP (evidencia directa) y del código de resultado de la ROM; devuelve (ganador, coherente)."""
    p_dead = all(m["hp"] <= 0 for m in st["player"]["party"])
    e_dead = all(m["hp"] <= 0 for m in st["enemy"]["party"])
    by_hp = "enemy" if p_dead and not e_dead else "user" if e_dead and not p_dead else "draw" if p_dead and e_dead else None
    by_code = OUTCOME.get(st.get("outcome"))
    return (by_hp or by_code), (by_hp == by_code or by_hp is None or by_code is None)


def _hp_pct(st_after, side, mon_id):
    m = next(q for q in st_after[side]["party"] if q["id"] == mon_id)
    return round(100.0 * m["hp"] / m["maxhp"], 2) if m["maxhp"] else 0.0


def events_for_apply(battle_id, turn, action, result, user_names=None):
    """Eventos del esquema v1 para un apply() del conductor. Una entrada 'turn' por cada daño observado
    (actor = el bando contrario al que pierde vida; el movimiento solo se conoce para el usuario)."""
    st = result["state"]
    dmg = [e for e in result["events"] if e["type"] == "damage"]
    # orden cronológico: 'order' lista los bandos cuyo HP activo bajó, en orden; solo se usa si coincide con los daños.
    objetivo = [e["side"] for e in dmg]
    fiable = sorted(result.get("order", [])) == sorted(objetivo)
    if fiable:
        pend, orden = list(dmg), []
        for side in result["order"]:
            i = next(k for k, e in enumerate(pend) if e["side"] == side)
            orden.append(pend.pop(i))
        dmg = orden
    out = []
    for e in dmg:
        actor = "enemy" if e["side"] == "player" else "user"
        move = (action.get("name") if action.get("kind") == "move" else None) if actor == "user" else None
        ev = {"type": "turn", "battle_id": battle_id, "turn": turn, "actor": actor, "move": move, "damage": e["amount"],
              "target_hp_pct": _hp_pct(st, e["side"], e["id"]), "ko": e["hp"] == 0, "orden_fiable": fiable, "fuente": "rom"}
        out.append(ev)
    return out


def _team_view(party, names=None, specs=None):
    out = []
    for i, m in enumerate(party):
        d = {"id": m["id"], "level": m["level"], "maxhp": m["maxhp"]}
        if m.get("species"):
            d["species"] = m["species"]
        elif specs and names and names["species"].get(specs[i]["species"]):
            d["species"] = names["species"][specs[i]["species"]]
        out.append(d)
    return out


DEFAULT_CLOCK = 1767225600000   # 2026-01-01T00:00:00Z; la ROM depende de la hora → se fija para que el combate sea reproducible (clock=None = hora real)


def run(battle_input, publish):
    bi = battle_input
    bid = bi["battle_id"]
    user, enemy = bi["user_team"], bi["enemy_team"]
    own_client = bi.get("client") is None
    sim = bi.get("sim") or os.environ.get("TRE_SIM")
    client = bi.get("client") or RomBattleClient(rom=bi.get("rom") or os.environ.get("TRE_ROM"), sim=sim, fake=bool(bi.get("fake")),
                                                 timeout=bi.get("timeout", 60.0), clock=bi.get("clock", DEFAULT_CLOCK))
    names = load_names(sim)
    pol, no_mapeado = bi.get("policy", "first_move"), {"heal": 0, "switch": 0, "orden_no_fiable": 0, "rechazos": []}
    emitted = []

    def pub(ev):
        emitted.append(ev)
        publish(ev)

    try:
        client.start(user, enemy, bi.get("difficulty", "normal"), bi.get("idle_frames", 0))
        st = client.state()
        pub({"type": "battle_start", "battle_id": bid, "user_team": _team_view(st["player"]["party"], names, user),
             "enemy_team": _team_view(st["enemy"]["party"], names, enemy), "difficulty": bi.get("difficulty", "normal"),
             "motor": "rom", "idle_frames": bi.get("idle_frames", 0)})
        turn, n, manual = 0, 0, list(bi.get("actions") or [])
        while st["phase"] != "ended" and n < bi.get("max_turns", 60):
            legal = client.legal_actions()
            if pol == "manual" and not manual:
                break
            if st["phase"] == "action":
                turn += 1
            if callable(pol):
                act = pol(st, legal)
            elif pol == "manual":
                act = manual.pop(0)
            else:
                mv = [a for a in legal if a["kind"] == "move"]
                act = mv[0] if mv else legal[0]
            try:
                res = client.apply(act)
            except RomError as e:                          # rechazo tipado: se anota y se detiene (no se reintenta a ciegas)
                no_mapeado["rechazos"].append({"accion": act, "tipo": e.type, "mensaje": str(e)})
                raise
            n += 1
            lookup = {a.get("slot"): a for a in legal if a["kind"] == "move"}
            act_full = {**act, **({"name": lookup[act["slot"]]["name"]} if act.get("kind") == "move" and act.get("slot") in lookup else {})}
            evs = events_for_apply(bid, turn, act_full, res)
            no_mapeado["heal"] += sum(1 for e in res["events"] if e["type"] == "heal")
            no_mapeado["switch"] += sum(1 for e in res["events"] if e["type"] == "switch")
            if evs and not evs[0].get("orden_fiable"):
                no_mapeado["orden_no_fiable"] += 1
            for ev in evs:
                pub(ev)
            if bi.get("emit_switch_events"):
                for e in res["events"]:
                    if e["type"] == "switch":
                        pub({"type": "switch", "battle_id": bid, "turn": turn, "actor": SIDE_ACTOR[e["side"]], "to": e["to"], "forced": st["phase"] == "party"})
            st = res["state"]
        winner, coherente = _winner_from_state(st)
        if st["phase"] == "ended":
            pub({"type": "battle_end", "battle_id": bid, "winner": winner, "outcome_code": st.get("outcome"), "coherente": coherente, "turns": turn})
        log = client.log()
        return {"winner": winner if st["phase"] == "ended" else None, "turns": turn, "precision": None, "log": log, "no_simulado": no_mapeado,
                "motor": "rom", "terminado": st["phase"] == "ended"}
    finally:
        if own_client:
            client.close()


def register(host):
    host.register_engine("porybattle_rom", run)
