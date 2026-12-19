"""Gerente-Z — orquestador de pipelines sobre el host de plugins.

Sustituye a gerente_orquestador_legacy.py. No importa ningún plugin: pide los módulos con
host.module(id) y, si un plugin no está instalado o activo, lo dice con una estructura clara
("modulo_faltante") en vez de un error técnico (ver PLAN_Porydroid P2).

Contratos que usa (por nombre; confirmar con contratos/INTERFACES.md cuando exista):
  analisis  -> build_verdict(payload) -> dict veredicto
  ranker    -> rank_team(payload, intent=None), map_intent(texto), coach_hints(intent, equipo),
               analyze_team_structure(members)           [opcionales: sin ranker, ranker=None]
  maestro   -> analyze_battle(payload), coach_from_summary(texto, team=None)
"""
from typing import Any, Dict, List, Optional

PLUGIN_ANALISIS, PLUGIN_RANKER, PLUGIN_MAESTRO = "analisis", "ranker", "maestro"
NOMBRES = {"analisis": "Analista-Y", "ranker": "Ranker-X", "maestro": "Maestro-&", "porybattle": "PoryBattle"}


def _mod(host, pid):
    """Módulo del plugin o None si no está cargado."""
    try:
        return host.module(pid)
    except KeyError:
        return None


def _faltante(pid, host=None):
    motivo = "no instalado o desactivado"
    if host is not None:
        if pid in getattr(host, "errors", {}):
            motivo = "con error al cargar"
    return {"id": pid, "nombre": NOMBRES.get(pid, pid), "motivo": motivo,
            "mensaje": f"El módulo {NOMBRES.get(pid, pid)} no está disponible ({motivo})."}


def _funcion(mod, nombre):
    f = getattr(mod, nombre, None)
    return f if callable(f) else None


def reconcile_grades(analyst, ranker):
    """Explica divergencia entre la nota de Analista-Y (rendimiento simulado) y la de Ranker-X (estructura)."""
    notes = []
    if not ranker:
        return notes
    rg, rs = ranker.get("grade"), ranker.get("score")
    if analyst and analyst.get("composite") is not None and rs is not None:
        c = float(analyst.get("composite") or 0)
        ag = "A" if c >= 78 else "B" if c >= 58 else "C" if c >= 42 else "D"
        if ag != rg:
            notes.append(
                f"Gerente-Z: Analista-Y habla de rendimiento hard (perfil ~{ag}, índice {c}); "
                f"Ranker-X habla de estructura de builder (grado {rg}, {rs}). "
                f"No son notas intercambiables: un equipo puede arrasar el hard y aún así tener un hueco estructural, o al revés.")
    return notes


def _facts_from_metrics(metrics):
    """Hechos numéricos de las métricas (se adjuntan al veredicto de equipo)."""
    m, out = metrics or {}, {}
    for key, aliases in (("SE", ("SE", "SE%")), ("OUT", ("OUT", "OUT%")), ("CLEAN", ("CLEAN", "CLEAN%")),
                         ("THR", ("THR", "THR%")), ("score", ("score",)), ("teams_cleared_pct", ("teams_cleared_pct",))):
        for a in aliases:
            if a in m and m[a] is not None:
                try:
                    out[key] = float(m[a])
                except (TypeError, ValueError):
                    pass
                break
    return out


def _qa_ranker_facts(r):
    notes, eng = [], (r or {}).get("engineered") or {}
    if eng.get("empty_items"):
        notes.append(f"Z: Ranker detectó sets sin objeto ({', '.join(str(x) for x in eng['empty_items'][:3])}).")
    if eng.get("empty_moves"):
        notes.append("Z: faltan moves/cobertura en algunos slots — la cobertura ofensiva puede estar subestimada o inflada por STAB puro.")
    if eng.get("set_completeness") is not None and float(eng["set_completeness"]) < 0.55:
        notes.append("Z: completitud media de sets baja; el grado estructural es provisional hasta cerrar items/habilidades/moves.")
    return notes


_HARSH = [("no sostienen los combates densos", "cuestan más en combates densos"),
          ("poco fiable", "mejorable"),
          ("obligan a sac sacrifices", "piden juego cuidadoso")]


