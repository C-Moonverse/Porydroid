"""Ranker-X: evaluación competitiva por Pokémon y por equipo (esquema R1-R5).

Rutas que expone a Porydroid (montadas por webapp._dispatch_plugin_route):
  POST /api/ranker/pokemon   {set | text}          -> evaluación + explicación (reglas R-*)
  POST /api/ranker/equipo    {text} | {sets:[...]} -> evaluación de equipo + explicación
  POST /api/ranker/analista  {set | text}          -> perfil + análisis + publicar (Fases 1–6)

El set puede venir en el contrato de Porydroid (evs con atk/spe/hp...) o como texto Showdown.
Los EVs usan los mismos nombres que el contrato de Porydroid (hp, atk, def, spa, spd, spe).
"""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

_STATS_EV = ("hp", "atk", "def", "spa", "spd", "spe")


def _a_ranker(c):
    """Contrato Porydroid -> set de Ranker-X (EVs con claves cortas)."""
    evs = {k: int(v or 0) for k, v in (c.get("evs") or {}).items() if k in _STATS_EV}
    return {
        "species": c.get("species") or "", "form": c.get("form") or "",
        "form_index": c.get("form_index"),
        "level": c.get("level") or 100, "item": c.get("item") or "",
        "ability": c.get("ability") or "", "nature": c.get("nature") or "",
        "moves": list(c.get("moves") or []), "evs": evs,
        "ivs": {k: int(v if v is not None else 31) for k, v in (c.get("ivs") or {}).items()
                if k in _STATS_EV},
    }


def _bloques_showdown(texto):
    """Separa un equipo Showdown en bloques (uno por Pokémon)."""
    return [b.strip() for b in (texto or "").replace("\r", "").split("\n\n") if b.strip()]


def _avisos_set(s, avisos_base=()):
    """Avisos de un set ya traducido. ORDEN §4.1/§4.3: la especie/forma se resuelve con tre_store.form_card
    y los movimientos fuera del movepool dicen solo eso, con el nombre exacto."""
    import datos_tre
    card = datos_tre.resolver_ficha(s.get("species", ""), s.get("form", ""))
    out = []
    for w in avisos_base:
        # Avisos de Showdown que Ranker reemplaza por los suyos (verdad del movepool y de la forma).
        if "no existe en TREGuia" in w and card:
            continue
        if w.startswith("movimientos no aprendibles por"):
            continue
        out.append(w)
    if not card and s.get("species"):
        etiqueta = f"{s.get('form')} {s['species']}".strip()
        if not any("no existe en TREGuia" in w for w in out):
            out.append(f"especie o forma '{etiqueta}' no existe en TREGuia")
    out.extend(datos_tre.avisos_movepool(card, s.get("moves"), s.get("level") or 100))
    return out


def _sets_desde_texto(texto):
    from core.set_contract import from_showdown
    sets, avisos = [], []
    for bloque in _bloques_showdown(texto):
        imp = from_showdown(bloque)
        s = _a_ranker(imp["contract"])
        sets.append(s)
        avisos.extend(_avisos_set(s, imp.get("warnings") or []))
    return sets, avisos


def _ranker_pokemon(body):
    from evaluacion import evaluar_set
    from explicaciones import explicar
    if body.get("text"):
        sets, avisos = _sets_desde_texto(body["text"])
        if not sets:
            return {"error": "sin_set", "detalle": "No se pudo leer el set"}
        s = sets[0]
    else:
        s = _a_ranker(body.get("set") or {})
        avisos = _avisos_set(s)
    if not s.get("species"):
        return {"error": "sin_especie", "detalle": "Falta la especie"}
    ev = evaluar_set(s, rivales=body.get("rivales"))
    return {"evaluacion": ev, "explicacion": explicar(ev), "avisos": avisos}


def _ranker_equipo(body):
    from equipo import evaluar_equipo
    from explicaciones import explicar
    if body.get("text"):
        sets, avisos = _sets_desde_texto(body["text"])
    else:
        sets = [_a_ranker(c) for c in (body.get("sets") or [])]
        avisos = [w for s in sets for w in _avisos_set(s)]
    if not sets:
        return {"error": "sin_equipo", "detalle": "Pega al menos un miembro"}
    if len(sets) > 6:
        return {"error": "demasiados", "detalle": "Un equipo tiene máximo 6 miembros"}
    ev = evaluar_equipo(sets, rivales=body.get("rivales"))
    return {"evaluacion": ev, "explicacion": explicar(ev), "avisos": avisos}


def _yo():
    """Este módulo como objeto (el host no siempre lo registra en sys.modules con un nombre estable)."""
    from types import SimpleNamespace
    return SimpleNamespace(_ranker_pokemon=_ranker_pokemon, _ranker_equipo=_ranker_equipo,
                           _sets_desde_texto=_sets_desde_texto, _a_ranker=_a_ranker)



def _ranker_analista(body):
    """Pipeline analista: perfil TRE + motor E2/Gen5+ + razonador + verificadores.

    Body igual que /api/ranker/pokemon: {set} o {text} Showdown.
    motor: "e2" (default) | "stub"
    """
    from pipeline import analizar_set
    motor = body.get("motor") or "e2"
    if body.get("text"):
        sets, avisos = _sets_desde_texto(body["text"])
        if not sets:
            return {"error": "sin_set", "detalle": "No se pudo leer el set"}
        s = sets[0]
    else:
        s = _a_ranker(body.get("set") or {})
        avisos = _avisos_set(s)
    if not s.get("species"):
        return {"error": "sin_especie", "detalle": "Falta la especie"}
    # form -> forma for perfil
    entrada = dict(s)
    if entrada.get("form") and not entrada.get("forma"):
        entrada["forma"] = entrada["form"]
    out = analizar_set(entrada, motor=motor)
    return {
        "publicable": out.get("publicable"),
        "texto_usuario": out.get("texto_usuario"),
        "analisis": out.get("analisis"),
        "perfil_resumen": {
            "species": (out.get("perfil") or {}).get("species"),
            "ficha": (out.get("perfil") or {}).get("ficha"),
            "sin_datos": (out.get("perfil") or {}).get("sin_datos"),
            "motor_stats": ((out.get("perfil") or {}).get("motor") or {}).get("stats"),
            "moves": [
                {"name": m.get("name"), "disponible": m.get("disponible"),
                 "type": m.get("type"), "power": m.get("power"), "priority": m.get("priority")}
                for m in ((out.get("perfil") or {}).get("moves") or [])
            ],
        },
        "avisos": avisos,
        "versiones": {
            "perfil": out.get("perfil_version"),
            "analisis": out.get("analisis_version"),
        },
    }


def _pdf_pokemon(body):
    """Mismo body que /api/ranker/pokemon. Devuelve {filename, mime, bytes, pdf_base64} (el dispatcher de plugins solo habla JSON)."""
    import pdf
    return pdf.pdf_pokemon(body, _yo())


def _pdf_equipo(body):
    import pdf
    return pdf.pdf_equipo(body, _yo())


ROUTES = {
    "/api/ranker/pokemon": ("POST", _ranker_pokemon),
    "/api/ranker/equipo": ("POST", _ranker_equipo),
    "/api/ranker/analista": ("POST", _ranker_analista),
    "/api/ranker/pdf/pokemon": ("POST", _pdf_pokemon),
    "/api/ranker/pdf/equipo": ("POST", _pdf_equipo),
}


def register(host):
    """El host expone este módulo por host.module('ranker'); las rutas van en ROUTES."""
    return None
