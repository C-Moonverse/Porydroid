"""Rol de identidad de un mon por sus stats base (copia propia de Analista-Y; no usa Ranker-X).
Salida: {id, name, reason}. Lo usa team_builder para el balance de roles del equipo."""


def role_of(dex_entry):
    """
    Rol de identidad del mon (independiente del reparto de EVs).
    Orden: tanques puros → rompe-muros → sweepers → glass → pivot/TR.
    """
    if not dex_entry:
        return {"id": "mixed", "name": "Mixto", "reason": "Sin datos de stats."}
    a = float(dex_entry.get("a", 50))
    sa = float(dex_entry.get("sa", 50))
    s = float(dex_entry.get("s", 50))
    d = float(dex_entry.get("d", 50))
    sd = float(dex_entry.get("sd", 50))
    h = float(dex_entry.get("h", 50))
    phys = a >= sa
    off = a if phys else sa
    def_stat = d if phys else sd
    bulk_score = h * 0.4 + max(d, sd) * 0.6
    atk_ratio = off / max(1, bulk_score)
    spe_ratio = s / max(1, bulk_score)

    # Tank puro: bulk alto y ofensiva no prioritaria
    if bulk_score >= 100 and off < 100:
        if sd >= d + 15:
            return {"id": "spec_tank", "name": "Tank Especial",
                    "reason": "SpD/HP prioritarios; ofensiva secundaria."}
        if d >= sd + 15:
            return {"id": "phys_tank", "name": "Tank Físico",
                    "reason": "Def/HP prioritarios; ofensiva secundaria."}
        if sd >= d:
            return {"id": "spec_tank", "name": "Tank Especial",
                    "reason": "Bulk especial destacado."}
        return {"id": "phys_tank", "name": "Tank Físico",
                "reason": "Bulk físico destacado."}

    # Rompe-muros: ofensiva alta + bulk suficiente para no ser glass
    if off >= 110 and bulk_score >= 85 and s < 100:
        if phys:
            return {"id": "wallbreaker_phys", "name": "Rompe-muros Físico",
                    "reason": "Atk alto con defensas para presionar y aguantar."}
        return {"id": "wallbreaker_spec", "name": "Rompe-muros Especial",
                "reason": "SpA alto con bulk para atrición."}

    if off >= 120 and bulk_score >= 90:
        if phys:
            return {"id": "wallbreaker_phys", "name": "Rompe-muros Físico",
                    "reason": "Poder físico de elite con cuerpo resistente."}
        return {"id": "wallbreaker_spec", "name": "Rompe-muros Especial",
                "reason": "Poder especial de elite con cuerpo resistente."}

    # Glass: frágil + rápido + fuerte
    if off >= 110 and s >= 95 and bulk_score < 85:
        return {"id": "glass_cannon", "name": "Cañón de Cristal",
                "reason": "Frágil y ofensivo: maximiza daño y velocidad."}

    # Sweeper rápido
    if s >= 100 and off >= 100:
        if phys:
            return {"id": "phys_sweep", "name": "Físico Sweeper",
                    "reason": "Velocidad + ataque para limpiar bandos."}
        return {"id": "spec_sweep", "name": "Especial Sweeper",
                "reason": "Velocidad + SpA para limpiar bandos."}

    # Trick Room
    if s <= 55 and off >= 100:
        if phys:
            return {"id": "trickroom", "name": "Trick Room Físico",
                    "reason": "Lento y fuerte: encaja bajo TR."}
        return {"id": "trickroom_spa", "name": "Trick Room Especial",
                "reason": "Lento y fuerte en especial: encaja bajo TR."}

    # Pivot / soporte
    if s >= 90 and off < 100:
        return {"id": "pivot", "name": "Pivot / Soporte",
                "reason": "Veloz con ofensiva moderada; útil pivotando."}

    # Bulk attack
    if off >= 95 and bulk_score >= 90:
        if phys:
            return {"id": "bulky_attack", "name": "Atacante Bulk",
                    "reason": "Ofensiva y HP para combates largos."}
        return {"id": "bulky_spa", "name": "Especial Bulk",
                "reason": "SpA y HP para combates largos."}

    if phys:
        return {"id": "bulky_attack", "name": "Atacante Bulk",
                "reason": "Perfil físico equilibrado."}
    return {"id": "bulky_spa", "name": "Especial Bulk",
            "reason": "Perfil especial equilibrado."}
