"""
Load dex.json and season battle JSONs.
Provides name normalization between Spanish battle names and English dex names.
"""

import json
import os
import re
from pathlib import Path
from .hidden_mons import is_hidden

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Rough Spanish -> English name map for common cases + forms
NAME_MAP = {
    "ferrotesta": "Iron Treads",
    "akueria": "Akueria",
    "boohoo": "Boohoo",
    "madaamu": "Madaamu",
    "trxatu": "Trxatu",
    "yanmteura": "Yanmteura",
    "wrongsparce": "Wrongsparce",
    "guardia": "Guardia",
    "ghost": "Ghost",
    "ghost primigenio": "Ghost Primal",
    "mewtwo armadura": "Mewtwo Armor",
    "zapdos-p": "Zapdos Primal",
    "zapdos p": "Zapdos Primal",
    "rapidash-&": "Rapidash&",
    "crobat-&": "Crobat&",
    "goodra-&": "Goodra&",
    "ninetales-&": "Ninetales&",
    "hypno-&": "Hypno&",
    "rhyperior-&": "Rhyperior&",
    "milotic-&": "Milotic&",
    "nidoking-x": "Nidoking X",
    "nidoqueen-y": "Nidoqueen Y",
    "porygonz-y": "Porygon-Z Y",
    "porygonz-x": "Porygon-Z X",
    "porygon-z": "Porygon-Z",
    "porygon3": "Porygon3",
    "deoxys-s": "Deoxys-S",
    "deoxys-d": "Deoxys-D",
    "landorus-t": "Landorus-T",
    "thundurus-t": "Thundurus-T",
    "tornadus-t": "Tornadus-T",
    "calyrex espectral": "Calyrex Shadow",
    "kyogre-p": "Kyogre Primal",
    "relicanth-p": "Relicanth Primal",
    "aerodactyl-p": "Aerodactyl Primal",
    "cradily-p": "Cradily Primal",
    "armaldo-p": "Armaldo Primal",
    "elective-x": "Electivire-X",
    "butterfree-&": "Butterfree&",
    "kingdra-&": "Kingdra&",
    "feraligatr&": "Feraligatr&",
    "serperior&": "Serperior&",
    "weavile&": "Weavile&",
    "aegislash&": "Aegislash&",
    "hydreigon&": "Hydreigon&",
    "volcarona&": "Volcarona&",
    "dragonite&": "Dragonite&",
    "jirachi&": "Jirachi&",
    "raikou&": "Raikou&",
    "entei&": "Entei&",
    "suicune&": "Suicune&",
    "palafin héroe": "Palafin Hero",
    "darmanitan-zen": "Darmanitan-Zen",
    "moltres galar": "Galarian Moltres",
    "articuno galar": "Galarian Articuno",
    "zapdos galar": "Galarian Zapdos",
    "ursaluna carmesí": "Bloodmoon Ursaluna",
    "lycanrock-dusk": "Lycanroc Dusk",
    "ting lu": "Ting-Lu",
    "urshifu": "Urshifu",
    "kommo-o": "Kommo-o",
    "sirfetch'd": "Sirfetch'd",
    "basculegion": "Basculegion",
    "gholdengo": "Gholdengo",
    "annihilape": "Annihilape",
    "kingambit": "Kingambit",
    "baxcalibur": "Baxcalibur",
    "archaludon": "Archaludon",
    "ferropúas": "Iron Thorns",
    "ferroverdor": "Iron Leaves",
    "furioseta": "Iron Boulder",
    "caminante del alba": "Walking Wake",
    "walking wake": "Walking Wake",
}

def normalize_name(name: str) -> str:
    if not name:
        return ""
    n = str(name).strip()
    low = n.lower().replace("  ", " ")
    if low in NAME_MAP:
        return NAME_MAP[low]
    # remove common suffixes/prefixes for matching
    clean = re.sub(r"\s*[&\-]\s*", "-", n)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean

