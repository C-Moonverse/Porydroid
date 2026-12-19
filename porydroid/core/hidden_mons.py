"""Formas no obtenibles / teóricas que no deben existir en la app."""
from __future__ import annotations

import re
import unicodedata

_RAW = [
    "Rampardos X",
    "Bastiodon X",
    "Tyrantrum X",
    "Archeops X",
    "Regirock X",
    "Regice Y",
    "Registeel Z",
    "Deoxys Ataque Y",
    "Deoxys Velocidad Y",
    "Genesect X",
    "Genesect Y",
    "Lapras&",
    "Empoleon&",
    "Infernape&",
    "Mesprit&",
    "Serperior&",
    "Haxorus&",
    "Weavile&",
    "Aegislash&",
    "Hydreigon&",
    "Goodra&",
    "Celebi Primal",
    "Jirachi Primal",
    "Victini Primal",
    "Magnezone Z",
    "Charizard Z",
    "Venusaur Z",
    "Articuno Z",
    "Moltres Z",
]


def canon(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().strip().replace("–", "-").replace("—", "-")
    s = s.replace("&", " & ")
    s = re.sub(r"[\s_\-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.replace(" & ", "&")


_BANNED = {canon(x) for x in _RAW}
_COMPACT = {b.replace(" ", "") for b in _BANNED}


def is_hidden(name: str) -> bool:
    if not name:
        return False
    c = canon(name)
    if c in _BANNED:
        return True
    compact = c.replace(" ", "")
    return compact in _COMPACT


def hidden_names():
    return list(_RAW)
