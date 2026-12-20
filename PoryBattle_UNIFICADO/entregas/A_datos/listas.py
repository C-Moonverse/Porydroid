"""A1 — carga de listas de obtención / spoiler (PoryBattle)."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATOS = ROOT / "datos"
LISTAS_PATH = DATOS / "listas_obtencion.json"
NOMBRES_PATH = DATOS / "listas_obtencion_nombres.json"
FORMATOS_PATH = DATOS / "formatos.json"

def load_listas(path: Path | None = None) -> dict:
    p = path or LISTAS_PATH
    return json.loads(p.read_text(encoding="utf-8"))

def load_nombres(path: Path | None = None) -> dict:
    p = path or NOMBRES_PATH
    return json.loads(p.read_text(encoding="utf-8"))

def load_formatos(path: Path | None = None) -> dict:
    p = path or FORMATOS_PATH
    return json.loads(p.read_text(encoding="utf-8"))

def is_blocked(species_name: str, listas: dict | None = None) -> bool:
    """True si el nombre aparece en cualquier lista de bloqueo (formato limpio)."""
    data = listas or load_listas()
    name = species_name.strip()
    for status, names in data["by_status"].items():
        if status == "spoiler":
            # spoiler is overlay; still blocked
            pass
        if name in names:
            return True
    # also match entries by name field (mega notes etc.)
    for e in data.get("entries", []):
        if e["name"] == name:
            return True
    return False

def blocked_reasons(species_name: str, listas: dict | None = None) -> list[str]:
    data = listas or load_listas()
    name = species_name.strip()
    reasons = []
    for status, names in data["by_status"].items():
        if name in names:
            reasons.append(status)
    return reasons
