"""Adaptador del modo ROM con la forma del plugin PoryBattle: run(battle_input, publish) y register(host).
La ROM es el motor: se traducen los resultados del conductor (vía RomBattleClient) a eventos del esquema v1.1
(battle_start / turn / battle_end / switch / heal / faint). Ver INFORME.md «Mapeo de eventos».

battle_input = {
  battle_id, user_team: [spec del simulador], enemy_team: [spec], difficulty ("normal"), idle_frames (semilla, 0),
  double: False (combate doble si True; requiere ≥2 por bando),
  policy: "first_move" (por defecto) | "manual" | callable(state, legal) -> acción (una por elección),
  actions: [acciones del conductor] (solo policy "manual"; en dobles, listas de 1-2 acciones por turno vía apply_turn),
  max_turns (60),
  rom, sim (o variables TRE_ROM/TRE_SIM), fake (bool), timeout (s), client (inyectado, para pruebas),
  emit_switch_events (True por defecto en v1.1): emite type="switch" del conductor
  emit_heal_events (True): emite type="heal"
  emit_faint_events (True): emite type="faint" cuando ko
  schema_version ("1.1")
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


def events_for_apply(battle_id, turn, action, result, user_names=None, *, schema_version="1.1",
                     emit_switch=True, emit_heal=True, emit_faint=True):
    """Eventos schema v1.1 para un apply() del conductor.

    turn: una entrada por daño (actor = bando que inflige; move solo si actor==user y la acción fue move).
    switch/heal/faint: desde result['events'] del conductor (VERIFICADO en driver._diff).

    Dobles (v1.1): battler desde orderBattlers / timeline cuando hay 1 daño por entrada alineable;
    target desde action.target si la acción del usuario fue move. Si no hay evidencia → campo omitido
    o no_mapeado en run (no se inventa).

    Movimiento del rival: el conductor NO expone el nombre del move enemigo → move=None y
    move_source="unknown_enemy" (NO VERIFICADO en ROM sin lectura extra).
    """
    st = result["state"]
    dmg = [e for e in result["events"] if e["type"] == "damage"]
    objetivo = [e["side"] for e in dmg]
    order = result.get("order") or []
    order_battlers = result.get("orderBattlers") or []
    fiable = sorted(order) == sorted(objetivo)
    if fiable and order:
        pend, orden = list(dmg), []
        for side in order:
            i = next((k for k, e in enumerate(pend) if e["side"] == side), None)
            if i is None:
                continue
            orden.append(pend.pop(i))
        dmg = orden + pend  # resto sin orden conocido
    out = []
    # Mapear battler por daño: orderBattlers alineado con order (mismo índice)
    side_to_battlers = {}
    for i, side in enumerate(order):
        if i < len(order_battlers):
            side_to_battlers.setdefault(side, []).append(order_battlers[i])

    for e in dmg:
        actor = "enemy" if e["side"] == "player" else "user"
        if actor == "user" and action.get("kind") == "move":
            move = action.get("name")
            move_source = "player_action"
        elif actor == "user":
            move, move_source = None, "user_non_move"
        else:
            move, move_source = None, "unknown_enemy"  # rival: sin nombre en API del conductor
        ev = {
            "type": "turn", "battle_id": battle_id, "turn": turn, "actor": actor, "move": move,
            "damage": e["amount"], "target_hp_pct": _hp_pct(st, e["side"], e["id"]),
            "ko": e["hp"] == 0, "orden_fiable": fiable, "fuente": "rom", "move_source": move_source,
        }
        # Dobles / batallador
        blist = side_to_battlers.get(e["side"]) or []
        if len(blist) == 1:
            ev["battler"] = blist[0]
        elif "id" in e and st.get("double"):
            # intentar slot por id en actives
            actives = st.get(e["side"], {}).get("actives") or []
            for slot, mon in enumerate(actives):
                if mon and mon.get("id") == e.get("id"):
                    ev["slot"] = slot
                    break
        if actor == "user" and action.get("kind") == "move" and action.get("target") is not None:
            ev["target"] = action["target"]
        out.append(ev)
        if emit_faint and e["hp"] == 0 and schema_version.startswith("1.1"):
            faint = {
                "type": "faint", "battle_id": battle_id, "turn": turn,
                "actor": SIDE_ACTOR[e["side"]],  # quien cae
                "fuente": "rom", "from_damage": True, "id": e.get("id"),
            }
            if "battler" in ev:
                faint["battler"] = ev["battler"]
            if "slot" in ev:
                faint["slot"] = ev["slot"]
            out.append(faint)

    if emit_switch and schema_version.startswith("1.1"):
        for e in result["events"]:
            if e["type"] != "switch":
                continue
            sw = {
                "type": "switch", "battle_id": battle_id, "turn": turn,
                "actor": SIDE_ACTOR[e["side"]], "to": e.get("to"),
                "fuente": "rom",
            }
            if "slot" in e:
                sw["slot"] = e["slot"]
            if action.get("kind") == "switch":
                sw["forced"] = result.get("phase") == "party" or (result.get("state", {}).get("phase") == "party")
                # mejor: forced si la fase ANTES era party — el caller puede pasar forced
            out.append(sw)

    if emit_heal and schema_version.startswith("1.1"):
        for e in result["events"]:
            if e["type"] != "heal":
                continue
            out.append({
                "type": "heal", "battle_id": battle_id, "turn": turn,
                "actor": SIDE_ACTOR[e["side"]], "amount": e["amount"],
                "hp": e.get("hp"), "id": e.get("id"), "fuente": "rom",
                "target_hp_pct": _hp_pct(st, e["side"], e["id"]),
            })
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
    client = bi.get("client") or RomBattleClient(rom=bi.get("rom") or os.environ.get("TRE_ROM"), sim=sim,
                                                 fake=bool(bi.get("fake")), timeout=bi.get("timeout", 60.0),
                                                 clock=bi.get("clock"))
    names = load_names(sim)
    schema_version = str(bi.get("schema_version", "1.1"))
    emit_switch = bi.get("emit_switch_events", schema_version.startswith("1.1"))
    emit_heal = bi.get("emit_heal_events", schema_version.startswith("1.1"))
    emit_faint = bi.get("emit_faint_events", schema_version.startswith("1.1"))
    pol, no_mapeado = bi.get("policy", "first_move"), {
        "heal": 0, "switch": 0, "orden_no_fiable": 0, "rechazos": [],
        "enemy_move_name": 0, "dobles_batallador_sin_dato": 0,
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
            evs = events_for_apply(
                bid, turn, act_for_ev, res,
                schema_version=schema_version,
                emit_switch=emit_switch, emit_heal=emit_heal, emit_faint=emit_faint,
            )
            no_mapeado["heal"] += sum(1 for e in res["events"] if e["type"] == "heal") if not emit_heal else 0
            no_mapeado["switch"] += sum(1 for e in res["events"] if e["type"] == "switch") if not emit_switch else 0
            no_mapeado["enemy_move_name"] += sum(1 for e in evs if e.get("type") == "turn" and e.get("move_source") == "unknown_enemy")
            if is_double:
                no_mapeado["dobles_batallador_sin_dato"] += sum(
                    1 for e in evs if e.get("type") == "turn" and "battler" not in e and "slot" not in e
                )
            if evs and any(e.get("type") == "turn" and not e.get("orden_fiable") for e in evs):
                no_mapeado["orden_no_fiable"] += 1
            for ev in evs:
                pub(ev)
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
