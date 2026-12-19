"""Ranker-X — modelo competitivo por función (ORDEN §2).

Clasifica movimientos y habilidades por FUNCIÓN (desgaste, prioridad, control de campo,
control de velocidad, pivot, recuperación), asigna rol por el set completo y detecta
amenazas por CAPACIDAD. No usa combates hard, entrenadores ni jefes (ORDEN §0/§1).

Fuentes:
- datos de movimientos: porydroid/data/tre/oleada1/moves_tre.json (prioridad = raw[6]).
- movepools: porydroid/data/tre/oleada2/movepools_tre.json (vía core.tre_store.validate_moves).
- listas por nombre: ORDEN_instancia_Ranker §2.1/§2.2 (literal). Lo que añade Ranker
  y no está en la ORDEN se marca en REGLA_RANKER_CONFIRMAR.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

import evaluacion as E

FUENTE_MOVES = "porydroid/data/tre/oleada1/moves_tre.json"
FUENTE_POOL = "porydroid/data/tre/oleada2/movepools_tre.json"
FUENTE_ORDEN = "ORDEN_instancia_Ranker §2.1-2.3"
FECHA = "2026-12-16"


def _k(s) -> str:
    return E._nkey(s)


def _ks(*names) -> Set[str]:
    return {_k(n) for n in names}


# --- Listas literales de la ORDEN (nombres tal como existen en moves_tre.json) ---
DESGASTE = _ks("Tóxico", "Viento Afín", "Lluevehojas", "Púas", "Trampa Rocas", "Trampas Rocas", "Púas Tóxicas", "Red Viscosa")
PRIORIDAD_ORDEN = _ks("Rompecoraza", "Golpe Bajo", "Chupavidas", "At. Rápido", "Ataque Rápido")
CONTROL_VELOCIDAD = _ks("Onda Trueno", "Vel. Extrema", "Velocidad Extrema", "Trampa Rocas", "Trampas Rocas", "Viento Afín", "Mofa")
PIVOT = _ks("Ida y Vuelta", "Ala Bis", "Golpe Bajo", "Rapidez")
RECUPERACION = _ks("Respiro", "Recuperación", "Síntesis")
# Conditional priority: Fitoimpulso (Grassy Glide) — prioridad solo en Campo de Hierba (descripción del dato).
PRIORIDAD_CONDICIONAL = {_k("Fitoimpulso"): "hierba"}
# Nombres alternativos que la ORDEN escribe de otra forma (el dato real es "Fitoimpulso").
ALIAS = {_k("Fito Impulso"): _k("Fitoimpulso")}

# Añadidos de Ranker NO incluidos en la ORDEN literal: confirmar con el dueño.
REGLA_RANKER_CONFIRMAR = {
    "recuperacion": "Las categorías 'recovery' ya catalogadas en evaluacion._STATUS_CATS (Descanso, Deseo…) cuentan también como recuperación.",
    "pivot": "Voltiocambio, Viraje y Últ. Palabra (descripción: 'se cambia') cuentan como pivot.",
    "prioridad": "Cualquier movimiento de daño con prioridad > 0 en moves_tre.json (raw[6]) cuenta como prioridad.",
}
_PIVOT_EXTRA = _ks("Voltiocambio", "Viraje", "Últ. Palabra")
FRASES_FASE = ("Fase de campo",)

# Habilidades que fijan clima/terreno (reutiliza las tablas ya existentes de evaluacion)
CAMPO_HAB_EXTRA = {  # en TRE: nombres vistos en el dato
    "llovizna": "lluvia", "psicogenesis": "campo psíquico", "herbogenesis": "campo de hierba",
}
# Movimientos que fijan clima/terreno (nombres de moves_tre.json)
CAMPO_MOV = {
    "danza lluvia": "lluvia", "dia soleado": "sol", "granizo": "granizo", "tormenta arena": "arena",
    "campo hierba": "campo de hierba", "campo niebla": "campo de niebla", "campo psi.": "campo psíquico",
    "campo electrico": "campo eléctrico",
}

FUNCIONES = ("desgaste", "prioridad", "control_campo", "control_velocidad", "pivot", "recuperacion")
FUNCION_ES = {
    "desgaste": "desgaste", "prioridad": "prioridad", "control_campo": "control de campo",
    "control_velocidad": "control de velocidad", "pivot": "pivot", "recuperacion": "recuperación",
}


def _norm_mov(nombre: str) -> str:
    k = _k(nombre)
    return ALIAS.get(k, k)


def _prioridad(mov: dict) -> int:
    """Prioridad del dato (raw[6]); 0 si no se conoce."""
    p = mov.get("priority")
    if p is not None:
        return int(p)
    try:
        from core import tre_store as S
        m = S.move(mov.get("name") or "")
        if m and m.get("raw") and len(m["raw"]) > 6:
            return int(m["raw"][6])
    except Exception:
        pass
    return 0


def funciones_movimiento(mov: dict) -> Dict[str, str]:
    """{función: fuente} de un movimiento ({name, category, power, ...}).

    Una misma entrada puede tener varias funciones (p. ej. Golpe Bajo: prioridad y pivot, por la ORDEN).
    """
    k = _norm_mov(mov.get("name") or "")
    out: Dict[str, str] = {}
    dmg = mov.get("category") in ("physical", "special") and (mov.get("power") or 0) > 0
    if k in DESGASTE:
        out["desgaste"] = FUENTE_ORDEN
    elif E._STATUS_CATS.get(k) in ("hazard",) or (k in E._STATUS_CATS and E._STATUS_CATS[k] == "status_cond" and k in _ks("Tóxico", "Onda Tóxica")):
        out["desgaste"] = "evaluacion._STATUS_CATS (hazard)"
    if k in PRIORIDAD_ORDEN:
        out["prioridad"] = FUENTE_ORDEN
    elif dmg and _prioridad(mov) > 0:
        out["prioridad"] = f"{FUENTE_MOVES} (raw[6]={_prioridad(mov)})"
    if k in PRIORIDAD_CONDICIONAL:
        out["prioridad_condicional"] = f"{FUENTE_MOVES}: «Va primero en Campo de Hierba» (raw[6]=0)"
    if k in CONTROL_VELOCIDAD:
        out["control_velocidad"] = FUENTE_ORDEN
    if k in PIVOT:
        out["pivot"] = FUENTE_ORDEN
    elif k in _PIVOT_EXTRA:
        out["pivot"] = "regla Ranker, confirmar (descripción del dato: se cambia)"
    if k in RECUPERACION:
        out["recuperacion"] = FUENTE_ORDEN
    elif E._STATUS_CATS.get(k) == "recovery":
        out["recuperacion"] = "regla Ranker, confirmar (evaluacion._STATUS_CATS)"
    if k in CAMPO_MOV or E._STATUS_CATS.get(k) in ("weather", "terrain"):
        out["control_campo"] = FUENTE_MOVES
    return out


def campo_de_habilidad(ability: str) -> Optional[str]:
    k = _k(ability)
    return (E._WEATHER_ABILITIES.get(k) or E._TERRAIN_ABILITIES.get(k) or CAMPO_HAB_EXTRA.get(k))


def campo_de_movimiento(mov: dict) -> Optional[str]:
    return CAMPO_MOV.get(_norm_mov(mov.get("name") or ""))


def perfil_set(set_: dict, movs: List[dict]) -> Dict[str, Any]:
    """Funciones que cumple el set completo (movimientos + habilidad + objeto)."""
    funcs: Dict[str, List[dict]] = {f: [] for f in FUNCIONES}
    funcs["prioridad_condicional"] = []
    campos: List[str] = []
    for m in movs:
        for f, fuente in funciones_movimiento(m).items():
            funcs[f].append({"movimiento": m.get("name"), "fuente": fuente})
        c = campo_de_movimiento(m)
        if c and c not in campos:
            campos.append(c)
    hab = (set_ or {}).get("ability") or ""
    c = campo_de_habilidad(hab)
    campo_entrada = None
    if c:
        campo_entrada = c
        funcs["control_campo"].append({"habilidad": hab, "fuente": "habilidad (evaluacion._WEATHER/_TERRAIN_ABILITIES o dato TRE)"})
        if c not in campos:
            campos.insert(0, c)
    return {"funciones": funcs, "campos": campos, "campo_entrada": campo_entrada,
            "ofensivos": len(E._movs_ofensivos(movs)),
            "setup": any(E._STATUS_CATS.get(_norm_mov(m.get("name") or "")) == "setup" for m in movs)}


def _tiene(p, f) -> bool:
    return bool(p["funciones"].get(f))


ROLES_FUNCIONALES = {
    "pivot": "Pivot / switcher",
    "setter_campo": "Setter de campo",
    "control_velocidad": "Control de velocidad",
    "cierre": "Atacante de cierre",
    "desgaste": "Desgaste / tanque",
}
ROLES_FUNC_OFENSIVOS = {"cierre"}
ROLES_FUNC_TANK = {"desgaste"}


def rol_por_funcion(set_: dict, movs: List[dict], dex: Optional[dict] = None) -> Optional[Dict[str, Any]]:
    """Rol por función del set completo (ORDEN §2.2). None si el set no tiene señales funcionales.

    Precedencia (regla Ranker diseñada contra los 3 casos del dueño; confirmar):
    pivot > setter de campo > cierre (setup/prioridad + daño) > control de velocidad > desgaste.
    """
    if not movs and not ((set_ or {}).get("ability")):
        return None
    p = perfil_set(set_, movs)
    F = p["funciones"]
    detalle = {f: [x.get("movimiento") or x.get("habilidad") for x in v] for f, v in F.items() if v}
    desg = _tiene(p, "desgaste")
    campo = p["campo_entrada"] or (p["campos"][0] if p["campos"] else None)
    cierre_senal = (p["setup"] or _tiene(p, "prioridad") or _tiene(p, "prioridad_condicional")) and p["ofensivos"] >= 1

    # Golpe Bajo y Rapidez no cambian de cancha por sí solos: pivot "débil" (ORDEN los lista como pivot; ver informe).
    _debiles = {_k("Golpe Bajo"), _k("Rapidez")}
    piv_fuertes = [x for x in F["pivot"] if _norm_mov(x.get("movimiento") or "") not in _debiles]
    if piv_fuertes and p["ofensivos"] >= 2:
        nombre = "Pivot de " + campo if campo else "Pivot / switcher"
        return {"id": "pivot", "nombre": nombre, "razon": f"Tiene pivot ({', '.join(x['movimiento'] for x in piv_fuertes)}) y un daño secundario.",
                "detalle": detalle, "campo": campo}
    if _tiene(p, "control_campo") and (p["campo_entrada"] or campo):
        # El nombre del rol depende de si además hay prioridad (para no caer a 1 PS) → "switcher".
        sw = _tiene(p, "prioridad") or _tiene(p, "prioridad_condicional")
        return {"id": "setter_campo",
                "nombre": ("Switcher de campo" if sw else "Setter de campo") + (f" ({campo})" if campo else ""),
                "razon": "Pone " + (campo or "campo") + (" en la entrada" if p["campo_entrada"] else " con un movimiento")
                         + (" y lleva prioridad." if sw else "."),
                "detalle": detalle, "campo": campo}
    if _tiene(p, "pivot") and p["ofensivos"] >= 2 and not cierre_senal:
        return {"id": "pivot", "nombre": "Pivot / switcher", "razon": f"Tiene pivot ({', '.join(detalle['pivot'])}) y un daño secundario.",
                "detalle": detalle, "campo": None}
    if cierre_senal and (p["setup"] or p["ofensivos"] >= 2):
        qual = " con desgaste" if desg else ""
        return {"id": "cierre", "nombre": "Atacante de cierre" + qual,
                "razon": "Daño con " + ("setup" if p["setup"] else "prioridad") + (" y desgaste" if desg else "") + ".",
                "detalle": detalle, "campo": None}
    if _tiene(p, "control_velocidad"):
        return {"id": "control_velocidad", "nombre": "Control de velocidad",
                "razon": f"Controla la velocidad ({', '.join(detalle['control_velocidad'])}).", "detalle": detalle, "campo": None}
    if desg or _tiene(p, "recuperacion"):
        return {"id": "desgaste", "nombre": "Desgaste / tanque",
                "razon": "Desgasta (" + ", ".join(detalle.get("desgaste", []) or detalle.get("recuperacion", [])) + ").",
                "detalle": detalle, "campo": None}
    return None


# ------------------------------------------------------------------ amenazas por capacidad

def _legal(especie: str, mov: str, nivel: int = 100) -> bool:
    """True si el movimiento figura en el movepool TRE de la especie (movepools_tre.json)."""
    from core import tre_store as S
    try:
        r = S.validate_moves(especie, [mov], nivel)
    except Exception:
        return False
    return bool(r.get("found")) and bool(r["legal"] or r["unverified"])


def _hab_nombres(card: dict) -> List[str]:
    out = []
    for a in card.get("abilities") or []:
        n = a.get("name")
        if n and n not in out:
            out.append(n)
    return out


UMBRAL_BULK = 15000  # regla Ranker, confirmar: h*(d+sd) de stats base


def capacidades_especie(especie: str, forma: str = "", moves: Optional[List[str]] = None) -> Dict[str, Any]:
    """Capacidades de una especie rival por movepool y habilidades (ORDEN §2.3). Sin datos de aventura.

    Con `moves` se evalúa ese set concreto (validando movepool); sin `moves` se reporta lo que PUEDE aprender.
    """
    from core import tre_store as S
    import datos_tre
    card = datos_tre.resolver_ficha(especie, forma)
    if not card:
        return {"encontrada": False, "especie": especie, "forma": forma, "capacidades": []}
    nombre = card["species"]
    habs = _hab_nombres(card)
    caps: List[Dict[str, Any]] = []
    b = card["base_stats"]

    def add(c, detalle, fuente):
        caps.append({"capacidad": c, "detalle": detalle, "fuente": fuente})

    candidatos = list(moves) if moves is not None else None
    pool = S.learnset(nombre) if candidatos is None else None
    todos: List[str] = []
    if candidatos is not None:
        todos = [m for m in candidatos if _legal(nombre, m)]
    else:
        ls = pool or {}
        todos = list((ls.get("level_up") or {}).keys()) + list(ls.get("tm") or []) + list(ls.get("egg") or [])
    infos = []
    for m in todos:
        mi = S.move(m)
        if mi:
            infos.append({"name": mi["name"], "category": mi["category"], "power": mi["power"], "priority": _prioridad(mi) if mi.get("raw") else 0})
    fun_por_mov: Dict[str, List[str]] = {}
    for mi in infos:
        for f in funciones_movimiento(mi):
            fun_por_mov.setdefault(f, []).append(mi["name"])
    campo_hab = next(((h, campo_de_habilidad(h)) for h in habs if campo_de_habilidad(h)), None)
    prio_cond = fun_por_mov.get("prioridad_condicional", [])
    if prio_cond:
        terreno_hierba = any(campo_de_habilidad(h) == "campo de hierba" or _k(h) in ("herbogenesis",) for h in habs)
        add("prioridad_condicional",
            f"{', '.join(prio_cond)} (va primero en Campo de Hierba)" + (f"; la habilidad {campo_hab[0]} lo activa" if terreno_hierba and campo_hab else ""),
            f"{FUENTE_MOVES} + {FUENTE_POOL}")
    if fun_por_mov.get("prioridad"):
        add("prioridad", f"{', '.join(sorted(set(fun_por_mov['prioridad']))[:5])} (puede dejar a 1 PS y evitar barridos)", f"{FUENTE_MOVES} + {FUENTE_POOL}")
    if fun_por_mov.get("desgaste"):
        add("desgaste", ", ".join(sorted(set(fun_por_mov["desgaste"]))[:5]), f"{FUENTE_ORDEN} + {FUENTE_POOL}")
    if campo_hab or fun_por_mov.get("control_campo"):
        det = f"{campo_hab[0]} ({campo_hab[1]})" if campo_hab else ", ".join(sorted(set(fun_por_mov["control_campo"]))[:4])
        add("control_campo", det, "habilidades TRE" if campo_hab else FUENTE_MOVES)
    bulk = b["hp"] * (b["def"] + b["spd"])
    if bulk >= UMBRAL_BULK and fun_por_mov.get("recuperacion"):
        add("tanque_recuperacion", f"muy resistente (PS×(Def+DEfEsp)={bulk}) con {', '.join(sorted(set(fun_por_mov['recuperacion']))[:3])}",
            "stats TRE + movepool; umbral regla Ranker, confirmar")
    elif bulk >= UMBRAL_BULK:
        add("tanque", f"muy resistente (PS×(Def+DefEsp)={bulk}); sin recuperación en el movepool",
            "stats TRE; umbral regla Ranker, confirmar")
    return {"encontrada": True, "especie": nombre, "forma": card.get("form_name") or "", "habilidades": habs,
            "capacidades": caps, "stats": b, "bulk": bulk}


# --- Arquetipos de amenaza por capacidad y qué respuesta tiene un equipo (ORDEN §2.3)
ARQUETIPOS = {
    "prioridad": "Daño con prioridad que deja a 1 PS e impide barrer",
    "desgaste": "Desgaste que obliga a sacrificar (Tóxico, Púas, Viento Afín)",
    "control_campo": "Control de campo que anula al equipo (hierba, lluvia, sol…)",
    "tanque_recuperacion": "Tanque con recuperación que no cae a un wipeout",
}
_PHAZE_O_ANULA = _ks("Mofa", "Remolino", "Cola Dragón", "Rugido", "Otra Vez", "Anulación", "Niebla", "Neblina")


def respuestas_equipo(miembros: List[dict]) -> Dict[str, List[str]]:
    """{arquetipo: [miembros que tienen respuesta]} calculado SOLO con los sets del equipo."""
    out: Dict[str, List[str]] = {a: [] for a in ARQUETIPOS}
    for m in miembros:
        movs = m.get("movs") or []
        p = perfil_set(m.get("set") or {}, movs)
        item = E._OBJETOS.get(E._norm_item((m.get("set") or {}).get("item")), ("", ""))[0]
        nombres = {_norm_mov(x.get("name") or "") for x in movs}
        # prioridad rival: respondes con prioridad propia, o con objeto de supervivencia que la aguante
        if _tiene(p, "prioridad") or item in ("sash",):
            out["prioridad"].append(m["especie"])
        # desgaste: control de peligros, recuperación o Botas
        if any(E._STATUS_CATS.get(n) == "hazard_control" for n in nombres) or _tiene(p, "recuperacion") or item in ("boots", "leftovers"):
            out["desgaste"].append(m["especie"])
        # control de campo: setter propio o Mofa/anulación
        if _tiene(p, "control_campo") or nombres & _ks("Mofa"):
            out["control_campo"].append(m["especie"])
        # tanque con recuperación: estados, phazing, Mofa/anulación
        if any(E._STATUS_CATS.get(n) == "status_cond" for n in nombres) or nombres & _PHAZE_O_ANULA:
            out["tanque_recuperacion"].append(m["especie"])
    return out