class DataLoader:
    def __init__(self, data_dir=None):
        self.data_dir = Path(data_dir) if data_dir else DATA_DIR
        self.dex = []
        self.dex_by_name = {}
        self.seasons = {}
        self.obtencion = {}
        self._load_dex()
        self._load_seasons()
        self._load_obtencion()

    def _load_dex(self):
        path = self.data_dir / "dex.json"
        with open(path, encoding="utf-8") as f:
            self.dex = [p for p in json.load(f) if not is_hidden(p.get("n") or "")]
        for p in self.dex:
            key = p["n"].lower().strip()
            self.dex_by_name[key] = p
            # also store without mega/form prefixes for fuzzy
            base = re.sub(r"^(mega|primal|alolan|hisuian|galarian)\s+", "", key)
            if base not in self.dex_by_name:
                self.dex_by_name[base] = p

    def get_pokemon(self, name: str):
        """Return dex entry or None. Prefer exact / mapped names over partial."""
        if not name or is_hidden(name):
            return None
        raw = name.lower().strip()
        # 1) NAME_MAP exact
        mapped = NAME_MAP.get(raw) or NAME_MAP.get(raw.replace("-", " "))
        if mapped:
            mkey = mapped.lower().strip()
            if mkey in self.dex_by_name and not is_hidden(self.dex_by_name[mkey].get("n")):
                return self.dex_by_name[mkey]
            for k, v in self.dex_by_name.items():
                if is_hidden(v.get("n")):
                    continue
                if mkey == k or mkey in k:
                    return v
        # 2) exact keys
        candidates = [
            raw,
            re.sub(r"[^a-z0-9&\- ]", "", raw),
            raw.replace("-", " "),
            raw.replace(" ", "-"),
        ]
        for c in candidates:
            if c in self.dex_by_name and not is_hidden(self.dex_by_name[c].get("n")):
                return self.dex_by_name[c]
        # 3) startswith longer keys first
        best = None
        best_len = -1
        for k, v in self.dex_by_name.items():
            if k.startswith(raw) or raw.startswith(k):
                if len(k) > best_len:
                    best, best_len = v, len(k)
        if best is not None and not is_hidden(best.get("n")):
            return best
        # 4) contains
        for k, v in self.dex_by_name.items():
            if is_hidden(v.get("n")):
                continue
            if raw in k or k in raw:
                return v
        # 5) respaldo: la Dex legacy (dex.json) no tiene todas las especies TRE.
        #    Se consulta el store TRE, que es la fuente de verdad, y se devuelve con la misma forma.
        return _desde_store(name)


    def _load_seasons(self):
        files = {
            1: "kanto_temporada_1_misiones_secundarias_hard.json",
            2: "arch7_temporada_2_misiones_secundarias_hard.json",
            3: "johto_temporada_3_misiones_secundarias_hard.json",
            4: "dlc_neo_kanto_temporada_4_misiones_secundarias_hard.json",
            5: "hoenn_temporada_5_misiones_secundarias_hard.json",
        }
        for season, fname in files.items():
            path = self.data_dir / fname
            if path.exists():
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                self.seasons[season] = self._strip_hidden_battles(data.get("battles", []))

    def _strip_hidden_battles(self, battles):
        out = []
        for b in battles or []:
            team = [m for m in (b.get("team") or []) if not is_hidden(m.get("name") or "")]
            if len(team) != len(b.get("team") or []):
                b = dict(b)
                b["team"] = team
            if team:
                out.append(b)
        return out

    def get_battles(self, season: int = None):
        """Return list of battles. If season is None, all seasons."""
        if season is not None:
            return self.seasons.get(season, [])
        all_b = []
        for s in sorted(self.seasons.keys()):
            all_b.extend(self.seasons[s])
        return all_b


    def max_level_in_season(self, season=None):
        """Highest enemy level in the given season (or all)."""
        battles = self.get_battles(season)
        mx = 50
        for b in battles:
            for mon in b.get("team", []):
                lv = mon.get("level") or 0
                if lv > mx:
                    mx = lv
        return mx

    def sample_battles(self, season=None, n=3):
        """Return up to n random battles from the season."""
        import random
        battles = self.get_battles(season)
        if not battles:
            return []
        return random.sample(battles, min(n, len(battles)))


    def _load_obtencion(self):
        path = self.data_dir / "obtencion.json"
        if path.exists():
            import json
            with open(path, encoding="utf-8") as f:
                self.obtencion = json.load(f)

    def get_obtencion(self, name: str):
        if not name or not self.obtencion:
            return None
        import re
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        if key in self.obtencion:
            return self.obtencion[key].get("obtencion")
        # partial
        for k, v in self.obtencion.items():
            if key in k or k in key:
                return v.get("obtencion")
        return None

    def list_candidates(self, query: str = "", limit: int = 40):
        """Improved search: prioritizes starts-with, then contains, case-insensitive."""
        q = query.lower().strip()
        if not q:
            return [p["n"] for p in self.dex if not is_hidden(p.get("n")) ][:limit]
        starts = []
        contains = []
        for p in self.dex:
            name = p["n"]
            if is_hidden(name):
                continue
            low = name.lower()
            if low.startswith(q):
                starts.append(name)
            elif q in low:
                contains.append(name)
        results = starts + contains
        return results[:limit]


def _desde_store(name):
    """Entrada con la forma de dex.json construida desde el store TRE (tipos, stats y habilidades)."""
    try:
        from core import tre_store as S
        from core.type_chart import normalize_type
        c = S.form_card(name)
    except Exception:
        return None
    if not c:
        return None
    tipos = [normalize_type(t) for t in (c.get("types") or []) if t]
    bs = c.get("base_stats") or {}
    habilidades = [a.get("name") for a in (c.get("abilities") or []) if a.get("name")]
    return {
        "n": c.get("form_name") or name,
        "h": bs.get("hp"), "a": bs.get("atk"), "d": bs.get("def"),
        "sa": bs.get("spa"), "sd": bs.get("spd"), "s": bs.get("spe"),
        "t1": tipos[0] if tipos else None, "t2": tipos[1] if len(tipos) > 1 else None,
        "ab": habilidades, "c": False, "fuente": "tre_store",
    }
