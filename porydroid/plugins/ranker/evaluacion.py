"""Ranker-X — evaluación individual (R2).

Esquema: docs/ESQUEMA_EVALUACION.md (borrador, pendiente de revisión).
Toda afirmación lleva una referencia (dato o regla). No se afirma nada de
metagame: el paquete de conocimiento está vacío.

Los datos de especie/movimientos/naturaleza llegan por el objeto `datos`
(contrato mínimo abajo). Si faltan, el criterio queda `sin_datos`; nunca se inventa.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import spreads as _sp
from core.type_chart import TYPES, effectiveness, normalize_type
from motor.motor_e2 import calcular_stats_finales

ESQUEMA = "ranker.evaluacion/1"
VERSION_REGLAS = "ranker-reglas/0.6.0"
FECHA_REGLAS = "2026-12-15"
FUENTE_TIPOS = "porydroid/core/type_chart.py"
FUENTE_ENTRADA = "entrada del llamante"

ROLES_OFENSIVOS = {
    "phys_sweep", "spec_sweep", "wallbreaker_phys", "wallbreaker_spec", "glass_cannon",
    "bulky_attack", "bulky_spa", "trickroom", "trickroom_spa", "assault_vest",
    "choice_scarf", "choice_specs", "dual_phase", "mixed_fast", "spe_creeper",
}
ROLES_TANK = {"phys_tank", "spec_tank", "mixed_wall"}

TIPO_ES = {
    "Normal": "Normal", "Fire": "Fuego", "Water": "Agua", "Electric": "Eléctrico", "Grass": "Planta",
    "Ice": "Hielo", "Fighting": "Lucha", "Poison": "Veneno", "Ground": "Tierra", "Flying": "Volador",
    "Psychic": "Psíquico", "Bug": "Bicho", "Rock": "Roca", "Ghost": "Fantasma", "Dragon": "Dragón",
    "Dark": "Siniestro", "Steel": "Acero", "Fairy": "Hada",
}
STAT_ES = {"atk": "Atk", "def": "Def", "spa": "SpA", "spd": "SpD", "spe": "Spe"}


ESTADO_ES = {"ok": "ok", "atencion": "atención", "problema": "problema", "sin_datos": "sin datos"}


def estado_es(estado: str) -> str:
    return ESTADO_ES.get(estado, estado)


def n_(n: int, singular: str, plural: str) -> str:
    """'1 miembro' / '3 miembros'."""
    return f"{n} {singular if n == 1 else plural}"


def es(tipo) -> str:
    """Nombre de tipo en español (acepta inglés o español)."""
    t = normalize_type(tipo)
    return TIPO_ES.get(t, str(tipo))


def lista_es(tipos) -> str:
    """Lista de tipos en español, ordenada, o 'ninguno'."""
    xs = sorted(es(t) for t in tipos)
    return ", ".join(xs) if xs else "ninguno"


LIMITES_DECLARADOS = []  # velocidad evaluada (R-VEL-1); lista vacía por compatibilidad

# --- Clasificación de movimientos de estado / clima / terreno (EN + ES, normalizados) ---
def _nkey(s: str) -> str:
    s = (s or "").strip().lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n")):
        s = s.replace(a, b)
    return " ".join(s.split())

_STATUS_CATS = {
    # hazards
    "stealth rock": "hazard", "trampas rocas": "hazard", "movimientos en roca": "hazard",
    "spikes": "hazard", "pua": "hazard", "púas": "hazard", "puas": "hazard",
    "toxic spikes": "hazard", "pua toxica": "hazard", "púas tóxicas": "hazard", "puas toxicas": "hazard",
    "sticky web": "hazard", "red viscosa": "hazard",
    # hazard control
    "defog": "hazard_control", "despejar": "hazard_control",
    "rapid spin": "hazard_control", "giro rapido": "hazard_control", "giro rápido": "hazard_control",
    "mortal spin": "hazard_control", "giro mortal": "hazard_control",
    "court change": "hazard_control", "cambio de cancha": "hazard_control",
    "tidy up": "hazard_control", "limpieza": "hazard_control",
    # recovery
    "recover": "recovery", "recuperacion": "recovery", "recuperación": "recovery",
    "roost": "recovery", "respiro": "recovery",
    "soft-boiled": "recovery", "soft boiled": "recovery", "amortiguador": "recovery",
    "milk drink": "recovery", "batido": "recovery",
    "slack off": "recovery", "relax": "recovery",
    "synthesis": "recovery", "sintesis": "recovery", "síntesis": "recovery",
    "moonlight": "recovery", "luz lunar": "recovery",
    "morning sun": "recovery", "sol matinal": "recovery",
    "shore up": "recovery", "recurrir": "recovery",
    "heal order": "recovery", "relevo curativo": "recovery",
    "wish": "recovery", "deseo": "recovery",
    "aqua ring": "recovery", "anillo acuatico": "recovery", "anillo acuático": "recovery",
    "ingrain": "recovery", "arraigar": "recovery",
    "leech seed": "recovery", "drenadoras": "recovery",
    "strength sap": "recovery", "absorbefuerza": "recovery",
    # status condition
    "toxic": "status_cond", "toxico": "status_cond", "tóxico": "status_cond",
    "will-o-wisp": "status_cond", "will o wisp": "status_cond", "fuego fatuo": "status_cond",
    "thunder wave": "status_cond", "onda trueno": "status_cond",
    "glare": "status_cond", "deslumbrar": "status_cond",
    "stun spore": "status_cond", "paralizador": "status_cond",
    "sleep powder": "status_cond", "somnifero": "status_cond", "somnífero": "status_cond",
    "spore": "status_cond", "espora": "status_cond",
    "hypnosis": "status_cond", "hipnosis": "status_cond",
    "yawn": "status_cond", "bostezo": "status_cond",
    "nuzzle": "status_cond", "moflete estatico": "status_cond",
    "scary face": "status_cond", "cara susto": "status_cond",
    # screens
    "reflect": "screen", "reflejo": "screen",
    "light screen": "screen", "pantalla de luz": "screen",
    "aurora veil": "screen", "velo aurora": "screen",
    # setup
    "swords dance": "setup", "danza espada": "setup",
    "nasty plot": "setup", "maquinacion": "setup", "maquinación": "setup",
    "dragon dance": "setup", "danza dragon": "setup", "danza dragón": "setup",
    "calm mind": "setup", "paz mental": "setup",
    "quiver dance": "setup", "danza aleteo": "setup",
    "shell smash": "setup", "rompecoraza": "setup",
    "shift gear": "setup", "cambio de marcha": "setup",
    "bulk up": "setup", "corpulencia": "setup",
    "coil": "setup", "enrosque": "setup",
    "iron defense": "setup", "defensa ferrea": "setup", "defensa férrea": "setup",
    "agility": "setup", "agilidad": "setup",
    "rock polish": "setup", "pulimento": "setup",
    "automize": "setup", "autotomia": "setup", "autotomía": "setup",
    "growth": "setup", "desarrollo": "setup",
    "work up": "setup", "avivar": "setup",
    "hone claws": "setup", "afilagarras": "setup",
    "belly drum": "setup", "tambor": "setup",
    "tail glow": "setup", "rastro de luz": "setup",
    # weather setters (moves)
    "sunny day": "weather", "dia soleado": "weather", "día soleado": "weather",
    "rain dance": "weather", "danza lluvia": "weather",
    "sandstorm": "weather", "tormenta arena": "weather", "tormenta de arena": "weather",
    "hail": "weather", "granizo": "weather",
    "snowscape": "weather", "paisaje nevado": "weather",
    "chilly reception": "weather", "recibimiento frio": "weather",
    # terrain setters
    "electric terrain": "terrain", "campo electrico": "terrain", "campo eléctrico": "terrain",
    "grassy terrain": "terrain", "campo de hierba": "terrain",
    "psychic terrain": "terrain", "campo psiquico": "terrain", "campo psíquico": "terrain",
    "misty terrain": "terrain", "campo de niebla": "terrain",
    # other useful status
    "taunt": "utility", "mofa": "utility",
    "encore": "utility", "otra vez": "utility",
    "disable": "utility", "anulacion": "utility", "anulación": "utility",
    "trick": "utility", "trick room": "trick_room", "espacio raro": "trick_room",
    "willowisp": "status_cond",
    "protect": "utility", "proteccion": "utility", "protección": "utility",
    "detect": "utility", "deteccion": "utility", "detección": "utility",
    "substitute": "utility", "sustituto": "utility",
    "destiny bond": "utility", "mismo destino": "utility",
    "pain split": "utility", "divide dolor": "utility",
    "knock off": "utility",  # often physical but listed for name match if status-flagged wrongly
    "defogear": "hazard_control",
}

# Habilidades que fijan clima/terreno
_WEATHER_ABILITIES = {
    "drought": "sol", "sequia": "sol", "sequía": "sol",
    "drizzle": "lluvia", "lluvia": "lluvia",
    "sand stream": "arena", "corriente de arena": "arena", "baile arena": "arena",
    "snow warning": "nieve", "nevada": "nieve", "aviso nieve": "nieve",
    "orichalcum pulse": "sol", "pulso oricalco": "sol",
    "desolate land": "sol extremo", "tierra desolada": "sol extremo",
    "primordial sea": "lluvia intensa", "mar del albor": "lluvia intensa",
    "delta stream": "turbulencias", "ráfaga delta": "turbulencias", "rafaga delta": "turbulencias",
}
_TERRAIN_ABILITIES = {
    "electric surge": "eléctrico", "surges electrico": "eléctrico", "amperaje": "eléctrico",
    "psychic surge": "psíquico", "surges psiquico": "psíquico",
    "grassy surge": "hierba", "surges hierba": "hierba",
    "misty surge": "niebla", "surges niebla": "niebla",
    "hadron engine": "eléctrico", "motor hadron": "eléctrico",
}

# Catálogo de objetos competitivos frecuentes (EN + ES) y su perfil.
# familia: choice_atk | choice_spa | choice_spe | leftovers | life_orb | vest |
#          sash | boots | rocky | eviolite | safety_goggles | utility | other
_OBJETOS = {
    # Choice
    "choice band": ("choice_atk", "Cinta Elegida"),
    "cinta elegida": ("choice_atk", "Cinta Elegida"),
    "choice specs": ("choice_spa", "Gafas Elegidas"),
    "gafas elegidas": ("choice_spa", "Gafas Elegidas"),
    "choice scarf": ("choice_spe", "Pañuelo Elegido"),
    "pañuelo elegido": ("choice_spe", "Pañuelo Elegido"),
    "panuelo elegido": ("choice_spe", "Pañuelo Elegido"),
    # Supervivencia / bulk
    "leftovers": ("leftovers", "Restos"),
    "restos": ("leftovers", "Restos"),
    "black sludge": ("leftovers", "Lodo Negro"),
    "lodo negro": ("leftovers", "Lodo Negro"),
    "assault vest": ("vest", "Chaleco Asalto"),
    "chaleco asalto": ("vest", "Chaleco Asalto"),
    "eviolite": ("eviolite", "Eviolita"),
    "eviolita": ("eviolite", "Eviolita"),
    # Ofensivo
    "life orb": ("life_orb", "Vidasfera"),
    "vidasfera": ("life_orb", "Vidasfera"),
    "expert belt": ("life_orb", "Cinta Expertos"),
    "cinta expertos": ("life_orb", "Cinta Expertos"),
    # Supervivencia frágil
    "focus sash": ("sash", "Banda Focus"),
    "banda focus": ("sash", "Banda Focus"),
    "focus band": ("sash", "Cinta Focus"),
    "cinta focus": ("sash", "Cinta Focus"),
    # Hazards / utility
    "heavy-duty boots": ("boots", "Botas Gruesas"),
    "heavy duty boots": ("boots", "Botas Gruesas"),
    "botas gruesas": ("boots", "Botas Gruesas"),
    "rocky helmet": ("rocky", "Casco Dentado"),
    "casco dentado": ("rocky", "Casco Dentado"),
    "safety goggles": ("safety_goggles", "Gafas de Seguridad"),
    "gafas de seguridad": ("safety_goggles", "Gafas de Seguridad"),
    # Otros frecuentes
    "air balloon": ("utility", "Globo Helio"),
    "globo helio": ("utility", "Globo Helio"),
    "weakness policy": ("utility", "Política Debilidad"),
    "politica debilidad": ("utility", "Política Debilidad"),
    "política debilidad": ("utility", "Política Debilidad"),
    "shed shell": ("utility", "Muda Concha"),
    "muda concha": ("utility", "Muda Concha"),
    "mental herb": ("utility", "Hierba Mental"),
    "hierba mental": ("utility", "Hierba Mental"),
    "white herb": ("utility", "Hierba Blanca"),
    "hierba blanca": ("utility", "Hierba Blanca"),
}


def _norm_item(nombre: str) -> str:
    if not nombre:
        return ""
    s = str(nombre).strip().lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n")):
        s = s.replace(a, b)
    return " ".join(s.split())


def _mega_form_parts(nombre: str) -> Optional[tuple[str, str]]:
    """Devuelve (especie base, variante X/Y/Z) para una forma Mega."""
    k = _norm_item(nombre)
    if not k.startswith("mega "):
        return None
    rest = k[5:].strip()
    variant = ""
    for suffix in (" x", " y", " z"):
        if rest.endswith(suffix):
            variant = suffix[-1]
            rest = rest[:-2].strip()
            break
    return (rest, variant)


def _mega_stone_parts(nombre: str) -> Optional[tuple[str, str]]:
    """Devuelve (especie base, variante X/Y/Z) de una Megapiedra española/inglesa."""
    k = _norm_item(nombre)
    variant = ""
    for suffix in (" x", " y", " z"):
        if k.endswith(suffix):
            variant = suffix[-1]
            k = k[:-2].strip()
            break
    for suffix in ("ita", "ite"):
        if k.endswith(suffix):
            base = k[:-len(suffix)].strip()
            return (base, variant) if base else None
    return None


def _mega_stone_for_form(nombre: str, form_name: str) -> bool:
    return _mega_form_parts(form_name) == _mega_stone_parts(nombre)


def _comparar_forma_base(dex: dict, set_: Optional[dict] = None) -> Optional[dict]:
    """Compara stats de Spe de una Mega con su especie base, usando solo datos TRE."""
    form_name = str((dex or {}).get("n") or "")
    parts = _mega_form_parts(form_name)
    if not parts:
        return None
    import datos_tre
    card = datos_tre.resolver_ficha(form_name)
    base_card = datos_tre.resolver_ficha(card["species"]) if card else None
    if not card or not base_card:
        return None
    base_spe = int((base_card.get("base_stats") or {}).get("spe") or 0)
    mega_spe = int((dex or {}).get("s") or 0)
    if set_:
        final = _stats_finales(set_, dex)
        base_dex = datos_tre.dex_de_especie(base_card["species"])
        base_final = _stats_finales(set_, base_dex) if base_dex else None
        if final and base_final:
            mega_spe, base_spe = final["spe"], base_final["spe"]
    if not base_spe or not mega_spe:
        return None
    return {
        "forma": card.get("form_name") or form_name,
        "forma_base": base_card.get("form_name") or base_card.get("species"),
        "spe": mega_spe,
        "spe_base": base_spe,
        "delta_spe": mega_spe - base_spe,
    }

# Habilidades que modifican la tabla de tipos (mecánica canónica).
# Claves normalizadas en minúsculas sin acentos para matching flexible.
# efecto: "immune" → mult = 0; "resist" → mult *= 0.5; "weak" → mult *= 2
# tipos: lista de tipos atacantes afectados (nombres en inglés del type chart)
_HABILIDAD_TIPO_EFECTOS = {
    # Inmunidades
    "levitate": ("immune", ["Ground"]),
    "levitacion": ("immune", ["Ground"]),
    "levitación": ("immune", ["Ground"]),
    "flash fire": ("immune", ["Fire"]),
    "absorbe fuego": ("immune", ["Fire"]),
    "flashfire": ("immune", ["Fire"]),
    "water absorb": ("immune", ["Water"]),
    "absorbe agua": ("immune", ["Water"]),
    "dry skin": ("immune", ["Water"]),  # también debilita a Fire; se anota aparte
    "piel seca": ("immune", ["Water"]),
    "storm drain": ("immune", ["Water"]),
    "colector": ("immune", ["Water"]),
    "volt absorb": ("immune", ["Electric"]),
    "absorbe electricidad": ("immune", ["Electric"]),
    "lightning rod": ("immune", ["Electric"]),
    "pararrayos": ("immune", ["Electric"]),
    "motor drive": ("immune", ["Electric"]),
    "electromotor": ("immune", ["Electric"]),
    "sap sipper": ("immune", ["Grass"]),
    "herbivoro": ("immune", ["Grass"]),
    "herbívoro": ("immune", ["Grass"]),
    "earth eater": ("immune", ["Ground"]),
    "geofagia": ("immune", ["Ground"]),
    "well-baked body": ("immune", ["Fire"]),
    "cuerpo horneado": ("immune", ["Fire"]),
    # Resistencias (×0.5 adicional)
    "thick fat": ("resist", ["Fire", "Ice"]),
    "sebo": ("resist", ["Fire", "Ice"]),
    "heatproof": ("resist", ["Fire"]),
    "ignifugo": ("resist", ["Fire"]),
    "ignífugo": ("resist", ["Fire"]),
    "water bubble": ("resist", ["Fire"]),
    "pompa": ("resist", ["Fire"]),
    "fluffy": ("weak", ["Fire"]),  # Fluffy aumenta daño de Fuego
    "pelo afable": ("weak", ["Fire"]),
}

# Efectos secundarios a mencionar (no cambian la tabla de debilidades base de la misma forma)
_HABILIDAD_NOTAS = {
    "dry skin": "Piel Seca también aumenta el daño de movimientos de Fuego (×1.25).",
    "piel seca": "Piel Seca también aumenta el daño de movimientos de Fuego (×1.25).",
    "fluffy": "Pelo Afable reduce el daño de movimientos de contacto a la mitad, pero aumenta el de Fuego.",
    "pelo afable": "Pelo Afable reduce el daño de movimientos de contacto a la mitad, pero aumenta el de Fuego.",
    "wonder guard": "Wonder Guard solo deja pasar movimientos supereficaces (el resto hace 0). No se modela como inmunidad total.",
    "superguarda": "Wonder Guard solo deja pasar movimientos supereficaces (el resto hace 0). No se modela como inmunidad total.",
}


def _norm_ability(nombre: str) -> str:
    """Normaliza nombre de habilidad para matching (minúsculas, sin espacios dobles)."""
    if not nombre:
        return ""
    s = str(nombre).strip().lower()
    # quitar acentos básicos
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n")):
        s = s.replace(a, b)
    return " ".join(s.split())


def aplicar_habilidad_a_multiplicadores(mults: Dict[str, float], ability: str):
    """Aplica efectos de habilidad sobre un dict tipo→multiplicador.
    Devuelve (mults_modificados, descripcion_efecto | None, nota_extra | None).
    """
    key = _norm_ability(ability)
    if not key:
        return mults, None, None
    # intentar clave exacta y sin espacios
    efecto = _HABILIDAD_TIPO_EFECTOS.get(key) or _HABILIDAD_TIPO_EFECTOS.get(key.replace(" ", ""))
    nota = _HABILIDAD_NOTAS.get(key) or _HABILIDAD_NOTAS.get(key.replace(" ", ""))
    if not efecto:
        # Wonder Guard y similares: solo nota
        if key in ("wonder guard", "superguarda", "wonderguard"):
            return mults, None, nota or _HABILIDAD_NOTAS.get("wonder guard")
        return mults, None, nota
    kind, tipos = efecto
    out = dict(mults)
    aplicados = []
    for t in tipos:
        tn = normalize_type(t)
        if tn not in out:
            continue
        if kind == "immune":
            out[tn] = 0.0
            aplicados.append(f"inmune a {es(tn)}")
        elif kind == "resist":
            out[tn] = out[tn] * 0.5
            aplicados.append(f"resiste más {es(tn)} (×0.5 adicional)")
        elif kind == "weak":
            out[tn] = out[tn] * 2.0
            aplicados.append(f"más débil a {es(tn)} (×2 adicional)")
    if not aplicados:
        return mults, None, nota
    desc = f"Habilidad «{ability}»: " + "; ".join(aplicados) + "."
    return out, desc, nota


class DatosVacios:
    """Contrato mínimo de datos. Un llamante real implementa estos métodos.

    move(nombre)      -> {"type": str, "category": "physical"|"special"|"status", "power": int} | None
    nature(nombre)    -> {"plus": "atk"|"def"|"spa"|"spd"|"spe"|None, "minus": ...} | None
    """

    def move(self, nombre: str) -> Optional[Dict[str, Any]]:
        return None

    def nature(self, nombre: str) -> Optional[Dict[str, Any]]:
        return None


def _ref(tipo: str, id_: str, fuente: str, fecha: str = FECHA_REGLAS) -> Dict[str, str]:
    return {"tipo": tipo, "id": id_, "fuente": fuente, "fecha": fecha}


def _regla(id_: str) -> Dict[str, str]:
    return _ref("regla", id_, VERSION_REGLAS)


def _dato(id_: str, fuente: str) -> Dict[str, str]:
    return _ref("dato", id_, fuente)


def _af(texto: str, ref: Dict[str, str]) -> Dict[str, Any]:
    return {"texto": texto, "ref": ref}


def _criterio(id_: str, nombre: str, estado: str, puntuacion, afirmaciones: List[dict], datos=None) -> Dict[str, Any]:
    return {
        "id": id_, "nombre": nombre, "estado": estado,
        "puntuacion": None if estado == "sin_datos" else puntuacion,
        "datos": datos or {},   # datos estructurados que usan las explicaciones (R4)
        "afirmaciones": afirmaciones,
        # La justificación se arma SOLO con el texto de las afirmaciones.
        "justificacion": " ".join(a["texto"] for a in afirmaciones),
    }


def _sin_datos(id_: str, nombre: str, falta: str) -> Dict[str, Any]:
    return _criterio(id_, nombre, "sin_datos", None,
                     [_af(f"No evaluable: falta {falta}.", _dato(f"falta:{falta}", FUENTE_ENTRADA))])


# ---------------------------------------------------------------- criterios

def _stats(dex: Optional[dict]) -> Optional[Dict[str, float]]:
    if not dex or any(k not in dex for k in ("h", "a", "d", "sa", "sd", "s")):
        return None
    return {k: float(dex[k]) for k in ("h", "a", "d", "sa", "sd", "s")}


def _stats_finales(set_: dict, dex: dict) -> Optional[Dict[str, int]]:
    """Stats finales estándar: nivel 1–150, EVs, IVs y naturaleza."""
    st = _stats(dex)
    if not st:
        return None
    bases = {"hp": st["h"], "atk": st["a"], "def": st["d"],
             "spa": st["sa"], "spd": st["sd"], "spe": st["s"]}
    return calcular_stats_finales(
        bases,
        level=(set_ or {}).get("level") or 100,
        evs=(set_ or {}).get("evs") or {},
        ivs=(set_ or {}).get("ivs") or {},
        nature=(set_ or {}).get("nature") or None,
    )


def _c_rol(dex) -> Dict[str, Any]:
    if not _stats(dex):
        return _sin_datos("rol", "Rol", "stats base (h,a,d,sa,sd,s)")
    r = _sp.best_role_for_mon(dex)
    af = [_af(f"Rol de identidad: {r['name']}. {r['reason']}", _regla("R-ROL-1"))]
    datos = {"rol_id": r["id"], "rol_nombre": r["name"]}
    comp = _comparar_forma_base(dex)
    if comp:
        import datos_tre
        base_dex = datos_tre.dex_de_especie(comp["forma_base"])
        base_role = _sp.best_role_for_mon(base_dex) if base_dex else None
        if base_role:
            if base_role["id"] == r["id"]:
                af.append(_af(
                    f"{comp['forma']} conserva el rol de identidad de {comp['forma_base']}: {r['name']}.",
                    _regla("R-ROL-1")))
            else:
                af.append(_af(
                    f"{comp['forma']} cambia el rol respecto a {comp['forma_base']}: "
                    f"{r['name']} vs {base_role['name']}.",
                    _regla("R-ROL-1")))
            datos["forma_base"] = {
                "nombre": comp["forma_base"],
                "rol_id": base_role["id"],
                "rol_nombre": base_role["name"],
                "mismo_rol": base_role["id"] == r["id"],
            }
    return _criterio("rol", "Rol", "ok", None, af, datos)


def defensa_tipos(t1, t2=None) -> Dict[str, float]:
    """Multiplicador de cada tipo atacante contra la especie (R-DEF-1)."""
    d1, d2 = normalize_type(t1), normalize_type(t2)
    return {a: effectiveness(a, d1, d2) for a in TYPES}


def _c_defensa(dex, ability: str = "") -> Dict[str, Any]:
    """Defensa por tipos con R-DEF-2 recalibrada (2026-12-15) + R-DEF-3 (habilidades).

    Filosofía (basada en rankings competitivos y análisis de duales):
    - Una sola debilidad 4x es mucho mejor que tres debilidades 2x.
    - Muchas resistencias e inmunidades son una fortaleza real.
    - Bicho/Acero, Agua/Tierra, Acero/Hada, etc. deben salir alto.
    - Las habilidades con efecto de tipo (Levitate, Flash Fire, Thick Fat…)
      modifican la tabla antes de puntuar (R-DEF-3).

    Puntuación:
      n2 = debilidades 2x (sin contar 4x)
      n4 = debilidades 4x
      penalty = 1.5·n2 + 2.5·n4
      bonus  = min(3.0, 0.25·resistencias + 0.8·inmunidades)
      score  = clamp(round(10 − penalty + bonus), 0, 10)

    Estado:
      ok       si score ≥ 8  o  ≤ 1 debilidad total
      atencion si score ≥ 5
      problema si score < 5  o  ≥ 5 debilidades  o  ≥ 2 de 4x
    """
    t1, t2 = normalize_type((dex or {}).get("t1")), normalize_type((dex or {}).get("t2"))
    if not t1:
        return _sin_datos("defensa_tipos", "Defensa por tipos", "tipos de la especie")
    m = defensa_tipos(t1, t2)
    tipos = f"{t1}/{t2}" if t2 else t1

    # R-DEF-3: aplicar habilidad con efecto de tipo si se indicó
    m, hab_desc, hab_nota = aplicar_habilidad_a_multiplicadores(m, ability or "")

    deb = sorted(a for a, v in m.items() if v >= 2)
    x4 = sorted(a for a, v in m.items() if v >= 4)
    res = sorted(a for a, v in m.items() if 0 < v < 1)
    inm = sorted(a for a, v in m.items() if v == 0)
    n_deb, n4, n_res, n_imm = len(deb), len(x4), len(res), len(inm)
    n2 = n_deb - n4  # solo las 2x "puras"

    penalty = 1.5 * n2 + 2.5 * n4
    bonus = min(3.0, 0.25 * n_res + 0.8 * n_imm)
    punt = max(0, min(10, round(10 - penalty + bonus)))

    if n_deb >= 5 or n4 >= 2:
        estado = "problema"
    elif punt >= 8 or n_deb <= 1:
        estado = "ok"
    elif punt >= 5:
        estado = "atencion"
    else:
        estado = "problema"

    fuente = _dato(f"tipos:{tipos}", FUENTE_TIPOS)
    tipos_es = "/".join(es(x) for x in (t1, t2) if x)
    af = [_af(f"Tipos {tipos_es}: débil a {lista_es(deb)}"
              f"{' (4x: ' + lista_es(x4) + ')' if x4 else ''}.", fuente),
          _af(f"Resiste {n_(n_res, 'tipo', 'tipos')} e inmune a {lista_es(inm)}.", fuente)]
    if hab_desc:
        af.append(_af(hab_desc, _regla("R-DEF-3")))
    if hab_nota:
        af.append(_af(hab_nota, _regla("R-DEF-3")))
    if ability and not hab_desc and not hab_nota:
        af.append(_af(
            f"Habilidad «{ability}» indicada; no modifica la tabla de tipos (o no está modelada).",
            _dato(f"habilidad:{ability}", FUENTE_ENTRADA)))
    af.append(_af(
        f"{n_deb} debilidades ({n4} de 4x), {n_res} resistencias, {n_imm} inmunidades "
        f"→ {punt}/10 ({estado_es(estado)}).",
        _regla("R-DEF-2")))
    return _criterio("defensa_tipos", "Defensa por tipos", estado, punt, af,
                     {"debilidades": deb, "x4": x4, "resistencias": res, "inmunidades": inm,
                      "habilidad": ability or None, "habilidad_aplicada": bool(hab_desc)})


def _movs_ofensivos(movs: List[dict]) -> List[dict]:
    return [m for m in movs if m.get("category") in ("physical", "special") and (m.get("power") or 0) > 0]


def _resolver_movs(set_: dict, datos) -> (List[dict], List[str]):
    """Devuelve (movimientos con datos, nombres sin datos)."""
    ok, falta = [], []
    for n in (set_.get("moves") or []):
        info = n if isinstance(n, dict) else datos.move(n)
        if info and info.get("type"):
            ok.append({"name": info.get("name") or (n if isinstance(n, str) else ""), **info})
        else:
            falta.append(n if isinstance(n, str) else str(n))
    return ok, falta


def _c_ofensiva(set_, dex, movs, falta, datos) -> Dict[str, Any]:
    st = _stats(dex)
    if not st or not movs:
        return _sin_datos("ofensiva_coherencia", "Coherencia ofensiva", "stats base y datos de movimientos")
    of = _movs_ofensivos(movs)
    principal = "physical" if st["a"] >= st["sa"] else "special"
    dif = abs(st["a"] - st["sa"])
    af, estado = [], "ok"
    nf = sum(1 for m in of if m["category"] == "physical")
    ns = len(of) - nf
    af.append(_af(f"{n_(len(of), 'movimiento ofensivo', 'movimientos ofensivos')} (físicos: {nf}, especiales: {ns}); "
                  f"stat ofensivo principal: {'Atk' if principal == 'physical' else 'SpA'} "
                  f"({int(max(st['a'], st['sa']))} vs {int(min(st['a'], st['sa']))}).",
                  _regla("R-OFE-1")))
    if of and dif >= 20:
        menor = "special" if principal == "physical" else "physical"
        cnt_menor = nf if menor == "physical" else ns
        if cnt_menor * 2 > len(of):
            estado = "problema"
            af.append(_af("La mayoría de los movimientos ofensivos usa el stat ofensivo menor "
                          f"(diferencia {int(dif)}).", _regla("R-OFE-2")))
    if not of:
        estado = "problema"
        af.append(_af("El set no tiene movimientos ofensivos con poder.", _regla("R-OFE-1")))
    nat = datos.nature(set_.get("nature")) if set_.get("nature") else None
    clave = "atk" if principal == "physical" else "spa"
    if nat:
        if nat.get("minus") == clave:
            estado = "problema"
            af.append(_af(f"La naturaleza {set_['nature']} reduce {STAT_ES[clave]}, su stat ofensivo principal.",
                          _regla("R-OFE-3")))
        elif nat.get("plus") == clave:
            af.append(_af(f"La naturaleza {set_['nature']} aumenta {STAT_ES[clave]}, su stat ofensivo principal.",
                          _regla("R-OFE-3")))
    else:
        af.append(_af("Naturaleza no evaluada: sin datos de la naturaleza.", _dato("falta:naturaleza", FUENTE_ENTRADA)))
    if falta:
        af.append(_af(f"Movimientos sin datos, no considerados: {', '.join(falta)}.", _dato("falta:movimientos", FUENTE_ENTRADA)))
    punt = {"ok": 10, "problema": 3}[estado]
    razones = []
    if not of: razones.append("sin_ofensivos")
    if any(a["ref"]["id"] == "R-OFE-2" for a in af): razones.append("categoria_menor")
    if nat and nat.get("minus") == clave: razones.append("naturaleza_reduce")
    return _criterio("ofensiva_coherencia", "Coherencia ofensiva", estado, punt, af,
                     {"principal": principal, "stat_principal": clave, "razones": razones})


def cobertura_set(movs: List[dict]) -> Dict[str, Any]:
    """Tipos defensivos (uno a uno) golpeados SE por algún movimiento ofensivo (R-COB-1)."""
    of = _movs_ofensivos(movs)
    cubiertos, no_cub = [], []
    for d in TYPES:
        mejor = max((effectiveness(normalize_type(m["type"]), d) for m in of), default=0)
        (cubiertos if mejor >= 2 else no_cub).append(d)
    return {"cubiertos": cubiertos, "no_cubiertos": no_cub}


def _c_cobertura(movs, falta) -> Dict[str, Any]:
    if not movs:
        return _sin_datos("cobertura", "Cobertura ofensiva", "datos de movimientos")
    c = cobertura_set(movs)
    n = len(c["cubiertos"])
    estado = "ok" if n >= 7 else ("atencion" if n >= 4 else "problema")
    af = [_af(f"Golpea súper eficaz a {n} de {len(TYPES)} tipos: {lista_es(c['cubiertos'])}.", _regla("R-COB-1")),
          _af(f"Sin súper eficaz contra: {lista_es(c['no_cubiertos'])} → estado {estado_es(estado)}.", _regla("R-COB-2"))]
    if falta:
        af.append(_af(f"Movimientos sin datos, no considerados: {', '.join(falta)}.", _dato("falta:movimientos", FUENTE_ENTRADA)))
    return _criterio("cobertura", "Cobertura ofensiva", estado, round(10 * n / len(TYPES)), af,
                     {"cubiertos": c["cubiertos"], "no_cubiertos": c["no_cubiertos"]})


def _c_evs(set_, dex) -> Dict[str, Any]:
    evs = set_.get("evs") or {}
    st = _stats(dex)
    if not st:
        return _sin_datos("evs", "EVs", "EVs del set y stats base")
    k = {"h": "hp", "a": "atk", "d": "def", "sa": "spa", "sd": "spd", "s": "spe"}
    v = {c: int(evs.get(l, 0) or 0) for c, l in k.items()}
    total = sum(v.values())
    af, estado = [], "ok"
    if any(x < 0 or x > 252 for x in v.values()) or total > 510:
        return _criterio("evs", "EVs", "problema", 0, [
            _af(f"EVs inválidos (total {total}; cada stat debe estar entre 0 y 252 y el total ≤ 510).", _regla("R-EVS-1"))],
            {"invalidos": True, "total": total})
    af.append(_af(f"EVs válidos: total {total} de 510.", _regla("R-EVS-1")))
    r_ = _sp.best_role_for_mon(dex)
    rol, rol_n = r_["id"], r_["name"]
    faltante = None
    if rol in ROLES_OFENSIVOS:
        clave = "a" if st["a"] >= st["sa"] else "sa"
        if v[clave] < 100:
            estado = "atencion"
            faltante = "Atk" if clave == "a" else "SpA"
            af.append(_af(f"Rol {rol_n}: solo {v[clave]} EVs en su stat ofensivo principal ({faltante}); "
                          "se esperan al menos 100.", _regla("R-EVS-2")))
        else:
            af.append(_af(f"Rol {rol_n}: {v[clave]} EVs en su stat ofensivo principal.", _regla("R-EVS-2")))
    elif rol in ROLES_TANK:
        if max(v["h"], v["d"], v["sd"]) < 100:
            estado = "atencion"
            faltante = "HP/Def/SpD"
            af.append(_af(f"Rol {rol_n}: menos de 100 EVs en HP y en ambas defensas.", _regla("R-EVS-2")))
        else:
            af.append(_af(f"Rol {rol_n}: inversión defensiva suficiente.", _regla("R-EVS-2")))
    else:
        af.append(_af(f"Rol {rol_n}: la regla R-EVS-2 no define umbral para este rol.", _regla("R-EVS-2")))
    final = _stats_finales(set_, dex)
    return _criterio("evs", "EVs", estado, 10 if estado == "ok" else 5, af,
                     {"invalidos": False, "total": total, "faltante": faltante,
                      "nivel": (set_ or {}).get("level") or 100,
                      "stats_finales": final})


def _c_objeto(set_, dex, movs: List[dict]) -> Dict[str, Any]:
    """Coherencia del objeto con el rol y los movimientos (R-OBJ-1/2).

    - Sin objeto → sin_datos (no se inventa que “falta”).
    - Objeto conocido y alineado con el rol → ok.
    - Conflicto claro (Choice + varios status, Vest + status, sash en tank muy bulk) → atención.
    - Objeto no catalogado → ok informativo.
    """
    raw = (set_ or {}).get("item") or ""
    if not str(raw).strip():
        return _sin_datos("objeto", "Objeto", "objeto del set")

    key = _norm_item(raw)
    entry = _OBJETOS.get(key)
    st = _stats(dex)
    rol = _sp.best_role_for_mon(dex)["id"] if st else None
    n_status = sum(1 for m in movs if (m.get("category") or "") == "status")
    n_off = len(_movs_ofensivos(movs))

    af = []
    if _mega_stone_for_form(raw, dex.get("n") or ""):
        af.append(_af(
            f"Megapiedra propia de {dex.get('n')}: {raw}. "
            "La forma Mega reconoce su objeto asociado.",
            _dato(f"objeto:{raw}", FUENTE_ENTRADA)))
        return _criterio("objeto", "Objeto", "ok", 9, af,
                         {"item": raw, "familia": "mega_stone", "catalogado": True,
                          "forma": dex.get("n")})
    if not entry:
        af.append(_af(
            f"Objeto «{raw}» indicado; no está en el catálogo de coherencia de Ranker-X "
            f"(no se penaliza).",
            _dato(f"objeto:{raw}", FUENTE_ENTRADA)))
        return _criterio("objeto", "Objeto", "ok", 8, af,
                         {"item": raw, "familia": None, "catalogado": False})

    familia, nombre_can = entry
    af.append(_af(f"Objeto: {nombre_can} (familia {familia}).",
                  _dato(f"objeto:{nombre_can}", FUENTE_ENTRADA)))

    estado, punt = "ok", 9
    # --- reglas de coherencia
    if familia in ("choice_atk", "choice_spa", "choice_spe"):
        if n_status >= 2:
            estado, punt = "atencion", 5
            af.append(_af(
                f"Choice con {n_status} movimientos de estado: el bloqueo a un solo movimiento "
                f"resta flexibilidad (R-OBJ-2).",
                _regla("R-OBJ-2")))
        elif familia == "choice_atk" and rol and rol in (
                "spec_sweep", "wallbreaker_spec", "choice_specs", "bulky_spa"):
            estado, punt = "atencion", 5
            af.append(_af(
                "Cinta Elegida en un perfil más especial: posible desalineación con el rol.",
                _regla("R-OBJ-2")))
        elif familia == "choice_spa" and rol and rol in (
                "phys_sweep", "wallbreaker_phys", "choice_scarf", "glass_cannon"):
            # glass_cannon puede ser mixto; solo avisamos si Atk claramente mayor
            if st and st["a"] >= st["sa"] + 20:
                estado, punt = "atencion", 5
                af.append(_af(
                    "Gafas Elegidas con Atk claramente superior a SpA: posible desalineación.",
                    _regla("R-OBJ-2")))
        else:
            af.append(_af("Choice alineado con un set ofensivo/de velocidad.", _regla("R-OBJ-1")))
    elif familia == "vest":
        if n_status >= 1:
            estado, punt = "atencion", 4
            af.append(_af(
                f"Chaleco Asalto impide movimientos de estado y el set tiene {n_status}.",
                _regla("R-OBJ-2")))
        else:
            af.append(_af("Chaleco Asalto coherente (sin movimientos de estado).", _regla("R-OBJ-1")))
    elif familia == "leftovers":
        if rol in ROLES_OFENSIVOS and n_off >= 3 and (not st or max(st.get("d", 0), st.get("sd", 0)) < 80):
            estado, punt = "atencion", 6
            af.append(_af(
                "Restos/Lodo en un perfil muy ofensivo y poco bulk: suele preferirse Vidasfera o Choice.",
                _regla("R-OBJ-2")))
        else:
            af.append(_af("Objeto de recuperación pasiva razonable para el perfil.", _regla("R-OBJ-1")))
    elif familia == "life_orb":
        if rol in ROLES_TANK:
            estado, punt = "atencion", 5
            af.append(_af(
                "Vidasfera en un rol tanque: el coste de PS choca con el perfil defensivo.",
                _regla("R-OBJ-2")))
        else:
            af.append(_af("Vidasfera/Cinta Expertos coherente con un set ofensivo.", _regla("R-OBJ-1")))
    elif familia == "sash":
        if st and (st["h"] + st["d"] + st["sd"]) >= 280:
            estado, punt = "atencion", 6
            af.append(_af(
                "Banda Focus en un Pokémon con bulk alto: el sash aporta poco si ya aguanta golpes.",
                _regla("R-OBJ-2")))
        else:
            af.append(_af("Banda Focus razonable en un perfil frágil o prioritario.", _regla("R-OBJ-1")))
    elif familia == "boots":
        af.append(_af("Botas Gruesas: neutralizan trampas de entrada (siempre útiles en muchos formatos).",
                      _regla("R-OBJ-1")))
    elif familia == "rocky":
        af.append(_af("Casco Dentado: castiga contacto; encaja en perfiles defensivos o pivotes.",
                      _regla("R-OBJ-1")))
    elif familia == "eviolite":
        af.append(_af("Eviolita: fuerte en no evolucionados con buen bulk base.",
                      _regla("R-OBJ-1")))
    else:
        af.append(_af(f"Objeto de utilidad ({nombre_can}) aceptado sin conflicto claro.",
                      _regla("R-OBJ-1")))

    return _criterio("objeto", "Objeto", estado, punt, af,
                     {"item": raw, "familia": familia, "catalogado": True})


def _clasificar_movimiento(m: dict) -> Optional[str]:
    """Devuelve la categoría de utilidad del movimiento o None."""
    nombre = m.get("name") or ""
    cat = _STATUS_CATS.get(_nkey(nombre))
    if cat:
        return cat
    # Si es status y no está catalogado, cuenta como utility genérica
    if (m.get("category") or "") == "status":
        return "utility"
    return None


def _c_utilidad(set_, movs: List[dict], falta: List[str]) -> Dict[str, Any]:
    """Movimientos de estado, clima y terreno (R-UTL-1/2, R-CLI-1).

    Evalúa la presencia y coherencia de:
    - Hazards / control de hazards
    - Recuperación
    - Condiciones de estado
    - Pantallas y setup
    - Clima y terreno (por movimiento o habilidad)
    """
    if not movs:  # sin datos de ningún movimiento no se puede evaluar utilidad (nunca se inventa)
        return _sin_datos("utilidad", "Utilidad / clima", "movimientos del set")

    cats_found = {}  # cat -> [nombres]
    for m in movs:
        c = _clasificar_movimiento(m)
        if not c:
            continue
        cats_found.setdefault(c, []).append(m.get("name") or "?")

    ability = (set_ or {}).get("ability") or ""
    ak = _nkey(ability)
    clima_hab = _WEATHER_ABILITIES.get(ak)
    terreno_hab = _TERRAIN_ABILITIES.get(ak)

    af = []
    utiles = []
    if "hazard" in cats_found:
        utiles.append("hazards")
        af.append(_af(f"Hazards: {', '.join(cats_found['hazard'])}.", _regla("R-UTL-1")))
    if "hazard_control" in cats_found:
        utiles.append("control de hazards")
        af.append(_af(f"Control de hazards: {', '.join(cats_found['hazard_control'])}.", _regla("R-UTL-1")))
    if "recovery" in cats_found:
        utiles.append("recuperación")
        af.append(_af(f"Recuperación: {', '.join(cats_found['recovery'])}.", _regla("R-UTL-1")))
    if "status_cond" in cats_found:
        utiles.append("condiciones de estado")
        af.append(_af(f"Condiciones de estado: {', '.join(cats_found['status_cond'])}.", _regla("R-UTL-1")))
    if "screen" in cats_found:
        utiles.append("pantallas")
        af.append(_af(f"Pantallas: {', '.join(cats_found['screen'])}.", _regla("R-UTL-1")))
    if "setup" in cats_found:
        utiles.append("setup")
        af.append(_af(f"Setup: {', '.join(cats_found['setup'])}.", _regla("R-UTL-1")))
    if "trick_room" in cats_found:
        utiles.append("Trick Room")
        af.append(_af(f"Trick Room: {', '.join(cats_found['trick_room'])}.", _regla("R-UTL-1")))
    if "utility" in cats_found:
        utiles.append("utilidad")
        af.append(_af(f"Utilidad diversa: {', '.join(cats_found['utility'][:4])}"
                      f"{'…' if len(cats_found['utility']) > 4 else ''}.", _regla("R-UTL-1")))

    # Clima / terreno por movimiento
    if "weather" in cats_found:
        utiles.append("clima (mov)")
        af.append(_af(f"Clima por movimiento: {', '.join(cats_found['weather'])}.", _regla("R-CLI-1")))
    if "terrain" in cats_found:
        utiles.append("terreno (mov)")
        af.append(_af(f"Terreno por movimiento: {', '.join(cats_found['terrain'])}.", _regla("R-CLI-1")))
    if clima_hab:
        utiles.append("clima (hab)")
        af.append(_af(f"Habilidad fija clima ({clima_hab}): «{ability}».", _regla("R-CLI-1")))
    if terreno_hab:
        utiles.append("terreno (hab)")
        af.append(_af(f"Habilidad fija terreno ({terreno_hab}): «{ability}».", _regla("R-CLI-1")))

    n_status = sum(1 for m in movs if (m.get("category") or "") == "status")
    n_off = len(_movs_ofensivos(movs))
    n_util_cats = len([c for c in cats_found if c not in ("utility",)]) + (
        1 if "utility" in cats_found else 0)
    if clima_hab or terreno_hab:
        n_util_cats += 1

    estado, punt = "ok", 7
    if n_util_cats >= 2 or (n_util_cats >= 1 and n_off >= 2):
        estado, punt = "ok", 9
        af.append(_af(
            f"Buen equilibrio de utilidad ({', '.join(utiles) or 'sí'}) con presencia ofensiva.",
            _regla("R-UTL-2")))
    elif n_util_cats == 1:
        estado, punt = "ok", 8
        af.append(_af(f"Aporta utilidad ({', '.join(utiles)}).", _regla("R-UTL-2")))
    elif n_status == 0 and n_off >= 1:
        # Set fully offensive — not a problem, just no utility layer
        estado, punt = "ok", 6
        af.append(_af(
            "Sin movimientos de estado ni clima/terreno: set puramente ofensivo (válido, sin capa de utilidad).",
            _regla("R-UTL-2")))
    elif n_status > 0 and n_util_cats == 0:
        # status moves but uncategorized only
        estado, punt = "ok", 7
        af.append(_af(
            f"{n_status} movimiento(s) de estado no catalogados en detalle; se cuentan como utilidad genérica.",
            _regla("R-UTL-1")))
    else:
        estado, punt = "atencion", 4
        af.append(_af(
            "Poca o ninguna utilidad detectada y sin ofensiva clara.",
            _regla("R-UTL-2")))

    if falta:
        af.append(_af(
            f"Movimientos sin datos (no clasificados): {', '.join(str(x) for x in falta[:4])}.",
            _dato("movs_falta", FUENTE_ENTRADA)))

    if not af:
        af.append(_af("No se detectó utilidad ni clima/terreno en el set.", _regla("R-UTL-2")))

    return _criterio("utilidad", "Utilidad / clima", estado, punt, af, {
        "categorias": sorted(cats_found.keys()),
        "utiles": utiles,
        "clima_habilidad": clima_hab,
        "terreno_habilidad": terreno_hab,
        "n_status": n_status,
    })


def _spe_efectiva(dex, set_) -> Optional[int]:
    """Velocidad final estándar con nivel, EVs, IVs y naturaleza."""
    final = _stats_finales(set_, dex)
    return final["spe"] if final else None


def _c_velocidad(set_, dex, datos=None, rivales=None) -> Dict[str, Any]:
    """Velocidad (R-VEL-1). Reporta la Spe propia y compara SOLO con rivales concretos que aporte el llamante.

    ORDEN §0: no se compara con amenazas de aventura. Sin `rivales` el criterio queda `sin_datos`
    (la Spe propia se informa en `datos`). No simula turnos ni Pañuelo Elegido rival.
    """
    mi_spe = _spe_efectiva(dex, set_)
    if mi_spe is None:
        return _sin_datos("velocidad", "Velocidad", "stats base (Spe)")
    nivel = max(1, min(int((set_ or {}).get("level") or 100), 150))
    af = [_af(f"Spe final del set = {mi_spe} (nivel {nivel}, EVs/IVs/naturaleza aplicados).",
              _dato("spe_set", FUENTE_ENTRADA))]
    comp = _comparar_forma_base(dex, set_)
    if comp:
        af.append(_af(
            f"{comp['forma']} tiene Spe {comp['spe']} frente a {comp['spe_base']} de "
            f"{comp['forma_base']} ({comp['delta_spe']:+d} Spe).",
            _dato("spe_forma_base", FUENTE_ENTRADA)))
    filas = []
    if rivales:
        import datos_tre
        for r in rivales:
            rd = datos_tre.dex_de_especie(r.get("species", ""), r.get("form", "")) or {}
            if rd.get("s") is None:
                continue
            rs = int(rd["s"])
            res = "supera" if mi_spe > rs else ("pierde" if mi_spe < rs else "empate")
            filas.append({"especie": rd.get("n"), "spe_rival": rs, "resultado": res})
    if not filas:
        c = _sin_datos("velocidad", "Velocidad", "rivales concretos con los que comparar (no se usan amenazas de aventura)")
        c["datos"] = {"spe": mi_spe, "nivel": nivel,
                      "stats_finales": _stats_finales(set_, dex)}
        if comp:
            c["datos"]["forma_base"] = comp
        c["afirmaciones"] = af + c["afirmaciones"]
        c["justificacion"] = " ".join(a["texto"] for a in c["afirmaciones"])
        return c
    sup = [f["especie"] for f in filas if f["resultado"] == "supera"]
    per = [f["especie"] for f in filas if f["resultado"] == "pierde"]
    af.append(_af(f"Frente a {len(filas)} rivales indicados: supera a {len(sup)}, pierde frente a {len(per)}.", _regla("R-VEL-1")))
    ratio = len(sup) / len(filas)
    estado, punt = ("ok", 9) if ratio >= 0.6 else (("ok", 7) if ratio >= 0.35 else ("atencion", 5))
    return _criterio("velocidad", "Velocidad", estado, punt, af, {"spe": mi_spe, "comparadas": len(filas), "supera": len(sup),
                                                                  "pierde": len(per), "filas": filas})


# ---------------------------------------------------------------- API

_ORDEN = {"ok": 0, "atencion": 1, "problema": 2}


def evaluar_pokemon(set_: dict, dex: dict, datos=None, rivales=None) -> Dict[str, Any]:
    """Evalúa un Pokémon con su set. `dex`: {n,t1,t2,h,a,d,sa,sd,s} (stats base)."""
    datos = datos or DatosVacios()
    movs, falta = _resolver_movs(set_, datos)
    ability = (set_ or {}).get("ability") or ""
    criterios = [
        _c_rol(dex),
        _c_defensa(dex, ability),
        _c_ofensiva(set_, dex, movs, falta, datos),
        _c_cobertura(movs, falta),
        _c_evs(set_, dex),
        _c_objeto(set_, dex, movs),
        _c_utilidad(set_, movs, falta),
        _c_velocidad(set_, dex, datos, rivales),
    ]
    # El rol es informativo: no entra en el veredicto.
    con_datos = [c for c in criterios if c["id"] != "rol" and c["estado"] in _ORDEN]
    estados = [c["estado"] for c in con_datos]
    if not estados:
        nivel = "sin_datos"
    else:
        nivel = max(estados, key=lambda e: _ORDEN[e])
    problemas = [c["nombre"] for c in criterios if c["estado"] == "problema"]
    atenciones = [c["nombre"] for c in criterios if c["estado"] == "atencion"]
    resumen = {
        "problema": f"Problemas en: {', '.join(problemas)}.",
        "atencion": f"Puntos a revisar: {', '.join(atenciones)}.",
        "ok": "Sin problemas en los criterios evaluados.",
        "sin_datos": "No hay datos suficientes para evaluar.",
    }[nivel]
    pendientes = [f"criterio sin datos: {c['id']}" for c in criterios if c["estado"] == "sin_datos"] + LIMITES_DECLARADOS
    return {
        "esquema": ESQUEMA,
        "objetivo": "pokemon",
        "sujeto": {"especie": (dex or {}).get("n") or set_.get("species"),
                   "rol": _sp.best_role_for_mon(dex)["id"] if _stats(dex) else None},
        "criterios": criterios,
        "veredicto": {"nivel": nivel, "resumen": resumen, "pendientes": pendientes},
        "conocimiento_usado": [],
    }


def evaluar_set(set_: dict, datos=None, rivales=None) -> Dict[str, Any]:
    """Evalúa un set en formato contrato resolviendo la especie con datos TRE reales.

    Si la especie no existe en TRE, los criterios que dependen de ella quedan `sin_datos`.
    """
    import datos_tre
    dex = datos_tre.dex_de_especie(set_.get("species", ""), set_.get("form", "")) or {}
    return evaluar_pokemon(set_, dex, datos or datos_tre.DatosTRE(), rivales)
