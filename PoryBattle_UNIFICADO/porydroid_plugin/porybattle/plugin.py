"""
Plugin PoryBattle 0.3.0 — motor Python + opcional motor ROM (Node/WASM).

Expone:
  - engine:porybattle     → motor Python de respaldo
  - engine:porybattle_rom → combate real TRE vía conductor Node
  - reader:analitica
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import _bootstrap  # noqa: E402

# --- Motor Python (requiere núcleo Porydroid en path) ---------------------------------
_PY_OK = False
_py_err = None
Battle = None
replay = None
position_value = None
AnalyticsReader = None

try:
    import porybattle_engine as engine  # noqa: E402
    from porybattle_engine import Battle, replay, position_value  # noqa: E402,F401
    from analitica import AnalyticsReader  # noqa: E402
    _PY_OK = True
except Exception as e:  # pragma: no cover
    _py_err = repr(e)

# --- ROM -------------------------------------------------------------------------------
_ROM_OK = False
_rom_err = None
try:
    from rom.plugin_rom import run as _run_rom  # noqa: E402
    from rom.porybattle_rom_client import RomBattleClient  # noqa: E402,F401
    _ROM_OK = True
except Exception as e:  # pragma: no cover
    _rom_err = repr(e)

    def _run_rom(battle_input, publish):  # type: ignore
        raise RuntimeError("Motor ROM no disponible: " + (_rom_err or ""))


def run(battle_input: dict, publish):
    if not _PY_OK:
        raise RuntimeError(
            "Motor Python no disponible (¿falta Porydroid core?): " + (_py_err or "")
        )
    b = Battle(
        battle_input["battle_id"],
        battle_input.get("user_set") or battle_input["user_team"][0],
        battle_input.get("enemy_set") or battle_input["enemy_team"][0],
        difficulty=battle_input.get("difficulty", "normal"),
        seed=battle_input.get("seed", 0),
        user_team=battle_input.get("user_team"),
        enemy_team=battle_input.get("enemy_team"),
    )
    for ev in b.events:
        publish(ev)
    if battle_input.get("policy", "best") == "manual":
        for mv in battle_input.get("moves", []):
            for ev in b.step(mv):
                publish(ev)
            if b.finished:
                break
    else:
        for ev in b.autoplay("best"):
            publish(ev)
    return {
        "winner": b.winner,
        "turns": b.turn,
        "precision": b.precision_report(),
        "log": b.log(),
        "engine": "porybattle",
    }


def run_rom_engine(battle_input: dict, publish):
    bi = dict(battle_input)
    bi.setdefault("rom", os.environ.get("TRE_ROM"))
    bi.setdefault("sim", os.environ.get("TRE_SIM"))
    for cand in (
        Path(os.environ["PORYBATTLE_DRIVER"]) if os.environ.get("PORYBATTLE_DRIVER") else None,
        _HERE.parents[2] / "vendor" / "porybattle_rom" / "driver.js",
        _HERE.parents[3] / "vendor" / "porybattle_rom" / "driver.js",
        _HERE / "rom" / "driver.js",
    ):
        if cand is not None and cand.is_file():
            bi.setdefault("driver", str(cand))
            break
    bi.setdefault("server", str(_HERE / "rom" / "server.js"))
    out = _run_rom(bi, publish)
    if isinstance(out, dict):
        out = dict(out)
        out["engine"] = "porybattle_rom"
    return out


def capabilities() -> dict:
    ver = "0.3.0"
    vf = _HERE / "VERSION"
    if vf.is_file():
        ver = vf.read_text(encoding="utf-8").strip()
    return {
        "version": ver,
        "python_engine": _PY_OK,
        "python_import_error": _py_err,
        "rom_engine": _ROM_OK,
        "rom_import_error": _rom_err,
        "env": {
            "TRE_ROM": bool(os.environ.get("TRE_ROM")),
            "TRE_SIM": bool(os.environ.get("TRE_SIM")),
            "PORYBATTLE_DRIVER": bool(os.environ.get("PORYBATTLE_DRIVER")),
            "PORYDROID_HOME": bool(os.environ.get("PORYDROID_HOME")),
        },
        "node_extensions": sorted(p.name for p in (_HERE / "node_extensions").glob("*.js"))
        if (_HERE / "node_extensions").is_dir()
        else [],
    }


def register(host):
    if _PY_OK:
        host.register_engine("porybattle", run)
        if AnalyticsReader is not None:
            host.register_reader("analitica", AnalyticsReader())
    host.register_engine("porybattle_rom", run_rom_engine)
