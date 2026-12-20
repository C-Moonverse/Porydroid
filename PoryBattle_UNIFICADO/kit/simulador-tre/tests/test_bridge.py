"""El Battle Bridge en C (bridge/bridge.c) debe comportarse igual que la referencia en Python."""
import ctypes as C
import json
import os
import random
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from tre_pokemon import Catalog, MonSpec, encode_mon, decode_mon, NATURES  # noqa: E402

ROM_PATH = os.environ.get("TRE_ROM", os.path.join(ROOT, "rom.gba"))
LIB = "/tmp/libtrebridge.so"
subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC", "-o", LIB,
                os.path.join(ROOT, "bridge", "bridge.c")], check=True)
lib = C.CDLL(LIB)
CAT = Catalog.from_rom(ROM_PATH)
ROM = CAT.rom.data
ROMBUF = C.create_string_buffer(ROM, len(ROM))
STAT_ORDER = ("hp", "atk", "def", "spe", "spa", "spd")


class Spec(C.Structure):
    _fields_ = [("species", C.c_uint16), ("level", C.c_uint16), ("item", C.c_uint16),
                ("moves", C.c_uint16 * 4), ("ability_slot", C.c_uint8), ("nature", C.c_uint8),
                ("shiny", C.c_uint8), ("gender", C.c_uint8), ("ivs", C.c_uint8 * 6),
                ("evs", C.c_uint8 * 6), ("friendship", C.c_uint16), ("pp_bonuses", C.c_uint8),
                ("_pad", C.c_uint8 * 3), ("seed", C.c_uint32), ("nickname", C.c_char * 40)]


class Mem(C.Structure):
    _fields_ = [("ewram", C.c_void_p), ("iwram", C.c_void_p), ("rom", C.c_void_p), ("rom_size", C.c_uint32)]


lib.tb_catalog_json.restype = C.c_void_p
lib.tb_summary_json.restype = C.c_void_p
lib.tb_ai_flags.restype = C.c_uint64
lib.tb_filter_keys.restype = C.c_uint32


def to_c(spec):
    s = Spec()
    s.species, s.level, s.item = spec.species, spec.level, spec.item
    for k, m in enumerate((list(spec.moves) + [0] * 4)[:4]):
        s.moves[k] = m
    s.ability_slot = spec.ability_slot
    s.nature = NATURES.index(spec.nature) if isinstance(spec.nature, str) else spec.nature
    s.shiny = int(spec.shiny)
    s.gender = {None: 0, "M": 1, "F": 2}[spec.gender]
    for k, key in enumerate(STAT_ORDER):
        s.ivs[k], s.evs[k] = spec.ivs[key], spec.evs[key]
    s.friendship = 0xFFFF if spec.friendship is None else spec.friendship
    s.pp_bonuses, s.seed = spec.pp_bonuses, spec.seed
    s.nickname = spec.nickname.encode("utf-8")
    return s


def c_encode(spec):
    out = C.create_string_buffer(100)
    err = C.create_string_buffer(160)
    r = lib.tb_encode_mon(ROMBUF, len(ROM), C.byref(to_c(spec)), out, err, 160)
    return r, out.raw, err.value.decode("utf-8")


def take_json(ptr):
    s = C.string_at(ptr).decode("utf-8")
    lib.tb_free(C.c_void_p(ptr))
    return json.loads(s)


class TestEquivalence(unittest.TestCase):
    def test_sha1(self):
        self.assertEqual(lib.tb_check_rom(ROMBUF, len(ROM)), 1)
        bad = C.create_string_buffer(ROM[:-1] + b"\x00", len(ROM))
        self.assertEqual(lib.tb_check_rom(bad, len(ROM)), 0)

    def test_random_specs_byte_identical(self):
        rng = random.Random(1234)
        species = [i for i in range(1, 1698) if CAT.rom.text_fixed(0x089758C0 + i * 0xA8 + 0x2C, 13).strip(" ?")]
        moves = list(range(1, 935))
        for n in range(300):
            evs = [rng.randint(0, 85) for _ in range(6)]
            spec = MonSpec(species=rng.choice(species), level=rng.randint(1, 150),
                           moves=rng.sample(moves, rng.randint(1, 4)), item=rng.randint(0, 1048),
                           ability_slot=rng.randint(0, 2), nature=rng.choice(NATURES),
                           ivs=dict(zip(STAT_ORDER, (rng.randint(0, 31) for _ in range(6)))),
                           evs=dict(zip(STAT_ORDER, evs)), shiny=rng.random() < .2,
                           gender=rng.choice([None, "M", "F"]),
                           friendship=rng.choice([None, 0, 255]), pp_bonuses=rng.randint(0, 255),
                           seed=rng.randint(0, 1 << 31),
                           nickname=rng.choice(["", "Tiburón", "Ñandú", "Doce letras", "Once letra"]))
            r, raw, err = c_encode(spec)
            self.assertEqual(r, 0, err)
            self.assertEqual(raw, encode_mon(spec, CAT), f"spec {n}: {spec}")
            self.assertTrue(decode_mon(raw)["checksumOk"])

    def test_rejects_like_python(self):
        for bad in (dict(level=151), dict(evs=dict(zip(STAT_ORDER, [255, 255, 1, 0, 0, 0])))):
            spec = MonSpec(species=CAT.species_id("Pikachu"), **bad)
            self.assertNotEqual(c_encode(spec)[0], 0)

    def test_catalog_json(self):
        cat = take_json(lib.tb_catalog_json(ROMBUF, len(ROM)))
        sp = {s["name"]: s for s in cat["species"]}
        self.assertEqual(sp["Bulbasaur"]["bs"], [46, 49, 49, 45, 65, 65])
        self.assertIn(CAT.move_id("Terremoto"), sp["Garchomp"]["tm"] + sp["Garchomp"]["lvl"])
        self.assertEqual(len(cat["moves"]), 934)
        self.assertEqual({i["name"] for i in cat["items"] if i["id"] == CAT.item_id("Restos")}, {"Restos"})
        self.assertEqual(cat["abilities"][64]["name"], "Espesura")


