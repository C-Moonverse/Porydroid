"""Fase 2: serializador de Pokémon de equipo (100 bytes) para Pokémon TRE ES 3.1.

Genera estructuras `struct Pokemon` que pasan las validaciones del motor:
  - cabecera de 32 bytes con flag hasSpecies
  - 4 subestructuras de 12 bytes ordenadas con sSubstructOffsets[tipo][pid % 24]
  - Substruct0 con el layout propio de TRE (objeto 11 bits, EXP 24 bits)
  - checksum de 16 bits y cifrado XOR (personality ^ otId)
  - stats de combate calculadas con la fórmula de CalculateMonStats

Ejemplo:
    from tre_pokemon import Catalog, MonSpec, encode_party
    cat = Catalog.from_rom("PkmnTeamRocket.gba")
    spec = MonSpec(species=cat.species_id("Garchomp"), level=100,
                   moves=[cat.move_id("Terremoto")], nature="Alegre")
    blob = encode_party([spec], cat)   # 600 bytes listos para gPlayerParty
"""
from dataclasses import dataclass, field
import os
import random
import struct
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tre_rom import Rom, encode as gba_encode, decode as gba_decode  # noqa: E402
from tre_layout import (ROM_TABLES, SPECIES_FIELDS as SF, NATURES,  # noqa: E402
                        MAX_LEVEL, PARTY_MON_SIZE)

LANGUAGE_SPANISH = 7
VERSION_EMERALD = 3
BALL_POKE = 1
SHINY_THRESHOLD = 8192   # valores >= nunca son shiny "naturales" con SHINY_ODDS <= 8192
SPECIES_SHEDINJA_NAME = "Shedinja"

# Orden de subestructuras tal y como lo usa GetSubstruct en TRE:
# índice físico = SUBSTRUCT_OFFSETS[tipo][personality % 24]
SUBSTRUCT_OFFSETS = (
    (0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 2, 3, 1, 1, 2, 3, 2, 3, 1, 1, 2, 3, 2, 3),
    (1, 1, 2, 3, 2, 3, 0, 0, 0, 0, 0, 0, 2, 3, 1, 1, 3, 2, 2, 3, 1, 1, 3, 2),
    (2, 3, 1, 1, 3, 2, 2, 3, 1, 1, 3, 2, 0, 0, 0, 0, 0, 0, 3, 2, 3, 2, 1, 1),
    (3, 2, 3, 2, 1, 1, 3, 2, 3, 2, 1, 1, 3, 2, 3, 2, 1, 1, 0, 0, 0, 0, 0, 0),
)

STAT_KEYS = ("hp", "atk", "def", "spe", "spa", "spd")


def _norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return "".join(ch for ch in s.lower() if ch.isalnum())


# ---------------------------------------------------------------------------
# Catálogo leído de la ROM
# ---------------------------------------------------------------------------
class Catalog:
    def __init__(self, rom):
        self.rom = rom
        st = ROM_TABLES["gSpeciesInfo"]
        mt = ROM_TABLES["gMovesInfo"]
        it = ROM_TABLES["gItemsInfo"]
        at = ROM_TABLES["gAbilitiesInfo"]
        self._species_names = {}
        for i in range(st["count"]):
            n = rom.text_fixed(st["addr"] + i * st["stride"] + SF["speciesName"], 13)
            if n and set(n) - {"?"}:
                self._species_names.setdefault(_norm(n), i)
        self._moves = {}
        for i in range(1, mt["count"]):
            p = rom.u32(mt["addr"] + i * mt["stride"])
            if rom.is_ptr(p):
                self._moves.setdefault(_norm(rom.text(p)), i)
        self._items = {}
        for i in range(1, it["count"]):
            p = rom.u32(it["addr"] + i * it["stride"] + 0x14)
            if p and rom.is_ptr(p):
                self._items.setdefault(_norm(rom.text(p)), i)
        self._abilities = {}
        for i in range(1, at["count"]):
            self._abilities.setdefault(_norm(rom.text_fixed(at["addr"] + i * at["stride"], 17)), i)

    @classmethod
    def from_rom(cls, path):
        return cls(Rom(path))

    # --- búsquedas por nombre (tolerantes a mayúsculas y tildes) ---
    def _lookup(self, table, name, kind):
        key = _norm(name)
        if key not in table:
            raise KeyError(f"{kind} desconocido en la ROM: {name!r}")
        return table[key]

    def species_id(self, name):
        return self._lookup(self._species_names, name, "especie")

    def move_id(self, name):
        return self._lookup(self._moves, name, "movimiento")

    def item_id(self, name):
        return self._lookup(self._items, name, "objeto")

    def ability_id(self, name):
        return self._lookup(self._abilities, name, "habilidad")

    # --- datos de especie/movimiento ---
    def _sp(self, species):
        st = ROM_TABLES["gSpeciesInfo"]
        if not 0 < species < st["count"]:
            raise ValueError(f"especie fuera de rango: {species}")
        return st["addr"] + species * st["stride"]

    def species_name(self, species):
        return self.rom.text_fixed(self._sp(species) + SF["speciesName"], 13)

    def base_stats(self, species):
        return dict(zip(STAT_KEYS, self.rom.read(self._sp(species) + SF["baseStats"], 6)))

    def abilities(self, species):
        a = self._sp(species) + SF["abilities"]
        return [self.rom.u16(a + 2 * k) for k in range(3)]

    def gender_ratio(self, species):
        return self.rom.u8(self._sp(species) + SF["genderRatio"])

    def growth_rate(self, species):
        return self.rom.u8(self._sp(species) + SF["growthRate"])

    def base_friendship(self, species):
        return self.rom.u8(self._sp(species) + SF["friendship"])

    def exp_for_level(self, species, level):
        t = ROM_TABLES["gExperienceTables"]
        return self.rom.u32(t["addr"] + self.growth_rate(species) * t["stride"] + 4 * level)

    def move_pp(self, move):
        mt = ROM_TABLES["gMovesInfo"]
        return self.rom.u8(mt["addr"] + move * mt["stride"] + 0x0E)


