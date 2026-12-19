"""Genera las tablas español->inglés para Showdown a partir de los CSV de PokeAPI (data/tre/showdown/*.csv)
y los catálogos TRE. Solo acepta coincidencias exactas o abreviaturas inequívocas; el resto va a `sin_mapear`.
Salida: data/tre/showdown/showdown_tables.json"""
import sys, csv, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import tre_store as S
from core.boss_names import _tokens, _abbrev_match

D = ROOT / "data" / "tre" / "showdown"
SD = json.loads((D / "showdown_dump.json").read_text(encoding="utf-8"))  # volcado de @pkmn/dex (nombres reales de Showdown)
SD_ITEMS = {S.norm(i["name"]): i for i in SD["items"]}
SD_SPECIES = {S.norm(i["name"]): i for i in SD["species"]}
SD_MEGA = {i["mega"]: i["name"] for i in SD["items"] if i.get("mega")}  # "Blastoise-Mega" -> "Blastoisinite"

def names(csvname, idcol):
    es, en = {}, {}
    for r in csv.DictReader(open(D / csvname, encoding="utf-8")):
        if r["local_language_id"] == "7": es[r[idcol]] = r["name"]
        if r["local_language_id"] == "9": en[r[idcol]] = r["name"]
    return es, en

def match(tre_name, es_by_norm, es_tokens):
    n = S.norm(tre_name)
    if n in es_by_norm: return "exact", es_by_norm[n]
    qt = _tokens(tre_name)
    hits = {i for i, t in es_tokens if _abbrev_match(qt, t)}
    if len(hits) == 1: return "abbrev", next(iter(hits))
    pref = {i for k, i in es_by_norm.items() if len(n) >= 5 and k.startswith(n)}
    if len(pref) == 1: return "abbrev", next(iter(pref))
    return None, None

out = {"items": {}, "species": {}, "natures": {}, "forms": {}, "sin_mapear": {"items": [], "species": [], "natures": [], "forms": [], "abilities": [], "moves": []}}

# ---- objetos: 1) igual que Showdown, 2) por `code` interno de la ROM (CHOICE_BAND -> Choice Band),
#                3) por nombre ES oficial (PokeAPI), 4) megapiedra por parecido de nombre. Todo validado contra Showdown.
es, en = names("item_names.csv", "item_id")
es_norm = {S.norm(v): k for k, v in es.items()}
es_tok = [(k, _tokens(v)) for k, v in es.items()]
MANUAL_ITEMS = {"Orbe Rojo": "Red Orb", "Orbe Azul": "Blue Orb"}  # nombres oficiales sin ambigüedad
mega_species = {S.norm(sd["name"]): sd["name"] for sd in SD["species"] if sd["forme"].startswith("Mega")}
import difflib
def mega_by_name(name):
    stem = re.sub(r"(nita|ita|nite|ite)(\s*[XYZ])?(-[XY])?$", "", name.strip(), flags=re.I)
    suf = re.search(r"([XYZ])$", name.strip())
    cands = []
    for mk, st in SD_MEGA.items():
        base = mk.split("-Mega")[0]
        if S.norm(base)[:len(S.norm(stem))] == S.norm(stem) or difflib.SequenceMatcher(None, S.norm(base), S.norm(stem)).ratio() >= 0.85:
            cands.append((mk, st))
    if suf:
        cands = [c for c in cands if c[0].endswith("-" + suf.group(1))] or cands
    else:  # sin letra: preferir la megapiedra "simple" si existe
        plain = [c for c in cands if not re.search(r"-Mega-[XYZ]$", c[0])]
        cands = plain or cands
    return cands[0][1] if len(cands) == 1 else None
