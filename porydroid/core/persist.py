"""Persistencia de builds, equipos, recientes y último análisis (v0.7)."""

from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

SAVE_DIR = Path(__file__).resolve().parent.parent / "saves"
BUILDS_FILE = SAVE_DIR / "builds.json"
TEAMS_FILE = SAVE_DIR / "teams.json"
RECENTS_FILE = SAVE_DIR / "recents.json"
LAST_ANALYSIS_FILE = SAVE_DIR / "last_analysis.json"


def _ensure():
    SAVE_DIR.mkdir(parents=True, exist_ok=True)


def _load(path: Path) -> Any:
    _ensure()
    if not path.exists():
        return [] if path != LAST_ANALYSIS_FILE else None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return [] if path != LAST_ANALYSIS_FILE else None


def _save(path: Path, data: Any):
    _ensure()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _safe_name(label: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in str(label))[:40]


# ---------- Builds ----------

def save_build(config, label=None, name=None, result_summary=None):
    """Guarda build. Opcional: resumen del último análisis."""
    if isinstance(config, str) and isinstance(label, dict):
        name, config = config, label
        label = name
    builds = _load(BUILDS_FILE) or []
    lab = label or name or (config or {}).get("name", "build")
    entry = {
        "label": lab,
        "saved_at": _now(),
        "config": config,
        "summary": result_summary,
    }
    builds = [b for b in builds if b.get("label") != lab]
    builds.insert(0, entry)
    builds = builds[:40]
    _save(BUILDS_FILE, builds)
    safe = _safe_name(lab)
    with open(SAVE_DIR / f"build_{safe}.json", "w", encoding="utf-8") as f:
        json.dump(entry, f, ensure_ascii=False, indent=2)
    push_recent_mon((config or {}).get("name") or lab)
    return entry


def list_builds() -> List[Dict]:
    builds = _load(BUILDS_FILE) or []
    if builds:
        return builds
    _ensure()
    out = []
    for p in sorted(SAVE_DIR.glob("build_*.json")):
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "config" in data:
                out.append(data)
            else:
                out.append({"label": p.stem.replace("build_", ""), "saved_at": "", "config": data})
        except Exception:
            out.append({"label": p.stem.replace("build_", ""), "saved_at": "", "config": {}})
    return out


def load_build(index_or_stem) -> Optional[Dict]:
    builds = list_builds()
    if isinstance(index_or_stem, int):
        if 0 <= index_or_stem < len(builds):
            return builds[index_or_stem].get("config")
        return None
    for b in builds:
        if b.get("label") == index_or_stem:
            return b.get("config")
    path = SAVE_DIR / f"build_{_safe_name(str(index_or_stem))}.json"
    if path.exists():
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data.get("config", data)
    return None


def delete_build(index_or_label) -> bool:
    builds = list_builds()
    lab = None
    if isinstance(index_or_label, int):
        if 0 <= index_or_label < len(builds):
            lab = builds[index_or_label].get("label")
            builds.pop(index_or_label)
    else:
        lab = str(index_or_label)
        builds = [b for b in builds if b.get("label") != lab]
    if lab is None:
        return False
    _save(BUILDS_FILE, builds)
    p = SAVE_DIR / f"build_{_safe_name(lab)}.json"
    if p.exists():
        p.unlink()
    return True


# ---------- Teams ----------

def save_team(member_configs, label=None, name=None, result_summary=None):
    if isinstance(member_configs, str) and isinstance(label, list):
        name, member_configs = member_configs, label
        label = name
    teams = _load(TEAMS_FILE) or []
    names = [c.get("name", "?") for c in (member_configs or [])]
    lab = label or name or " + ".join(names[:3])
    entry = {
        "label": lab,
        "saved_at": _now(),
        "members": member_configs,
        "names": names,
        "summary": result_summary,
    }
    teams = [t for t in teams if t.get("label") != lab]
    teams.insert(0, entry)
    teams = teams[:25]
    _save(TEAMS_FILE, teams)
    push_recent_team(names)
    return entry


def list_teams() -> List[Dict]:
    return _load(TEAMS_FILE) or []


