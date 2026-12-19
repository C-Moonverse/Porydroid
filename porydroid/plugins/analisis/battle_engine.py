"""
Motor de combate secuencial (v0.6.4).

Emula enfrentamientos contra EQUIPOS de entrenador, no 1v1 aislados:
- El mon analizado entra al equipo rival en orden.
- El HP, Banda Focus, Robustez y Multiescamas persisten entre rivales del mismo equipo.
- Tras un KO o entre turnos se aplican Restos / Campana Concha cuando corresponde.

Es una aproximación por turnos (no Showdown completo), orientada a TRE hard.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from core.type_chart import effectiveness, normalize_type
from core.pokemon import (
    approx_damage, ability_mults, ability_key, item_mults,
    defensive_type_modifier, offensive_ability_modifiers, incoming_damage_modifiers,
)


def _item_key(name: Optional[str]) -> str:
    return str(name or "").lower().strip()


def is_focus_sash(item: Optional[str]) -> bool:
    k = _item_key(item)
    return "focus sash" in k or "banda focus" in k or k == "focus"


def is_leftovers(item: Optional[str]) -> bool:
    k = _item_key(item)
    return "leftovers" in k or "restos" in k


def is_shell_bell(item: Optional[str]) -> bool:
    k = _item_key(item)
    return "shell bell" in k or "campana concha" in k or "campana" in k


def is_life_orb(item: Optional[str]) -> bool:
    k = _item_key(item)
    return "life orb" in k or "vidasfera" in k or "vida esfera" in k


# ---------------------------------------------------------------------------
# Clima y terreno (estado de campo por combate de entrenador)
# ---------------------------------------------------------------------------
WEATHER_SUN = "sun"
WEATHER_RAIN = "rain"
WEATHER_SAND = "sand"
WEATHER_SNOW = "snow"
TERRAIN_ELECTRIC = "electric"
TERRAIN_GRASSY = "grassy"
TERRAIN_PSYCHIC = "psychic"
TERRAIN_MISTY = "misty"

ABILITY_SETS_WEATHER = {
    "drizzle": WEATHER_RAIN,
    "drought": WEATHER_SUN,
    "sand stream": WEATHER_SAND,
    "sandspit": WEATHER_SAND,
    "snow warning": WEATHER_SNOW,
    "orichalcum pulse": WEATHER_SUN,
    "hadron engine": TERRAIN_ELECTRIC,  # handled as terrain below
}

ABILITY_SETS_TERRAIN = {
    "electric surge": TERRAIN_ELECTRIC,
    "grassy surge": TERRAIN_GRASSY,
    "psychic surge": TERRAIN_PSYCHIC,
    "misty surge": TERRAIN_MISTY,
    "hadron engine": TERRAIN_ELECTRIC,
}


@dataclass
class FieldState:
    weather: Optional[str] = None
    terrain: Optional[str] = None

    def apply_setter_ability(self, ability: Optional[str]) -> List[str]:
        events = []
        ab = ability_key(ability)
        if not ab:
            return events
        for key, w in ABILITY_SETS_WEATHER.items():
            if key in ab and key != "hadron engine":
                self.weather = w
                events.append(f"clima:{w}")
        for key, t in ABILITY_SETS_TERRAIN.items():
            if key in ab:
                self.terrain = t
                events.append(f"terreno:{t}")
        return events


def weather_move_mult(weather: Optional[str], move_type: Optional[str]) -> float:
    if not weather or not move_type:
        return 1.0
    if weather == WEATHER_SUN:
        if move_type == "Fire":
            return 1.5
        if move_type == "Water":
            return 0.5
    if weather == WEATHER_RAIN:
        if move_type == "Water":
            return 1.5
        if move_type == "Fire":
            return 0.5
    return 1.0


def terrain_move_mult(terrain: Optional[str], move_type: Optional[str], grounded: bool = True) -> float:
    if not terrain or not move_type or not grounded:
        return 1.0
    if terrain == TERRAIN_ELECTRIC and move_type == "Electric":
        return 1.3
    if terrain == TERRAIN_GRASSY and move_type == "Grass":
        return 1.3
    if terrain == TERRAIN_PSYCHIC and move_type == "Psychic":
        return 1.3
    if terrain == TERRAIN_MISTY and move_type == "Dragon":
        return 0.5
    return 1.0


def weather_spe_mult(weather: Optional[str], ability: Optional[str]) -> float:
    ab = ability_key(ability)
    if not weather or not ab:
        return 1.0
    if weather == WEATHER_RAIN and "swift swim" in ab:
        return 2.0
    if weather == WEATHER_SUN and "chlorophyll" in ab:
        return 2.0
    if weather == WEATHER_SAND and "sand rush" in ab:
        return 2.0
    if weather == WEATHER_SNOW and "slush rush" in ab:
        return 2.0
    return 1.0


def weather_spa_mult(weather: Optional[str], ability: Optional[str]) -> float:
    """Solar Power en sol."""
    ab = ability_key(ability)
    if weather == WEATHER_SUN and ab and "solar power" in ab:
        return 1.5
    return 1.0


def is_grounded(fighter: "Fighter") -> bool:
    if fighter.t1 == "Flying" or fighter.t2 == "Flying":
        return False
    if "levitate" in ability_key(fighter.ability):
        return False
    return True



@dataclass
class Fighter:
    name: str
    level: int
    stats: Dict[str, int]
    t1: Optional[str]
    t2: Optional[str]
    ability: Optional[str] = None
    item: Optional[str] = None
    coverage: List[str] = field(default_factory=list)
    # estado mutable
    hp: int = 0
    max_hp: int = 0
    sash_used: bool = False
    sturdy_used: bool = False
    atk_stages: int = 0  # -1 intimidate etc (aprox ×2/3 por stage negativo ofensivo)
    spe_stages: int = 0

    def __post_init__(self):
        self.max_hp = int(self.stats.get("h") or 1)
        self.hp = self.max_hp

    @property
    def hp_pct(self) -> float:
        return 100.0 * self.hp / max(1, self.max_hp)

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def reset_full(self):
        self.hp = self.max_hp
        self.sash_used = False
        self.sturdy_used = False
        self.atk_stages = 0
        self.spe_stages = 0

    def stage_mult(self, stages: int) -> float:
        # gen3+ simplified
        if stages >= 0:
            return (2 + stages) / 2
        return 2 / (2 - stages)

    def effective_atk(self, special: bool) -> float:
        base = self.stats["sa"] if special else self.stats["a"]
        return base * self.stage_mult(self.atk_stages)

    def effective_spe(self) -> float:
        return self.stats["s"] * self.stage_mult(self.spe_stages)


def best_move(attacker: Fighter, defender: Fighter) -> Tuple[str, float, bool]:
    """Elige mejor tipo de cobertura / STAB. Devuelve (tipo, eff, is_special_guess)."""
    types = list(attacker.coverage) if attacker.coverage else []
    if attacker.t1:
        types.append(attacker.t1)
    if attacker.t2:
        types.append(attacker.t2)
    # dedupe
    seen = []
    for t in types:
        t = normalize_type(t) or t
        if t and t not in seen:
            seen.append(t)
    if not seen:
        seen = ["Normal"]

    best_t, best_e = seen[0], -1.0
    for t in seen:
        eff = effectiveness(t, defender.t1, defender.t2)
        imm = defensive_type_modifier(defender.ability, t)
        if imm <= 0:
            eff = 0.0
        if defender.ability and "wonder guard" in ability_key(defender.ability):
            if eff < 2.0:
                eff = 0.0
        if eff > best_e:
            best_e, best_t = eff, t

    # Guess special: if SpA higher and type is typically special-ish
    special_types = {"Fire", "Water", "Electric", "Grass", "Ice", "Psychic", "Dragon", "Dark", "Fairy"}
    use_spec = attacker.stats["sa"] > attacker.stats["a"] and best_t in special_types
    if attacker.stats["sa"] >= attacker.stats["a"] * 1.15:
        use_spec = True
    if attacker.stats["a"] >= attacker.stats["sa"] * 1.15:
        use_spec = False
    return best_t, max(0.0, best_e), use_spec


def calc_hit_damage(attacker: Fighter, defender: Fighter, move_type: str, eff: float,
                    special: bool, power: int = 90, field: Optional[FieldState] = None) -> int:
    field = field or FieldState()
    atk = attacker.effective_atk(special)
    # Solar Power
    if special:
        atk *= weather_spa_mult(field.weather, attacker.ability)
    defense = defender.stats["sd"] if special else defender.stats["d"]
    # Arena: Rock receives 1.5 SpD (approx on defender Rock types)
    if field.weather == WEATHER_SAND and not special:
        pass
    if field.weather == WEATHER_SAND and special:
        if defender.t1 == "Rock" or defender.t2 == "Rock":
            defense = int(defense * 1.5)
    stab = 1.5 if move_type in (attacker.t1, attacker.t2) else 1.0
    off = offensive_ability_modifiers(attacker.ability, move_type, eff, power)
    if off.get("stab_override") and move_type in (attacker.t1, attacker.t2):
        stab = float(off["stab_override"])
    type_eff = float(off["type_eff"])
    full = defender.hp >= defender.max_hp
    type_eff *= incoming_damage_modifiers(defender.ability, type_eff, attacker_at_full_hp=full)
    if defender.ability and "thick fat" in ability_key(defender.ability) and move_type in ("Fire", "Ice"):
        type_eff *= 0.5

    item_boost = 1.0
    if is_life_orb(attacker.item):
        item_boost *= 1.3

    # Clima / terreno sobre el tipo del movimiento
    w_mult = weather_move_mult(field.weather, move_type)
    t_mult = terrain_move_mult(field.terrain, move_type, grounded=is_grounded(attacker))
    ability_boost = float(off["ability_boost"]) * w_mult * t_mult

    dmg = approx_damage(
        attacker.level, atk, defense, off["power"], stab, type_eff,
        item_boost=item_boost, ability_boost=ability_boost,
    )
    return max(0, dmg)


def apply_damage_to(defender: Fighter, dmg: int) -> Dict[str, Any]:
    """Aplica daño con Robustez / Banda Focus. Devuelve eventos."""
    events = []
    if dmg <= 0 or not defender.alive:
        return {"dmg": 0, "events": events, "ko": False}

    ab = ability_key(defender.ability)
    # Sturdy / Focus Sash: survive at 1 HP from full HP lethal hit, once
    lethal = dmg >= defender.hp
    at_full = defender.hp >= defender.max_hp

    if lethal and at_full:
        if is_focus_sash(defender.item) and not defender.sash_used:
            defender.hp = 1
            defender.sash_used = True
            events.append("banda_focus")
            return {"dmg": dmg, "events": events, "ko": False}
        if "sturdy" in ab and not defender.sturdy_used:
            defender.hp = 1
            defender.sturdy_used = True
            events.append("robustez")
            return {"dmg": dmg, "events": events, "ko": False}

    defender.hp = max(0, defender.hp - dmg)
    if defender.hp <= 0:
        events.append("ko")
        return {"dmg": dmg, "events": events, "ko": True}
    return {"dmg": dmg, "events": events, "ko": False}


def end_of_turn_recovery(fighter: Fighter) -> int:
    """Restos etc. Devuelve HP curado."""
    if not fighter.alive:
        return 0
    healed = 0
    if is_leftovers(fighter.item):
        healed = max(1, fighter.max_hp // 16)
        fighter.hp = min(fighter.max_hp, fighter.hp + healed)
    return healed


def on_deal_damage_heal(attacker: Fighter, dmg: int) -> int:
    """Campana Concha: cura ~1/8 del daño infligido."""
    if not attacker.alive or dmg <= 0:
        return 0
    if is_shell_bell(attacker.item):
        healed = max(1, dmg // 8)
        attacker.hp = min(attacker.max_hp, attacker.hp + healed)
        return healed
    if is_life_orb(attacker.item):
        # residual 10% max HP
        recoil = max(1, attacker.max_hp // 10)
        attacker.hp = max(0, attacker.hp - recoil)
        return -recoil
    return 0


def on_switch_in(fighter: Fighter, opponent: Fighter) -> List[str]:
    """Intimidate y similares al 'entrar' contra un rival nuevo."""
    events = []
    ab = ability_key(fighter.ability)
    if "intimidate" in ab:
        opponent.atk_stages = max(-6, opponent.atk_stages - 1)
        events.append("intimidacion")
    return events


def duel_until_ko(a: Fighter, b: Fighter, max_turns: int = 12,
                  field: Optional[FieldState] = None) -> Dict[str, Any]:
    """
    Combate por turnos entre A (usuario) y B (rival).
    field = clima/terreno del combate de entrenador (persiste entre slots).
    """
    field = field or FieldState()
    log = []
    log += on_switch_in(a, b)
    log += on_switch_in(b, a)
    # Setters de clima/terreno al entrar
    log += field.apply_setter_ability(a.ability)
    log += field.apply_setter_ability(b.ability)

    turn = 0
    for turn in range(1, max_turns + 1):
        if not a.alive or not b.alive:
            break
        a_spe = a.effective_spe() * weather_spe_mult(field.weather, a.ability)
        b_spe = b.effective_spe() * weather_spe_mult(field.weather, b.ability)
        a_first = a_spe >= b_spe
        order = [(a, b), (b, a)] if a_first else [(b, a), (a, b)]
        for atk, dfn in order:
            if not atk.alive or not dfn.alive:
                continue
            mt, eff, special = best_move(atk, dfn)
            dmg = calc_hit_damage(atk, dfn, mt, eff, special, field=field)
            res = apply_damage_to(dfn, dmg)
            on_deal_damage_heal(atk, res["dmg"] if not res.get("ko") else dmg)
            if res.get("events"):
                log.extend(res["events"])
            if not dfn.alive:
                log.append(f"ko_by_{atk.name}")
                break
        end_of_turn_recovery(a)
        end_of_turn_recovery(b)
        # Grassy terrain mild heal
        if field.terrain == TERRAIN_GRASSY:
            for f in (a, b):
                if f.alive and is_grounded(f):
                    heal = max(1, f.max_hp // 16)
                    f.hp = min(f.max_hp, f.hp + heal)

    return {
        "user_hp": a.hp,
        "user_hp_pct": a.hp_pct,
        "enemy_hp": b.hp,
        "enemy_fainted": not b.alive,
        "user_fainted": not a.alive,
        "events": log,
        "turns": turn,
        "weather": field.weather,
        "terrain": field.terrain,
    }


def emulate_vs_trainer_team(user: Fighter, enemies: List[Fighter]) -> Dict[str, Any]:
    """
    El usuario se enfrenta al equipo enemigo EN ORDEN.
    HP y sash/sturdy persisten. Clima/terreno persisten en el mismo equipo.
    """
    ko_count = 0
    mon_results = []
    field = FieldState()

    for i, enemy in enumerate(enemies):
        if not user.alive:
            break
        enemy.reset_full()
        duel = duel_until_ko(user, enemy, field=field)
        mon_results.append({
            "enemy": enemy.name,
            "level": enemy.level,
            "enemy_fainted": duel["enemy_fainted"],
            "user_hp_after": user.hp,
            "user_hp_pct_after": round(user.hp_pct, 1),
            "events": duel["events"],
        })
        if duel["enemy_fainted"]:
            ko_count += 1
        if not user.alive:
            cleared = False
            break
    else:
        # completed loop
        cleared = user.alive and ko_count >= len(enemies)

    return {
        "cleared": bool(user.alive and ko_count == len(enemies)),
        "ko_count": ko_count,
        "team_size": len(enemies),
        "user_survived": user.alive,
        "user_hp": user.hp,
        "user_hp_pct": round(user.hp_pct, 1),
        "mon_results": mon_results,
    }


# ---------------------------------------------------------------------------
# 6v6 con Battle AI (switches) — v0.8
# ---------------------------------------------------------------------------

def emulate_6v6(user_team: List[Fighter], enemy_team: List[Fighter],
                max_turns: int = 40, use_ai: bool = True) -> Dict[str, Any]:
    """
    Combate 6v6 simplificado:
    - Un activo por lado.
    - AI decide atacar o cambiar (ambos lados si use_ai).
    - Campo (clima/terreno) persiste.
    """
    from battle_ai import choose_action, pick_lead, action_score

    # clones de estado
    users = user_team
    foes = enemy_team
    for m in users + foes:
        m.reset_full()

    field = FieldState()
    u_idx = pick_lead(users, foes[0] if foes else None)
    e_idx = pick_lead(foes, users[0] if users else None)
    log = []
    switches_u = switches_e = 0
    turn = 0

    def alive_bench(team, active_i):
        return [(i, m) for i, m in enumerate(team) if i != active_i and m.alive]

    def force_next(team, active_i):
        for i, m in enumerate(team):
            if i != active_i and m.alive:
                return i
        return None

    while turn < max_turns:
        turn += 1
        if not any(m.alive for m in users) or not any(m.alive for m in foes):
            break
        if not users[u_idx].alive:
            nxt = force_next(users, u_idx)
            if nxt is None:
                break
            u_idx = nxt
            log.append(f"user_force_switch:{users[u_idx].name}")
        if not foes[e_idx].alive:
            nxt = force_next(foes, e_idx)
            if nxt is None:
                break
            e_idx = nxt
            log.append(f"enemy_force_switch:{foes[e_idx].name}")

        u_active = users[u_idx]
        e_active = foes[e_idx]

        # Decisiones
        u_bench = [m for i, m in alive_bench(users, u_idx)]
        e_bench = [m for i, m in alive_bench(foes, e_idx)]
        # map bench list back to indices
        u_bench_idx = [i for i, m in alive_bench(users, u_idx)]
        e_bench_idx = [i for i, m in alive_bench(foes, e_idx)]

        if use_ai:
            u_dec = choose_action(u_active, e_active, u_bench, field)
            e_dec = choose_action(e_active, u_active, e_bench, field)
        else:
            u_dec = {"action": "attack", **action_score(u_active, e_active, field)}
            e_dec = {"action": "attack", **action_score(e_active, u_active, field)}

        # Switches ocurren antes del ataque (prioridad de cambio)
        if u_dec.get("action") == "switch":
            bi = u_dec.get("bench_index", 0)
            if bi < len(u_bench_idx):
                u_idx = u_bench_idx[bi]
                switches_u += 1
                u_active = users[u_idx]
                log += field.apply_setter_ability(u_active.ability)
                log.append(f"user_switch:{u_active.name}({u_dec.get('reason','')})")

        if e_dec.get("action") == "switch":
            bi = e_dec.get("bench_index", 0)
            if bi < len(e_bench_idx):
                e_idx = e_bench_idx[bi]
                switches_e += 1
                e_active = foes[e_idx]
                log += field.apply_setter_ability(e_active.ability)
                log.append(f"enemy_switch:{e_active.name}({e_dec.get('reason','')})")

        # Tras posibles switches, recalcular ataques
        if use_ai:
            u_act = action_score(u_active, e_active, field)
            e_act = action_score(e_active, u_active, field)
        else:
            u_act = action_score(u_active, e_active, field)
            e_act = action_score(e_active, u_active, field)

        # Orden por Spe (con clima)
        from battle_engine import weather_spe_mult
        u_spe = u_active.effective_spe() * weather_spe_mult(field.weather, u_active.ability)
        e_spe = e_active.effective_spe() * weather_spe_mult(field.weather, e_active.ability)

        order = [("user", u_active, e_active, u_act), ("enemy", e_active, u_active, e_act)]
        if e_spe > u_spe:
            order = list(reversed(order))

        for side, atk, dfn, act in order:
            if not atk.alive or not dfn.alive:
                continue
            # Si este lado decidió switch este turno ya cambió; aún puede atacar
            mt = act.get("move_type") or "Normal"
            eff = act.get("eff", 1.0)
            special = act.get("special", False)
            dmg = calc_hit_damage(atk, dfn, mt, eff, special, field=field)
            res = apply_damage_to(dfn, dmg)
            on_deal_damage_heal(atk, dmg)
            if res.get("events"):
                log.extend([f"{side}:{ev}" for ev in res["events"]])
            if not dfn.alive:
                log.append(f"ko:{dfn.name}:by:{atk.name}")

        end_of_turn_recovery(u_active)
        end_of_turn_recovery(e_active)
        if field.terrain == TERRAIN_GRASSY:
            for f in (u_active, e_active):
                if f.alive and is_grounded(f):
                    f.hp = min(f.max_hp, f.hp + max(1, f.max_hp // 16))

    user_alive = sum(1 for m in users if m.alive)
    enemy_alive = sum(1 for m in foes if m.alive)
    return {
        "user_wins": user_alive > 0 and enemy_alive == 0,
        "enemy_wins": enemy_alive > 0 and user_alive == 0,
        "draw": user_alive > 0 and enemy_alive > 0,
        "user_alive": user_alive,
        "enemy_alive": enemy_alive,
        "turns": turn,
        "switches_user": switches_u,
        "switches_enemy": switches_e,
        "log": log[-40:],
        "weather": field.weather,
        "terrain": field.terrain,
    }