for r in S._load("oleada1/items_tre.json"):
    nm = r["name"]; code = (r.get("code") or "")
    sd = None; lv = None
    if S.norm(nm) in SD_ITEMS:
        sd, lv = SD_ITEMS[S.norm(nm)]["name"], "igual_showdown"
    elif nm in MANUAL_ITEMS and S.norm(MANUAL_ITEMS[nm]) in SD_ITEMS:
        sd, lv = SD_ITEMS[S.norm(MANUAL_ITEMS[nm])]["name"], "manual_oficial"
    elif re.fullmatch(r"[A-Z][A-Z_]+", code) and code not in ("MEGA_STONE", "PRIMAL_ORB", "Z_CRYSTAL") and S.norm(code.replace("_", " ")) in SD_ITEMS:
        sd, lv = SD_ITEMS[S.norm(code.replace("_", " "))]["name"], "code_rom"
    else:
        l2, iid = match(nm, es_norm, es_tok)
        if iid and iid in en and S.norm(en[iid]) in SD_ITEMS:
            sd, lv = SD_ITEMS[S.norm(en[iid])]["name"], "es_oficial_" + l2
        elif code == "MEGA_STONE":
            m = mega_by_name(nm)
            if m: sd, lv = m, "megapiedra_por_nombre"
    if sd: out["items"][nm] = {"en": sd, "nivel": lv}
    else: out["sin_mapear"]["items"].append(f"{nm} [{code}]")

# ---- especies (base)
es, en = names("pokemon_species_names.csv", "pokemon_species_id")
es_norm = {S.norm(v): k for k, v in es.items()}
es_tok = [(k, _tokens(v)) for k, v in es.items()]
for sp in S._load("oleada1/species_tre.json"):
    n = S.norm(sp["name"])
    sid = es_norm.get(n)   # solo exacto: la abreviatura en especies da falsos positivos (p. ej. "Dun")
    cand = en.get(sid) if sid else None
    key = S.norm(cand) if cand else n   # si el nombre ES = EN (muchas), también vale
    if key in SD_SPECIES:
        out["species"][sp["name"]] = {"en": SD_SPECIES[key]["name"], "nivel": "exacto"}
    elif n in SD_SPECIES:
        out["species"][sp["name"]] = {"en": SD_SPECIES[n]["name"], "nivel": "igual_showdown"}
    else:
        out["sin_mapear"]["species"].append(sp["name"])

# ---- naturalezas (verificadas por efecto +/- contra natures_tre)
STAT = {"2": "atk", "3": "def", "4": "spa", "5": "spd", "6": "spe"}  # stat ids PokeAPI
nat_es, nat_en = names("nature_names.csv", "nature_id")
eff = {r["id"]: (STAT.get(r["increased_stat_id"]), STAT.get(r["decreased_stat_id"])) for r in csv.DictReader(open(D / "natures.csv", encoding="utf-8"))}
for r in S._load("oleada1/natures_tre.json"):
    nid = next((k for k, v in nat_es.items() if S.norm(v) == S.norm(r["name"])), None)
    if nid and nid in nat_en:
        ok = (r["plus"], r["minus"]) == (eff[nid][0], eff[nid][1]) if not r["is_neutral"] else eff[nid][0] == eff[nid][1]
        if ok:
            out["natures"][r["name"]] = {"en": nat_en[nid], "verificada_por_efecto": True}
            continue
        out["sin_mapear"]["natures"].append(f"{r['name']} (nombre coincide pero el efecto +/- no)")
    else:
        out["sin_mapear"]["natures"].append(r["name"])

