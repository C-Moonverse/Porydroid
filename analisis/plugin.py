"""Analista-Y: simulador simple (SE/OUT/THR/CLEAN), veredicto, team builder, jefes y lógica del editor de sets.
API pública por host.module("analisis"). No importa otros plugins (ni ranker ni spreads)."""
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import analyst as _analyst            # noqa: E402
import editor_sets as _editor         # noqa: E402

API_VERSION = "0.4.0"
DATA = _HERE / "data"


# ---------------------------------------------------------------- veredicto
def _qa(v):
    """Garantiza campos y topes del veredicto (misma regla que usaba el orquestador de la base)."""
    v = dict(v or {})
    notes = []
    for k, default in (("headline", "Análisis TRE"), ("body", "Sin veredicto disponible."),
                       ("action", "Revisa métricas SE/OUT/CLEAN/THR."), ("tone", "solid"), ("grade_tag", "B"),
                       ("drivers", []), ("risks", []), ("tags", [])):
        if v.get(k) is None or v.get(k) == "":
            v[k] = default
            notes.append(f"faltaba {k}, rellenado")
    if isinstance(v.get("body"), str) and len(v["body"]) > 720:
        v["body"] = v["body"][:717] + "..."; notes.append("body recortado a 720")
    if isinstance(v.get("headline"), str) and len(v["headline"]) > 100:
        v["headline"] = v["headline"][:100]; notes.append("headline recortado")
    v["drivers"] = list(v["drivers"])[:3]
    v["risks"] = list(v["risks"])[:2]
    v["qa_notes"] = notes
    v["qa_ok"] = not any("faltaba" in n for n in notes)
    return v


def build_verdict(payload):
    """Veredicto de Analista-Y a partir de un payload (ver analyst.build_analyst_verdict)."""
    return _qa(_analyst.build_analyst_verdict(payload))


def verdict_for_mon_result(sim):
    """Resultado de simulate_mon -> {analyst, verdict, verdict_headline, verdict_action}. Sustituye a la ruta de la base
    que pasaba por el orquestador (y por Ranker-X)."""
    metrics = dict(sim.get("metrics") or {})
    if not metrics and ("SE%" in sim or "OUT%" in sim):
        metrics = {"SE": sim.get("SE%"), "OUT": sim.get("OUT%"), "CLEAN": sim.get("CLEAN%"), "THR": sim.get("THR%")}
    for k in ("teams_cleared_pct", "teams_cleared", "total_teams", "OUT_breakdown"):
        if k in sim and k not in metrics:
            metrics[k] = sim[k]
    v = build_verdict({"mode": "mon", "pokemon": sim.get("pokemon") or sim.get("name"), "season": sim.get("season"),
                       "level": sim.get("level"), "item": sim.get("item"), "suggested_item": sim.get("suggested_item"),
                       "ability": sim.get("ability"), "nature": sim.get("nature"), "role": sim.get("best_role") or sim.get("role"),
                       "coverage": sim.get("coverage"), "metrics": metrics, "top_threats": sim.get("top_threats") or []})
    return {"analyst": v, "verdict": v["body"], "verdict_headline": v["headline"], "verdict_action": v["action"]}


def verdict_for_team_result(team):
    """Resultado de evaluate_team -> {analyst, verdict...}. Solo rendimiento simulado; sin estructura de roles/spreads."""
    metrics = team.get("metrics") or {"SE": team.get("team_SE%") or team.get("SE%"), "OUT": team.get("team_OUT%") or team.get("OUT%"),
                                      "CLEAN": team.get("team_CLEAN%") or team.get("CLEAN%"), "THR": team.get("team_THR%") or team.get("THR%"),
                                      "score": team.get("score"), "grade": team.get("grade")}
    v = build_verdict({"mode": "team", "season": team.get("season"), "members": team.get("members") or [], "metrics": metrics,
                       "top_threats": team.get("top_threats") or team.get("residual_threats") or []})
    return {"analyst": v, "verdict": v["body"], "verdict_headline": v["headline"], "verdict_action": v["action"]}