# ---------------------------------------------------------------------------
# Especificación de un Pokémon
# ---------------------------------------------------------------------------
@dataclass
class MonSpec:
    species: int
    level: int = 50
    moves: list = field(default_factory=list)       # hasta 4 IDs de movimiento
    item: int = 0
    ability_slot: int = 0                            # 0, 1 o 2 (oculta)
    nature: str = "Seria"
    ivs: dict = field(default_factory=lambda: {k: 31 for k in STAT_KEYS})
    evs: dict = field(default_factory=lambda: {k: 0 for k in STAT_KEYS})
    nickname: str = ""                               # vacío = nombre de especie
    shiny: bool = False
    gender: str = None                               # "M", "F" o None (aleatorio)
    friendship: int = None                           # None = valor base de la especie
    pp_bonuses: int = 0                              # 2 bits por movimiento
    ot_name: str = "ROCKET"
    ot_id: int = 0x0001E240
    seed: int = 0                                    # determinismo del personality
    hp: int = None                                   # None = PS al máximo
    status: int = 0


def _nature_index(nature):
    if isinstance(nature, int):
        return nature % 25
    key = _norm(nature)
    english = ["hardy", "lonely", "brave", "adamant", "naughty", "bold", "docile",
               "relaxed", "impish", "lax", "timid", "hasty", "serious", "jolly",
               "naive", "modest", "mild", "quiet", "bashful", "rash", "calm",
               "gentle", "sassy", "careful", "quirky"]
    for i, n in enumerate(NATURES):
        if _norm(n) == key or english[i] == key:
            return i
    raise KeyError(f"naturaleza desconocida: {nature!r}")


def _shiny_value(ot_id, pid):
    return (ot_id >> 16) ^ (ot_id & 0xFFFF) ^ (pid >> 16) ^ (pid & 0xFFFF)


def choose_personality(spec, catalog):
    """Busca un personality determinista que cumpla naturaleza, género y no-shiny natural."""
    nature = _nature_index(spec.nature)
    ratio = catalog.gender_ratio(spec.species)
    # xorshift32: mismo algoritmo que bridge.c (tb_choose_personality)
    x = ((spec.species << 16) ^ spec.seed ^ 0x5EED) & 0xFFFFFFFF or 0x5EED
    for _ in range(2000000):
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        pid = x
        if pid % 25 != nature:
            continue
        if _shiny_value(spec.ot_id, pid) < SHINY_THRESHOLD:
            continue
        if spec.gender and ratio not in (0, 254, 255):
            female = (pid & 0xFF) < ratio
            if female != (spec.gender.upper() == "F"):
                continue
        return pid
    raise RuntimeError("no se encontró personality válido")


