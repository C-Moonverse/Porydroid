"""Verificadores Fase 5 — las reglas pasan de juez a comprobadores.

Principio: ninguna afirmación sin respaldo llega al usuario.
- Toda afirmación necesita `ref` con fuente (y fecha si aplica).
- Cifras de daño/stats/speed solo si el motor las aportó y coinciden.
- Metajuego inventado y daño inventado se rechazan.
- Salida pública: `publicar()` filtra lo rechazado.
"""
from __future__ import annotations

import re
from typing import Any, Optional

# Reglas usadas como comprobadores (no como scoring)
R_EXP_1 = "R-EXP-1"  # sin ref → no emitir
R_EXP_2 = "R-EXP-2"  # no metagame inventado
R_VER_1 = "R-VER-1"  # veredicto coherente con datos
R_MOT_1 = "R-MOT-1"  # cifras del motor

_PROHIBIDO_META = (
    "tier ou", "tier uu", "uso en ladder", "según smogon", "meta actual",
    "más usado del ladder", "overused",
)
_NUM = re.compile(r"\b(\d{1,4}(?:[.,]\d+)?)\s*(%|ps|hp|daño|damage)?\b", re.I)


def _motor_stats(perfil: dict) -> dict:
    return (perfil.get("motor") or {}).get("stats") or {}


def verificar_afirmacion(af: dict, *, perfil: Optional[dict] = None) -> list[str]:
    """Comprueba una afirmación suelta. Lista de rechazos (vacía = OK)."""
    rechazos: list[str] = []
    if not isinstance(af, dict):
        return ["afirmación no es objeto"]
    texto = (af.get("texto") or "").strip()
    if not texto:
        rechazos.append(f"{R_EXP_1}: texto vacío")
    ref = af.get("ref") or {}
    if not ref.get("fuente"):
        rechazos.append(f"{R_EXP_1}: falta ref.fuente")
    # metajuego
    low = texto.casefold()
    for p in _PROHIBIDO_META:
        if p in low:
            rechazos.append(f"{R_EXP_2}: metajuego no respaldado ({p!r})")
    # cifras si hay perfil/motor
    if perfil is not None:
        st = _motor_stats(perfil)
        if not st.get("disponible"):
            # no permitir porcentajes de daño / "KO en N" como hecho
            if re.search(r"\b\d+\s*%\s*(de\s+)?(ps|hp|vida|daño)", low) or re.search(r"\bko\s+en\s+\d", low):
                rechazos.append(f"{R_MOT_1}: cifra de daño/KO sin motor disponible")
        else:
            # si menciona Spe concreta, debe coincidir con motor si el texto dice "spe X"
            spe = st.get("spe")
            m = re.search(r"\bspe(?:ed)?\s*[:=]?\s*(\d{2,3})\b", low)
            if spe is not None and m and int(m.group(1)) != int(spe):
                rechazos.append(f"{R_MOT_1}: Spe afirmada {m.group(1)} ≠ motor {spe}")
    return rechazos


def verificar_evaluacion(ev: dict, *, perfil: Optional[dict] = None) -> dict:
    """Comprueba todas las afirmaciones de una evaluación Ranker clásica."""
    rechazos: list[str] = []
    limpias = []
    for c in ev.get("criterios") or []:
        afs_ok = []
        for i, af in enumerate(c.get("afirmaciones") or []):
            r = verificar_afirmacion(af, perfil=perfil)
            if r:
                for x in r:
                    rechazos.append(f"criterio {c.get('id')} afirmacion[{i}]: {x}")
            else:
                afs_ok.append(af)
        c2 = dict(c)
        c2["afirmaciones"] = afs_ok
        c2["justificacion"] = " ".join(a.get("texto") or "" for a in afs_ok)
        limpias.append(c2)
    out = dict(ev)
    out["criterios"] = limpias
    out["verificacion"] = {
        "ok": len(rechazos) == 0,
        "rechazos": rechazos,
        "reglas": [R_EXP_1, R_EXP_2, R_MOT_1],
        "fase": 5,
    }
    return out


