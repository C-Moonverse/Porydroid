"""Fase 3: arranque directo de combate en TRE ES 3.1 sin pasar por el overworld.

Replica DebugAction_Party_BattleSingle escribiendo en RAM:
  gIsDebugBattle = 1  -> CB2_InitBattleInternal NO regenera gEnemyParty
                         y BattleAI_SetupFlags copia gDebugAIFlags a los rivales.
"""
import struct

from tre_pokemon import encode_party

A = {
    "gMain": 0x03005CCC,             # callback2 +0x04, savedCallback +0x08, state +0x438
    "gBattleTypeFlags": 0x020000A8,
    "gBattleOutcome": 0x02000122,
    "gBattleMons": 0x0200055C,
    "gBattleEnvironment": 0x02000320,
    "gAiThinkingStructPtr": 0x02000434,  # aiFlags[b] en +0x14 + 8*b
    "gTrainerBattleParameter": 0x02000908,
    "gDebugAIFlags": 0x02000BA0,
    "gIsDebugBattle": 0x02000BA8,
    "gPlayerPartyCount": 0x02039369,
    "gEnemyPartyCount": 0x0203936A,
    "gEnemyParty": 0x02039370,
    "gPlayerParty": 0x020395C8,
    "CB2_InitBattle": 0x08079658,
    "CB2_HandleStartBattle": 0x08075C00,
}

BATTLE_TYPE_DOUBLE = 1 << 0
BATTLE_TYPE_TRAINER = 1 << 3
OUTCOMES = {1: "victoria", 2: "derrota", 3: "empate", 4: "huida", 5: "huida_rival", 7: "huida_rival"}

# Bits de AI_FLAG_* (pokeemerald-expansion 1.14.4)
AI = {"CHECK_BAD_MOVE": 0, "TRY_TO_FAINT": 1, "CHECK_VIABILITY": 2, "RISKY": 4, "TRY_TO_2HKO": 5,
      "HP_AWARE": 8, "SMART_SWITCHING": 14, "OMNISCIENT": 16, "SMART_MON_CHOICES": 17,
      "PREDICT_SWITCH": 23, "PREDICT_INCOMING_MON": 24, "PP_STALL_PREVENTION": 25,
      "PREDICT_MOVE": 26, "SMART_TERA": 27, "WEIGH_ABILITY_PREDICTION": 21,
      "ASSUME_STAB": 28, "ASSUME_STATUS_MOVES": 29}


def ai_mask(*names):
    return sum(1 << AI[n] for n in names)


BASIC = ("CHECK_BAD_MOVE", "TRY_TO_FAINT", "CHECK_VIABILITY")
SMART = BASIC + ("OMNISCIENT", "SMART_SWITCHING", "SMART_MON_CHOICES", "PP_STALL_PREVENTION", "SMART_TERA")
DIFFICULTY_AI = {
    "facil": ai_mask("CHECK_BAD_MOVE"),
    "normal": ai_mask(*BASIC),
    "dificil": ai_mask(*BASIC, "HP_AWARE", "TRY_TO_2HKO", "SMART_SWITCHING", "SMART_MON_CHOICES"),
    "competitivo": ai_mask(*SMART, "HP_AWARE", "WEIGH_ABILITY_PREDICTION"),
    "imposible": ai_mask(*SMART, "HP_AWARE", "TRY_TO_2HKO", "PREDICT_SWITCH",
                         "PREDICT_INCOMING_MON", "PREDICT_MOVE"),
}


def start_battle(emu, player, enemy, catalog, difficulty="normal", double=False, environment=0):
    """Inyecta equipos y lanza el combate. `player`/`enemy`: listas de MonSpec."""
    if double and (len(player) < 2 or len(enemy) < 2):
        raise ValueError("un combate doble necesita al menos 2 Pokémon por bando")
    emu.write(A["gPlayerParty"], encode_party(player, catalog))
    emu.write(A["gEnemyParty"], encode_party(enemy, catalog))
    emu.w8(A["gPlayerPartyCount"], len(player))
    emu.w8(A["gEnemyPartyCount"], len(enemy))
    emu.w32(A["gBattleTypeFlags"], BATTLE_TYPE_TRAINER | (BATTLE_TYPE_DOUBLE if double else 0))
    emu.write(A["gDebugAIFlags"], struct.pack("<Q", DIFFICULTY_AI[difficulty]))
    emu.w8(A["gIsDebugBattle"], 1)
    emu.w8(A["gBattleEnvironment"], environment)
    emu.w8(A["gBattleOutcome"], 0)
    emu.w32(A["gMain"] + 0x04, A["CB2_InitBattle"] | 1)   # callback2
    emu.w8(A["gMain"] + 0x438, 0)                           # state


def in_battle_main_loop(emu):
    return emu.r16(A["gBattleMons"]) != 0 and emu.r32(A["gMain"] + 4) != (A["CB2_HandleStartBattle"] | 1)


def outcome(emu):
    return OUTCOMES.get(emu.r8(A["gBattleOutcome"]))


def ai_flags(emu, battler):
    p = emu.r32(A["gAiThinkingStructPtr"])
    return struct.unpack("<Q", emu.read(p + 0x14 + 8 * battler, 8))[0] if p else None
