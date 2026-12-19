"""Sustituto de porydroid/core/gerente.py para la base (misma interfaz que usaba webapp.py).

La base lo copia como core/gerente.py cuando integre a Gerente-Z. No importa ningún plugin: delega en el plugin
"gerente" por host.module(). Si Gerente-Z no está cargado devuelve una estructura 'modulo_faltante', nunca una
excepción de importación (arregla el error "No module named core.ranker" de /api/analyze)."""
from core.plugins.host import get_host


def _g():
    try:
        return get_host().module("gerente")
    except KeyError:
        return None


def _falta():
    return {"manager": "Gerente-Z", "analyst": None, "ranker": None, "qa": {},
            "modulo_faltante": {"id": "gerente", "nombre": "Gerente-Z", "motivo": "no instalado o desactivado",
                                "mensaje": "El módulo Gerente-Z no está disponible (no instalado o desactivado)."}}


def run_mon_pipeline(sim_payload):
    g = _g()
    return g.run_mon_pipeline(sim_payload) if g else _falta()


def run_team_pipeline(sim_payload, intent=None):
    g = _g()
    return g.run_team_pipeline(sim_payload, intent) if g else _falta()


def run_battle_pipeline(battle_payload):
    g = _g()
    return g.run_battle_pipeline(battle_payload) if g else {**_falta(), "maestro": None}


def manage_intent_coach(user_text, partial_team=None):
    g = _g()
    return g.manage_intent_coach(user_text, partial_team) if g else {**_falta(), "intent": None, "coach": None}


def qa_pair(ranker=None, analyst=None):
    g = _g()
    return g.qa_pair(ranker, analyst) if g else {"ok": True, "issues": [], "notes": [], "cross_notes": []}


def reconcile_grades(analyst, ranker):
    g = _g()
    return g.reconcile_grades(analyst, ranker) if g else []
