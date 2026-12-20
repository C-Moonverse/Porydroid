"""Fuente única de offsets y layouts de Pokémon TRE ES 3.1.

Estado de cada dato:
  "rom"     -> verificado por análisis estático de la ROM (tablas leídas y validadas)
  "disasm"  -> verificado desensamblando el código de la ROM
  "refs"    -> dirección con cientos de referencias en el código; falta confirmar
               su significado en ejecución con probe_tre_es31.lua
"""

ROM_SHA1 = "32d9e438ab791a0477fffe9f1cca750cab5a4a80"

# --- Tablas en ROM -----------------------------------------------------------
ROM_TABLES = {
    "gMovesInfo":        {"addr": 0x08939A4C, "stride": 0x3C, "count": 935,  "status": "rom"},
    "gSpeciesInfo":      {"addr": 0x089758C0, "stride": 0xA8, "count": 1699, "status": "rom"},
    "gAbilitiesInfo":    {"addr": 0x08E65B68, "stride": 0x1C, "count": 320,  "status": "rom"},
    "gItemsInfo":        {"addr": 0x088D17EC, "stride": 0x2C, "count": 1049, "status": "rom"},
    "gExperienceTables": {"addr": 0x08A2A84C, "stride": 151 * 4, "count": 6, "status": "rom"},
    "sSubstructOffsets": {"addr": 0x08975588, "stride": 24, "count": 4, "status": "rom"},
}

# --- RAM (EWRAM 0x02xxxxxx / IWRAM 0x03xxxxxx) --------------------------------
RAM = {
    "gBattleTypeFlags":           {"addr": 0x020000A8, "size": 4,          "status": "refs"},
    "gBattleStruct":              {"addr": 0x020000B0, "size": 4,          "status": "refs", "note": "puntero"},
    "gBattlerAttacker":           {"addr": 0x02000120, "size": 1,          "status": "refs"},
    "gBattleOutcome":             {"addr": 0x02000122, "size": 1,          "status": "refs"},
    "gBattleCommunication":       {"addr": 0x020001B8, "size": 8,          "status": "refs"},
    "gBattleResources":           {"addr": 0x020002A8, "size": 4,          "status": "refs", "note": "puntero"},
    "gBattleControllerExecFlags": {"addr": 0x02000318, "size": 4,          "status": "refs"},
    "gBattlerTarget":             {"addr": 0x020003BE, "size": 1,          "status": "refs"},
    "gBattleMons":                {"addr": 0x0200055C, "size": 4 * 0x68,   "status": "refs"},
    "gLinkPlayers":               {"addr": 0x02007E98, "size": 5 * 0x1C,   "status": "refs",
                                   "note": "no tocar: el simulador no activa modo link"},
    "gEnemyParty":                {"addr": 0x02039370, "size": 6 * 100,    "status": "refs"},
    "gPlayerParty":               {"addr": 0x020395C8, "size": 6 * 100,    "status": "refs"},
    "gBattlerControllerFuncs":    {"addr": 0x03002EA8, "size": 4 * 4,      "status": "refs"},
    "gBattleMainFunc":            {"addr": 0x03002EC0, "size": 4,          "status": "refs"},
}

ROM_FUNCS = {
    "PrepareBufferDataTransfer": {"addr": 0x080585C4, "status": "plan"},
    "CB2_HandleStartBattle":     {"addr": 0x08075C00, "status": "plan"},
    "ConstantMod24":             {"addr": 0x081C7054, "status": "disasm"},
}

MAX_LEVEL = 150
BATTLE_MON_SIZE = 0x68
PARTY_MON_SIZE = 100

# Constantes de tipos/categorías (enum de pokeemerald-expansion 1.14.4)
TYPES = ["???", "Normal", "Lucha", "Volador", "Veneno", "Tierra", "Roca", "Bicho",
         "Fantasma", "Acero", "Misterio", "Fuego", "Agua", "Planta", "Eléctrico",
         "Psíquico", "Hielo", "Dragón", "Siniestro", "Hada", "Astral"]
CATEGORIES = ["Físico", "Especial", "Estado"]
GROWTH_RATES = ["medium_fast", "erratic", "fluctuating", "medium_slow", "fast", "slow"]
NATURES = ["Fuerte", "Huraña", "Audaz", "Firme", "Pícara", "Osada", "Dócil", "Plácida",
           "Agitada", "Floja", "Miedosa", "Activa", "Seria", "Alegre", "Ingenua",
           "Modesta", "Afable", "Mansa", "Tímida", "Alocada", "Serena", "Amable",
           "Grosera", "Cauta", "Rara"]
# Índice de stat que sube/baja cada naturaleza: [Atk, Def, Spe, SpA, SpD]
NATURE_STATS = ["atk", "def", "spe", "spa", "spd"]

# --- Campos de SpeciesInfo (0xA8, P_GENDER_DIFFERENCES=1, P_FOOTPRINTS=0) -----
SPECIES_FIELDS = {
    "baseStats": 0x00,     # 6 x u8: HP, Atk, Def, Spe, SpA, SpD
    "types": 0x06,         # 2 x u8
    "catchRate": 0x08,
    "expYield": 0x0A,      # u16
    "evYield": 0x0C,       # u16 (2 bits por stat)
    "itemCommon": 0x0E,
    "itemRare": 0x10,
    "genderRatio": 0x12,
    "eggCycles": 0x13,
    "friendship": 0x14,
    "growthRate": 0x15,
    "eggGroups": 0x16,     # 2 x u8
    "abilities": 0x18,     # 3 x u16
    "categoryName": 0x1F,  # 13 B
    "speciesName": 0x2C,   # 13 B
    "natDexNum": 0x3C,     # u16
    "height": 0x3E,
    "weight": 0x40,
    "description": 0x4C,   # ptr
    "flags": 0x88,         # u32 (isLegendary, isMegaEvolution, perfectIVCount...)
    "levelUpLearnset": 0x90,
    "teachableLearnset": 0x94,
    "eggMoveLearnset": 0x98,
    "evolutions": 0x9C,
    "formSpeciesIdTable": 0xA0,
    "formChangeTable": 0xA4,
}

# --- Substruct0 de TRE (difiere de la expansion 1.14.4) ----------------------
# Verificado en GetBoxMonData (0x08188662..0x08188560):
#   u16 species:11 | teraType:5
#   u16 heldItem:11 | unused:5          (vanilla 1.14.4: heldItem:10)
#   u32 experience:24 | nickname11:8    (vanilla 1.14.4: experience:21)
#   u8 ppBonuses; u8 friendship; u16 pokeball:6 | nickname12:8 | unused:2
SUBSTRUCT0_BITS = {"species": 11, "heldItem": 11, "experience": 24}