# ---- formas -> nombre Showdown (solo reglas seguras + formas confirmadas por el usuario)
REG = {"alola": "Alola", "galar": "Galar", "hisui": "Hisui", "paldea": "Paldea"}
CONFIRMADAS = {  # (especie, índice) -> sufijo Showdown, confirmadas por el usuario/stats
 ("Darmanitan", 1): "Galar", ("Darmanitan", 3): "Galar-Zen", ("Urshifu", 2): "Gmax", ("Urshifu", 3): "Rapid-Strike-Gmax",
 ("Deoxys", 1): "Attack", ("Deoxys", 2): "Defense", ("Deoxys", 3): "Speed", ("Giratina", 1): "Origin",
 ("Shaymin", 1): "Sky", ("Thundurus", 1): "Therian", ("Tornadus", 1): "Therian", ("Landorus", 1): "Therian",
 ("Kyurem", 1): "White", ("Kyurem", 2): "Black", ("Calyrex", 1): "Ice", ("Calyrex", 2): "Shadow",
 ("Necrozma", 1): "Dusk-Mane", ("Necrozma", 2): "Dawn-Wings", ("Lycanroc", 1): "Midnight", ("Lycanroc", 2): "Dusk",
 ("Rotom", 1): "Heat", ("Rotom", 2): "Wash", ("Rotom", 3): "Frost", ("Rotom", 4): "Fan", ("Rotom", 5): "Mow",
 ("Dialga", 1): "Origin", ("Palkia", 1): "Origin", ("Urshifu", 1): "Rapid-Strike", ("Palafin", 1): "Hero",
 ("Ursaluna", 1): "Bloodmoon", ("Basculegion", 1): "F", ("Floette", 5): "Eternal", ("Darmanitan", 2): "Zen",
 ("Charizard", 1): "Mega-X", ("Charizard", 2): "Mega-Y", ("Mewtwo", 1): "Mega-X", ("Mewtwo", 2): "Mega-Y",
 ("Pikachu", 1): "Starter", ("Eevee", 1): "Starter",  # "Compañero" = forma inicial de Let's Go
}
TYPED = ("Arceus", "Silvally")  # formas por tipo: el sufijo sale del tipo único de la forma (validado contra Showdown)
for sp in S._load("oleada1/species_tre.json"):
    base = out["species"].get(sp["name"])
    forms = sp.get("forms") or []
    megas = [i for i, f in enumerate(forms) if f.get("form_key") == "mega"]
    for i, f in enumerate(forms):
        if i == 0: continue
        key = f"{sp['name']}|{i}"
        if not base:
            out["sin_mapear"]["forms"].append(f"{key} (especie base sin nombre EN)"); continue
        b = base["en"]; fk = f.get("form_key"); fn = f.get("name") or ""
        sd = None
        if (sp["name"], i) in CONFIRMADAS:
            sd = f"{b}-{CONFIRMADAS[(sp['name'], i)]}"
        elif sp["name"] in TYPED and fk == "alt" and len(f.get("types") or []) == 1 and f["types"][0] in S.TYPE_EN:
            sd = f"{b}-{S.TYPE_EN[f['types'][0]]}"
        elif fk == "mega" and len(megas) == 1:
            sd = f"{b}-Primal" if sp["name"] in ("Kyogre", "Groudon") else f"{b}-Mega"
        elif fk == "gmax":
            sd = f"{b}-Gmax" if "Gigamax" in fn else None
        elif fk == "reg":
            m = re.search(r"de (\w+)$", fn)
            if m and S.norm(m.group(1)) in REG: sd = f"{b}-{REG[S.norm(m.group(1))]}"
        if sd and S.norm(sd) in SD_SPECIES:
            out["forms"][key] = {"en": SD_SPECIES[S.norm(sd)]["name"], "nivel": "regla"}
        elif sd:
            out["sin_mapear"]["forms"].append(f"{key} -> {sd} (no existe en Showdown)")
        else: out["sin_mapear"]["forms"].append(f"{key} ({fn}, {fk})")

# ---- dos objetos/formas TRE distintos con el mismo nombre Showdown = ambiguo: se retiran (no se adivina)
for sec in ("items", "forms"):
    inv = {}
    for k, v in out[sec].items(): inv.setdefault(v["en"], []).append(k)
    for en_name, ks in inv.items():
        if len(ks) > 1:
            for k in ks:
                del out[sec][k]
                out["sin_mapear"][sec].append(f"{k} (ambiguo: varios TRE -> {en_name})")

# ---- movimiento sin name_en: nombre oficial inequívoco, validado contra Showdown
MOVES_FIX = {"Hachazo Pétreo": "Stone Axe"}
SD_MOVES = {S.norm(m) for m in SD["moves"]}
out["moves_extra"] = {k: v for k, v in MOVES_FIX.items() if S.norm(v) in SD_MOVES}
# ---- habilidades sin name_en (se listan; no se inventan)
out["sin_mapear"]["abilities"] = [a["name"] for a in S._load("oleada1/abilities_tre.json") if not a.get("name_en")]
out["sin_mapear"]["moves"] = [m["name"] for m in S._load("oleada1/moves_tre.json") if not m.get("name_en") and m["name"] not in out["moves_extra"]]

(D / "showdown_tables.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print({k: len(v) for k, v in out.items() if k != "sin_mapear"})
print({k: len(v) for k, v in out["sin_mapear"].items()})
