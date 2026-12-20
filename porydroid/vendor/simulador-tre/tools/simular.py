"""CLI de la Fase 3: combate directo sin overworld (headless).

    python3 simular.py PkmnTeamRocket.gba jugador.txt rival.txt --dificultad dificil [--doble]

Los equipos van en formato Showdown con nombres en español. El jugador pulsa A
automáticamente (usa siempre el primer movimiento): sirve para validar el motor,
no para jugar. El juego interactivo llega con la app de la Fase 4.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import Emu  # noqa: E402
from tre_pokemon import Catalog, parse_showdown  # noqa: E402
import tre_battle as B  # noqa: E402

BOOT_FRAMES = 600   # hasta la pantalla de título: estado base neutro


def base_state(emu, cache):
    if os.path.exists(cache):
        emu.load_state(open(cache, "rb").read())
    else:
        emu.run(BOOT_FRAMES)
        open(cache, "wb").write(emu.save_state())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("jugador")
    ap.add_argument("rival")
    ap.add_argument("--dificultad", default="normal", choices=sorted(B.DIFFICULTY_AI))
    ap.add_argument("--doble", action="store_true")
    ap.add_argument("--max-frames", type=int, default=60000)
    ap.add_argument("--captura", default="")
    a = ap.parse_args()

    cat = Catalog.from_rom(a.rom)
    player = parse_showdown(open(a.jugador, encoding="utf-8").read(), cat)
    enemy = parse_showdown(open(a.rival, encoding="utf-8").read(), cat)
    for k, s in enumerate(enemy):
        s.seed += 100 + k            # personalities distintos a los del jugador

    t0 = time.time()
    emu = Emu(a.rom)
    base_state(emu, os.path.join("/tmp", "tre_base_title.state"))
    B.start_battle(emu, player, enemy, cat, a.dificultad, a.doble)
    f0 = emu.frames
    while emu.frames - f0 < a.max_frames and not emu.r8(B.A["gBattleOutcome"]):
        emu.press("A", hold=4, after=26)
    res = B.outcome(emu) or "sin terminar"
    if a.captura:
        emu.screenshot(a.captura)
    print(f"resultado={res} frames={emu.frames - f0} tiempo_real={time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
