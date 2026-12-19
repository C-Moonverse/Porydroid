"""
Core simulation engine for SE% / OUT% / THR% / CLEAN%.

Fase 0 improvements:
- OUT% is now desglosado into Outspeed / Outdamage / Outbulk.
- OUT% requires at least 2 of the 3 dimensions (stricter, less often 100%).
- Clear conditions documented in results.
- Basic support for damage-relevant abilities on the user side.
"""

from core.type_chart import effectiveness, normalize_type
from core.pokemon import (full_stats, approx_damage, can_ohko, can_2hko, item_mults, ability_mults,
                     defensive_type_modifier, offensive_ability_modifiers, incoming_damage_modifiers,
                     ability_key)
from battle_engine import Fighter, emulate_vs_trainer_team, best_move, calc_hit_damage
from core.data_loader import DataLoader


def cobertura_efectiva(config):
    """Cobertura ofensiva de un miembro. Si el usuario no eligió cobertura,
    se derivan los tipos de sus movimientos de daño (datos TREGuia), que es lo
    que mide el SE%. Sin esto, un miembro sin cobertura elegida da SE 0%."""
    from core.type_chart import normalize_type
    elegida = [normalize_type(t) for t in (config.get("coverage") or []) if t]
    if elegida:
        return elegida
    movs = [m for m in (config.get("moves") or []) if m]
    if not movs:
        return []
    try:
        from core import tre_store as _S
        tipos = _S.coverage_types(movs)
    except Exception:
        return []
    return [normalize_type(t) for t in tipos if t]


