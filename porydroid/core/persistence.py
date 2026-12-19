"""Guardado simple de builds y equipos (JSON local)."""

import json
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SAVES_DIR = DATA_DIR / "saves"
SAVES_DIR.mkdir(parents=True, exist_ok=True)
BUILDS_FILE = SAVES_DIR / "builds.json"
TEAMS_FILE = SAVES_DIR / "teams.json"


def _load(path):
    if not path.exists():
        return []
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_build(config, label=None):
    builds = _load(BUILDS_FILE)
    entry = {
        "label": label or config.get("name", "build"),
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "config": config,
    }
    builds = [b for b in builds if b.get("label") != entry["label"]]
    builds.insert(0, entry)
    builds = builds[:30]
    _save(BUILDS_FILE, builds)
    return entry


def list_builds():
    return _load(BUILDS_FILE)


def load_build(index):
    builds = _load(BUILDS_FILE)
    if 0 <= index < len(builds):
        return builds[index]["config"]
    return None


def save_team(member_configs, label=None):
    teams = _load(TEAMS_FILE)
    names = [c.get("name", "?") for c in member_configs]
    entry = {
        "label": label or " + ".join(names[:3]),
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "members": member_configs,
        "names": names,
    }
    teams.insert(0, entry)
    teams = teams[:20]
    _save(TEAMS_FILE, teams)
    return entry


def list_teams():
    return _load(TEAMS_FILE)


def load_team(index):
    teams = _load(TEAMS_FILE)
    if 0 <= index < len(teams):
        return teams[index]["members"]
    return None
