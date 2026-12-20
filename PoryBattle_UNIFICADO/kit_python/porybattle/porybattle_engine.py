"""
Motor de combate de PoryBattle (plugin de Porydroid).

Ejecuta combates con equipos de hasta 6 sobre datos reales de TREGuia y deja un LOG
reproducible. No analiza nada en vivo: el análisis lo hace Maestro-& después, leyendo
el log (core/maestro_analysis.py).

Incluye: movimientos reales, cambios de Pokémon, stats Gen 3, orden por velocidad,
IA con dificultad, estado copiable (clone) para simulación.

NO incluye aún (declarado, no simulado). Desde B2 lo no soportado se RECHAZA con
UnsupportedFeature (subclase de ValueError), nunca se ignora en silencio:
  - Objetos de combate (acción {"kind": "item"}), estados, clima y terreno.
  - Movimientos de estado y movimientos sin potencia fija en los datos.
  - Habilidades y objetos equipados: se validan pero NO se simulan (ver capabilities()).
    No hay datos estructurados de efectos en el store; sus valores no se inventan.
  - Fórmulas: aproximación estándar, no replica la ROM (diferencias medidas en B1).
"""
import copy
import math
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import _bootstrap  # noqa: F401  (añade Porydroid al path)
from core import tre_store as S  # noqa: E402
from core import type_chart as TC  # noqa: E402
from core import set_contract as SC  # noqa: E402
from core.tre_store import TYPE_EN  # noqa: E402

STAT_ORDER = ["hp", "atk", "def", "spa", "spd", "spe"]
RANDOM_AVG = 0.925
DIFFICULTY = {"facil": 0.35, "normal": 0.0, "dificil": 0.0}
MAX_TEAM = 6


class UnsupportedFeature(ValueError):
    """Función de combate que el motor no simula. Se lanza en vez de ignorarla.
    Atributos: feature (clave de CAPABILITIES), detail (texto), ctx (datos del rechazo)."""

    def __init__(self, feature: str, detail: str, **ctx):
        self.feature, self.detail, self.ctx = feature, detail, ctx
        super().__init__(f"no soportado [{feature}]: {detail}")


# Qué simula el motor. supported=False significa: se rechaza (acciones) o se declara (sets).
CAPABILITIES: Dict[str, Dict[str, Any]] = {
    "movimientos_de_daño": {"supported": True, "note": "daño directo con potencia fija; efectos secundarios, multigolpe y recarga no se simulan"},
    "cambios": {"supported": True, "note": "cambio voluntario y reemplazo tras KO"},
    "movimientos_de_estado": {"supported": False, "note": "sus efectos no están en los datos; se rechazan"},
    "movimientos_sin_potencia_fija": {"supported": False, "note": "potencia variable o sin dato; se rechazan"},
    "objetos_de_combate": {"supported": False, "note": "la acción {'kind': 'item'} se rechaza"},
    "objetos_equipados": {"supported": False, "note": "se validan en el set pero no se simulan (strict_sets=True los rechaza)"},
    "estados": {"supported": False, "note": "set_status() se rechaza"},
    "clima": {"supported": False, "note": "weather= y set_weather() se rechazan"},
    "terreno": {"supported": False, "note": "terrain= y set_terrain() se rechazan"},
    "habilidades": {"supported": False, "note": "se validan pero ninguna se simula (p. ej. Intimidar, medido en B1)"},
}


def move_unsupported_reason(move: dict) -> Optional[str]:
    """None si el motor puede simular el movimiento; si no, el motivo."""
    if move.get("category") not in ("physical", "special"):
        return "movimiento de estado: sus efectos no están en los datos"
    if not move.get("power"):
        return "sin potencia fija en los datos (potencia variable o efecto especial)"
    return None


def supported_moves(c: "Combatant") -> List[dict]:
    return [m for m in c.moves if move_unsupported_reason(m) is None]


def _type_key(t_es: Optional[str]) -> Optional[str]:
    if not t_es:
        return None
    return TC.normalize_type(TYPE_EN.get(t_es, t_es))


