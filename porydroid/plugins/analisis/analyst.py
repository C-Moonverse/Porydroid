"""
Analista-Y post-simulación (eje Y) — determinista.
Independiente de otros plugins (no importa ranker ni spreads). Entrada/salida: ver tests/test_analyst.py.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional


def _num(x, default=None):
    try:
        if x is None:
            return default
        return float(x)
    except (TypeError, ValueError):
        return default


def composite_score(m: Dict[str, Any]) -> float:
    se = _num(m.get("SE"), 0) or 0
    out = _num(m.get("OUT"), 0) or 0
    clean = _num(m.get("CLEAN"), 0) or 0
    thr = _num(m.get("THR"), 0) or 0
    return round(0.25 * se + 0.30 * out + 0.25 * clean + 0.20 * max(0.0, 100.0 - thr), 1)


def tone_from_composite(c: float, thr: float) -> str:
    """Umbrales suaves: el Analista-Y es juez retrospectivo, no lector de umbrales rígidos.
    Prioriza orientación y profundidad sobre castigo automático."""
    if thr >= 48 and c >= 80:
        return "risky"       # alto rendimiento con alto riesgo real
    if c >= 78 and thr < 30:
        return "strong"
    if c >= 78:
        return "solid"
    if c >= 58:
        return "solid" if thr < 35 else "risky"
    if c >= 42:
        return "risky"
    return "weak"


def grade_from_tone(tone: str) -> str:
    return {"strong": "A", "solid": "B", "risky": "C", "weak": "D"}.get(tone, "—")


def build_analyst_verdict(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Entrada: AnalystInputMon | AnalystInputTeam (ver SPEC).
    Salida: AnalystVerdict rígido.
    """
    mode = payload.get("mode") or ("team" if payload.get("members") else "mon")
    metrics = payload.get("metrics") or {}
    # accept both SE and SE%
    m = {
        "SE": _num(metrics.get("SE", metrics.get("SE%")), 0) or 0,
        "OUT": _num(metrics.get("OUT", metrics.get("OUT%")), 0) or 0,
        "CLEAN": _num(metrics.get("CLEAN", metrics.get("CLEAN%")), 0) or 0,
        "THR": _num(metrics.get("THR", metrics.get("THR%")), 0) or 0,
    }
    c = composite_score(m)
    tone = tone_from_tone_safe(c, m["THR"])
    tags: List[str] = []
    drivers: List[str] = []
    risks: List[str] = []
    # extra TRE context
    tcp = metrics.get("teams_cleared_pct")
    if tcp is None:
        tcp = payload.get("teams_cleared_pct")
    try:
        tcp_f = float(tcp) if tcp is not None else None
    except Exception:
        tcp_f = None
    bd = metrics.get("OUT_breakdown") or payload.get("OUT_breakdown") or {}

    if m["OUT"] - m["CLEAN"] >= 25:
        tags.append("out_gt_clean")
        drivers.append(
            f"OUT {m['OUT']}% por encima de CLEAN {m['CLEAN']}%: ganas el careo; mejor limpiar con ventaja y no encadenar a ciegas."
        )
    if m["SE"] < 55 and m["OUT"] >= 75:
        tags.append("low_se_high_out")
        drivers.append(
            f"SE {m['SE']}% correcto y OUT {m['OUT']}% alto: el set gana muchos trueques por stats/velocidad, no solo por tipo."
        )
    if m["THR"] >= 35:
        tags.append("high_thr")
        risks.append(f"THR {m['THR']}%: hay matchups del hard a respetar; no invalidan el set si se juegan bien.")
    if m["CLEAN"] >= 60 and m["THR"] < 20:
        tags.append("clean_machine")
        drivers.append(
            f"CLEAN {m['CLEAN']}% con THR {m['THR']}% bajo: perfil de limpieza fiable en la temporada."
        )
    if m["OUT"] >= 85:
        tags.append("out_dominant")
        drivers.append(f"OUT {m['OUT']}% dominante: controlas la mayoría de careos simulados.")
    if tcp_f is not None and tcp_f >= 70:
        tags.append("run_clear")
        drivers.append(f"Limpieza de equipos hard {tcp_f}%: perfil de campaña fiable en la temporada.")
    elif tcp_f is not None and tcp_f < 45 and mode == "mon":
        risks.append(f"Solo limpias {tcp_f}% de equipos hard: el mon pide apoyo o mejor timing de entrada.")
    if bd:
        os_, od, ob = bd.get("outspeed"), bd.get("outdamage"), bd.get("outbulk")
        if od is not None and os_ is not None and float(od) >= 90 and float(os_) < 55:
            drivers.append(f"Outdamage {od}% alto pero Outspeed {os_}% más bajo: ganas a cambio, no al destiempo.")

    threats = payload.get("top_threats") or payload.get("residual_threats") or []
    threat_names = []
    for t in threats[:2]:
        if isinstance(t, dict) and t.get("enemy"):
            threat_names.append(str(t["enemy"]))
    if threat_names:
        risks.append("Amenazas a respetar: " + ", ".join(threat_names) + ".")

    # Item sync note
    item = payload.get("item") or payload.get("suggested_item")
    suggested = payload.get("suggested_item")
    if item and suggested and item == suggested:
        tags.append("item_synced")
        drivers.append(f"Objeto alineado al rol: {item}.")

    role = payload.get("role") or {}
    role_name = role.get("name") if isinstance(role, dict) else (role or "")
    name = payload.get("pokemon") or (payload.get("members") or [{}])[0].get("name") or "El equipo"
    season = payload.get("season")
    season_txt = f"T{season}" if season not in (None, "ALL") else "multi-temporada"

    # Headline
    if mode == "team":
        grade = (payload.get("metrics") or {}).get("grade") or grade_from_tone(tone)
        score = (payload.get("metrics") or {}).get("score")
        headline = f"Equipo {grade}" + (f" ({score})" if score is not None else "") + f" · {season_txt}"
    else:
        headline = f"{name} · {role_name or 'sin rol'} · {season_txt}"
        grade = grade_from_tone(tone)

    # Body: juez profundo — ve números + Pokémon + contexto y emite juicio con consejo
    parts = []
    if mode == "mon":
        parts.append(
            f"{name} en {season_txt}: dictamen {tone} (índice compuesto {c}). "
            f"SE {m['SE']}% · OUT {m['OUT']}% · CLEAN {m['CLEAN']}% · THR {m['THR']}%."
        )
        if m["OUT"] >= 80 and m["THR"] < 25:
            parts.append(
                f"{name} se comporta como pieza fiable: gana la mayoría de careos y el hard no le castiga en exceso."
            )
        elif m["OUT"] >= 70 and m["THR"] >= 40:
            parts.append(
                f"{name} gana muchos trueques (OUT {m['OUT']}%), pero el THR {m['THR']}% avisa de matchups que pueden tumbar la run si no se juegan con cuidado."
            )
        elif m["SE"] < 50 and m["OUT"] < 55:
            parts.append(
                f"El set de {name} pide revisión: SE y OUT bajos sugieren que ni el tipo ni el set están dominando los trueques del hard."
            )
        if role_name:
            parts.append(f"Rol leído: {role_name}.")
    else:
        if m["SE"] == 0 and m["OUT"] == 0 and m["CLEAN"] == 0 and not metrics.get("score"):
            parts.append(
                "Lectura de campaña pendiente: Analista-Y espera métricas del Simulador hard. "
                "Este veredicto mide rendimiento simulado, no estructura del equipo (roles ni spreads)."
            )
        else:
            parts.append(
                f"Equipo en {season_txt}: SE {m['SE']}% · OUT {m['OUT']}% · "
                f"CLEAN {m['CLEAN']}% · THR {m['THR']}% (índice {c}). Perfil {tone}."
            )
            if m["OUT"] >= 90 and m["CLEAN"] >= 75:
                parts.append(
                    "El conjunto no solo gana careos: limpia equipos hard con consistencia de run. "
                    "Eso no garantiza invulnerabilidad (un Eternamax o amenaza residual puede destrozar un sexteto), pero el núcleo es sólido."
                )
            elif m["OUT"] - m["CLEAN"] >= 20:
                parts.append(
                    f"OUT {m['OUT']}% muy por encima de CLEAN {m['CLEAN']}%: domináis intercambios, "
                    "pero la limpieza de equipo pide más bulk, mejor orden de entrada o un pivot que estabilice."
                )
            if m["THR"] >= 28:
                parts.append(
                    f"THR {m['THR']}% eleva el riesgo de run: hay amenazas que frenan aunque el score medio se vea alto. "
                    "Un equipo de 6 puede ser D si no responde a esas piezas."
                )
            if m["CLEAN"] < 45 and m["OUT"] < 55:
                parts.append(
                    "Perfil flojo en ambos frentes: ni gana trueques de forma fiable ni limpia. "
                    "Revisar sets y sinergia antes de subir de temporada."
                )
    # drivers / risks
    if drivers:
        parts.append(drivers[0])
    if risks:
        parts.append(risks[0])
    if threat_names and len(parts) < 5:
        parts.append("Amenazas concretas a respetar: " + ", ".join(threat_names) + ".")

    body = " ".join(parts)
    if len(body) > 620:
        body = body[:617] + "..."

    # Action — consejo concreto de juez, no frase genérica
    if mode == "team" and m["SE"] == 0 and m["OUT"] == 0:
        action = "Corre el Simulador Team Builder: sin métricas hard no hay veredicto de rendimiento."
    elif m["THR"] >= 35 and threat_names:
        action = (
            f"Prioridad: cierra el matchup de {threat_names[0]} "
            "(set dedicado, cambio de orden o pivot que lo absorba) antes de subir de temporada."
        )
    elif "out_gt_clean" in tags:
        action = "Tras un careo duro, reagrupa y entra a limpiar con ventaja de tipo; no encadenes a ciegas."
    elif suggested and item and item != suggested:
        action = f"Prueba el objeto sugerido ({suggested}) en lugar de {item}: suele encajar mejor al rol leído."
    elif m["SE"] < 50 and mode == "mon":
        action = f"Amplía la cobertura de {name} hacia los tipos que menos SE te den; un move de cobertura bien elegido suele subir más que cambiar de mon."
    elif mode == "team" and m["CLEAN"] < 55 and m["OUT"] >= 70:
        action = "Mantén la presión ofensiva pero suma bulk o un pivot real; otro breaker clon no sube CLEAN."
    elif mode == "mon" and m["OUT"] >= 75 and m["THR"] < 25:
        action = f"{name} está en zona usable/alta: pule el set fino (item, nature, último move) y mídelo contra las amenazas residuales del hard."
    else:
        action = "Prioriza la amenaza THR más alta y el eje más flojo entre SE, OUT y CLEAN; un cambio concreto de set suele valer más que reconstruir todo."

    # dedupe drivers to ≤3
    drivers = drivers[:3]
    risks = risks[:2]

    return {
        "headline": headline[:90],
        "grade_tag": str(grade),
        "body": body,
        "drivers": drivers,
        "risks": risks,
        "action": action,
        "tone": tone,
        "tags": tags,
        "composite": c,
        # Hechos crudos para Gerente-Z / PDF (pipeline facts → narrativa)
        "facts": {
            "SE": m["SE"],
            "OUT": m["OUT"],
            "CLEAN": m["CLEAN"],
            "THR": m["THR"],
            "composite": c,
            "season": season,
            "mode": mode,
        },
    }


def tone_from_tone_safe(c: float, thr: float) -> str:
    return tone_from_composite(c, thr)
