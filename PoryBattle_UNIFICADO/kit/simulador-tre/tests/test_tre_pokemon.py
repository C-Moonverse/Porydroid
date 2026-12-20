"""Tests del serializador TRE ES 3.1.

Ejecutar:  TRE_ROM=ruta/PkmnTeamRocket.gba python3 -m unittest discover -s tests
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

from tre_pokemon import (Catalog, MonSpec, encode_mon, decode_mon, encode_party,  # noqa: E402
                         decode_party, parse_showdown, calc_stats, SUBSTRUCT_OFFSETS)
from tre_rom import ROM_BASE  # noqa: E402

ROM_PATH = os.environ.get("TRE_ROM", os.path.join(HERE, "..", "rom.gba"))
PROBE = os.path.join(HERE, "..", "out", "probe_tre_es31.lua")
CAT = Catalog.from_rom(ROM_PATH)


def full(stats):
    return {k: stats for k in ("hp", "atk", "def", "spe", "spa", "spd")}


def garchomp_spec(**kw):
    base = dict(species=CAT.species_id("Garchomp"), level=100, nature="Alegre",
                evs={"hp": 4, "atk": 252, "def": 0, "spe": 252, "spa": 0, "spd": 0},
                moves=[CAT.move_id("Terremoto"), CAT.move_id("Garra Dragón")])
    base.update(kw)
    return MonSpec(**base)


class TestLayout(unittest.TestCase):
    def test_substruct_table_matches_rom(self):
        addr = 0x08975588
        rom_tbl = tuple(tuple(CAT.rom.read(addr + 24 * t, 24)) for t in range(4))
        self.assertEqual(rom_tbl, SUBSTRUCT_OFFSETS)

    def test_every_personality_mod_is_a_permutation(self):
        for m in range(24):
            self.assertEqual(sorted(SUBSTRUCT_OFFSETS[t][m] for t in range(4)), [0, 1, 2, 3])


class TestEncode(unittest.TestCase):
    def test_size_checksum_and_flags(self):
        blob = encode_mon(garchomp_spec(), CAT)
        self.assertEqual(len(blob), 100)
        d = decode_mon(blob)
        self.assertTrue(d["checksumOk"])
        self.assertTrue(d["hasSpecies"])
        self.assertFalse(d["isBadEgg"])
        self.assertFalse(d["isEgg"])
        self.assertEqual(d["language"], 7)

    def test_known_stats_garchomp_jolly(self):
        # Valores de referencia de Showdown para Garchomp Alegre 4/252/252, IV 31, nv 100
        st = calc_stats(garchomp_spec(), CAT)
        self.assertEqual(st, {"hp": 358, "atk": 359, "def": 226, "spe": 333, "spa": 176, "spd": 206})

    def test_roundtrip_fields(self):
        spec = garchomp_spec(item=CAT.item_id("Garchompita Z"), ability_slot=2,
                             nickname="Tiburoncete", shiny=True, gender="F", friendship=255,
                             ivs={"hp": 31, "atk": 30, "def": 29, "spe": 28, "spa": 0, "spd": 1},
                             pp_bonuses=0b11000000)
        d = decode_mon(encode_mon(spec, CAT))
        self.assertEqual(d["species"], spec.species)
        self.assertGreater(d["heldItem"], 1023)               # necesita los 11 bits de TRE
        self.assertEqual(d["heldItem"], spec.item)
        self.assertEqual(d["abilityNum"], 2)
        self.assertEqual(d["nickname"], "Tiburoncete")        # 11 caracteres
        self.assertEqual(d["shinyModifier"], 1)
        self.assertEqual(d["friendship"], 255)
        self.assertEqual(d["ivs"], spec.ivs)
        self.assertEqual(d["evs"], spec.evs)
        self.assertEqual(d["moves"][:2], spec.moves)
        self.assertEqual(d["hiddenNature"], 13)               # Alegre (Jolly)
        self.assertEqual(d["personality"] % 25, 13)
        self.assertLess(d["personality"] & 0xFF, CAT.gender_ratio(spec.species))  # hembra

    def test_level_150_exp_needs_24_bits(self):
        spec = garchomp_spec(level=150)
        d = decode_mon(encode_mon(spec, CAT))
        self.assertEqual(d["level"], 150)
        self.assertGreaterEqual(d["experience"], 1 << 21)
        self.assertEqual(d["experience"], CAT.exp_for_level(spec.species, 150))

    def test_pp_bonuses(self):
        eq = CAT.move_id("Terremoto")
        d = decode_mon(encode_mon(garchomp_spec(moves=[eq], pp_bonuses=0b11), CAT))
        self.assertEqual(d["pp"][0], CAT.move_pp(eq) * 8 // 5)

    def test_tampering_breaks_checksum(self):
        blob = bytearray(encode_mon(garchomp_spec(), CAT))
        blob[0x30] ^= 0x01
        self.assertFalse(decode_mon(bytes(blob))["checksumOk"])

    def test_deterministic(self):
        self.assertEqual(encode_mon(garchomp_spec(), CAT), encode_mon(garchomp_spec(), CAT))

    def test_party_padding(self):
        party = encode_party([garchomp_spec()], CAT)
        self.assertEqual(len(party), 600)
        self.assertEqual(party[100:], bytes(500))
        self.assertIsNone(decode_party(party)[1])

    def test_rejects_invalid(self):
        with self.assertRaises(ValueError):
            encode_mon(garchomp_spec(level=151), CAT)
        with self.assertRaises(ValueError):
            encode_mon(garchomp_spec(evs=full(252)), CAT)


class TestShowdown(unittest.TestCase):
    TEAM = """Tiburón (Garchomp) @ Restos
