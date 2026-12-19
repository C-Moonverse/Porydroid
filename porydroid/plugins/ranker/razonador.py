"""Razonador (Fase 4+) — interpreta el perfil con mayor profundidad de roles.

No es solo keywords sueltos: combina movimientos + EVs + naturaleza + objeto +
habilidad + (si hay) textos de efecto, y clasifica roles con taxonomía explícita:

- Tank Setup: boost de aguante y/o ataque sin Spe alta (lento que se sube)
- Sweeper Setup: boost ofensivo + Spe / setup de velocidad
- Setup ofensivo (omni): Danza Triunfal, Danza Aleteo, Geocontrol, etc.
- Wallbreaker: presión de daño sin pivot (esp. SpA + moves de poder)
- Suicida / Shell Smash glass: Rompecoraza + ofensiva
- Soporte / pivot / clima / terreno / martillo (Tambor) etc.

Principio: hipótesis anclada a hechos del perfil; sin inventar metajuego.
"""
from __future__ import annotations

from typing import Any, Protocol

ANALISIS_VERSION = "ranker.analisis/1.1"


def _ev(texto: str, fuente: str, detalle: str = "") -> dict:
    return {
        "texto": texto,
        "ref": {"fuente": fuente, "fecha": "2026-12-17", "tipo": "dato", "detalle": detalle},
    }


def _norm_species(s: str) -> str:
    return (s or "").casefold().replace("é", "e").replace("á", "a")


def _has_any(names: list[str], *frags: str) -> list[str]:
    out = []
    for n in names:
        nl = n.casefold()
        if any(f.casefold() in nl for f in frags):
            out.append(n)
    return out


