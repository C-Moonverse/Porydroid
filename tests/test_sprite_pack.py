"""Valida que todas las formas TRE tienen sprite y que el pack es consistente."""
import json
import re
import unicodedata
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "porydroid"
PACK = json.loads((ROOT / "data" / "sprite_pack.json").read_text(encoding="utf-8"))
INDEX = json.loads((ROOT / "data" / "form_sprite_index.json").read_text(encoding="utf-8"))
SPECIES = json.loads((ROOT / "data" / "tre" / "oleada1" / "species_tre.json").read_text(encoding="utf-8"))
SPRITES = ROOT / "web" / "assets" / "renders_front"


def sprite_key(text):
    text = (text or "").replace("♀", "__female__").replace("♂", "__male__").lower()
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = text.replace("__female__", "♀").replace("__male__", "♂")
    return re.sub(r"[^a-z0-9♀♂]+", "", text)


def main():
    failures = []
    forms = 0
    index_forms = INDEX["forms"]
    if INDEX["form_count"] != len(index_forms):
        failures.append("form_count del índice no coincide")
    for species in SPECIES:
        key = sprite_key(species["name"])
        entries = PACK["f"].get(key) or []
        for form_index, form in enumerate(species["forms"]):
            forms += 1
            indexed = index_forms[forms - 1]
            if (indexed["species"], indexed["species_id"], indexed["form_id"],
                    indexed["form_index"], indexed["source_form_name"],
                    indexed["sprite_index"]) != (
                    species["name"], species["id"], form["form_id"], form_index,
                    form["name"], form["sprite_index"]):
                failures.append(f"índice desordenado: {species['name']} i={form_index}")
            if not indexed["sprite_assigned"]:
                failures.append(f"sprite sin asignar: {species['name']} i={form_index}")
            if indexed["sprite_file"] != f"web/assets/renders_front/{form['sprite_index']}.png":
                failures.append(f"ruta sprite incorrecta: {species['name']} i={form_index}")
            if not (ROOT / indexed["sprite_file"]).exists():
                failures.append(f"PNG índice ausente: {indexed['sprite_file']}")
            matches = [e for e in entries if e.get("i") == form_index and e.get("sprite") == form["sprite_index"]]
            if len(matches) != 1:
                failures.append(f"{species['name']} {form['name']} i={form_index}")
                continue
            entry = matches[0]
            if not (SPRITES / f"{entry['sprite']}.png").exists():
                failures.append(f"PNG ausente: {entry['sprite']}")
            if entry.get("base") != (form["form_key"] == "base"):
                failures.append(f"base incorrecta: {species['name']} i={form_index}")

    for name, value in PACK["p"].items():
        if len(value) != 3:
            failures.append(f"p inválido: {name}")
            continue
        if not (SPRITES / f"{value[1]}.png").exists():
            failures.append(f"PNG p ausente: {name} -> {value[1]}")

    for species_id, value in PACK["id"].items():
        if len(value) != 3:
            failures.append(f"id inválido: {species_id}")
            continue
        matches = [
            form for species in SPECIES if str(species["id"]) == species_id
            for form in species["forms"]
            if form["form_key"] == "base"
            and value == [form["icon_index"], form["sprite_index"], form["name"]]
        ]
        if len(matches) != 1:
            failures.append(f"id sin coincidencia exacta: {species_id}")

    if forms > sum(len(v) for v in PACK["f"].values()):
        failures.append(f"total f: {forms} formas, {sum(len(v) for v in PACK['f'].values())} entradas")
    if forms != len(index_forms):
        failures.append(f"total índice: {forms} formas, {len(index_forms)} entradas")

    if failures:
        raise SystemExit("\n".join(failures))
    print(f"PASA: {forms} formas, {len(PACK['p'])} aliases, {len(PACK['id'])} ids, "
          f"índice JSON completo, todos los PNG existen")


if __name__ == "__main__":
    main()
