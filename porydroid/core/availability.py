
"""
Reglas de disponibilidad por temporada en TRE (Fase 2.1).
"""

# Season max level hard cap (Johto fixed 100)
SEASON_LEVEL_CAP = {
    1: 80,   # Kanto - max rival ~70 +5
    2: 90,   # Arch7
    3: 100,  # Johto fixed 100
    4: 120,  # DLC Neo Kanto
    5: 135,  # Hoenn
}

LEVEL_OFFSET = 5  # max levels above highest rival (was 10)

# Items unlocked from season N onwards (inclusive)
ITEM_MIN_SEASON = {
    # Megas / mega stones - from T3 generally, some later
    "megapiedra": 3,
    "ita": 3,  # substring for -ita stones
    "venusaurita": 3,
    "charizardita": 3,
    "blastoisenita": 3,
    "mewtwonita-x": 5,  # Mega Mewtwo X late
    "mewtwonita x": 5,
    "mewtwonita-y": 4,
    "mewtwonita y": 4,
    "diancita": 4,
    # Z-crystals / Z-moves
    "cristal z": 4,
    "z-": 4,
    # Specific late items
    "piedra pómez": 4,
    "piedra pomez": 4,
    "botas gruesas": 4,
    "nerviosfera": 4,
    "spray bucal": 4,
    "seguro fallo": 4,
    "paraguas multiuso": 4,
    "gafas protectoras": 4,
    "cubresuelos": 4,
    "paracontacto": 4,
    "mochila escape": 4,
    # plates / advanced
    "tabla ": 3,
    # berries complex - T2+
    "baya ": 2,
    "semilla electro": 4,
    "semilla hierba": 4,
    "semilla psique": 4,
    "semilla bruma": 4,
}

# Name patterns blocked until season N (forms)
FORM_MIN_SEASON = {
    "mega ": 3,
    "mega": 3,
    " primal": 4,  # most primals T4+, exceptions below
    "primal": 4,
    "&": 3,  # strong bond / & forms mostly mid-late; Crobat exception
    " z": 5,
    "-z": 5,
    " galar": 3,
    "galarian": 3,
    " hisui": 4,
    "hisuian": 4,
    " alola": 3,
    "alolan": 3,
}

# Exceptions allowed earlier
FORM_EXCEPTIONS = {
    # name substring lower -> min season override
    "crobat&": 3,
    "crobat &": 3,
    "zapdos-p": 4,
    "zapdos p": 4,
    "zapdos primal": 4,
    "aerodactyl-p": 4,
    "aerodactyl p": 4,
    "aerodactyl primal": 4,
    "armaldo-p": 4,
    "cradily-p": 4,
    "relicanth-p": 4,
}

def effective_level_cap(season, max_rival_level):
    """Return max candidate level for season."""
    if season is None:
        return 135
    hard = SEASON_LEVEL_CAP.get(season, 100)
    soft = (max_rival_level or 50) + LEVEL_OFFSET
    return min(hard, soft)

def item_available(item_name, season):
    if season is None or not item_name:
        return True
    key = str(item_name).lower().strip()
    if key in ("ninguno", "none", ""):
        return True
    min_s = 1
    for pat, s in ITEM_MIN_SEASON.items():
        if pat in key:
            min_s = max(min_s, s)
    # mega stones by -ita suffix
    if key.endswith("ita") or "megapiedra" in key or "mega stone" in key:
        min_s = max(min_s, 3)
        if "mewtwo" in key and ("x" in key or "-x" in key):
            min_s = max(min_s, 5)
    return season >= min_s

def pokemon_available(name, season):
    """Whether this form is obtainable in the season."""
    if season is None or not name:
        return True
    low = name.lower().strip()
    # exceptions first
    for pat, min_s in FORM_EXCEPTIONS.items():
        if pat in low:
            return season >= min_s
    min_s = 1
    for pat, s in FORM_MIN_SEASON.items():
        if pat in low:
            min_s = max(min_s, s)
    # generic mega
    if low.startswith("mega ") or " mega" in low:
        min_s = max(min_s, 3)
    return season >= min_s

def filter_candidates(names, season):
    return [n for n in names if pokemon_available(n, season)]