def qa_analyst(v):
    """Control de calidad del veredicto de Analista-Y: campos obligatorios, topes y tono."""
    notes: List[str] = []
    v = dict(v or {})
    prev = list(v.get("qa_notes") or [])
    for k, default in (("headline", "Análisis TRE"), ("body", "Sin veredicto disponible."),
                       ("action", "Revisa métricas SE/OUT/CLEAN/THR."), ("tone", "solid"), ("grade_tag", "B"),
                       ("drivers", []), ("risks", []), ("tags", [])):
        if v.get(k) is None or v.get(k) == "":
            v[k] = default
            notes.append(f"Y: faltaba {k}, rellenado.")
    if isinstance(v.get("body"), str) and len(v["body"]) > 720:
        v["body"] = v["body"][:717] + "..."
        notes.append("Y: body recortado a 720.")
    if isinstance(v.get("headline"), str) and len(v["headline"]) > 100:
        v["headline"] = v["headline"][:100]
        notes.append("Y: headline recortado.")
    if isinstance(v.get("drivers"), list):
        v["drivers"] = v["drivers"][:3]
    if isinstance(v.get("risks"), list):
        v["risks"] = v["risks"][:2]
    for a, b in _HARSH:
        if isinstance(v.get("body"), str) and a in v["body"]:
            v["body"] = v["body"].replace(a, b)
            notes.append("Y: tono suavizado.")
    v["qa_notes"] = prev + notes
    v["qa_ok"] = not any("faltaba" in n for n in notes) and v.get("qa_ok") is not False
    return v


def qa_ranker(r):
    """Control de calidad del veredicto de Ranker-X (campos, límites y coherencia score/grado)."""
    notes: List[str] = []
    r = dict(r or {})
    for k, default in (("score", 50.0), ("grade", "C"), ("verdict", "Sin crítica estructural."), ("critiques", []),
                       ("actions", []), ("checklist", {}), ("plan_detected", "unknown"), ("subs", []),
                       ("pillars", []), ("axes", {}), ("team_size", 0)):
        if r.get(k) is None:
            r[k] = default
            notes.append(f"X: faltaba {k}.")
    try:
        r["score"] = round(max(0.0, min(100.0, float(r["score"]))), 1)
    except (TypeError, ValueError):
        r["score"] = 50.0
        notes.append("X: score inválido → 50.")
    if not isinstance(r.get("critiques"), list):
        r["critiques"] = []
    r["critiques"] = r["critiques"][:4]
    for c in r["critiques"]:
        if not isinstance(c, dict):
            continue
        if c.get("severity") not in ("high", "mid", "low"):
            c["severity"] = "mid"
            notes.append("X: severity normalizada.")
        if not c.get("text"):
            c["text"] = "Observación estructural."
            notes.append("X: crítica sin texto.")
    if not r.get("actions"):
        r["actions"] = ["Revisa cobertura, roles e items antes de cerrar el equipo."]
        notes.append("X: actions por defecto.")
    axes, grade = r.get("axes") or {}, str(r.get("grade") or "")
    try:
        n = int(r.get("team_size") or 0)
        sets_ax = axes.get("sets_e_items")
        if grade in ("S", "A") and sets_ax is not None and float(sets_ax) < 45:
            notes.append("Z-QA: grado alto con sets_e_items bajo — revisar si el veredicto sobrevalora estructura vacía.")
        if n >= 6 and grade in ("S", "A") and float(r.get("score") or 0) < 70:
            notes.append("Z-QA: inconsistencia score/grade en sexteto; se mantiene grade del Ranker.")
        if n <= 1 and grade == "S":
            notes.append("Z-QA: S en plantilla 1/6 — Ranker debería techar a A; se deja nota.")
    except (TypeError, ValueError):
        notes.append("Z-QA: team_size o axes ilegibles; no se evaluó coherencia.")
    if isinstance(r.get("verdict"), str) and len(r["verdict"]) > 700:
        r["verdict"] = r["verdict"][:697] + "..."
        notes.append("X: verdict recortado a 700.")
    r["qa_notes"] = list(r.get("qa_notes") or []) + notes
    r["qa_ok"] = True
    return r


