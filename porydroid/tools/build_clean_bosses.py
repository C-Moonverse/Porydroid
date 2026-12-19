"""Genera data/tre/jefes/jefes_hard_limpios.json: los 211 combates hard con nombres canónicos TRE.
Conserva el texto original de cada campo en `origen` (nada se pierde) y añade los campos resueltos.
Uso: python3 tools/build_clean_bosses.py"""
import sys, json, glob
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import boss_names as B

out, tot, sin = [], 0, []
for f in sorted(glob.glob(str(ROOT / "data" / "*hard.json"))):
    d = json.load(open(f, encoding="utf-8"))
    for b in d["battles"]:
        team = []
        for m in b["team"]:
            n = B.normalize_mon(m, b["id"])
            tot += 1
            if n["sin_resolver"]:
                sin.append((b["id"], m["name"], n["sin_resolver"]))
            team.append({
                "especie": n["species_tre"], "forma_index": n["form_index"], "nombre": n["name_tre"] or m["name"],
                "nivel": m.get("level"), "objeto": n["item_tre"], "naturaleza": m.get("nature"),
                "habilidad": n["ability_tre"], "movimientos": n["moves_tre"],
                "ivs": m.get("ivs"), "evs": m.get("evs"),
                "registro_treguia": not any("sin registro" in x for x in n["sin_resolver"]),
                "origen": {k: m.get(k) for k in ("name", "item", "ability", "moves")},
            })
        out.append({"id": b["id"], "temporada": b["season"], "region": b["region"], "categoria": b["category"],
                    "lugar": b["location"], "entrenador": b["trainer"], "dificultad": b["difficulty"],
                    "notas": b.get("battle_notes") or b.get("notes"), "equipo": team})
dest = ROOT / "data" / "tre" / "jefes"
dest.mkdir(parents=True, exist_ok=True)
(dest / "jefes_hard_limpios.json").write_text(json.dumps({"fuente": "data/*_misiones_secundarias_hard.json + boss_manual_map.json",
    "combates": len(out), "pokemon": tot, "sin_resolver": [{"combate": a, "pokemon": b, "campos": c} for a, b, c in sin],
    "battles": out}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "combates,", tot, "pokémon; con avisos:", len(sin))
for x in sin: print("  ", x)
