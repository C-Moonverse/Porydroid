"""Adaptador del modo ROM con la forma del plugin PoryBattle: run(battle_input, publish) y register(host).
La ROM es el motor: aquí solo se traducen los resultados del conductor (vía RomBattleClient) a eventos del esquema v1
(battle_start / turn / battle_end). Ver INFORME.md, sección «Mapeo de eventos», para lo que NO tiene equivalente.

battle_input = {
  battle_id, user_team: [spec del simulador], enemy_team: [spec], difficulty ("normal"), idle_frames (semilla, 0),
  double: False (combate doble si True; requiere ≥2 por bando),
  policy: "first_move" (por defecto) | "manual" | callable(state, legal) -> acción (una por elección),
  actions: [acciones del conductor] (solo policy "manual"; en dobles, listas de 1-2 acciones por turno vía apply_turn),
  max_turns (60),
  rom, sim (o variables TRE_ROM/TRE_SIM), fake (bool), timeout (s), client (inyectado, para pruebas),
  emit_switch_events (False): emite eventos type="switch" que el esquema v1 NO admite (el host los rechazaría)
}
"""
import json
import os
from pathlib import Path

from .porybattle_rom_client import RomBattleClient, RomError, UnsupportedAction  # noqa: F401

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
    (actor = el bando contrario al que pierde vida; el movimiento solo se conoce para el usuario).

    En dobles el esquema v1 no distingue batallador: se reporta el daño agregado por bando y se anota
    en no_mapeado lo que no cabe (ver run).
    """
    st = result["state"]
    dmg = [e for e in result["events"] if e["type"] == "damage"]
    objetivo = [e["side"] for e in dmg]
    fiable = sorted(result.get("order", [])) == sorted(objetivo)
    if fiable:
        pend, orden = list(dmg), []
        for side in result["order"]:
            i = next((k for k, e in enumerate(pend) if e["side"] == side), None)
            if i is None:
                continue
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


def _pick_action(pol, st, legal, manual):
    if callable(pol):
        return pol(st, legal)
    if pol == "manual":
        if not manual:
            return None
        return manual.pop(0)
    mv = [a for a in legal if a["kind"] == "move"]
    if mv:
        a = dict(mv[0])
        if st.get("double") and a.get("targets"):
            a["target"] = a["targets"][0]
            a.pop("targets", None)
        return a
    return legal[0] if legal else None


def run(battle_input, publish):
    bi = battle_input
    bid = bi["battle_id"]
    user, enemy = bi["user_team"], bi["enemy_team"]
    is_double = bool(bi.get("double"))
    own_client = bi.get("client") is None
    sim = bi.get("sim") or os.environ.get("TRE_SIM")
    # clock se acepta e ignora (compatibilidad). El conductor congela el reloj solo.
    client = bi.get("client") or RomBattleClient(
        rom=bi.get("rom") or os.environ.get("TRE_ROM"),
        sim=sim,
        fake=bool(bi.get("fake")),
        timeout=bi.get("timeout", 60.0),
        server=bi.get("server"),
        driver=bi.get("driver"),
        clock=bi.get("clock"),
    )
    names = load_names(sim)
    pol, no_mapeado = bi.get("policy", "first_move"), {
        "heal": 0, "switch": 0, "orden_no_fiable": 0, "rechazos": [],
        "dobles_batallador": 0,  # eventos de daño en dobles: el esquema v1 no distingue batallador
    }
    emitted = []

    def pub(ev):
        emitted.append(ev)
        publish(ev)

    try:
        client.start(user, enemy, bi.get("difficulty", "normal"), bi.get("idle_frames", 0), double=is_double)
        st = client.state()
        pub({"type": "battle_start", "battle_id": bid, "user_team": _team_view(st["player"]["party"], names, user),
             "enemy_team": _team_view(st["enemy"]["party"], names, enemy), "difficulty": bi.get("difficulty", "normal"),
             "motor": "rom", "idle_frames": bi.get("idle_frames", 0), "double": is_double})
        turn, n, manual = 0, 0, list(bi.get("actions") or [])
        while st["phase"] != "ended" and n < bi.get("max_turns", 60):
            if pol == "manual" and not manual:
                break
            if st["phase"] == "party":
                # reemplazo forzado: una acción por slot caído
                legal = client.legal_actions()
                act = _pick_action(pol, st, legal, manual)
                if act is None:
                    break
                try:
                    res = client.apply(act)
                except RomError as e:
                    no_mapeado["rechazos"].append({"accion": act, "tipo": e.type, "mensaje": str(e)})
                    raise
                n += 1
                no_mapeado["switch"] += sum(1 for e in res["events"] if e["type"] == "switch")
                st = res["state"]
                continue

            if st["phase"] != "action":
                break

            turn += 1
            if is_double:
                # reunir una acción por elección hasta resolved
                actions = []
                last = None
                while True:
                    legal = client.legal_actions()
                    act = _pick_action(pol, st, legal, manual)
                    if act is None:
                        break
                    actions.append(act)
                    try:
                        # apply uno a uno para respetar chooser intermedio
                        last = client.apply(act)
                    except RomError as e:
                        no_mapeado["rechazos"].append({"accion": act, "tipo": e.type, "mensaje": str(e)})
                        raise
                    n += 1
                    st = last["state"]
                    if last.get("resolved", True) or last["phase"] != "action":
                        break
                    # actualizar st para la siguiente elección
                res = last
                if res is None:
                    break
            else:
                legal = client.legal_actions()
                act = _pick_action(pol, st, legal, manual)
                if act is None:
                    break
                try:
                    res = client.apply(act)
                except RomError as e:
                    no_mapeado["rechazos"].append({"accion": act, "tipo": e.type, "mensaje": str(e)})
                    raise
                n += 1
                actions = [act]

            act_full = actions[0] if actions else {}
            if act_full.get("kind") == "move":
                legal0 = client.legal_actions() if False else []  # nombres ya pueden venir del legal previo
            lookup_name = act_full.get("name")
            act_for_ev = {**act_full, **({"name": lookup_name} if lookup_name else {})}
            evs = events_for_apply(bid, turn, act_for_ev, res)
            if is_double and evs:
                no_mapeado["dobles_batallador"] += len(evs)
            no_mapeado["heal"] += sum(1 for e in res["events"] if e["type"] == "heal")
            no_mapeado["switch"] += sum(1 for e in res["events"] if e["type"] == "switch")
            if evs and not evs[0].get("orden_fiable"):
                no_mapeado["orden_no_fiable"] += 1
            for ev in evs:
                pub(ev)
            if bi.get("emit_switch_events"):
                for e in res["events"]:
                    if e["type"] == "switch":
                        pub({"type": "switch", "battle_id": bid, "turn": turn, "actor": SIDE_ACTOR[e["side"]],
                             "to": e["to"], "forced": st["phase"] == "party"})
            st = res["state"]
        winner, coherente = _winner_from_state(st)
        if st["phase"] == "ended":
            pub({"type": "battle_end", "battle_id": bid, "winner": winner, "outcome_code": st.get("outcome"),
                 "coherente": coherente, "turns": turn})
        log = client.log()
        return {"winner": winner if st["phase"] == "ended" else None, "turns": turn, "precision": None, "log": log,
                "no_simulado": no_mapeado, "motor": "rom", "terminado": st["phase"] == "ended", "double": is_double}
    finally:
        if own_client:
            client.close()


def register(host):
    host.register_engine("porybattle_rom", run)
