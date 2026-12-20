"""Test de integración de la Fase 3 (requiere libretro-mgba)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
ROM_PATH = os.environ.get("TRE_ROM", os.path.join(HERE, "..", "rom.gba"))

try:
    from emu import Emu, CORE
    HAVE_CORE = os.path.exists(CORE)
except Exception:  # pragma: no cover
    HAVE_CORE = False


@unittest.skipUnless(HAVE_CORE, "núcleo libretro-mgba no instalado")
class TestDirectBattle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tre_pokemon import Catalog, MonSpec
        import tre_battle as B
        cls.B, cls.cat, cls.MonSpec = B, Catalog.from_rom(ROM_PATH), MonSpec
        cls.emu = Emu(ROM_PATH)
        cls.emu.run(600)
        cls.base = cls.emu.save_state()

    def mon(self, name, level, move, seed):
        return self.MonSpec(species=self.cat.species_id(name), level=level,
                            moves=[self.cat.move_id(move)], seed=seed)

    def test_single_battle_runs_to_victory(self):
        e, B = self.emu, self.B
        e.load_state(self.base)
        B.start_battle(e, [self.mon("Garchomp", 100, "Terremoto", 0)],
                       [self.mon("Pikachu", 30, "Impactrueno", 1)], self.cat, "competitivo")
        e.run(300)
        self.assertEqual(e.r16(B.A["gBattleMons"]), self.cat.species_id("Garchomp"))
        self.assertEqual(e.r16(B.A["gBattleMons"] + 0x68), self.cat.species_id("Pikachu"))
        self.assertEqual(B.ai_flags(e, 1), B.DIFFICULTY_AI["competitivo"])
        f0 = e.frames
        while e.frames - f0 < 20000 and not e.r8(B.A["gBattleOutcome"]):
            e.press("A", hold=4, after=26)
        self.assertEqual(B.outcome(e), "victoria")

    def test_double_battle_layout(self):
        e, B = self.emu, self.B
        e.load_state(self.base)
        P = [self.mon("Garchomp", 60, "Terremoto", 0), self.mon("Mewtwo", 60, "Psíquico", 1)]
        E = [self.mon("Pikachu", 60, "Impactrueno", 2), self.mon("Gyarados", 60, "Cascada", 3)]
        B.start_battle(e, P, E, self.cat, "dificil", double=True)
        e.run(900)
        got = [e.r16(B.A["gBattleMons"] + 0x68 * b) for b in range(4)]
        want = [self.cat.species_id(n) for n in ("Garchomp", "Pikachu", "Mewtwo", "Gyarados")]
        self.assertEqual(got, want)
        self.assertEqual(B.ai_flags(e, 1), B.ai_flags(e, 3))


if __name__ == "__main__":
    unittest.main()