# ---------------------------------------------------------------- simulación
def simulate_mon(user_config, season=None, loader=None, progress_cb=None, enriquecer=True):
    """Simulación de un Pokémon. Con enriquecer=True (por defecto) añade best_role, effects y ability_es,
    como core/api.analyze_mon (ver enriquecer.py). enriquecer=False devuelve solo la salida cruda del simulador."""
    from simulator import Simulator
    from core.data_loader import DataLoader
    loader = loader or DataLoader()
    res = Simulator(loader).run(user_config, season=season, progress_cb=progress_cb)
    if enriquecer:
        import enriquecer as _enr
        _enr.enriquecer_mon(res, user_config, loader)
    return res


def evaluate_team(member_configs, season=None, loader=None, progress_cb=None):
    from team_builder import TeamBuilder
    from core.data_loader import DataLoader
    return TeamBuilder(loader or DataLoader()).evaluate_team(member_configs, season=season, progress_cb=progress_cb)


# ---------------------------------------------------------------- jefes
_JEFES = None


def _jefes():
    global _JEFES
    if _JEFES is None:
        _JEFES = json.loads((DATA / "jefes" / "jefes_hard_limpios.json").read_text(encoding="utf-8"))
    return _JEFES


def bosses(season=None):
    """Lista resumida de combates de jefe (id, temporada, región, lugar, entrenador, nº de Pokémon)."""
    return [{"id": b["id"], "temporada": b["temporada"], "region": b["region"], "categoria": b["categoria"], "lugar": b["lugar"],
             "entrenador": b["entrenador"], "pokemon": len(b["equipo"])} for b in _jefes()["battles"] if season in (None, b["temporada"])]


def boss(battle_id):
    return next((b for b in _jefes()["battles"] if b["id"] == battle_id), None)


def resolve_boss_mon(mon, battle_id=None):
    """Resuelve nombres de un Pokémon de jefe con boss_names (necesita los datos TRE de la base)."""
    import boss_names
    return boss_names.normalize_mon(mon, battle_id)


# ---------------------------------------------------------------- editor de sets
def validate_set(contract):
    """Validación autoritativa (core.set_contract de la base): {ok, errors, warnings, normalized, ev_total}."""
    from core import set_contract
    return set_contract.validate(contract)


team_mon_to_set = _editor.team_mon_to_set
set_to_team_mon = _editor.set_to_team_mon
set_to_contract = _editor.to_contract
filter_moves = _editor.filter_moves
empty_set = _editor.empty_set


# ---------------------------------------------------------------- integración
# Rutas que la base puede montar: ruta -> (método HTTP, función que recibe el cuerpo JSON y devuelve un dict).
ROUTES = {
    "/api/analisis/verdict": ("POST", lambda b: build_verdict(b)),
    "/api/analisis/verdict_mon": ("POST", lambda b: verdict_for_mon_result(b)),
    "/api/analisis/verdict_team": ("POST", lambda b: verdict_for_team_result(b)),
    "/api/analisis/set/validate": ("POST", lambda b: validate_set(b)),
    "/api/analisis/set/from_team_mon": ("POST", lambda b: team_mon_to_set(b)),
    "/api/analisis/set/to_team_mon": ("POST", lambda b: set_to_team_mon(b.get("set"), b.get("prev"))),
    "/api/analisis/set/moves": ("POST", lambda b: {"moves": filter_moves(b.get("learn"), b.get("level"), b.get("query"))}),
    "/api/analisis/bosses": ("POST", lambda b: {"bosses": bosses(b.get("season"))}),
}


def capabilities():
    return {"verdict": True, "simulator": True, "team_builder": True, "bosses": True, "set_editor": True,
            "ranker_dependency": False, "version": API_VERSION}


def register(host):
    """El host expone este módulo por host.module('analisis'); no hay motores ni lectores que registrar."""
    return None