class Simulator:
    def __init__(self, loader: DataLoader = None):
        self.loader = loader or DataLoader()

    def _enemy_stats(self, mon, level_fallback=50):
        """Build approx final stats for an enemy from battle JSON entry."""
        name = mon.get("name", "")
        dex = self.loader.get_pokemon(name)
        level = mon.get("level") or level_fallback
        nature = mon.get("nature", "Seria")
        item = mon.get("item")
        ivs = mon.get("ivs", "31/31")
        evs = mon.get("evs", "0")
        ability = mon.get("ability")

        if dex:
            base = {
                "h": dex.get("h", 50),
                "a": dex.get("a", 50),
                "d": dex.get("d", 50),
                "sa": dex.get("sa", 50),
                "sd": dex.get("sd", 50),
                "s": dex.get("s", 50),
            }
            t1 = normalize_type(dex.get("t1"))
            t2 = normalize_type(dex.get("t2"))
        else:
            base = {"h": 80, "a": 80, "d": 80, "sa": 80, "sd": 80, "s": 80}
            t1, t2 = "Normal", None

        stats = full_stats(base, level, nature, evs, ivs, item, ability)
        return {
            "name": name,
            "level": level,
            "stats": stats,
            "t1": t1,
            "t2": t2,
            "item": item,
            "ability": ability,
        }

    def _user_stats(self, base, level, nature, evs, ivs, item, ability=None):
        return full_stats(base, level, nature, evs, ivs, item, ability)

    def evaluate_matchup(self, user, enemy, coverage_types, user_level):
        """
        Return dict with flags and breakdown:
        se, out (bool), outspeed, outdamage, outbulk,
        thr, clean, best_eff, dmg, ...
        """
        u_stats = user["stats"]
        e_stats = enemy["stats"]
        u_t1, u_t2 = user["t1"], user["t2"]
        e_t1, e_t2 = enemy["t1"], enemy["t2"]
        user_ability = user.get("ability")
        ab_mults = ability_mults(user_ability)

        # --- SE% / daño: mejor cobertura considerando inmunidades del rival ---
        enemy_ability = enemy.get("ability")
        best_eff = 0.0
        best_type = None
        best_eff_raw = 0.0
        for ct in coverage_types:
            if not ct:
                continue
            eff = effectiveness(ct, e_t1, e_t2)
            # Pseudo-inmunidad (Levitate, Flash Fire, Absorbes...)
            imm = defensive_type_modifier(enemy_ability, ct)
            if imm <= 0:
                eff = 0.0
            # Wonder Guard: solo deja pasar SE
            if enemy_ability and "wonder guard" in ability_key(enemy_ability):
                if eff < 2.0:
                    eff = 0.0
            if eff > best_eff:
                best_eff = eff
                best_type = ct
                best_eff_raw = effectiveness(ct, e_t1, e_t2)
        is_se = best_eff >= 2.0

        # --- Damage estimate (Outdamage + CLEAN) ---
        use_phys = u_stats["a"] >= u_stats["sa"]
        atk_stat = u_stats["a"] if use_phys else u_stats["sa"]
        def_stat = e_stats["d"] if use_phys else e_stats["sd"]
        power = 90
        stab = 1.5 if best_type and best_type in (u_t1, u_t2) else 1.0
        off = offensive_ability_modifiers(user_ability, best_type, best_eff if best_eff > 0 else 0.0, power)
        if off.get("stab_override") and best_type in (u_t1, u_t2):
            stab = float(off["stab_override"])
        type_eff = float(off["type_eff"])
        # Resistencias del defensor (Solid Rock, Multiscale...)
        type_eff *= incoming_damage_modifiers(enemy_ability, type_eff, attacker_at_full_hp=True)
        # Thick Fat vs Fire/Ice
        if enemy_ability and "thick fat" in ability_key(enemy_ability) and best_type in ("Fire", "Ice"):
            type_eff *= 0.5
        dmg = approx_damage(
            user_level, atk_stat, def_stat, off["power"], stab,
            type_eff, ability_boost=off["ability_boost"],
        )

        # Enemy damage vs us
        e_use_phys = e_stats["a"] >= e_stats["sa"]
        e_atk = e_stats["a"] if e_use_phys else e_stats["sa"]
        u_def = u_stats["d"] if e_use_phys else u_stats["sd"]
        e_best_eff = 0.0
        e_best_type = None
        for et in (e_t1, e_t2):
            if not et:
                continue
            eff = effectiveness(et, u_t1, u_t2)
            imm = defensive_type_modifier(user_ability, et)
            if imm <= 0:
                eff = 0.0
            if user_ability and "wonder guard" in ability_key(user_ability) and eff < 2.0:
                eff = 0.0
            if eff > e_best_eff:
                e_best_eff = eff
                e_best_type = et
        if e_best_eff <= 0:
            e_best_eff = 0.0
        else:
            e_best_eff *= incoming_damage_modifiers(user_ability, e_best_eff, True)
            if user_ability and "thick fat" in ability_key(user_ability) and e_best_type in ("Fire", "Ice"):
                e_best_eff *= 0.5
        e_dmg = approx_damage(
            enemy.get("level", user_level), e_atk, u_def, 90, 1.5,
            e_best_eff if e_best_eff > 0 else 0.0,
        )

        # --- OUT dimensions (strict) ---
        outspeed = u_stats["s"] > e_stats["s"]

        # Outdamage requires real KO pressure (≥50% or 2HKO)
        can_1 = can_ohko(dmg, e_stats["h"])
        can_2 = can_2hko(dmg, e_stats["h"])
        significant = dmg >= e_stats["h"] * 0.50
        outdamage = can_2 or significant
        if ab_mults.get("truant"):
            outdamage = can_1 or (dmg * 2 >= e_stats["h"] * 0.6)

        # Outbulk: survive at least one hit AND have bulk advantage
        survives = e_dmg < u_stats["h"]
        u_phys_bulk = u_stats["h"] * u_stats["d"]
        u_spec_bulk = u_stats["h"] * u_stats["sd"]
        e_phys_bulk = e_stats["h"] * e_stats["d"]
        e_spec_bulk = e_stats["h"] * e_stats["sd"]
        bulk_adv = (u_phys_bulk > e_phys_bulk * 1.1) or (u_spec_bulk > e_spec_bulk * 1.1)
        outbulk = survives and bulk_adv

        dimensions = sum([outspeed, outdamage, outbulk])
        is_out = dimensions >= 2

        # --- THR% : enemy can actually pressure / KO us ---
        enemy_se = e_best_eff >= 2.0
        enemy_fast = e_stats["s"] > u_stats["s"]
        enemy_2hko = e_dmg * 2 >= u_stats["h"]
        enemy_ohko = e_dmg >= u_stats["h"]
        is_threat = enemy_ohko or (enemy_se and enemy_2hko) or (enemy_fast and enemy_2hko)

        # --- CLEAN% ---
        is_clean = is_se and (can_1 or (outspeed and can_2))

        return {
            "se": is_se,
            "out": is_out,
            "outspeed": outspeed,
            "outdamage": outdamage,
            "outbulk": outbulk,
            "thr": is_threat,
            "clean": is_clean,
            "best_eff": best_eff,
            "dmg": dmg,
            "e_dmg": e_dmg,
            "enemy_hp": e_stats["h"],
            "dimensions": dimensions,
        }



    def _team_hardcore_offset(self, team_raw) -> int:
        """1 o 2 niveles por debajo del rival según dureza del equipo."""
        if not team_raw:
            return 1
        levels = [int(m.get("level") or 50) for m in team_raw]
        mx = max(levels)
        avg = sum(levels) / len(levels)
        # Hardcore: niveles altos, o varios legendarios / megas
        hard_names = 0
        for m in team_raw:
            n = (m.get("name") or "").lower()
            if any(x in n for x in ("mega", "legend", "mewtwo", "rayquaza", "kyogre",
                                    "groudon", "dialga", "palkia", "giratina", "arceus",
                                    "deoxys", "zygarde", "necrozma")):
                hard_names += 1
        if mx >= 90 or avg >= 78 or hard_names >= 2:
            return 2
        if mx >= 70 or avg >= 60 or hard_names >= 1:
            return 2 if mx >= 80 else 1
        return 1

    def run(self, user_config, season=None, progress_cb=None):
        """
        Simulación por EQUIPOS de entrenador (no 1v1 aislado).

        El mon analizado se enfrenta a cada equipo hard en orden de slot.
        HP, Banda Focus, Robustez y curas (Restos/Campana) persisten dentro
        del mismo equipo rival.

        progress_cb(current, total, message) opcional.
        """
        name = user_config["name"]
        dex = self.loader.get_pokemon(name)
        if not dex:
            return {"error": f"No se encontró {name} en la dex"}

        level = user_config.get("level", 50)
        nature = user_config.get("nature", "Seria")
        evs = user_config.get("evs") or {}
        ivs = user_config.get("ivs", 31)
        item = user_config.get("item")
        ability = user_config.get("ability")
        coverage = cobertura_efectiva(user_config)

        base = {k: dex.get(k, 50) for k in ("h", "a", "d", "sa", "sd", "s")}
        u_stats = self._user_stats(base, level, nature, evs, ivs, item, ability)
        u_t1 = normalize_type(dex.get("t1"))
        u_t2 = normalize_type(dex.get("t2"))

        battles = self.loader.get_battles(season)
        total_battles = len(battles) or 1
        if progress_cb:
            progress_cb(0, total_battles, "inicio")

        # Agregados estilo métricas (sobre mons enfrentados en contexto de equipo)
        mons_faced = 0
        se_count = out_count = clean_count = thr_count = 0
        outspeed_count = outdamage_count = outbulk_count = 0
        teams_cleared = 0
        teams_total = 0
        top_threats = []
        sash_procs = 0
        sample_team_logs = []

        for bi, battle in enumerate(battles):
            team_raw = battle.get("team") or []
            if not team_raw:
                continue
            teams_total += 1
            # Nivel del usuario
            if season is None:
                # Modo TODAS: SIEMPRE escala al equipo rival (1-2 por debajo).
                # Se ignora el nivel del formulario.
                e_levels = [int(m.get("level") or 50) for m in team_raw]
                rival_top = max(e_levels) if e_levels else 50
                offset = self._team_hardcore_offset(team_raw)
                user_level = max(1, min(100, int(rival_top) - int(offset)))
                u_stats_team = self._user_stats(base, user_level, nature, evs, ivs, item, ability)
            else:
                user_level = int(level or 50)
                u_stats_team = u_stats

            user = Fighter(
                name=name, level=user_level, stats=dict(u_stats_team),
                t1=u_t1, t2=u_t2, ability=ability, item=item,
                coverage=list(coverage),
            )
            enemies = []
            for mon in team_raw:
                e = self._enemy_stats(mon, level_fallback=user_level)
                enemies.append(Fighter(
                    name=e["name"], level=e.get("level", user_level),
                    stats=dict(e["stats"]), t1=e.get("t1"), t2=e.get("t2"),
                    ability=e.get("ability") or mon.get("ability"),
                    item=e.get("item") or mon.get("item"),
                    coverage=[x for x in (e.get("t1"), e.get("t2")) if x],
                ))

            result = emulate_vs_trainer_team(user, enemies)
            if result["cleared"]:
                teams_cleared += 1

            # Por cada rival del equipo: métricas de matchup + estado tras la pelea
            hp_before = user.max_hp
            # Re-simular resumen por mon desde mon_results
            for mr, enemy in zip(result["mon_results"], enemies):
                mons_faced += 1
                # Type SE opportunity (cobertura)
                mt, eff, special = best_move(
                    Fighter(name, level, u_stats, u_t1, u_t2, ability, item, coverage),
                    enemy,
                )
                is_se = eff >= 2.0
                if is_se:
                    se_count += 1

                # Dimensiones con stats frescas (referencia) + resultado real del duelo
                outspeed = u_stats_team["s"] > enemy.stats["s"]
                dmg = calc_hit_damage(
                    Fighter(name, user_level, u_stats_team, u_t1, u_t2, ability, item, coverage),
                    enemy, mt, eff, special,
                )
                outdamage = dmg * 2 >= enemy.max_hp or dmg >= enemy.max_hp * 0.5
                survived = mr["user_hp_after"] > 0
                outbulk = survived and (u_stats_team["h"] * max(u_stats_team["d"], u_stats_team["sd"]) >=
                                       enemy.stats["h"] * max(enemy.stats["d"], enemy.stats["sd"]) * 0.9)
                dims = sum([outspeed, outdamage, outbulk])
                is_out = dims >= 2 or mr["enemy_fainted"]
                is_clean = is_se and mr["enemy_fainted"] and mr["user_hp_pct_after"] >= 40
                # amenaza: el mon hizo daño serio o tumbo al usuario en ese slot
                is_thr = (not mr["enemy_fainted"] and mr["user_hp_pct_after"] < 50) or (
                    "ko_by_" + enemy.name in str(mr.get("events"))
                )
                # mejor: si el usuario perdió mucho HP en este slot
                # comparar con HP del slot anterior
                if mons_faced == 1:
                    prev_pct = 100.0
                else:
                    prev_pct = 100.0
                # use events
                if any(x in mr.get("events", []) for x in ("banda_focus", "robustez")):
                    sash_procs += 1
                    is_thr = True

                if not mr["enemy_fainted"]:
                    is_thr = True
                    top_threats.append({
                        "enemy": enemy.name,
                        "level": enemy.level,
                        "best_eff": eff,
                        "dmg": dmg,
                        "user_hp_after": mr["user_hp_pct_after"],
                    })

                if outspeed:
                    outspeed_count += 1
                if outdamage:
                    outdamage_count += 1
                if outbulk:
                    outbulk_count += 1
                if is_out:
                    out_count += 1
                if is_clean:
                    clean_count += 1
                if is_thr:
                    thr_count += 1

            if bi < 3:
                sample_team_logs.append({
                    "trainer": battle.get("trainer") or battle.get("location") or f"Batalla {bi+1}",
                    "cleared": result["cleared"],
                    "ko_count": result["ko_count"],
                    "user_hp_pct": result["user_hp_pct"],
                    "mons": result["mon_results"][:6],
                })

            if progress_cb:
                progress_cb(bi + 1, total_battles, battle.get("trainer") or enemies[0].name)

        total = max(1, mons_faced)

        def pct(n):
            return round(100.0 * n / total, 1)

        top_threats = sorted(top_threats, key=lambda x: (x["user_hp_after"], -x["dmg"]))[:10]

        return {
            "pokemon": name,
            "level": None if season is None else level,
            "level_display": "Escalado (por rival)" if season is None else level,
            "season": season if season is not None else "ALL",
            "nature": nature,
            "item": item,
            "ability": ability,
            "coverage": coverage,
            "user_stats": u_stats,
            "total_enemies": total,
            "total_teams": teams_total,
            "teams_cleared": teams_cleared,
            "teams_cleared_pct": round(100.0 * teams_cleared / max(1, teams_total), 1),
            "SE%": pct(se_count),
            "OUT%": pct(out_count),
            "CLEAN%": pct(clean_count),
            "THR%": pct(thr_count),
            "OUT_breakdown": {
                "outspeed": pct(outspeed_count),
                "outdamage": pct(outdamage_count),
                "outbulk": pct(outbulk_count),
            },
            "sash_or_sturdy_procs": sash_procs,
            "top_threats": [
                {"enemy": t["enemy"], "level": t["level"], "best_eff": t["best_eff"],
                 "dmg": t["dmg"]} for t in top_threats
            ],
            "sample_team_battles": sample_team_logs,
            "mode": "team_emulation",
            "level_mode": "scaled_per_team" if season is None else "fixed",
            "criteria_note": (
                "Simulación por equipos: el mon se enfrenta al equipo del entrenador en orden. "
                "HP, Banda Focus, Robustez, Restos y Campana Concha persisten en el mismo equipo. "
                "SE/OUT/CLEAN/THR se agregan sobre cada rival enfrentado en ese contexto."
            ),
        }
