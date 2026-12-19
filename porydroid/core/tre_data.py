"""
Carga perezosa de datos TRE (oleadas Guía → Porydroid).
No sustituye dex.json del motor; amplía amenazas, ítems y corpus.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
TRE = ROOT / "data" / "tre"


def _load(path: Path) -> Any:
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def items_by_id() -> Dict[str, Dict[str, Any]]:
    data = _load(TRE / "oleada1" / "items_tre.json") or []
    out = {}
    if isinstance(data, list):
        for it in data:
            if isinstance(it, dict) and it.get("id") is not None:
                out[str(it["id"])] = it
    elif isinstance(data, dict):
        out = {str(k): v for k, v in data.items()}
    return out


@lru_cache(maxsize=1)
def items_by_name() -> Dict[str, Dict[str, Any]]:
    out = {}
    for it in items_by_id().values():
        n = (it.get("name") or "").strip().lower()
        if n:
            out[n] = it
    return out


def item_icon_path(item_id: Optional[str] = None, name: Optional[str] = None) -> Optional[str]:
    """Ruta web relativa si el PNG existe en static o assets empaquetados."""
    it = None
    if item_id and str(item_id) in items_by_id():
        it = items_by_id()[str(item_id)]
    elif name:
        it = items_by_name().get(name.strip().lower())
    if not it:
        return None
    iid = str(it.get("id"))
    # prefer project static
    candidates = [
        ROOT / "web" / "assets" / "items_icons" / f"{iid}.png",
        ROOT / "assets" / "items_icons" / f"{iid}.png",
    ]
    for p in candidates:
        if p.exists():
            return f"/assets/items_icons/{iid}.png"
    return None


@lru_cache(maxsize=1)
def boss_usage() -> Dict[str, List[Dict[str, Any]]]:
    """name.lower() -> list of trainer appearances."""
    data = _load(TRE / "oleada2" / "boss_usage_tre.json") or []
    out: Dict[str, List[Dict[str, Any]]] = {}
    if isinstance(data, list):
        for row in data:
            if not isinstance(row, dict):
                continue
            name = (row.get("species") or row.get("name") or row.get("mon") or "").strip()
            if not name:
                # maybe nested
                continue
            out.setdefault(name.lower(), []).append(row)
    elif isinstance(data, dict):
        for k, v in data.items():
            out[str(k).lower()] = v if isinstance(v, list) else [v]
    return out


@lru_cache(maxsize=1)
def corpus_threats() -> List[Dict[str, Any]]:
    data = _load(TRE / "oleada4" / "corpus_threats_tre.json") or []
    return data if isinstance(data, list) else []


def residual_threats_for_team(member_names: List[str], limit: int = 12) -> List[Dict[str, Any]]:
    """Amenazas frecuentes del hard TRE ausentes en el equipo del usuario."""
    have = {str(n).lower().strip() for n in member_names if n}
    scored: Dict[str, Dict[str, Any]] = {}
    for row in corpus_threats():
        if not isinstance(row, dict):
            continue
        name = (row.get("species_name") or row.get("species") or row.get("name") or row.get("enemy") or "").strip()
        if not name or name.lower() in have:
            continue
        key = name.lower()
        cnt = int(row.get("usage_count") or row.get("count") or 1)
        scored[key] = {
            "enemy": name,
            "count": cnt,
            "level": row.get("max_level") or row.get("level"),
            "trainers": (row.get("sample_trainers") or [])[:3],
            "source": "corpus_threats_tre",
        }
    ordered = sorted(scored.values(), key=lambda x: -int(x.get("count") or 0))
    return ordered[:limit]



@lru_cache(maxsize=1)
def trainers_hard() -> List[Dict[str, Any]]:
    data = _load(TRE / "oleada1" / "trainers_hard_tre.json") or []
    return data if isinstance(data, list) else list((data or {}).values())


def dex_entry(species_id: Optional[int] = None, name: Optional[str] = None) -> Optional[Dict[str, Any]]:
    entries = _load(TRE / "oleada1" / "dex_entries_tre.json") or []
    if not isinstance(entries, list):
        return None
    if species_id is not None:
        for e in entries:
            if e.get("species_id") == species_id or e.get("form_id") == species_id:
                return e
    if name:
        nl = name.lower().strip()
        for e in entries:
            if str(e.get("name", "")).lower() == nl:
                return e
    return None
