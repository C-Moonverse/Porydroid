"""
Team Builder – evaluación de equipos (v0.6 – Team Builder real).

No promedia 6 análisis: cobertura de equipo, residuales, roles,
speed tiers, habilidades de equipo y score global con fortalezas/debilidades.
"""

from collections import defaultdict
from core.type_chart import effectiveness, normalize_type, TYPES
from core.pokemon import full_stats
from simulator import Simulator
from simulator import cobertura_efectiva  # noqa: E402
from cobertura_equipo import team_coverage_gaps, recommend_coverage
from roles_tre import role_of as best_role_for_mon
from battle_engine import Fighter, emulate_6v6
from battle_ai import summarize_ai_threats


# Habilidades con efecto de equipo / apoyo (peso en sinergia)
TEAM_SUPPORT_ABILITIES = {
    "Intimidate": ("support", "Baja Atk rival al entrar – ayuda a todo el equipo físico."),
    "Drizzle": ("weather", "Lluvia: potencia Agua, debilita Fuego."),
    "Drought": ("weather", "Sol: potencia Fuego, debilita Agua."),
    "Sand Stream": ("weather", "Arena: boost SpD Roca; desgaste a no-Roca/Tierra/Acero."),
    "Snow Warning": ("weather", "Nieve/granizo: favorece Hielo."),
    "Electric Surge": ("terrain", "Campo eléctrico: boost Eléctrico, anti-prioridad."),
    "Psychic Surge": ("terrain", "Campo psíquico: boost Psíquico, anti-prioridad."),
    "Grassy Surge": ("terrain", "Campo de hierba: boost Planta, cura leve."),
    "Misty Surge": ("terrain", "Campo de niebla: reduce dragón, anti-status."),
    "Swift Swim": ("weather_abuser", "Duplica Spe bajo lluvia."),
    "Chlorophyll": ("weather_abuser", "Duplica Spe bajo sol."),
    "Sand Rush": ("weather_abuser", "Duplica Spe en arena."),
    "Slush Rush": ("weather_abuser", "Duplica Spe en nieve."),
    "Regenerator": ("pivot", "Cura al salir – excelentepivot."),
    "Natural Cure": ("pivot", "Cura status al salir."),
    "Magic Bounce": ("support", "Refleja hazards/status al equipo enemigo."),
    "Volt Absorb": ("answer", "Inmuniza Eléctrico."),
    "Water Absorb": ("answer", "Inmuniza Agua."),
    "Flash Fire": ("answer", "Inmuniza Fuego."),
    "Levitate": ("answer", "Inmuniza Tierra."),
    "Lightning Rod": ("answer", "Atrae Eléctrico."),
    "Storm Drain": ("answer", "Atrae Agua."),
    "Sap Sipper": ("answer", "Inmuniza Planta."),
}


