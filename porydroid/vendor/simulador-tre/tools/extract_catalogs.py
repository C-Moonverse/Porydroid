"""Fase 1.2: extrae especies, movimientos, habilidades, objetos y tablas de EXP
de PkmnTeamRocket.gba (TRE ES 3.1) a JSON para el teambuilder.

Uso:
    python3 extract_catalogs.py ruta/PkmnTeamRocket.gba carpeta_salida/
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tre_rom import Rom  # noqa: E402
from tre_layout import (ROM_TABLES, SPECIES_FIELDS as SF, TYPES, CATEGORIES,  # noqa: E402
                        GROWTH_RATES, MAX_LEVEL)


def _ptr_or_none(rom, v):
    return v if v and rom.is_ptr(v) else None


def _text_at(rom, ptr):
    p = _ptr_or_none(rom, ptr)
    return rom.text(p) if p else ""


def extract_moves(rom):
    t = ROM_TABLES["gMovesInfo"]
    moves = []
    for i in range(t["count"]):
        a = t["addr"] + i * t["stride"]
        w1 = rom.u16(a + 0x0A)          # type:5 category:2 power:9
        w2 = rom.u16(a + 0x0C)          # accuracy:7 target:9
        # TRE añade una palabra en +0x10 (1 en mov. de estado); los flags y la
        # prioridad están en +0x14 (verificado: At. Rápido +1, Protección +4).
        flags = rom.u32(a + 0x14)
        prio = flags & 0xF
        if prio & 0x8:
            prio -= 16
        t_idx = w1 & 0x1F
        cat = (w1 >> 5) & 0x3
        moves.append({
            "id": i,
            "name": _text_at(rom, rom.u32(a)),
            "description": _text_at(rom, rom.u32(a + 4)).replace("\n", " "),
            "effect": rom.u16(a + 8),
            "type": TYPES[t_idx] if t_idx < len(TYPES) else t_idx,
            "category": CATEGORIES[cat] if cat < len(CATEGORIES) else cat,
            "power": w1 >> 7,
            "accuracy": w2 & 0x7F,
            "target": w2 >> 7,
            "pp": rom.u8(a + 0x0E),
            "priority": prio,
            "strikeCount": (flags >> 4) & 0xF,
            "critStage": (flags >> 8) & 0x3,
            "makesContact": bool(flags >> 14 & 1),
            "soundMove": bool(flags >> 22 & 1),
        })
    return moves


def _learnset_levelup(rom, ptr):
    out = []
    p = _ptr_or_none(rom, ptr)
    while p:
        move, level = rom.u16(p), rom.u16(p + 2)
        if move == 0xFFFF:
            break
        out.append([level, move])
        p += 4
    return out


def _u16_list(rom, ptr, limit=1000):
    out = []
    p = _ptr_or_none(rom, ptr)
    while p and len(out) < limit:
        v = rom.u16(p)
        if v == 0xFFFF:
            break
        out.append(v)
        p += 2
    return out


def extract_species(rom):
    t = ROM_TABLES["gSpeciesInfo"]
    species = []
    for i in range(t["count"]):
        a = t["addr"] + i * t["stride"]
        name = rom.text_fixed(a + SF["speciesName"], 13)
        if not name or set(name) <= {"?"}:
            continue
        bs = list(rom.read(a + SF["baseStats"], 6))
        types = [rom.u8(a + SF["types"]), rom.u8(a + SF["types"] + 1)]
        flags = rom.u32(a + SF["flags"])
        growth = rom.u8(a + SF["growthRate"])
        species.append({
            "id": i,
            "name": name,
            "category": rom.text_fixed(a + SF["categoryName"], 13),
            "natDex": rom.u16(a + SF["natDexNum"]),
            "baseStats": dict(zip(["hp", "atk", "def", "spe", "spa", "spd"], bs)),
            "bst": sum(bs),
            "types": [TYPES[x] for x in (types if types[0] != types[1] else types[:1])],
            "abilities": [rom.u16(a + SF["abilities"] + 2 * k) for k in range(3)],
            "genderRatio": rom.u8(a + SF["genderRatio"]),
            "growthRate": GROWTH_RATES[growth] if growth < len(GROWTH_RATES) else growth,
            "growthRateId": growth,
            "friendship": rom.u8(a + SF["friendship"]),
            "heightDm": rom.u16(a + SF["height"]),
            "weightHg": rom.u16(a + SF["weight"]),
            "isLegendary": bool(flags & 1),
            "isMythical": bool(flags >> 1 & 1),
            "isMegaEvolution": bool(flags >> 5 & 1),
            "isPrimalReversion": bool(flags >> 6 & 1),
            "perfectIVCount": (flags >> 15) & 0x7,
            "levelUpMoves": _learnset_levelup(rom, rom.u32(a + SF["levelUpLearnset"])),
            "teachableMoves": _u16_list(rom, rom.u32(a + SF["teachableLearnset"])),
            "eggMoves": _u16_list(rom, rom.u32(a + SF["eggMoveLearnset"])),
            "formSpecies": _u16_list(rom, rom.u32(a + SF["formSpeciesIdTable"]), 64),
        })
    return species


def extract_abilities(rom):
    t = ROM_TABLES["gAbilitiesInfo"]
    out = []
    for i in range(t["count"]):
        a = t["addr"] + i * t["stride"]
        out.append({
            "id": i,
            "name": rom.text_fixed(a, 17),
            "description": _text_at(rom, rom.u32(a + 0x14)).replace("\n", " "),
            "aiRating": int.from_bytes(rom.read(a + 0x18, 1), "little", signed=True),
        })
    return out


def extract_items(rom):
    t = ROM_TABLES["gItemsInfo"]
    out = []
    for i in range(t["count"]):
        a = t["addr"] + i * t["stride"]
        name_ptr = rom.u32(a + 0x14)
        if not _ptr_or_none(rom, name_ptr):
            continue  # hueco vacío en la tabla
        out.append({
            "id": i,
            "name": rom.text(name_ptr),
            "description": _text_at(rom, rom.u32(a + 0x0C)).replace("\n", " "),
            "price": rom.u32(a),
            "holdEffect": rom.u8(a + 0x1C),
            "holdEffectParam": rom.u8(a + 0x1D),
            "pocket": rom.u8(a + 0x1E) >> 3,
            "flingPower": rom.u8(a + 0x22),
            "holdable": i < 2048,  # heldItem es de 11 bits en TRE
        })
    return out


def extract_exp_tables(rom):
    t = ROM_TABLES["gExperienceTables"]
    return {GROWTH_RATES[g]: [rom.u32(t["addr"] + g * t["stride"] + 4 * lv)
                              for lv in range(MAX_LEVEL + 1)]
            for g in range(t["count"])}


def main(rom_path, out_dir):
    rom = Rom(rom_path)
    os.makedirs(out_dir, exist_ok=True)
    data = {
        "species": extract_species(rom),
        "moves": extract_moves(rom),
        "abilities": extract_abilities(rom),
        "items": extract_items(rom),
        "experience": extract_exp_tables(rom),
    }
    for name, payload in data.items():
        path = os.path.join(out_dir, f"{name}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
        n = len(payload)
        print(f"{name:10s} {n:5d} -> {path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