Habilidad: Piel Tosca
Nivel: 100
EVs: 252 Atk / 4 SpD / 252 Spe
Jolly Nature
- Terremoto
- Garra Dragón
- Danza Espada
- Roca Afilada

Mewtwo @ Vidasfera
Ability: Presión
Level: 70
IVs: 0 Atk
Naturaleza: Modesta
- Psíquico
- Esfera Aural
"""

    def test_parse_and_encode(self):
        specs = parse_showdown(self.TEAM, CAT)
        self.assertEqual(len(specs), 2)
        g, m = specs
        self.assertEqual(g.nickname, "Tiburón")
        self.assertEqual(g.item, CAT.item_id("Restos"))
        self.assertEqual(g.ability_slot, 2)
        self.assertEqual(g.evs["atk"], 252)
        self.assertEqual(m.ivs["atk"], 0)
        self.assertEqual(m.level, 70)
        party = decode_party(encode_party(specs, CAT))
        self.assertTrue(all(p["checksumOk"] for p in party[:2]))
        self.assertEqual(party[0]["nickname"], "Tiburón")

    def test_unknown_names_fail_loudly(self):
        with self.assertRaises(KeyError):
            parse_showdown("Garchomp\n- Earthquake", CAT)


class TestProbeAgreesWithSerializer(unittest.TestCase):
    """Carga probe_tre_es31.lua con un emulador simulado y comprueba que su
    decodificador acepta lo que genera el serializador."""

    def test_probe_decodes_injected_party(self):
        try:
            from lupa import LuaRuntime
        except ImportError:
            self.skipTest("lupa no instalado")
        specs = [garchomp_spec(level=150, item=CAT.item_id("Garchompita Z")),
                 garchomp_spec(species=CAT.species_id("Pikachu"), level=5, moves=[CAT.move_id("Impactrueno")],
                               evs=full(0), nature="Modesta")]
        party = encode_party(specs, CAT)
        ram = {0x020395C8 + i: b for i, b in enumerate(party)}
        rom = CAT.rom.data

        def rd(addr, n):
            if addr >= ROM_BASE:
                return int.from_bytes(rom[addr - ROM_BASE:addr - ROM_BASE + n], "little")
            return int.from_bytes(bytes(ram.get(addr + i, 0) for i in range(n)), "little")

        logs = []
        L = LuaRuntime(unpack_returned_tuples=True)
        g = L.globals()
        mk = L.eval("function(r, log) return {"
                    " read8=function(self,a) return r(a,1) end,"
                    " read16=function(self,a) return r(a,2) end,"
                    " read32=function(self,a) return r(a,4) end,"
                    " getGameTitle=function() return 'POKEMON EMER' end,"
                    " getGameCode=function() return 'AGB-BPEE' end}, "
                    "{log=function(self,s) log(s) end}, {add=function() end} end")
        emu, console, callbacks = mk(rd, logs.append)
        g.emu, g.console, g.callbacks = emu, console, callbacks
        with open(PROBE, encoding="utf-8") as fh:
            L.execute(fh.read())
        out = "\n".join(logs)
        self.assertIn("CONFIRMADO", out, out)
        self.assertIn("nv=150", out)
        self.assertNotIn("REVISAR", out, out)


if __name__ == "__main__":
    unittest.main()