class TestClauses(unittest.TestCase):
    def validate(self, specs, difficulty):
        arr = (Spec * len(specs))(*[to_c(s) for s in specs])
        err = C.create_string_buffer(200)
        return lib.tb_validate_team(ROMBUF, len(ROM), arr, len(specs), difficulty, err, 200), err.value.decode()

    def mon(self, name, **kw):
        return MonSpec(species=CAT.species_id(name), **kw)

    def test_free_difficulties_allow_everything(self):
        team = [self.mon("Pikachu", moves=[CAT.move_id("Hipnosis")]), self.mon("Pikachu", seed=1)]
        self.assertEqual(self.validate(team, 0)[0], 0)

    def test_competitive_clauses(self):
        cases = {
            "Species": [self.mon("Pikachu"), self.mon("Pikachu", seed=1)],
            "sueño": [self.mon("Gengar", moves=[CAT.move_id("Hipnosis")])],
            "Bostezo": [self.mon("Slowbro", moves=[CAT.move_id("Bostezo")])],
            "evasión": [self.mon("Pikachu", moves=[CAT.move_id("Doble Equipo")])],
            "Relevo": [self.mon("Pikachu", moves=[CAT.move_id("Relevo")])],
            "objeto": [self.mon("Pikachu", item=CAT.item_id("Roca del Rey"))],
        }
        for name, team in cases.items():
            for d in (3, 4):
                self.assertEqual(self.validate(team, d)[0], -3, name)
        ok = [self.mon("Garchomp", ability_slot=2, moves=[CAT.move_id("Terremoto")]), self.mon("Pikachu")]
        self.assertEqual(self.validate([self.mon("Garchomp")], 3)[0], -3)  # Velo Arena (Sand Veil)
        self.assertEqual(self.validate(ok, 3)[0], 0)


try:
    from emu import Emu, CORE
    HAVE_CORE = os.path.exists(CORE)
except Exception:  # pragma: no cover
    HAVE_CORE = False


@unittest.skipUnless(HAVE_CORE, "núcleo libretro-mgba no instalado")
class TestBattleThroughBridge(unittest.TestCase):
    def test_bridge_starts_battle_blocks_bag_and_summarises(self):
        e = Emu(ROM_PATH)
        e.run(600)
        mem = Mem(e._ptr(0x02000000, 0x40000), e._ptr(0x03000000, 0x8000), e._ptr(0x08000000, len(ROM)), len(ROM))
        P = (Spec * 1)(to_c(MonSpec(species=CAT.species_id("Garchomp"), level=100, moves=[CAT.move_id("Terremoto")])))
        E = (Spec * 1)(to_c(MonSpec(species=CAT.species_id("Pikachu"), level=30, moves=[CAT.move_id("Impactrueno")], seed=7)))
        err = C.create_string_buffer(200)
        self.assertEqual(lib.tb_start_battle(C.byref(mem), P, 1, E, 1, 1, 0, err, 200), 0, err.value)
        self.assertEqual(lib.tb_ai_flags(1), 0x7)
        # llegar al menú de acción
        e.run(300)
        e.press("A", hold=4, after=20)
        e.run(700)
        self.assertEqual(e.r32(0x03002EA8), 0x0805500D)
        e.press("RIGHT", hold=4, after=30)               # cursor en MOCHILA
        a = 1 << 8
        self.assertEqual(lib.tb_filter_keys(C.byref(mem), a, 1), 0)      # Normal: bloqueada
        self.assertEqual(lib.tb_filter_keys(C.byref(mem), a, 0), a)      # Fácil: permitida
        e.press("LEFT", hold=4, after=30)                # cursor en LUCHAR
        self.assertEqual(lib.tb_filter_keys(C.byref(mem), a, 1), a)
        f0 = e.frames
        while e.frames - f0 < 20000 and not lib.tb_outcome(C.byref(mem)):
            e.press("A", hold=4, after=26)
        summary = take_json(lib.tb_summary_json(C.byref(mem)))
        self.assertEqual(summary["outcome"], "victoria")
        self.assertEqual(summary["rival"][0]["hp"], 0)
        self.assertEqual(summary["jugador"][0]["species"], CAT.species_id("Garchomp"))


if __name__ == "__main__":
    unittest.main()