def _payload_mon(sim):
    metrics = dict(sim.get("metrics") or {})
    if not metrics and ("SE%" in sim or "OUT%" in sim):
        metrics = {"SE": sim.get("SE%"), "OUT": sim.get("OUT%"), "CLEAN": sim.get("CLEAN%"), "THR": sim.get("THR%")}
    for k in ("teams_cleared_pct", "teams_cleared", "total_teams", "OUT_breakdown"):
        if k in sim and k not in metrics:
            metrics[k] = sim[k]
    return {"mode": "mon", "pokemon": sim.get("pokemon") or sim.get("name"), "season": sim.get("season"),
            "level": sim.get("level"), "level_mode": sim.get("level_mode"), "item": sim.get("item"),
            "suggested_item": sim.get("suggested_item"), "ability": sim.get("ability"), "nature": sim.get("nature"),
            "role": sim.get("best_role") or sim.get("role"), "coverage": sim.get("coverage"), "metrics": metrics,
            "top_threats": sim.get("top_threats") or [], "effects": sim.get("effects") or []}


def run_mon_pipeline(host, sim_payload):
    """Resultado del simulador de un Pokémon → Analista-Y → QA-Z."""
    y = _mod(host, PLUGIN_ANALISIS)
    f = _funcion(y, "build_verdict") if y else None
    if f is None:
        faltan = [_faltante(PLUGIN_ANALISIS, host)] if y is None else [{"id": PLUGIN_ANALISIS, "nombre": "Analista-Y", "motivo": "sin build_verdict",
                                                                         "mensaje": "El módulo Analista-Y instalado no expone build_verdict."}]
        return {"manager": "Gerente-Z", "analyst": None, "ranker": None, "modulo_faltante": faltan[0],
                "qa": {"analyst_notes": [], "ranker_notes": []}}
    verdict = qa_analyst(f(_payload_mon(sim_payload)))
    return {"manager": "Gerente-Z", "analyst": verdict, "ranker": None,
            "qa": {"analyst_notes": verdict.get("qa_notes") or [], "ranker_notes": []}}


def run_team_pipeline(host, sim_payload, intent=None):
    """Resultado del simulador de equipo → Analista-Y (+ Ranker-X si está) → QA-Z."""
    metrics = sim_payload.get("metrics") or {
        "SE": sim_payload.get("team_SE%") or sim_payload.get("SE%"), "OUT": sim_payload.get("team_OUT%") or sim_payload.get("OUT%"),
        "CLEAN": sim_payload.get("team_CLEAN%") or sim_payload.get("CLEAN%"), "THR": sim_payload.get("team_THR%") or sim_payload.get("THR%"),
        "score": sim_payload.get("score"), "grade": sim_payload.get("grade")}
    members = sim_payload.get("members") or []
    rk = _mod(host, PLUGIN_RANKER)
    struct, x_notes = {}, []
    f_struct = _funcion(rk, "analyze_team_structure") if rk else None
    if f_struct:
        try:
            struct = f_struct(members) or {}
        except Exception as e:  # el ranker no tumba al orquestador
            struct = {}
            x_notes.append(f"Z: Ranker-X falló al analizar la estructura ({type(e).__name__}).")
    payload = {"mode": "team", "season": sim_payload.get("season"), "metrics": metrics, "members": members,
               "residual_threats": sim_payload.get("residual_threats") or [],
               "coverage_gaps": sim_payload.get("coverage_gaps") or struct.get("coverage_gaps") or [],
               "bad_shared_weaknesses": sim_payload.get("bad_shared_weaknesses") or struct.get("bad_shared_weaknesses") or [],
               "speed_tiers": sim_payload.get("speed_tiers") or struct.get("speed_tiers") or [],
               "roles_count": sim_payload.get("roles") or sim_payload.get("roles_count") or struct.get("roles_count") or {},
               "intent": intent or sim_payload.get("intent")}
    y_mod = _mod(host, PLUGIN_ANALISIS)
    f_y = _funcion(y_mod, "build_verdict") if y_mod else None
    if f_y is None:
        return {"manager": "Gerente-Z", "analyst": None, "ranker": None, "modulo_faltante": _faltante(PLUGIN_ANALISIS, host),
                "qa": {"analyst_notes": [], "ranker_notes": [], "cross_notes": [], "facts": _facts_from_metrics(metrics)}}
    facts = _facts_from_metrics(metrics)
    y_raw = dict(f_y(payload) or {})
    y_raw["facts"] = facts
    y = qa_analyst(y_raw)

    x = None
    f_rank = _funcion(rk, "rank_team") if rk else None
    if f_rank:
        try:
            x = qa_ranker(f_rank(payload, intent=payload.get("intent")))
            x.setdefault("qa_notes", []).extend(_qa_ranker_facts(x))
        except Exception as e:
            x_notes.append(f"Z: Ranker-X falló al evaluar el equipo ({type(e).__name__}); se muestra solo Analista-Y.")
    cross: List[str] = list(x_notes)
    if x is not None:
        try:
            ys, xs = float(y.get("composite") or 0), float(x.get("score") or 0)
            if ys >= 75 and xs < 50:
                cross.append("Z: Analista-Y optimista (hard) vs Ranker-X duro (estructura) — se muestran ambos; un equipo puede arrasar y aún tener hueco estructural.")
                y["body"] = (y.get("body") or "") + " Ranker-X marca fallos de estructura que conviene mirar aparte."
            if ys < 45 and xs >= 80:
                cross.append("Z: Ranker-X ve estructura sana pero la sim TRE hard fue floja — prioriza amenazas THR y orden de entrada antes de confiar en el builder.")
            thr = float((metrics or {}).get("THR") or (metrics or {}).get("THR%") or 0)
            if thr >= 35 and not (payload.get("residual_threats") or payload.get("top_threats")):
                cross.append("Z: THR alto sin lista de amenazas en payload — el consejo de Y puede quedar genérico.")
            if len(members) >= 6 and xs < 48:
                cross.append("Z: sexteto con score estructural bajo — correcto que pueda ser C/D; el tamaño no salva sets vacíos o sin sinergia.")
            if len(members) <= 1 and str(x.get("grade")) == "S":
                cross.append("Z: S en 1 mon team-rank — preferible A + aclaración de esqueleto (filosofía 2026).")
        except (TypeError, ValueError):
            cross.append("Z: no se pudieron cruzar las notas (valores no numéricos).")
        cross.extend(reconcile_grades(y, x))
    out = {"manager": "Gerente-Z", "analyst": y, "ranker": x,
           "qa": {"analyst_notes": y.get("qa_notes") or [], "ranker_notes": (x or {}).get("qa_notes") or [],
                  "cross_notes": cross, "facts": facts}}
    if rk is None:
        out["modulo_faltante_opcional"] = _faltante(PLUGIN_RANKER, host)
    return out