def verificar_analisis(perfil: dict, analisis: dict) -> dict:
    """Comprueba el bloque `analisis` del razonador (Fase 4+5)."""
    rechazos: list[str] = []
    conciencia = analisis.get("conciencia") or {}
    motor_ok = bool(_motor_stats(perfil).get("disponible"))

    if conciencia.get("afirma_dano") and not motor_ok:
        rechazos.append(f"{R_MOT_1}: análisis afirma daño sin motor")
    if conciencia.get("motor_conectado") and not motor_ok:
        rechazos.append(f"{R_MOT_1}: conciencia.motor_conectado inconsistente")

    evidencias_ok = []
    for i, e in enumerate(analisis.get("evidencias") or []):
        # evidencia es casi una afirmación
        af = {"texto": e.get("texto"), "ref": e.get("ref")}
        r = verificar_afirmacion(af, perfil=perfil)
        if r:
            for x in r:
                rechazos.append(f"evidencia[{i}]: {x}")
        else:
            evidencias_ok.append(e)

    if not (analisis.get("plan") or "").strip():
        rechazos.append(f"{R_VER_1}: plan vacío")

    if not (perfil.get("ficha") or {}).get("disponible"):
        if analisis.get("veredicto_sugerido") not in ("sin_datos", None):
            if analisis.get("veredicto_sugerido") != "sin_datos":
                rechazos.append(f"{R_VER_1}: sin ficha TRE pero veredicto ≠ sin_datos")

    ok = len(rechazos) == 0
    limpio = dict(analisis)
    limpio["evidencias"] = evidencias_ok
    limpio["verificacion"] = {
        "ok": ok,
        "rechazos": rechazos,
        "reglas": [R_EXP_1, R_EXP_2, R_VER_1, R_MOT_1],
        "fase": 5,
        "principio": "no responder mal: sin ref o sin hecho → no se publica",
    }
    if not ok:
        limpio["veredicto_sugerido"] = "atencion"
        limpio["limitaciones"] = list(limpio.get("limitaciones") or []) + [
            "Fase 5: parte del análisis fue rechazada por los comprobadores."
        ]
    return {"ok": ok, "rechazos": rechazos, "analisis": limpio}


def analizar_verificado(perfil: dict, razonador=None) -> dict:
    from razonador import analizar as _an
    raw = (razonador.analizar if razonador else _an)(perfil)
    return verificar_analisis(perfil, raw)["analisis"]


def publicar(perfil: dict, analisis: Optional[dict] = None, evaluacion: Optional[dict] = None) -> dict:
    """Única puerta de salida al usuario: solo contenido que pasó comprobadores."""
    out: dict[str, Any] = {
        "fase": 5,
        "publicable": True,
        "rechazos_totales": [],
    }
    if analisis is not None:
        r = verificar_analisis(perfil, analisis)
        out["analisis"] = r["analisis"]
        out["rechazos_totales"].extend(r["rechazos"])
        if not r["ok"]:
            out["publicable"] = False
    if evaluacion is not None:
        ev = verificar_evaluacion(evaluacion, perfil=perfil)
        out["evaluacion"] = ev
        out["rechazos_totales"].extend(ev.get("verificacion", {}).get("rechazos") or [])
        if not ev.get("verificacion", {}).get("ok"):
            out["publicable"] = False
    # texto usuario: solo evidencias/plan verificados
    an = out.get("analisis") or {}
    if an.get("verificacion", {}).get("ok"):
        out["texto_usuario"] = {
            "plan": an.get("plan"),
            "evidencias": [e.get("texto") for e in an.get("evidencias") or []],
            "contradicciones": an.get("contradicciones") or [],
            "limitaciones": an.get("limitaciones") or [],
            "veredicto": an.get("veredicto_sugerido"),
        }
    else:
        out["texto_usuario"] = {
            "plan": None,
            "mensaje": "Análisis no publicado: no superó los comprobadores (Fase 5).",
            "rechazos": out["rechazos_totales"][:10],
        }
    return out