class TeamBuilder:
    def __init__(self, loader):
        self.loader = loader
        self.sim = Simulator(loader)

    def _build_member(self, config):
        name = config["name"]
        dex = self.loader.get_pokemon(name)
        if not dex:
            return None
        level = config.get("level", 50)
        nature = config.get("nature", "Seria")
        evs = config.get("evs") or {"h": 0, "a": 0, "d": 0, "sa": 0, "sd": 0, "s": 0}
        ivs = config.get("ivs", 31)
        item = config.get("item")
        ability = config.get("ability")
        coverage = cobertura_efectiva(config)
        t1 = normalize_type(dex.get("t1"))
        t2 = normalize_type(dex.get("t2"))
        base = {k: dex.get(k, 50) for k in ("h", "a", "d", "sa", "sd", "s")}
        stats = full_stats(base, level, nature, evs, ivs, item, ability)
        role = best_role_for_mon(dex)
        return {
            "name": name,
            "level": level,
            "nature": nature,
            "evs": evs,
            "item": item,
            "ability": ability,
            "coverage": coverage,
            "t1": t1,
            "t2": t2,
            "stats": stats,
            "dex": dex,
            "role": role,
        }

    def evaluate_team(self, member_configs, season=None, progress_cb=None):
        members = []
        for cfg in member_configs[:6]:
            m = self._build_member(cfg)
            if m:
                members.append(m)
        if not members:
            return {"error": "Equipo vacío o ningún Pokémon válido."}

        battles = self.loader.get_battles(season)
        enemies = []
        for b in battles:
            for mon in b.get("team", []):
                enemies.append(self.sim._enemy_stats(mon, level_fallback=50))

        total = len(enemies) or 1
        if progress_cb:
            progress_cb(0, total, "inicio")

        # Per-enemy: which members SE / OUT / CLEAN / get threatened
        team_se = team_out = team_clean = team_thr = 0
        residual_threats = []
        member_scores = [
            {
                "name": m["name"],
                "role": m["role"]["name"],
                "role_id": m["role"]["id"],
                "role_reason": m["role"]["reason"],
                "se": 0, "out": 0, "clean": 0, "thr": 0,
                "spe": m["stats"]["s"],
                "types": [m["t1"], m["t2"]],
                "ability": m.get("ability"),
                "item": m.get("item"),
            }
            for m in members
        ]

        # Shared type weaknesses (defensive)
        type_weak_count = defaultdict(int)
        for m in members:
            for atk in TYPES:
                if effectiveness(atk, m["t1"], m["t2"]) >= 2.0:
                    type_weak_count[atk] += 1

        step = max(1, total // 25)
        for i, enemy in enumerate(enemies):
            se_any = out_any = clean_any = False
            thr_count = 0
            cleaners = []
            # Escalado TODAS: nivel del miembro = nivel rival - offset
            if season is None:
                elv = int(enemy.get("level") or 50)
                offset = 1 if elv < 70 else 2
                scale_lv = max(1, min(100, elv - offset))
            else:
                scale_lv = None
            for mi, m in enumerate(members):
                lv = scale_lv if scale_lv is not None else m["level"]
                if scale_lv is not None:
                    # recalc stats at scaled level
                    dex = self.loader.get_pokemon(m["name"]) or {}
                    base = {k: dex.get(k, 50) for k in ("h", "a", "d", "sa", "sd", "s")}
                    st = self.sim._user_stats(
                        base, lv, m.get("nature") or "Seria",
                        m.get("evs") or {}, m.get("ivs", 31),
                        m.get("item"), m.get("ability"),
                    )
                else:
                    st = m["stats"]
                r = self.sim.evaluate_matchup(
                    {
                        "name": m["name"], "level": lv, "stats": st,
                        "t1": m["t1"], "t2": m["t2"], "item": m.get("item"),
                        "ability": m.get("ability"),
                    },
                    enemy, m["coverage"], lv,
                )
                if r.get("se"):
                    se_any = True
                    member_scores[mi]["se"] += 1
                if r.get("out"):
                    out_any = True
                    member_scores[mi]["out"] += 1
                if r.get("clean"):
                    clean_any = True
                    member_scores[mi]["clean"] += 1
                    cleaners.append(m["name"])
                if r.get("thr"):
                    thr_count += 1
                    member_scores[mi]["thr"] += 1

            if se_any:
                team_se += 1
            if out_any:
                team_out += 1
            if clean_any:
                team_clean += 1
            # Team threatened if majority of members are threatened
            if thr_count >= max(1, (len(members) + 1) // 2):
                team_thr += 1
            # Residual: threatens ≥2 and nobody cleans
            if thr_count >= 2 and not clean_any:
                residual_threats.append({
                    "enemy": enemy.get("name"),
                    "level": enemy.get("level"),
                    "threatened_members": thr_count,
                    "types": [enemy.get("t1"), enemy.get("t2")],
                })

            if progress_cb and (i % step == 0 or i + 1 == total):
                progress_cb(i + 1, total, enemy.get("name", ""))

        def pct(n):
            return round(100.0 * n / total, 1)

        for sc in member_scores:
            sc["SE%"] = pct(sc.pop("se"))
            sc["OUT%"] = pct(sc.pop("out"))
            sc["CLEAN%"] = pct(sc.pop("clean"))
            sc["THR%"] = pct(sc.pop("thr"))

        # Coverage gaps
        member_covs = [m.get("coverage") or [] for m in members]
        member_types = [(m.get("t1"), m.get("t2")) for m in members]
        cov_gaps = team_coverage_gaps(member_covs, member_types)
        for m, sc in zip(members, member_scores):
            rec = recommend_coverage({"t1": m.get("t1"), "t2": m.get("t2")}, max_types=4)
            sc["coverage_suggested"] = rec["as_input"]
            sc["coverage_used"] = " ".join(m.get("coverage") or [])

        # Roles distribution
        role_counts = defaultdict(int)
        for m in members:
            role_counts[m["role"]["name"]] += 1

        # Speed tiers (sorted)
        speed_tiers = sorted(
            [{"name": m["name"], "spe": m["stats"]["s"], "level": m["level"],
              "role": m["role"]["name"]} for m in members],
            key=lambda x: -x["spe"],
        )

        # Team abilities
        ability_notes = []
        ability_tags = defaultdict(list)
        for m in members:
            ab = m.get("ability")
            if ab and ab in TEAM_SUPPORT_ABILITIES:
                tag, desc = TEAM_SUPPORT_ABILITIES[ab]
                ability_tags[tag].append(m["name"])
                ability_notes.append(f"{m['name']}: {ab} – {desc}")

        # Shared weaknesses: types that hit ≥3 members SE
        bad_weaks = sorted(
            [(t, c) for t, c in type_weak_count.items() if c >= max(2, len(members) - 2)],
            key=lambda x: -x[1],
        )

        # --- Global score (0-100) ---
        se_p, out_p, clean_p, thr_p = pct(team_se), pct(team_out), pct(team_clean), pct(team_thr)
        # Residual penalty
        residual_unique = len({r["enemy"] for r in residual_threats})
        residual_penalty = min(25, residual_unique * 1.5)
        # Role balance: want at least 1 breaker/sweeper and some bulk
        role_ids = {m["role"]["id"] for m in members}
        has_offense = bool(role_ids & {
            "phys_sweep", "spec_sweep", "wallbreaker_phys", "wallbreaker_spec",
            "glass_cannon", "choice_scarf", "choice_specs", "bulky_attack", "bulky_spa",
        })
        has_bulk = bool(role_ids & {
            "phys_tank", "spec_tank", "mixed_wall", "wallbreaker_phys", "wallbreaker_spec",
            "bulky_attack", "bulky_spa", "assault_vest",
        })
        balance_bonus = (5 if has_offense else 0) + (5 if has_bulk else 0)
        # Ability support bonus
        ability_bonus = min(8, len(ability_notes) * 2)
        # Coverage gap penalty
        gap_pen = min(15, len(cov_gaps.get("uncovered") or []) * 1.2)

        score = (
            se_p * 0.25
            + out_p * 0.30
            + clean_p * 0.25
            + max(0, 100 - thr_p) * 0.20
        )
        score = score + balance_bonus + ability_bonus - residual_penalty - gap_pen
        score = round(max(0, min(100, score)), 1)

        # Strengths / weaknesses text (TRE-oriented, personalized)
        strengths = []
        weaknesses = []
        member_names = [m.get("name") or "?" for m in members]
        roles = [str(m.get("role") or "") for m in members]

        if se_p >= 80:
            strengths.append(
                f"Cobertura ofensiva excelente (SE% {se_p}): el equipo presiona gran parte del hard de la temporada con ventaja de tipo. Ideal para abrir caminos en leaders y rivales densos."
            )
        elif se_p >= 65:
            strengths.append(
                f"Cobertura ofensiva sólida (SE% {se_p}): en la mayoría de combates TRE tienes al menos un mon que responde bien al tipo rival."
            )
        elif se_p >= 50:
            strengths.append(
                f"Cobertura aceptable (SE% {se_p}), pero hay huecos: algunos hard de la temporada te obligarán a jugar más por OUT% que por tipo."
            )

        if out_p >= 80:
            strengths.append(
                f"Control de matchup muy alto (OUT% {out_p}): en 1v1 simulados sueles ganar el canje. Encaja bien con el ritmo agresivo de TRE."
            )
        elif out_p >= 65:
            strengths.append(
                f"Buen OUT% ({out_p}): el equipo gana bastantes careos directos gracias a daño, velocidad o bulk combinados."
            )

        if clean_p >= 60:
            strengths.append(
                f"Cierre fiable (CLEAN% {clean_p}): tras abrir el combate, el equipo puede limpiar sin dejar vivos peligrosos — clave en combates largos de gym/E4."
            )
        elif clean_p >= 45:
            strengths.append(
                f"Cierre razonable (CLEAN% {clean_p}): no siempre barre, pero suele dejar el campo controlado."
            )

        if has_offense and has_bulk:
            strengths.append(
                "Balance de roles: hay presión ofensiva y mon(es) que aguantan. Eso reduce resets en el recorrido TRE."
            )
        if ability_notes:
            strengths.append(
                "Sinergias de habilidad útiles en equipo: " + "; ".join(ability_notes[:3]) + "."
            )
        if thr_p < 30 and thr_p > 0:
            strengths.append(
                f"Pocas amenazas reales (THR% {thr_p}): el metagame hard de la temporada te incomoda poco."
            )

        if thr_p >= 45:
            weaknesses.append(
                f"THR% alto ({thr_p}): una parte grande del hard te gana o te obliga a sac sacrifices. Prioriza respuestas a las amenazas residuales listadas abajo antes de subir de temporada."
            )
        elif thr_p >= 35:
            weaknesses.append(
                f"Amenazas de equipo notables (THR% {thr_p}): no es inviable, pero hay matchups que te castigan si fallas el lead."
            )
        if residual_unique >= 8:
            weaknesses.append(
                f"Muchas amenazas residuales ({residual_unique} mons): el equipo no tiene respuesta limpia a varios hard. Añade cobertura o un check dedicado."
            )
        elif residual_unique >= 5:
            weaknesses.append(
                f"Amenazas residuales relevantes ({residual_unique}): conviene un mon que las limpie o las checkee de forma fiable."
            )
        if not has_offense:
            weaknesses.append(
                "Falta un rol ofensivo claro (sweeper / rompe-muros). En TRE el hard castiga equipos que solo resisten sin romper."
            )
        if not has_bulk:
            weaknesses.append(
                "Poco bulk: en combates largos (toxico, arenas, multi-KO) el equipo se desgasta. Considera un tank o pivot."
            )
        if bad_weaks:
            weaknesses.append(
                "Debilidades compartidas (varios miembros caen al mismo tipo): "
                + ", ".join(f"{t}(×{c})" for t, c in bad_weaks[:4])
                + ". Un solo movimiento de ese tipo puede destrozar el equipo."
            )
        if cov_gaps.get("suggested_types"):
            weaknesses.append(
                "Cobertura a reforzar para el hard de esta temporada: "
                + ", ".join(cov_gaps["suggested_types"][:4])
                + ". Esos tipos aparecen mucho en rivales que aún te pesan."
            )
        if len(members) < 6:
            weaknesses.append(
                f"Equipo incompleto ({len(members)}/6): el score y la muestra 6v6 subirán al completar el roster con checks a las residuales."
            )

        if not strengths:
            strengths.append(
                "Equipo funcional sin picos claros: sirve para avanzar, pero no domina el hard de la temporada."
            )
        if not weaknesses:
            weaknesses.append(
                "Sin debilidades graves detectadas en esta temporada: buen candidato a core para subir de liga."
            )

        # Grade
        if score >= 80:
            grade = "S"
        elif score >= 70:
            grade = "A"
        elif score >= 60:
            grade = "B"
        elif score >= 45:
            grade = "C"
        else:
            grade = "D"

        # Verdict + why_use (shown prominently in UI)
        if grade in ("S", "A"):
            verdict = (
                f"Core recomendable para esta temporada TRE (grado {grade}, score {score}). "
                f"OUT {out_p}% / SE {se_p}% indican que puedes forzar la mayoría de combates hard con buen lead y switches."
            )
            why_use = (
                "Vale la pena usarlo: la simulación muestra ventaja sostenida frente al metagame hard. "
                "Prioriza lead que abra con SE y reserva el cleaner para el mid/late."
            )
        elif grade == "B":
            verdict = (
                f"Equipo viable para progresar en TRE (grado B, score {score}), con condiciones. "
                f"OUT {out_p}% y CLEAN {clean_p}% aguantan, pero THR {thr_p}% marca matchups a respetar."
            )
            why_use = (
                "Úsalo si conoces las amenazas residuales y preparas switches. "
                "No es free-win, pero con buen play supera la mayoría de trainers hard de la muestra."
            )
        elif grade == "C":
            verdict = (
                f"Equipo irregular (grado C, score {score}). Puede pasar combates medios, "
                f"pero el hard de la temporada te castiga (THR {thr_p}%, residuales {residual_unique})."
            )
            why_use = (
                "Solo compensa si es temporal o temático. Para subir de temporada, refuerza cobertura "
                "y un check a las amenazas residuales antes de confiar en este core."
            )
        else:
            verdict = (
                f"Equipo poco fiable para el hard TRE de esta temporada (grado {grade}, score {score}). "
                f"SE {se_p}% / OUT {out_p}% no sostienen los combates densos."
            )
            why_use = (
                "No lo uses como equipo principal todavía: reconstruye roles (breaker + tank + speed) "
                "y cubre los tipos que más te amenazan en la lista residual."
            )

        notes = []
        notes.append(f"Score global {score}/100 (grado {grade}) — pondera SE/OUT/CLEAN y penaliza THR y huecos de rol.")
        if len(members) < 6:
            notes.append(
                f"Roster {len(members)}/6: cada slot vacío reduce la flexibilidad en 6v6; la AI rival aprovecha huecos."
            )
        for ab_line in ability_notes[:4]:
            notes.append(ab_line)
        if speed_tiers:
            notes.append(
                "Speed tier propio (más rápido primero): "
                + ", ".join(f"{x['name']}({x['spe']})" for x in speed_tiers[:3])
                + ". Define quién puede outspeed a threats comunes."
            )
        if member_names:
            notes.append("Core analizado: " + ", ".join(member_names) + ".")


        # --- 0.8: muestra de combates 6v6 con Battle AI ---
        v6_wins = v6_total = 0
        v6_samples = []
        switches_seen = 0
        battles = self.loader.get_battles(season)
        # Muestrear hasta 12 equipos hard (rendimiento)
        sample_battles = battles[:12] if battles else []
        user_fighters_base = []
        for m in members:
            user_fighters_base.append(Fighter(
                name=m["name"], level=m["level"], stats=dict(m["stats"]),
                t1=m["t1"], t2=m["t2"], ability=m.get("ability"),
                item=m.get("item"), coverage=list(m.get("coverage") or []),
            ))
        for bi, battle in enumerate(sample_battles):
            team_raw = battle.get("team") or []
            if not team_raw:
                continue
            # rebuild user team fresh (escala en modo TODAS)
            if season is None:
                e_levels = [int(m.get("level") or 50) for m in team_raw]
                rival_top = max(e_levels) if e_levels else 50
                offset = self.sim._team_hardcore_offset(team_raw)
                team_lv = max(1, min(100, rival_top - offset))
            else:
                team_lv = None
            users = []
            for m in members:
                lv = team_lv if team_lv is not None else m["level"]
                if team_lv is not None:
                    dex = self.loader.get_pokemon(m["name"]) or {}
                    base = {k: dex.get(k, 50) for k in ("h", "a", "d", "sa", "sd", "s")}
                    st = self.sim._user_stats(
                        base, lv, m.get("nature") or "Seria",
                        m.get("evs") or {}, m.get("ivs", 31),
                        m.get("item"), m.get("ability"),
                    )
                else:
                    st = dict(m["stats"])
                users.append(Fighter(
                    name=m["name"], level=lv, stats=st,
                    t1=m["t1"], t2=m["t2"], ability=m.get("ability"),
                    item=m.get("item"), coverage=list(m.get("coverage") or []),
                ))
            enemies = []
            for mon in team_raw:
                e = self.sim._enemy_stats(mon, level_fallback=members[0]["level"])
                enemies.append(Fighter(
                    name=e["name"], level=e.get("level", 50),
                    stats=dict(e["stats"]), t1=e.get("t1"), t2=e.get("t2"),
                    ability=e.get("ability") or mon.get("ability"),
                    item=e.get("item") or mon.get("item"),
                    coverage=[x for x in (e.get("t1"), e.get("t2")) if x],
                ))
            result = emulate_6v6(users, enemies, max_turns=30, use_ai=True)
            v6_total += 1
            if result.get("user_wins"):
                v6_wins += 1
            switches_seen += result.get("switches_enemy", 0)
            if bi < 3:
                v6_samples.append({
                    "trainer": battle.get("trainer") or battle.get("location") or f"T{bi}",
                    "user_wins": result.get("user_wins"),
                    "user_alive": result.get("user_alive"),
                    "enemy_alive": result.get("enemy_alive"),
                    "turns": result.get("turns"),
                    "enemy_switches": result.get("switches_enemy"),
                    "log_tail": (result.get("log") or [])[-6:],
                })
            if progress_cb:
                progress_cb(bi + 1, max(1, len(sample_battles)), "6v6 AI")

        v6_winrate = round(100.0 * v6_wins / max(1, v6_total), 1)
        # Ajuste leve del score por winrate 6v6
        if v6_total:
            score = round(max(0, min(100, score * 0.85 + v6_winrate * 0.15)), 1)
            if score >= 80: grade = "S"
            elif score >= 70: grade = "A"
            elif score >= 60: grade = "B"
            elif score >= 45: grade = "C"
            else: grade = "D"
            notes.append(f"6v6 AI: {v6_wins}/{v6_total} wins ({v6_winrate}%) en muestra hard.")
            if switches_seen:
                notes.append(f"El rival cambió {switches_seen} veces en la muestra (AI activa).")

        ai_threats = summarize_ai_threats(user_fighters_base, [])  # placeholder empty

        return {
            "season": season if season is not None else "ALL",
            "total_enemies": total,
            "team_size": len(members),
            "score": score,
            "grade": grade,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "verdict": verdict,
            "why_use": why_use,
            "team_SE%": se_p,
            "team_OUT%": out_p,
            "team_CLEAN%": clean_p,
            "team_THR%": thr_p,
            "v6_winrate": v6_winrate if v6_total else None,
            "v6_wins": v6_wins,
            "v6_sample_size": v6_total,
            "v6_samples": v6_samples,
            "members": [
                {
                    "name": m["name"], "level": m["level"], "item": m.get("item"),
                    "ability": m.get("ability"), "coverage": m["coverage"],
                    "types": [m["t1"], m["t2"]], "spe": m["stats"]["s"],
                    "role": m["role"]["name"],
                }
                for m in members
            ],
            "member_scores": member_scores,
            "speed_tiers": speed_tiers,
            "roles": dict(role_counts),
            "shared_weaknesses": dict(type_weak_count),
            "bad_shared_weaknesses": bad_weaks,
            "residual_threats": sorted(
                residual_threats, key=lambda x: -x["threatened_members"]
            )[:15],
            "coverage_gaps": cov_gaps,
            "ability_notes": ability_notes,
            "synergy_notes": notes,
            "criteria_note": (
                "Team SE/OUT/CLEAN = al menos un miembro cumple. "
                "Team THR = mayoría del equipo amenazada. "
                "Score combina cobertura, cierre, amenazas, roles, habilidades, gaps y muestra 6v6 con Battle AI."
            ),
        }