def _pistas(perfil: dict) -> dict[str, Any]:
    moves = [m for m in (perfil.get("moves") or []) if m.get("disponible")]
    names = [m.get("name") or "" for m in moves]
    item = (perfil.get("item") or {}).get("name")
    ability = (perfil.get("ability") or {}).get("name")
    item_ef = ((perfil.get("item") or {}).get("efecto") or {}).get("texto") or ""
    ab_ef = ((perfil.get("ability") or {}).get("efecto") or {}).get("texto") or ""
    evs = perfil.get("evs") or {}
    species = (perfil.get("species") or "") or ((perfil.get("ficha") or {}).get("form_name") or "")

    def e(k):
        return int(evs.get(k) or 0)

    return {
        "species": species,
        "names": names,
        "moves": moves,
        "item": item,
        "ability": ability,
        "item_ef": item_ef,
        "ab_ef": ab_ef,
        "evs": evs,
        "nature": perfil.get("nature"),
        "level": perfil.get("level") or 100,
        "hp": e("hp"), "atk": e("atk"), "defe": e("def"), "spa": e("spa"), "spd": e("spd"), "spe": e("spe"),
        "setup_atk": _has_any(names, "Danza Espada", "Enrosque", "Corpulencia", "Aullido"),
        "setup_spa": _has_any(names, "Maquinación", "Paz Mental", "Carga"),
        "setup_spe": _has_any(names, "Pulimento", "Agilidad", "Ráfaga Escamas", "Danza Dragón"),
        "setup_omni": _has_any(names, "Geocontrol", "Danza Aleteo", "Danza Triunfal", "Conversión2"),
        "setup_shell": _has_any(names, "Rompecoraza"),
        "setup_drum": _has_any(names, "Tambor"),
        "pivot": _has_any(names, "Ida y Vuelta", "Voltiocambio", "Viraje", "Relay", "Relevo"),
        "protect": _has_any(names, "Protección", "Detección"),
        "recovery": _has_any(names, "Recuperación", "Síntesis", "Respiro", "Descanso", "Relajo",
                             "Amortiguador", "Plegaria Vital", "Beso Drenaje"),
        "support_heal_team": _has_any(names, "Sylveotornad", "Aromaterapia", "Campana Cura", "Pulso Cura"),
        "hazards": _has_any(names, "Púas", "Trampa Rocas", "Toxipuntas"),
        "status": _has_any(names, "Tóxico", "Onda Trueno", "Fuego Fatuo", "Bostezo", "Anulación"),
        "priority": [m for m in moves if (m.get("priority") or 0) > 0],
        "attack_moves": [m for m in moves if m.get("category") in ("physical", "special")],
        "high_power": [m for m in moves if (m.get("power") or 0) >= 100],
        "weather_item": item in ("Roca Lluvia", "Roca Calor", "Roca Suave", "Roca Helada"),
        "weather_ability": ability in ("Llovizna", "Sequía", "Chorro Arena", "Nevada"),
        "terrain_ability": ability in ("Psicogénesis", "Herbogénesis", "Electrogénesis", "Nebulogénesis"),
        "terrain_item": item in ("Cubresuelos",),
        "mega_z": bool(item and (" Z" in item or item.endswith("ita Z") or "Absolita Z" in item or item.endswith(" Z"))),
        "mega_stone": bool(item and item.endswith("ita") and " Z" not in item),
        "motor_ok": bool((perfil.get("motor") or {}).get("stats", {}).get("disponible")),
        "sin_datos": list(perfil.get("sin_datos") or []),
        "retaliate": _has_any(names, "Represalia", "Desquite", "Vendetta"),
        "crit_focus": (
            ability in ("Afortunado", "Francotirador", "Super Luck", "Sniper")
            or "crític" in ab_ef.casefold() or "critic" in ab_ef.casefold()
            or _has_any(names, "Periscopio", "Foco")
            or (item or "") in ("Periscopio", "Ámbito Lente", "Scope Lens")
        ),
        "anger_shell": ability in ("Coraza Ira", "Anger Point") or "crític" in ab_ef.casefold() and "ira" in (ability or "").casefold(),
        "choice": item in ("Cinta Elegida", "Gafas Elegida", "Pañuelo Elegido", "Choice Band", "Choice Specs", "Choice Scarf"),
        "life_orb": item in ("Vidasfera", "Life Orb"),
        "expert_belt": item in ("Cinta Xperto", "Expert Belt"),
        "assault": item in ("Chal.Asalto", "Chaleco Asalto", "Assault Vest"),
    }


