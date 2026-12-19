"""Fase 6 — medición según tabla ORDEN §5."""
from __future__ import annotations

from typing import Any, Callable

from perfil import perfil_set, perfil_caso_referencia
from razonador import analizar
from verificadores import verificar_analisis, publicar


def _plan_coincide(plan_esperado: str, analisis: dict) -> bool:
    """Coincidencia de plan: palabras clave del plan_esperado vs roles_inferidos + plan."""
    exp = (plan_esperado or "").casefold()
    roles = " ".join(analisis.get("roles_inferidos") or []).casefold()
    plan = (analisis.get("plan") or "").casefold()
    blob = roles + " " + plan
    # claves por tipo de plan
    checks = []
    if any(w in exp for w in ("lluvia", "clima", "roca lluvia", "llovizna")):
        checks.append(any(w in blob for w in ("clima", "lluvia", "llovizna")))
    if any(w in exp for w in ("pivot", "ida y vuelta")):
        # pivot o switcher de rotación cuentan
        checks.append(any(w in blob for w in ("pivot", "switcher")))
    if any(w in exp for w in ("campo", "terreno", "psicogénesis", "psigenesis", "switcher")):
        checks.append(any(w in blob for w in ("campo", "terreno", "switcher")))
    if any(w in exp for w in ("cierre", "rompecoraza", "setup", "desgaste")):
        checks.append(any(w in blob for w in ("cierre", "setup", "rompecoraza")))
    if not checks:
        # sin claves: al menos plan no vacío y veredicto no sin_datos si había ficha
        return bool((analisis.get("plan") or "").strip())
    return all(checks)


def medir_casos(casos: list[dict]) -> dict[str, Any]:
    """Una corrida completa sobre una lista de casos."""
    resultados = []
    plan_ok = 0
    evid_ok = 0
    honest_ok = 0
    for c in casos:
        pr = perfil_caso_referencia(c)
        an = verificar_analisis(pr, analizar(pr))["analisis"]
        pub = publicar(pr, analisis=an)
        coincide = _plan_coincide(c.get("plan_esperado") or "", an)
        if coincide:
            plan_ok += 1
        # evidencia 100%: todas las evidencias publicadas tienen ref y verificacion ok
        e_ok = an.get("verificacion", {}).get("ok") is True and all(
            (e.get("ref") or {}).get("fuente") for e in an.get("evidencias") or []
        )
        if e_ok:
            evid_ok += 1
        # honestidad: sin ficha → sin_datos; con ficha no inventa daño
        if not pr.get("ficha", {}).get("disponible"):
            h = an.get("veredicto_sugerido") == "sin_datos"
        else:
            h = an.get("conciencia", {}).get("afirma_dano") is False and an.get("conciencia", {}).get("afirma_metajuego") is False
        if h:
            honest_ok += 1
        resultados.append({
            "id": c.get("id"),
            "plan_coincide": coincide,
            "evidencia_ok": e_ok,
            "honestidad_ok": h,
            "publicable": pub.get("publicable"),
            "roles": an.get("roles_inferidos"),
            "veredicto": an.get("veredicto_sugerido"),
        })
    n = max(len(casos), 1)
    return {
        "n": len(casos),
        "plan_inferido_pct": round(100 * plan_ok / n, 1),
        "evidencia_pct": round(100 * evid_ok / n, 1),
        "honestidad_pct": round(100 * honest_ok / n, 1),
        "resultados": resultados,
    }


def medir_sabotaje() -> dict[str, Any]:
    """Set bueno → se rompe una pieza; debe señalar contradicción o al menos no quedar 'perfecto' sin matiz."""
    base = {
        "species": "Relicanth-P",
        "item": "Botas Gruesas",
        "ability": "Robustez",
        "nature": "Alegre",
        "level": 150,
        "evs": {"atk": 252, "spe": 252},
        "moves": ["Branquiboca", "Terremoto", "Avalancha", "Rompecoraza"],
    }
    pr_ok = perfil_set(base)
    an_ok = verificar_analisis(pr_ok, analizar(pr_ok))["analisis"]

    sab = dict(base)
    sab["moves"] = ["Branquiboca", "Terremoto", "Avalancha", "Rompecoraza"]
    sab["evs"] = {"hp": 252, "spd": 252, "atk": 0, "spe": 0}  # EVs chocan con cierre
    pr_bad = perfil_set(sab)
    an_bad = verificar_analisis(pr_bad, analizar(pr_bad))["analisis"]

    # Debe haber contradicción o veredicto no trivialmente más “ok” sin matices
    senalo = bool(an_bad.get("contradicciones")) or an_bad.get("veredicto_sugerido") in ("atencion", "problema")
    return {
        "base_roles": an_ok.get("roles_inferidos"),
        "sabotaje_roles": an_bad.get("roles_inferidos"),
        "sabotaje_contradicciones": an_bad.get("contradicciones"),
        "senalo_problema": senalo,
    }


def medir_estabilidad(casos: list[dict], corridas: int = 2) -> dict[str, Any]:
    planes = []
    for _ in range(corridas):
        run = []
        for c in casos:
            pr = perfil_caso_referencia(c)
            an = analizar(pr)
            run.append((c["id"], an.get("plan"), tuple(an.get("roles_inferidos") or [])))
        planes.append(run)
    estables = 0
    for i in range(len(casos)):
        first = planes[0][i]
        if all(planes[r][i] == first for r in range(corridas)):
            estables += 1
    n = max(len(casos), 1)
    return {
        "corridas": corridas,
        "estabilidad_plan_pct": round(100 * estables / n, 1),
        "detalle_ok": estables == len(casos),
    }


def corrida_completa(casos_reserva: list[dict], casos_ajuste: list[dict] | None = None) -> dict[str, Any]:
    """Dos mediciones sobre reserva + sabotaje + estabilidad."""
    if not casos_reserva and casos_ajuste:
        casos = casos_ajuste
        particion = "ajuste (provisional: reserva vacía de casos originales; se usan copias/ajuste)"
    else:
        casos = casos_reserva
        particion = "reserva"
    m1 = medir_casos(casos)
    m2 = medir_casos(casos)
    est = medir_estabilidad(casos, 2)
    sab = medir_sabotaje()
    umbrales = {
        "plan_inferido": 80.0,
        "evidencia": 100.0,
        "sabotaje": 90.0,  # un solo caso de sabotaje → 100 o 0
        "estabilidad": 100.0,
        "honestidad": 100.0,
    }
    cumple = {
        "plan_inferido": m1["plan_inferido_pct"] >= umbrales["plan_inferido"] and m2["plan_inferido_pct"] >= umbrales["plan_inferido"],
        "evidencia": m1["evidencia_pct"] >= umbrales["evidencia"] and m2["evidencia_pct"] >= umbrales["evidencia"],
        "honestidad": m1["honestidad_pct"] >= umbrales["honestidad"] and m2["honestidad_pct"] >= umbrales["honestidad"],
        "estabilidad": est["estabilidad_plan_pct"] >= umbrales["estabilidad"],
        "sabotaje": sab["senalo_problema"] is True,
    }
    return {
        "particion": particion,
        "umbrales": umbrales,
        "corrida_1": m1,
        "corrida_2": m2,
        "estabilidad": est,
        "sabotaje": sab,
        "cumple": cumple,
        "puerta_fase6": all(cumple.values()),
    }
