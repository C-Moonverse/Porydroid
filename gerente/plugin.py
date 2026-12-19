"""Gerente-Z: registro, instalación/desinstalación desde zip, activación, dependencias, checklist y orquestador.
API pública por host.module("gerente"). No importa otros plugins: los pide con host.module()."""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import gz_orquestador as _orq        # noqa: E402
from gz_manifiesto import cumple, parse_version, validar_manifiesto   # noqa: E402,F401
from gz_registro import (CANONICOS, DependenciasFaltantes, Gestor, GestorError, SISTEMA)  # noqa: E402,F401

API_VERSION = "0.3.0"
_HOST = None
_GESTOR = None


def register(host):
    """Crea el gestor sobre las carpetas del host y reconcilia el registro con el disco."""
    global _HOST, _GESTOR
    _HOST = host
    _GESTOR = Gestor(host.plugins_dir)
    _GESTOR.escribir_reglas()
    _GESTOR.reconciliar()
    return None


def gestor():
    if _GESTOR is None:
        raise GestorError("Gerente-Z no está registrado en un host")
    return _GESTOR


# --- módulos (para la sección "Módulos" de la base) ---
def listar_modulos():
    return gestor().listar(_HOST)

def estado_modulo(pid):
    return gestor().estado(pid, _HOST)

def checklist():
    return gestor().checklist(_HOST)

def plan_seleccion(ids):
    return gestor().plan_seleccion(ids)

def aplicar_seleccion(ids):
    return gestor().aplicar_seleccion(ids, _HOST)

def instalar(pid, con_dependencias=False):
    return gestor().instalar(pid, con_dependencias=con_dependencias, host=_HOST)

def desinstalar(pid, cascada=False):
    return gestor().desinstalar(pid, cascada=cascada, host=_HOST)

def activar(pid):
    return gestor().activar(pid, _HOST)

def desactivar(pid, cascada=False):
    return gestor().desactivar(pid, cascada=cascada, host=_HOST)


# --- pipelines (la base los llama; reemplazan a core/gerente.py) ---
def run_mon_pipeline(sim_payload):
    return _orq.run_mon_pipeline(_HOST, sim_payload)

def run_team_pipeline(sim_payload, intent=None):
    return _orq.run_team_pipeline(_HOST, sim_payload, intent)

def run_battle_pipeline(battle_payload):
    return _orq.run_battle_pipeline(_HOST, battle_payload)

def manage_intent_coach(user_text, partial_team=None):
    return _orq.manage_intent_coach(_HOST, user_text, partial_team)

qa_pair = _orq.qa_pair
reconcile_grades = _orq.reconcile_grades


def _err(e):
    if isinstance(e, DependenciasFaltantes):
        return {"ok": False, "error": str(e), "faltan": e.faltan, "ofrecer": e.ofrecer}
    return {"ok": False, "error": str(e)}


def _seguro(f):
    def g(b):
        try:
            r = f(b or {})
            return r if isinstance(r, dict) else {"ok": True, "resultado": r}
        except (GestorError, KeyError, ValueError) as e:
            return _err(e)
    return g


# ruta -> (método, función(cuerpo_json) -> dict). La base las monta; ver HANDOFF_gerente.md.
ROUTES = {
    "/api/modulos": ("GET", _seguro(lambda b: {"modulos": listar_modulos()})),
    "/api/modulos/checklist": ("GET", _seguro(lambda b: {"checklist": checklist()})),
    "/api/modulos/plan": ("POST", _seguro(lambda b: plan_seleccion(b.get("ids") or []))),
    "/api/modulos/aplicar": ("POST", _seguro(lambda b: {"ok": True, "plan": aplicar_seleccion(b.get("ids") or [])})),
    "/api/modulos/instalar": ("POST", _seguro(lambda b: {"ok": True, **instalar(b["id"], bool(b.get("con_dependencias")))})),
    "/api/modulos/desinstalar": ("POST", _seguro(lambda b: {"ok": True, **desinstalar(b["id"], bool(b.get("cascada")))})),
    "/api/modulos/activar": ("POST", _seguro(lambda b: {"ok": True, "modulo": activar(b["id"])})),
    "/api/modulos/desactivar": ("POST", _seguro(lambda b: {"ok": True, **desactivar(b["id"], bool(b.get("cascada")))})),
}


def capabilities():
    return {"registro": True, "instalacion": True, "dependencias": True, "checklist": True, "pipelines": True,
            "importa_otros_plugins": False, "version": API_VERSION}