def inferir_plan(perfil: dict) -> dict:
    p = _pistas(perfil)
    evidencias: list[dict] = []
    contradicciones: list[str] = []
    roles: list[str] = []
    notas: list[str] = []
    confianza = "media"

    names = p["names"]
    species_l = _norm_species(p["species"])

    # --- Clima / terreno / pivot ---
    if p["weather_ability"] or p["weather_item"]:
        roles.append("control de clima")
        evidencias.append(_ev(
            f"Clima: habilidad={p['ability']!r} objeto={p['item']!r}",
            "perfil.ability/item",
        ))
    if p["terrain_ability"] or p["terrain_item"]:
        roles.append("setter de campo/terreno")
        evidencias.append(_ev(
            f"Terreno/campo: habilidad={p['ability']!r} objeto={p['item']!r}",
            "perfil.ability/item",
        ))
    if p["pivot"]:
        roles.append("pivot")
        evidencias.append(_ev(f"Pivot: {', '.join(p['pivot'])}", "perfil.moves"))

    # --- Taxonomía de setup (feedback dueño) ---
    has_setup = bool(p["setup_atk"] or p["setup_spa"] or p["setup_spe"] or p["setup_omni"] or p["setup_shell"] or p["setup_drum"])

    if p["setup_omni"]:
        roles.append("setup ofensivo (omni-buff)")
        evidencias.append(_ev(
            f"Omni-buff / setup de múltiples stats: {', '.join(p['setup_omni'])}. "
            "Geocontrol / Danza Aleteo / Danza Triunfal suben varias estadísticas y cargan el set.",
            "perfil.moves",
            ",".join(p["setup_omni"]),
        ))
        if any("Geocontrol" in x for x in p["setup_omni"]):
            notas.append(
                "Geocontrol es el eje: tras el boost el set puede volverse altamente competente en varias stats."
            )

    if p["setup_shell"]:
        roles.append("suicida / glass (Rompecoraza)")
        evidencias.append(_ev(
            "Rompecoraza baja defensas y dispara ofensiva: patrón suicida/glass cannon; "
            "diseñado para barrer un turno o morir intentándolo.",
            "perfil.moves",
        ))
        if p["anger_shell"] or p["ability"] == "Coraza Ira":
            notas.append(
                "Habilidad tipo Coraza Ira/Anger Point refuerza el plan de Rompecoraza (críticos / ira al ser golpeado)."
            )
            evidencias.append(_ev(
                f"Habilidad {p['ability']!r} encaja con abuso de Rompecoraza.",
                "perfil.ability",
            ))

    if p["setup_drum"]:
        roles.append("martillo (Tambor)")
        evidencias.append(_ev(
            "Tambor: sube el Ataque al máximo a costa de PS; plan de martillo.",
            "perfil.moves",
        ))
        if p["recovery"] and _has_any(names, "Relajo", "Descanso"):
            notas.append("Tambor + Relajo/Descanso: recupera PS para no quedar en el aire tras el boost.")
        if p["setup_spe"]:
            notas.append(f"Tras Tambor, {', '.join(p['setup_spe'])} acelera el cierre.")
        if p["retaliate"]:
            notas.append(
                "Represalia/Desquite escala tras la muerte de un compañero: el martillo cierra con STAB potenciado."
            )
            evidencias.append(_ev(
                f"Cierre post-KO aliado: {', '.join(p['retaliate'])}",
                "perfil.moves",
            ))

    # Tank vs Sweeper setup
    if has_setup and not p["setup_omni"] and not p["setup_shell"] and not p["setup_drum"]:
        slow_tankish = p["spe"] < 100 and (p["hp"] >= 252 or p["defe"] >= 252 or p["spd"] >= 252)
        speed_sweep = p["spe"] >= 252 or bool(p["setup_spe"])
        if (p["setup_atk"] or p["setup_spa"]) and (p["setup_spe"] or speed_sweep) and not slow_tankish:
            roles.append("sweeper setup")
            evidencias.append(_ev(
                "Setup ofensivo + inversión en Velocidad (EVs Spe y/o Pulimento/Agilidad/Danza Dragón): sweeper setup.",
                "perfil.moves+evs",
            ))
        elif (p["setup_atk"] or p["setup_spa"] or p["setup_spe"]) and slow_tankish:
            roles.append("tank setup")
            evidencias.append(_ev(
                "Setup con EVs de aguante y Spe baja: tank setup (se sube ataque/defensa siendo lento).",
                "perfil.moves+evs",
            ))
        elif p["setup_atk"] or p["setup_spa"]:
            roles.append("setup ofensivo")
            evidencias.append(_ev(
                f"Setup ofensivo: {', '.join(p['setup_atk'] + p['setup_spa'])}",
                "perfil.moves",
            ))

    # Crit breaker / disruptor (Madaamu-like)
    if p["crit_focus"] or (p["item"] == "Periscopio") or (p["ability"] == "Afortunado"):
        roles.append("breaker / disruptor (críticos)")
        evidencias.append(_ev(
            f"Enfoque crítico: habilidad={p['ability']!r} objeto={p['item']!r}. "
            "Al acumular índices de crítico el daño se vuelve consistente y disruptivo.",
            "perfil.ability/item",
        ))

    # Wallbreaker especial (Magmortar-like): high SpA EV + strong special moves, no pivot
    special_powers = [m for m in p["attack_moves"] if m.get("category") == "special" and (m.get("power") or 0) >= 80]
    if p["spa"] >= 252 and special_powers and not p["pivot"] and not p["setup_omni"]:
        if not any("wallbreaker" in r for r in roles):
            roles.append("wallbreaker especial")
            evidencias.append(_ev(
                f"252 SpA + movimientos especiales potentes ({', '.join(m.get('name') for m in special_powers[:3])}) "
                "sin pivot: presión de wallbreaker especial.",
                "perfil.moves+evs",
            ))

    physical_powers = [m for m in p["attack_moves"] if m.get("category") == "physical" and (m.get("power") or 0) >= 80]
    if p["atk"] >= 252 and physical_powers and not p["pivot"] and p["spe"] >= 252 and not has_setup:
        if "wallbreaker" not in " ".join(roles):
            roles.append("wallbreaker físico / cleaner")
            evidencias.append(_ev(
                "252 Atk + 252 Spe + STAB potentes: cleaner/wallbreaker físico.",
                "perfil.moves+evs",
            ))

    # Soporte ofensivo / mixto (Sylveon-like)
    if p["support_heal_team"] or (
        p["recovery"] and (p["setup_spa"] or p["setup_omni"] or _has_any(names, "Danza Aleteo"))
        and (p["spa"] > 0 or p["hp"] >= 252)
    ):
        if p["support_heal_team"] and (p["setup_spa"] or p["setup_omni"] or _has_any(names, "Danza Aleteo", "Maquinación")):
            roles.append("soporte ofensivo / mixto")
            evidencias.append(_ev(
                "Cura/apoyo de equipo + setup ofensivo: puede sanar aliados y a la vez subirse stats para presionar.",
                "perfil.moves",
            ))
        elif p["support_heal_team"]:
            roles.append("soporte")
            evidencias.append(_ev(f"Soporte de equipo: {', '.join(p['support_heal_team'])}", "perfil.moves"))

    # Tank mixto (Slowbro-like): bulk EVs, little speed, recovery/status/offense mixed
    defensive_tools = _has_any(names, "Manto Espejo", "Contador", "Metrónomo", "Amago")
    mixed_offense = any(m.get("category") == "physical" for m in p["attack_moves"]) and any(
        m.get("category") == "special" for m in p["attack_moves"]
    )
    if (p["hp"] >= 252 or p["defe"] >= 252 or p["spd"] >= 252) and p["spe"] < 100:
        if not any(x.startswith("tank") or x.startswith("tanque") for x in roles) and not p["setup_shell"]:
            if p["recovery"] or p["protect"] or p["status"] or defensive_tools or mixed_offense:
                roles.append("tanque mixto")
                evidencias.append(_ev(
                    "EVs de aguante, Spe baja, y herramientas de sustain/control u ofensiva mixta: tanque mixto.",
                    "perfil.evs+moves",
                ))
    elif p["spe"] == 0 and p["hp"] == 0 and p["defe"] == 0 and p["spd"] == 0 and not has_setup and not p["pivot"]:
        # EVs no indicados: inferir por tools
        if defensive_tools or mixed_offense or p["status"] or p["recovery"]:
            if not any("tanque" in r for r in roles):
                roles.append("tanque mixto")
                evidencias.append(_ev(
                    "Sin EVs indicados, pero moves de control/respuesta (p. ej. Manto Espejo) y/o daño mixto: "
                    "lectura de tanque mixto (hipótesis débil hasta fijar EVs).",
                    "perfil.moves",
                ))
                confianza = "baja"

    if p["protect"] and (p["hp"] >= 252 or p["spd"] >= 252 or p["defe"] >= 252):
        if "switcher/tank de turnos" not in roles and "tanque mixto" not in roles:
            roles.append("switcher/tank de turnos")
            evidencias.append(_ev("Protección + aguante: elige turnos.", "perfil.moves+evs"))

    if p["recovery"] and "martillo (Tambor)" not in roles and "soporte" not in " ".join(roles):
        if "sustain" not in roles and "tanque mixto" not in roles:
            roles.append("sustain")
            evidencias.append(_ev(f"Curación propia: {', '.join(p['recovery'])}", "perfil.moves"))

    # Mega Z vs mega normal
    if p["mega_z"] or "absolita z" in (p["item"] or "").casefold():
        roles.append("mega Z")
        evidencias.append(_ev(
            f"Objeto {p['item']!r}: forma Mega Z (distinta de la mega estándar).",
            "perfil.item",
        ))
        if "absol" in species_l:
            notas.append("Mega Absol Z ≠ Mega Absol: piedra Absolita Z / set fantasma-siniestro distinto.")
    elif p["mega_stone"]:
        roles.append("megaevolución")
        evidencias.append(_ev(f"Megapiedra {p['item']!r}.", "perfil.item"))

    # Contradicciones
    if p["setup_shell"] and p["hp"] >= 252 and p["spe"] < 100:
        contradicciones.append(
            "Rompecoraza con EVs muy defensivos/Spe baja: el boost ofensivo puede no capitalizarse a tiempo."
        )
    if p["setup_drum"] and not p["recovery"] and p["hp"] < 252:
        contradicciones.append("Tambor sin Relajo/Descanso ni bulk claro: muy frágil tras el boost.")
    if has_setup and not p["attack_moves"]:
        contradicciones.append("Hay setup pero no hay movimientos de daño listados.")
    if p["weather_item"] and not p["weather_ability"] and not p["pivot"]:
        contradicciones.append(
            "Objeto de clima sin habilidad de clima ni pivot: puede ser apoyo a un compañero."
        )

    limitaciones = []
    if not p["motor_ok"]:
        limitaciones.append("Sin stats/daño/speed del motor: no se afirman KO ni outspeed numéricos.")
    for hueco in p["sin_datos"][:4]:
        limitaciones.append(f"Sin datos: {hueco.get('campo')} — {hueco.get('motivo')}")

    if not roles:
        roles.append("rol poco definido con los datos actuales")
        confianza = "baja"
        evidencias.append(_ev(
            "No hay pistas fuertes de clima, setup, tank, pivot o breaker en moves/item/ability/EVs.",
            "perfil",
        ))

    # Deduplicate roles preserving order
    roles = list(dict.fromkeys(roles))
    texto_plan = f"Plan inferido (hipótesis): {' + '.join(roles)}."
    if notas:
        texto_plan += " " + " ".join(notas[:3])

    veredicto = "atencion" if contradicciones else ("ok" if confianza != "baja" else "atencion")
    if not (perfil.get("ficha") or {}).get("disponible"):
        veredicto = "sin_datos"
        texto_plan = "No se puede inferir plan con rigor: especie/forma sin ficha TRE."
        confianza = "ninguna"

    return {
        "version": ANALISIS_VERSION,
        "plan": texto_plan,
        "roles_inferidos": roles,
        "notas": notas,
        "confianza": confianza,
        "evidencias": evidencias,
        "contradicciones": contradicciones,
        "limitaciones": limitaciones,
        "veredicto_sugerido": veredicto,
        "conciencia": {
            "solo_hechos_perfil": True,
            "afirma_dano": False,
            "afirma_metajuego": False,
            "motor_conectado": p["motor_ok"],
            "taxonomia_setup": True,
        },
    }


class RazonadorProtocol(Protocol):
    def analizar(self, perfil: dict) -> dict: ...


class RazonadorConsciente:
    def analizar(self, perfil: dict) -> dict:
        return inferir_plan(perfil)


_razonador: RazonadorProtocol = RazonadorConsciente()


def get_razonador() -> RazonadorProtocol:
    return _razonador


def set_razonador(r: RazonadorProtocol) -> None:
    global _razonador
    _razonador = r


def analizar(perfil: dict) -> dict:
    return get_razonador().analizar(perfil)