def calc_stats(base: Dict[str, int], level: int, ivs: Dict[str, int], evs: Dict[str, int],
               nature: Optional[dict]) -> Dict[str, int]:
    """Fórmula Gen 3 estándar."""
    out = {}
    for k in STAT_ORDER:
        core = (2 * base[k] + ivs[k] + evs[k] // 4) * level // 100
        if k == "hp":
            out[k] = core + level + 10
        else:
            mult = 1.0
            if nature:
                if nature.get("plus") == k:
                    mult = 1.1
                if nature.get("minus") == k:
                    mult = 0.9
            out[k] = int((core + 5) * mult)
    return out


@dataclass
class Combatant:
    name: str
    level: int
    types: List[str]
    stats: Dict[str, int]
    moves: List[dict]
    max_hp: int = 0
    hp: int = 0

    def __post_init__(self):
        self.max_hp = self.stats["hp"]
        self.hp = self.max_hp

    @property
    def hp_pct(self) -> float:
        return 100.0 * self.hp / max(1, self.max_hp)

    @property
    def alive(self) -> bool:
        return self.hp > 0


def expected_damage(att: Combatant, dfn: Combatant, move: dict) -> float:
    """Daño esperado de un movimiento de daño (0 para estado o inmunidad)."""
    if move.get("category") not in ("physical", "special") or not move.get("power"):
        return 0.0
    mtype = TC.normalize_type(TYPE_EN.get(move["type"], move["type"]))
    eff = 1.0
    for dt in dfn.types:
        eff *= TC.effectiveness(mtype, dt)
    if eff == 0:
        return 0.0
    special = move["category"] == "special"
    a = att.stats["spa" if special else "atk"]
    d = dfn.stats["spd" if special else "def"]
    base = math.floor(math.floor((2 * att.level / 5 + 2) * move["power"] * a / max(1, d)) / 50) + 2
    stab = 1.5 if mtype in att.types else 1.0
    acc = (move.get("accuracy") or 100) / 100.0
    return base * stab * eff * RANDOM_AVG * acc


def _best(att: Combatant, dfn: Combatant):
    scored = [(m["name"], expected_damage(att, dfn, m), m) for m in supported_moves(att)]
    scored.sort(key=lambda x: -x[1])
    return scored[0] if scored else (None, 0.0, None)


def position_value(b: "Battle") -> float:
    """Valor de la posición para el USUARIO en [-1, 1]. +1 = victoria, -1 = derrota."""
    if b.finished:
        return 1.0 if b.winner == "user" else -1.0
    # HP restante SUMADO por equipo, normalizado por el equipo más grande:
    # tener más Pokémon vivos cuenta como ventaja (en 1v1 equivale a la diferencia directa).
    u = sum(max(0, m.hp) / m.max_hp for m in b.user_team)
    e = sum(max(0, m.hp) / m.max_hp for m in b.enemy_team)
    norm = max(len(b.user_team), len(b.enemy_team))
    return max(-1.0, min(1.0, (u - e) / norm))


class Battle:
    def __init__(self, battle_id: str, user_set: dict, enemy_set: dict, difficulty: str = "normal",
                 seed: int = 0, user_team: Optional[List[dict]] = None, enemy_team: Optional[List[dict]] = None,
                 weather: Optional[str] = None, terrain: Optional[str] = None, strict_sets: bool = False):
        if weather:
            raise UnsupportedFeature("clima", f"el clima no se simula: {weather!r}", weather=weather)
        if terrain:
            raise UnsupportedFeature("terreno", f"el terreno no se simula: {terrain!r}", terrain=terrain)
        if difficulty not in DIFFICULTY:
            raise ValueError(f"dificultad desconocida: {difficulty}")
        self.id = battle_id
        self.difficulty = difficulty
        self.seed = seed
        self._rng = random.Random(seed)
        self.turn = 0
        self.finished = False
        self.winner = None
        ut = user_team or [user_set]
        et = enemy_team or [enemy_set]
        if not (1 <= len(ut) <= MAX_TEAM) or not (1 <= len(et) <= MAX_TEAM):
            raise ValueError(f"los equipos deben tener entre 1 y {MAX_TEAM} Pokémon")
        # contratos originales: el log los guarda para reproducir la partida
        self.spec = {"battle_id": battle_id, "difficulty": difficulty, "seed": seed,
                     "user_team": ut, "enemy_team": et}
        if strict_sets:
            for side, team in (("user", ut), ("enemy", et)):
                for c in team:
                    if (c.get("item") or "").strip():
                        raise UnsupportedFeature("objetos_equipados", f"{c.get('species')} lleva {c['item']!r}: los objetos equipados no se simulan",
                                                 side=side, species=c.get("species"), item=c["item"])
        self._sets = {"user": list(ut), "enemy": list(et)}
        self.user_team = [self._build(c) for c in ut]
        self.enemy_team = [self._build(c) for c in et]
        self.user_idx = 0
        self.enemy_idx = 0
        self.events: List[dict] = [{"type": "battle_start", "battle_id": battle_id,
                                    "user_team": [m.name for m in self.user_team],
                                    "enemy_team": [m.name for m in self.enemy_team]}]
        self.actions: List[dict] = []   # log de decisiones (para reproducir y analizar)

    # --- construcción -------------------------------------------------------
    def _build(self, s: dict) -> Combatant:
        v = SC.validate(s)
        if not v["ok"]:
            raise ValueError("set inválido: " + "; ".join(v["errors"]))
        n = v["normalized"]
        card = S.form_card(f"{n['species']} {n['form']}".strip()) or S.form_card(n["species"])
        nature = next((x for x in SC._natures() if x["name"] == n["nature"]), None)
        stats = calc_stats(card["base_stats"], n["level"], n["ivs"], n["evs"], nature)
        moves = []
        for mname in n["moves"]:
            mv = S.move(mname)
            if not mv:
                raise ValueError(f"movimiento sin datos en el catálogo: {mname!r}")
            moves.append(mv)
        if not any(move_unsupported_reason(m) is None for m in moves):
            raise UnsupportedFeature("movimientos_de_estado", f"{card['species']} no tiene ningún movimiento que el motor pueda simular "
                                     f"({', '.join(m['name'] for m in moves)})", species=card["species"])
        return Combatant(name=card["form_name"] or card["species"], level=n["level"],
                         types=[_type_key(t) for t in card["types"] if _type_key(t)],
                         stats=stats, moves=moves)

    # --- acceso al activo ---------------------------------------------------
    @property
    def user(self) -> Combatant:
        return self.user_team[self.user_idx]

    @property
    def enemy(self) -> Combatant:
        return self.enemy_team[self.enemy_idx]

    # --- acciones legales ---------------------------------------------------
    def legal_actions(self, side: str) -> List[dict]:
        team = self.user_team if side == "user" else self.enemy_team
        idx = self.user_idx if side == "user" else self.enemy_idx
        acts = []
        act = team[idx]
        if act.alive:
            for m in supported_moves(act):
                acts.append({"kind": "move", "name": m["name"]})
        # si el activo cayó, el reemplazo es una decisión obligatoria: solo cambios legales
        for i, m in enumerate(team):
            if i != idx and m.alive:
                acts.append({"kind": "switch", "index": i})
        return acts

    def unsupported_actions(self, side: str) -> List[dict]:
        """Acciones que el motor rechaza para este lado, con el motivo (apply lanza UnsupportedFeature)."""
        team = self.user_team if side == "user" else self.enemy_team
        act = team[self.user_idx if side == "user" else self.enemy_idx]
        out = []
        if act.alive:
            for m in act.moves:
                why = move_unsupported_reason(m)
                if why:
                    out.append({"kind": "move", "name": m["name"], "reason": why})
            out.append({"kind": "item", "reason": CAPABILITIES["objetos_de_combate"]["note"]})
        return out

    def unsupported_in_sets(self) -> List[dict]:
        """Objetos equipados que el motor valida pero NO simula (el resultado no los refleja)."""
        return [{"side": side, "species": c.get("species"), "item": c["item"]}
                for side, team in self._sets.items() for c in team if (c.get("item") or "").strip()]

    @staticmethod
    def capabilities() -> Dict[str, Dict[str, Any]]:
        return copy.deepcopy(CAPABILITIES)

    # --- hooks para funciones aún sin datos: rechazan con error explícito ----
    def use_item(self, side: str, name: str):
        raise UnsupportedFeature("objetos_de_combate", f"no se puede usar {name!r}: los objetos de combate no se simulan", side=side, item=name)

    def set_status(self, side: str, status: str):
        raise UnsupportedFeature("estados", f"no se puede aplicar el estado {status!r}: los estados no se simulan", side=side, status=status)

    def set_weather(self, weather: str):
        raise UnsupportedFeature("clima", f"no se puede fijar el clima {weather!r}: el clima no se simula", weather=weather)

    def set_terrain(self, terrain: str):
        raise UnsupportedFeature("terreno", f"no se puede fijar el terreno {terrain!r}: el terreno no se simula", terrain=terrain)

    def _enemy_ai(self) -> dict:
        name, dmg, mv = _best(self.enemy, self.user)
        if self.difficulty == "facil" and self._rng.random() < DIFFICULTY["facil"]:
            ranked = sorted(supported_moves(self.enemy), key=lambda m: -expected_damage(self.enemy, self.user, m))
            if len(ranked) > 1:
                return {"kind": "move", "name": ranked[1]["name"]}
        return {"kind": "move", "name": name}

    # --- resolución de un turno ---------------------------------------------
    def _validate_action(self, side: str, act: dict) -> Optional[dict]:
        """Valida una acción sin tocar el estado. Devuelve el movimiento (kind move) o None (cambio).
        Lanza UnsupportedFeature (item, movimiento no simulable) o ValueError (acción inválida)."""
        kind = act.get("kind")
        if kind == "item":
            raise UnsupportedFeature("objetos_de_combate", f"{side} intenta usar un objeto de combate: no se simula", side=side, action=act)
        if kind not in ("move", "switch"):
            raise ValueError(f"acción desconocida para {side}: {kind!r}")
        team = self.user_team if side == "user" else self.enemy_team
        cur = self.user_idx if side == "user" else self.enemy_idx
        if kind == "switch":
            i = act.get("index")
            if not isinstance(i, int) or isinstance(i, bool) or not (0 <= i < len(team)) or i == cur or not team[i].alive:
                raise ValueError(f"cambio no válido para {side}: índice {i!r}")
            return None
        actor = team[cur]
        mv = next((m for m in actor.moves if S.norm(m["name"]) == S.norm(str(act.get("name")))), None)
        if mv is None or not actor.alive:
            raise ValueError(f"movimiento {'rival ' if side == 'enemy' else ''}no disponible: {act.get('name')!r}")
        why = move_unsupported_reason(mv)
        if why:
            raise UnsupportedFeature("movimientos_de_estado" if mv.get("category") not in ("physical", "special") else "movimientos_sin_potencia_fija",
                                     f"{mv['name']}: {why}", side=side, move=mv["name"])
        return mv

    def apply(self, user_action: dict, enemy_action: Optional[dict] = None) -> List[dict]:
        """Resuelve un turno. enemy_action None = la IA elige. Devuelve los eventos del turno.
        Una acción rechazada (inválida o no soportada) lanza excepción ANTES de cambiar el estado:
        turno, HP, activos, semilla y log quedan intactos."""
        if self.finished:
            raise RuntimeError("la batalla ya terminó")
        if not self.user.alive and self.user_action_is_forced(user_action):
            raise ValueError("el activo cayó: debes elegir un reemplazo (cambio)")
        ua = dict(user_action)
        chosen = self._validate_action("user", ua)
        if enemy_action is None:
            enemy_action = self._enemy_ai()
        if not self.enemy.alive and enemy_action.get("kind") == "move":
            # el rival reemplaza por IA: el vivo con más daño esperado contra el usuario
            alive = [i for i, m in enumerate(self.enemy_team) if m.alive]
            if alive:
                best = max(alive, key=lambda i: _best(self.enemy_team[i], self.user)[1])
                enemy_action = {"kind": "switch", "index": best}
        ea = dict(enemy_action)
        emv = self._validate_action("enemy", ea)
        # --- desde aquí la acción es válida: se puede mutar el estado ---
        self.turn += 1
        out: List[dict] = []
        best_name, best_dmg, _ = _best(self.user, self.enemy)
        if chosen is not None:
            chosen_dmg = expected_damage(self.user, self.enemy, chosen)
            precision = 100.0 if best_dmg <= 0 else min(100.0, 100.0 * chosen_dmg / best_dmg)
        else:
            chosen_dmg, precision = 0.0, None
        # 1) cambios primero (usuario, luego rival)
        if ua["kind"] == "switch":
            out += self._switch("user", ua["index"])
        if ea["kind"] == "switch":
            out += self._switch("enemy", ea["index"])
        # 2) movimientos, por velocidad del activo actual (empate: usuario)
        moves = []
        if ua["kind"] == "move":
            moves.append(("user", self.user, self.enemy, chosen))
        if ea["kind"] == "move":
            moves.append(("enemy", self.enemy, self.user, emv))
        moves.sort(key=lambda a: (-a[1].stats["spe"], 0 if a[0] == "user" else 1))
        for actor, att, dfn, mv in moves:
            if not att.alive or not dfn.alive:
                continue
            dmg = int(round(expected_damage(att, dfn, mv)))
            dfn.hp = max(0, dfn.hp - dmg)
            ev = {"type": "turn", "battle_id": self.id, "turn": self.turn, "actor": actor,
                  "move": mv["name"], "damage": dmg, "target_hp_pct": round(dfn.hp_pct, 2),
                  "ko": not dfn.alive}
            if actor == "user":
                ev.update({"precision": None if precision is None else round(precision, 2),
                           "chosen_damage": round(chosen_dmg, 2), "best_move": best_name,
                           "best_damage": round(best_dmg, 2)})
            out.append(ev)
            if not dfn.alive:
                self._after_faint(dfn, out)
            if self.finished:
                break

        self.actions.append({"turn": self.turn, "user": ua, "enemy": ea})
        if self.finished:
            out.append({"type": "battle_end", "battle_id": self.id, "winner": self.winner})
        self.events.extend(out)
        return out

    def user_action_is_forced(self, a: dict) -> bool:
        """True si la acción no es un cambio pero el activo del usuario ya cayó."""
        return a.get("kind") != "switch"

    def _switch(self, side: str, index: int, forced: bool = False) -> List[dict]:
        team = self.user_team if side == "user" else self.enemy_team
        if side == "user":
            self.user_idx = index
        else:
            self.enemy_idx = index
        ev = {"type": "switch", "battle_id": self.id, "turn": self.turn, "actor": side,
              "to": team[index].name, "forced": forced}
        return [ev]

    def _after_faint(self, fainted: Combatant, out: List[dict]):
        side_team = self.user_team if fainted in self.user_team else self.enemy_team
        if not any(m.alive for m in side_team):
            self.finished = True
            self.winner = "enemy" if side_team is self.user_team else "user"

    # --- compatibilidad con la API anterior ----------------------------------
    def step(self, user_move: Optional[str] = None) -> List[dict]:
        if user_move is None:
            raise ValueError("movimiento no disponible: None")
        return self.apply({"kind": "move", "name": user_move})

    def autoplay(self, policy: str = "best") -> List[dict]:
        emitted = []
        while not self.finished and self.turn < 200:
            legal = self.legal_actions("user")
            if not self.user.alive:
                choice = next(a for a in legal if a["kind"] == "switch")
            elif policy == "best":
                choice = {"kind": "move", "name": _best(self.user, self.enemy)[0]}
            else:
                choice = {"kind": "move", "name": supported_moves(self.user)[0]["name"]}
            emitted.extend(self.apply(choice))
        return emitted

    def clone(self) -> "Battle":
        return copy.deepcopy(self)

    def precision_report(self) -> dict:
        turns = [e for e in self.events if e.get("type") == "turn" and e.get("actor") == "user"
                 and e.get("precision") is not None]
        if not turns:
            return {"precision_media": None, "turnos": 0, "turnos_clave": []}
        media = sum(t["precision"] for t in turns) / len(turns)
        clave = [{"turno": t["turn"], "usado": t["move"], "precision": t["precision"],
                  "mejor": t["best_move"], "dano_usado": t["chosen_damage"], "dano_mejor": t["best_damage"]}
                 for t in turns if t["precision"] < 70]
        return {"precision_media": round(media, 2), "turnos": len(turns), "turnos_clave": clave}

    def log(self) -> dict:
        """Log reproducible: contratos iniciales, semilla y acciones de cada turno."""
        return {"spec": self.spec, "actions": self.actions}


def replay(log: dict) -> Battle:
    """Reconstruye la partida a partir del log (determinista)."""
    sp = log["spec"]
    b = Battle(sp["battle_id"], sp["user_team"][0], sp["enemy_team"][0], difficulty=sp["difficulty"],
               seed=sp["seed"], user_team=sp["user_team"], enemy_team=sp["enemy_team"])
    for a in log["actions"]:
        b.apply(a["user"], a["enemy"])
    return b