def load_team(index_or_stem) -> Optional[List]:
    teams = list_teams()
    if isinstance(index_or_stem, int):
        if 0 <= index_or_stem < len(teams):
            return teams[index_or_stem].get("members")
        return None
    for t in teams:
        if t.get("label") == index_or_stem:
            return t.get("members")
    return None


def delete_team(index_or_label) -> bool:
    teams = list_teams()
    if isinstance(index_or_label, int):
        if 0 <= index_or_label < len(teams):
            teams.pop(index_or_label)
            _save(TEAMS_FILE, teams)
            return True
        return False
    new = [t for t in teams if t.get("label") != str(index_or_label)]
    if len(new) == len(teams):
        return False
    _save(TEAMS_FILE, new)
    return True


# ---------- Recientes (disco) ----------

def _recents_default():
    return {"mons": [], "teams": []}


def push_recent_mon(name: str):
    if not name:
        return
    data = _load(RECENTS_FILE) or _recents_default()
    if not isinstance(data, dict):
        data = _recents_default()
    mons = [n for n in data.get("mons", []) if n != name]
    mons.insert(0, name)
    data["mons"] = mons[:15]
    _save(RECENTS_FILE, data)


def push_recent_team(names: List[str]):
    if not names:
        return
    data = _load(RECENTS_FILE) or _recents_default()
    if not isinstance(data, dict):
        data = _recents_default()
    key = " / ".join(names)
    teams = [t for t in data.get("teams", []) if t.get("key") != key]
    teams.insert(0, {"key": key, "names": list(names), "at": _now()})
    data["teams"] = teams[:10]
    _save(RECENTS_FILE, data)


def get_recents() -> Dict:
    data = _load(RECENTS_FILE)
    if not isinstance(data, dict):
        return _recents_default()
    return {"mons": data.get("mons") or [], "teams": data.get("teams") or []}


# ---------- Último análisis (auto) ----------

def save_last_analysis(kind: str, payload: Dict):
    """kind: 'mon' | 'team'."""
    _save(LAST_ANALYSIS_FILE, {
        "kind": kind,
        "saved_at": _now(),
        "payload": payload,
    })


def load_last_analysis() -> Optional[Dict]:
    return _load(LAST_ANALYSIS_FILE)


# ---------- Comparador ----------

def compare_builds(cfg_a: Dict, cfg_b: Dict, res_a: Optional[Dict] = None,
                   res_b: Optional[Dict] = None) -> Dict:
    """Comparación básica de dos builds (config + métricas opcionales)."""
    def _line(cfg):
        return {
            "name": cfg.get("name"),
            "level": cfg.get("level"),
            "nature": cfg.get("nature"),
            "item": cfg.get("item"),
            "ability": cfg.get("ability"),
            "coverage": cfg.get("coverage"),
            "evs": cfg.get("evs"),
        }
    out = {"a": _line(cfg_a or {}), "b": _line(cfg_b or {}), "diffs": []}
    for key in ("name", "level", "nature", "item", "ability"):
        va, vb = (cfg_a or {}).get(key), (cfg_b or {}).get(key)
        if va != vb:
            out["diffs"].append({"field": key, "a": va, "b": vb})
    if res_a and res_b:
        metrics = {}
        for k in ("SE%", "OUT%", "CLEAN%", "THR%", "teams_cleared_pct", "score"):
            if k in res_a or k in res_b:
                metrics[k] = {"a": res_a.get(k), "b": res_b.get(k)}
        out["metrics"] = metrics
    return out


def compare_teams(members_a: List[Dict], members_b: List[Dict],
                  res_a: Optional[Dict] = None, res_b: Optional[Dict] = None) -> Dict:
    names_a = [m.get("name") for m in (members_a or [])]
    names_b = [m.get("name") for m in (members_b or [])]
    out = {
        "a": names_a,
        "b": names_b,
        "only_a": [n for n in names_a if n not in names_b],
        "only_b": [n for n in names_b if n not in names_a],
        "shared": [n for n in names_a if n in names_b],
    }
    if res_a and res_b:
        out["metrics"] = {
            k: {"a": res_a.get(k), "b": res_b.get(k)}
            for k in ("score", "grade", "team_SE%", "team_OUT%", "team_CLEAN%", "team_THR%")
            if k in res_a or k in res_b
        }
    return out