def calc_stats(spec, catalog):
    base = catalog.base_stats(spec.species)
    nature = _nature_index(spec.nature)
    up, down = nature // 5, nature % 5      # índices sobre (atk, def, spe, spa, spd)
    lv = spec.level
    out = {}
    if catalog.species_name(spec.species) == SPECIES_SHEDINJA_NAME:
        out["hp"] = 1
    else:
        n = 2 * base["hp"] + spec.ivs["hp"]
        out["hp"] = ((n + spec.evs["hp"] // 4) * lv) // 100 + lv + 10
    for i, k in enumerate(("atk", "def", "spe", "spa", "spd")):
        n = ((2 * base[k] + spec.ivs[k] + spec.evs[k] // 4) * lv) // 100 + 5
        if up != down:
            if i == up:
                n = n * 110 // 100
            elif i == down:
                n = n * 90 // 100
        out[k] = n
    return out


def _validate(spec):
    if not 1 <= spec.level <= MAX_LEVEL:
        raise ValueError(f"nivel fuera de rango (1-{MAX_LEVEL}): {spec.level}")
    if len(spec.moves) > 4:
        raise ValueError("máximo 4 movimientos")
    if not 0 <= spec.item < 2048:
        raise ValueError("objeto fuera de rango (11 bits)")
    if spec.ability_slot not in (0, 1, 2):
        raise ValueError("ability_slot debe ser 0, 1 o 2")
    for k in STAT_KEYS:
        if not 0 <= spec.ivs[k] <= 31:
            raise ValueError(f"IV {k} fuera de rango")
        if not 0 <= spec.evs[k] <= 255:
            raise ValueError(f"EV {k} fuera de rango")
    if sum(spec.evs.values()) > 510:
        raise ValueError("los EV suman más de 510")


# ---------------------------------------------------------------------------
# Codificación
# ---------------------------------------------------------------------------
def encode_mon(spec, catalog):
    """Devuelve los 100 bytes cifrados de un `struct Pokemon` de TRE."""
    _validate(spec)
    pid = choose_personality(spec, catalog)
    ot_id = spec.ot_id & 0xFFFFFFFF
    nature = _nature_index(spec.nature)

    nick = spec.nickname or catalog.species_name(spec.species)
    nick_bytes = gba_encode(nick, 12)            # 12 caracteres máximo (POKEMON_NAME_LENGTH)
    nick11, nick12 = nick_bytes[10], nick_bytes[11]
    if len(nick) <= 10:
        nick11 = nick12 = 0                      # convención vanilla -> el juego pone EOS

    moves = (list(spec.moves) + [0, 0, 0, 0])[:4]
    pps = []
    for k, m in enumerate(moves):
        if m == 0:
            pps.append(0)
            continue
        bonus = (spec.pp_bonuses >> (2 * k)) & 3
        base_pp = catalog.move_pp(m)
        pps.append(min(127, base_pp + (base_pp * bonus) // 5))

    friendship = catalog.base_friendship(spec.species) if spec.friendship is None else spec.friendship
    exp = catalog.exp_for_level(spec.species, spec.level)
    if exp >= 1 << 24:
        raise ValueError("EXP no cabe en 24 bits")

    # --- Substruct0 (layout TRE) ---
    s0 = struct.pack("<HHIBBH",
                     (spec.species & 0x7FF),                  # teraType 0 = tipo por defecto
                     (spec.item & 0x7FF),
                     (exp & 0xFFFFFF) | (nick11 << 24),
                     spec.pp_bonuses & 0xFF,
                     friendship & 0xFF,
                     (BALL_POKE & 0x3F) | (nick12 << 6))
    # --- Substruct1: movimientos y PP ---
    s1 = struct.pack("<HHHHBBBB", *(m & 0x7FF for m in moves), *(p & 0x7F for p in pps))
    # --- Substruct2: EVs y concursos ---
    ev = spec.evs
    s2 = struct.pack("<6B6x", ev["hp"], ev["atk"], ev["def"], ev["spe"], ev["spa"], ev["spd"])
    # --- Substruct3: IVs, habilidad, origen ---
    iv = spec.ivs
    met_level = min(spec.level, 100)
    w_origin = (met_level & 0x7F) | (VERSION_EMERALD << 7)
    w_iv = (iv["hp"] | iv["atk"] << 5 | iv["def"] << 10 | iv["spe"] << 15
            | iv["spa"] << 20 | iv["spd"] << 25)
    w_rib = (spec.ability_slot & 3) << 29
    s3 = struct.pack("<BBHII", 0, 0, w_origin, w_iv, w_rib)

    logical = (s0, s1, s2, s3)
    physical = [None] * 4
    m = pid % 24
    for t in range(4):
        physical[SUBSTRUCT_OFFSETS[t][m]] = logical[t]
    if any(p is None for p in physical):
        raise AssertionError("orden de subestructuras inválido")
    secure = b"".join(physical)

    words = struct.unpack("<12I", secure)
    checksum = sum((w & 0xFFFF) + (w >> 16) for w in words) & 0xFFFF
    key = pid ^ ot_id
    enc = struct.pack("<12I", *(w ^ key for w in words))

    stats = calc_stats(spec, catalog)
    hp = stats["hp"] if spec.hp is None else max(0, min(spec.hp, stats["hp"]))
    shiny_mod = 1 if spec.shiny else 0          # personality nunca es shiny "natural"
    hidden_nature_mod = (pid % 25) ^ nature      # 0 porque pid ya tiene la naturaleza

    header = struct.pack("<II", pid, ot_id)
    header += gba_encode(nick[:10], 10) if len(nick) > 10 else nick_bytes[:10]
    header += bytes([(LANGUAGE_SPANISH & 7) | (hidden_nature_mod << 3),
                     0b00000010])                # hasSpecies=1, isBadEgg=0, isEgg=0
    header += gba_encode(spec.ot_name, 7)
    header += bytes([0])                         # markings / compressedStatus
    header += struct.pack("<HH", checksum, ((stats["hp"] - hp) & 0x3FFF) | (shiny_mod << 14))
    assert len(header) == 0x20

    tail = struct.pack("<IBBHHHHHHH", spec.status, spec.level, 0, hp, stats["hp"],
                       stats["atk"], stats["def"], stats["spe"], stats["spa"], stats["spd"])
    blob = header + enc + tail
    assert len(blob) == PARTY_MON_SIZE, len(blob)
    return blob


def encode_party(specs, catalog):
    """Equipo completo (6 x 100 B). Los huecos van a cero, como hace ZeroMonData."""
    if len(specs) > 6:
        raise ValueError("máximo 6 Pokémon")
    out = b"".join(encode_mon(s, catalog) for s in specs)
    return out + bytes(PARTY_MON_SIZE * (6 - len(specs)))


# ---------------------------------------------------------------------------
# Decodificación (para tests, para leer RAM y para la sonda)
# ---------------------------------------------------------------------------
def decode_mon(blob):
    if len(blob) != PARTY_MON_SIZE:
        raise ValueError("se esperan 100 bytes")
    pid, ot_id = struct.unpack_from("<II", blob, 0)
    if pid == 0 and ot_id == 0 and not any(blob):
        return None
    key = pid ^ ot_id
    words = [w ^ key for w in struct.unpack_from("<12I", blob, 0x20)]
    checksum = sum((w & 0xFFFF) + (w >> 16) for w in words) & 0xFFFF
    secure = struct.pack("<12I", *words)
    m = pid % 24
    sub = [secure[SUBSTRUCT_OFFSETS[t][m] * 12:SUBSTRUCT_OFFSETS[t][m] * 12 + 12] for t in range(4)]
    w00, w_item = struct.unpack_from("<HH", sub[0])
    exp_w, ppb, fr, ball_w = struct.unpack_from("<IBBH", sub[0], 4)
    mv = struct.unpack_from("<HHHHBBBB", sub[1])
    evs = struct.unpack_from("<6B", sub[2])
    _, _, origin, ivw, rib = struct.unpack_from("<BBHII", sub[3])
    flags13 = blob[0x13]
    stored_checksum, hp_lost_w = struct.unpack_from("<HH", blob, 0x1C)
    status, level, _, hp, max_hp, atk, df, spe, spa, spd = struct.unpack_from("<IBBHHHHHHH", blob, 0x50)
    nick = gba_decode(blob[8:18])
    n11, n12 = exp_w >> 24, (ball_w >> 6) & 0xFF
    if not (n11 == 0 and n12 == 0):
        nick = gba_decode(blob[8:18] + bytes([n11, n12]))
    return {
        "personality": pid, "otId": ot_id,
        "checksumOk": checksum == stored_checksum,
        "isBadEgg": bool(flags13 & 1), "hasSpecies": bool(flags13 & 2), "isEgg": bool(flags13 & 4),
        "nickname": nick, "language": blob[0x12] & 7,
        "hiddenNature": (pid % 25) ^ (blob[0x12] >> 3),
        "species": w00 & 0x7FF, "teraType": w00 >> 11, "heldItem": w_item & 0x7FF,
        "experience": exp_w & 0xFFFFFF, "ppBonuses": ppb, "friendship": fr, "pokeball": ball_w & 0x3F,
        "moves": [x & 0x7FF for x in mv[:4]], "pp": [x & 0x7F for x in mv[4:]],
        "evs": dict(zip(STAT_KEYS, evs)),
        "ivs": {k: (ivw >> (5 * i)) & 0x1F for i, k in enumerate(STAT_KEYS)},
        "abilityNum": (rib >> 29) & 3, "metLevel": origin & 0x7F, "metGame": (origin >> 7) & 0xF,
        "shinyModifier": (hp_lost_w >> 14) & 1, "hpLost": hp_lost_w & 0x3FFF,
        "status": status, "level": level, "hp": hp,
        "stats": {"hp": max_hp, "atk": atk, "def": df, "spe": spe, "spa": spa, "spd": spd},
    }


def decode_party(blob):
    return [decode_mon(blob[i * PARTY_MON_SIZE:(i + 1) * PARTY_MON_SIZE]) for i in range(6)]


# ---------------------------------------------------------------------------
# Importador de texto estilo Showdown (nombres en español tal como están en la ROM)
# ---------------------------------------------------------------------------
_STAT_ALIASES = {"hp": "hp", "ps": "hp", "atk": "atk", "at": "atk", "def": "def",
                 "spa": "spa", "spatk": "spa", "ate": "spa", "spd": "spd", "spdef": "spd",
                 "dee": "spd", "spe": "spe", "vel": "spe"}


def _parse_spread(text, default):
    out = dict(default)
    for chunk in text.split("/"):
        parts = chunk.strip().split()
        if len(parts) >= 2:
            key = _STAT_ALIASES.get(_norm(parts[1]))
            if key:
                out[key] = int(parts[0])
    return out


def parse_showdown(text, catalog):
    """Convierte un equipo en formato Showdown a una lista de MonSpec.

    Los nombres de movimientos/objetos/habilidades deben ir en español (como en la ROM).
    La naturaleza acepta español o inglés.
    """
    specs = []
    for block in [b for b in text.strip().split("\n\n") if b.strip()]:
        lines = [ln.strip() for ln in block.strip().splitlines() if ln.strip()]
        head = lines[0]
        item = 0
        if " @ " in head:
            head, item_name = head.rsplit(" @ ", 1)
            item = catalog.item_id(item_name.strip())
        gender = None
        for g in ("(M)", "(F)"):
            if head.endswith(g):
                gender, head = g[1], head[: -len(g)].strip()
        nickname = ""
        if "(" in head and head.endswith(")"):
            nickname, species_name = head[:-1].split("(", 1)
            nickname = nickname.strip()
        else:
            species_name = head
        spec = MonSpec(species=catalog.species_id(species_name.strip()), item=item,
                       gender=gender, nickname=nickname, seed=len(specs))
        ability_name = None
        for ln in lines[1:]:
            low = ln.lower()
            if ln.startswith("-"):
                spec.moves.append(catalog.move_id(ln[1:].strip()))
            elif low.startswith(("ability:", "habilidad:")):
                ability_name = ln.split(":", 1)[1].strip()
            elif low.startswith(("level:", "nivel:")):
                spec.level = int(ln.split(":", 1)[1])
            elif low.startswith("shiny:"):
                spec.shiny = "yes" in low or "sí" in low or "si" in low.split(":")[1]
            elif low.startswith(("evs:", "ev:")):
                spec.evs = _parse_spread(ln.split(":", 1)[1], spec.evs)
            elif low.startswith(("ivs:", "iv:")):
                spec.ivs = _parse_spread(ln.split(":", 1)[1], spec.ivs)
            elif low.endswith(" nature") or low.startswith("naturaleza"):
                spec.nature = ln.split()[0] if low.endswith(" nature") else ln.split(":", 1)[1].strip()
            elif low.startswith(("happiness:", "amistad:")):
                spec.friendship = int(ln.split(":", 1)[1])
        if ability_name:
            aid = catalog.ability_id(ability_name)
            slots = catalog.abilities(spec.species)
            if aid not in slots:
                raise ValueError(f"{species_name.strip()} no puede tener {ability_name}")
            spec.ability_slot = slots.index(aid)
        specs.append(spec)
    return specs