def manage_intent_coach(host, user_text, partial_team=None):
    rk = _mod(host, PLUGIN_RANKER)
    fm, fc = (_funcion(rk, "map_intent"), _funcion(rk, "coach_hints")) if rk else (None, None)
    if not (fm and fc):
        return {"manager": "Gerente-Z", "intent": None, "coach": None, "modulo_faltante": _faltante(PLUGIN_RANKER, host)}
    intent = fm(user_text)
    return {"manager": "Gerente-Z", "intent": intent, "coach": fc(intent, partial_team)}


def qa_pair(ranker=None, analyst=None):
    """Empaqueta notas QA de Ranker-X + Analista-Y (compatibilidad con la webapp)."""
    notes, issues = [], []
    if ranker:
        notes.extend(ranker.get("qa_notes") or [])
        if ranker.get("qa_ok") is False:
            issues.append("ranker_qa_failed")
    if analyst:
        notes.extend(analyst.get("qa_notes") or [])
        if analyst.get("qa_ok") is False:
            issues.append("analyst_qa_failed")
    cross = reconcile_grades(analyst, ranker) if (analyst or ranker) else []
    return {"ok": not issues, "issues": issues, "notes": notes, "cross_notes": cross}


def run_battle_pipeline(host, battle_payload):
    """Log o resumen de combate → Maestro-& → QA ligero."""
    m = _mod(host, PLUGIN_MAESTRO)
    fa, fc = (_funcion(m, "analyze_battle"), _funcion(m, "coach_from_summary")) if m else (None, None)
    if not (fa and fc):
        return {"manager": "Gerente-Z", "maestro": None, "modulo_faltante": _faltante(PLUGIN_MAESTRO, host), "qa": {}}
    if battle_payload.get("timeline") or battle_payload.get("turns"):
        raw = fa(battle_payload)
    else:
        raw = fc(str(battle_payload.get("summary") or battle_payload.get("text") or ""),
                 team=battle_payload.get("team") or battle_payload.get("members"))
    raw = dict(raw or {})
    notes = []
    if not raw.get("errors"):
        notes.append("&: sin errores listados.")
    if not raw.get("mvp"):
        notes.append("&: sin MVP; el log puede estar vacío.")
    raw["qa_notes"] = notes
    return {"manager": "Gerente-Z", "maestro": raw, "qa": {"maestro_notes": notes}}
