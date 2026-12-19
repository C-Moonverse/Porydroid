"""Audita los combates hard (data/*hard.json) contra el catálogo TRE.
Genera:
  data/tre/reconciliacion/boss_name_map.json      -> equivalencias ACEPTADAS (exacto/abreviatura/regional)
  data/tre/reconciliacion/boss_name_pending.json  -> lo que necesita decisión (con sugerencias; NO se aplica)
Uso: python3 tools/audit_bosses.py"""
import sys, json, glob, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import boss_names as B

OUT = ROOT / "data" / "tre" / "reconciliacion"
accepted = {k: {} for k in ("species", "move", "ability", "item")}
pending = {k: {} for k in ("species", "move", "ability", "item")}
stats = collections.Counter()
variants = {}
ov = {"move": "moves", "ability": "ability", "item": "item"}


def handle(kind, val, bid):
    if val in (None, "", "No item"):
        return
    if kind == "ability" and val in B.manual_map().get("ability_erronea", {}):
        return  # cubierto por mon_overrides
    parts = [p.strip() for p in val.split("/")] if kind == "ability" else [val]
    for p in parts:
        lv, nm, sg = B.resolve_species(p) if kind == "species" else B.resolve(kind, p)
        stats[(kind, lv)] += 1
        if lv in ("abbrev", "regional"):
            accepted[kind][p] = nm
        if lv in ("exact", "abbrev") and kind != "species":
            note = B.split_note(p)[1]
            if note:
                variants.setdefault(kind, {})[p] = {"base": nm, "nota": note}
                accepted[kind].setdefault(p, nm)
        elif lv in ("fuzzy", "none"):
            e = pending[kind].setdefault(p, {"veces": 0, "sugerencias": sg, "ejemplo": bid})
            e["veces"] += 1


for f in sorted(glob.glob(str(ROOT / "data" / "*hard.json"))):
    for b in json.load(open(f, encoding="utf-8"))["battles"]:
        for m in b["team"]:
            handle("species", m.get("name"), b["id"])
            for mv in m.get("moves", []):
                handle("move", mv, b["id"])
            handle("ability", m.get("ability"), b["id"])
            handle("item", m.get("item"), b["id"])

for k in pending:
    pending[k] = dict(sorted(pending[k].items(), key=lambda kv: -kv[1]["veces"]))
accepted["_variantes_con_nota"] = variants
(OUT / "boss_name_map.json").write_text(json.dumps(accepted, ensure_ascii=False, indent=1), encoding="utf-8")
(OUT / "boss_name_pending.json").write_text(json.dumps(pending, ensure_ascii=False, indent=1), encoding="utf-8")
for k in ("species", "move", "ability", "item"):
    tot = sum(v for (kk, _), v in stats.items() if kk == k)
    ok = sum(v for (kk, lv), v in stats.items() if kk == k and lv in ("exact", "abbrev", "regional", "manual", "sin_registro"))
    print(f"{k:8s} resueltos {ok}/{tot}  | aceptados por equivalencia: {len(accepted[k])} | pendientes distintos: {len(pending[k])}")
