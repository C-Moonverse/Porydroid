"""Reconstruye sprite_pack.json desde las formas TRE y el índice de sprites."""
import json
import re
import unicodedata
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SPECIES = ROOT / "data" / "tre" / "oleada1" / "species_tre.json"
SPRITE_INDEX = ROOT / "data" / "sprite_index_tre.json"
OUTPUT = ROOT / "data" / "sprite_pack.json"
INDEX_OUTPUT = ROOT / "data" / "form_sprite_index.json"


def _fold(text):
    return re.sub(r"[^a-z0-9]+", "",
                  unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower())


def _sprite_key(text):
    text = (text or "").replace("♀", "__female__").replace("♂", "__male__")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    text = text.replace("__female__", "♀").replace("__male__", "♂")
    return re.sub(r"[^a-z0-9♀♂]+", "", text)


def _current_form_name(current, species, form):
    if form["form_key"] == "base":
        return form["name"]
    name = current.get("name") if current else None
    if not name:
        return form["name"]
    if form["name"] == species["name"] or "(forma alternativa)" in form["name"]:
        return name
    if name and form["name"].startswith(name + " ") and form["name"].endswith((" X", " Y", " Z")):
        return form["name"]
    return name


def _current_forms(pack):
    out = {}
    for species_key, forms in (pack.get("f") or {}).items():
        for form in forms:
            out[(species_key, form.get("sprite"))] = form
    return out


def _expected_forms(species_data, current):
    expected = []
    current_by_species = {}
    for species_key, forms in (current.get("f") or {}).items():
        current_by_species.setdefault(species_key, {})
        for form in forms:
            current_by_species[species_key].setdefault(form.get("sprite"), form)

    for species in species_data:
        normal_key = _fold(species["name"])
        exact_key = _sprite_key(species["name"])
        for form_index, form in enumerate(species["forms"]):
            current_form = current_by_species.get(exact_key, {}).get(form["sprite_index"])
            if current_form is None:
                current_form = current_by_species.get(normal_key, {}).get(form["sprite_index"])
            name = _current_form_name(current_form or {}, species, form)
            expected.append({
                "species": species["name"],
                "species_id": species["id"],
                "form_id": form["form_id"],
                "form_key": form["form_key"],
                "form_index": form_index,
                "name": name,
                "icon": form["icon_index"],
                "sprite": form["sprite_index"],
                "normal_key": normal_key,
                "exact_key": exact_key,
            })
    return expected


def _form_lookup(expected):
    lookup = {}
    for form in expected:
        lookup.setdefault(form["name"], form)
    return lookup


def _alias_lookup(index, expected):
    expected_by_id = {
        (form["species_id"], form["form_id"], form["form_key"], form["sprite"]): form
        for form in expected
    }
    aliases = {}
    for alias, entry in index.items():
        if not entry.get("form_key"):
            continue
        form = expected_by_id.get((entry.get("species_id"), entry.get("n"),
                                   entry.get("form_key"), entry.get("sprite_index")))
        if form:
            aliases.setdefault(_fold(alias), form)
    return aliases


def _build_p(pack, expected, index):
    canonical = _form_lookup(expected)
    aliases = _alias_lookup(index, expected)
    output = {}

    for key, value in (pack.get("p") or {}).items():
        form = canonical.get(value[2]) or aliases.get(key)
        if form is None:
            raise ValueError(f"Alias de sprite sin resolver: {key} -> {value[2]}")
        output[key] = [form["icon"], form["sprite"], form["name"]]

    for form in expected:
        output.setdefault(_sprite_key(form["name"]), [form["icon"], form["sprite"], form["name"]])
    return output


def _build_f(expected):
    output = {}
    normal = {}
    exact = {}
    for form in expected:
        normal.setdefault(form["normal_key"], []).append({
            "name": form["name"], "icon": form["icon"], "sprite": form["sprite"],
            "i": form["form_index"], "base": form["form_key"] == "base",
        })
        if form["exact_key"] != form["normal_key"]:
            exact.setdefault(form["exact_key"], []).append({
                "name": form["name"], "icon": form["icon"], "sprite": form["sprite"],
                "i": form["form_index"], "base": form["form_key"] == "base",
            })

    output.update(normal)
    output.update(exact)
    return output


def _build_id(expected, current):
    output = {}
    current_by_id = {}
    for form in expected:
        if form["form_key"] == "base":
            current_by_id.setdefault(str(form["species_id"]), []).append(form)

    for form in expected:
        if form["form_key"] == "base":
            species_id = str(form["species_id"])
            previous = current.get(species_id)
            if previous and any(
                previous == [candidate["icon"], candidate["sprite"], candidate["name"]]
                for candidate in current_by_id.get(species_id, [])
            ):
                output[species_id] = previous
            else:
                output.setdefault(species_id, [form["icon"], form["sprite"], form["name"]])
    return output


def _build_index(species_data, pack):
    forms = []
    for species in species_data:
        entries = (pack.get("f") or {}).get(_sprite_key(species["name"])) or []
        for form_index, form in enumerate(species["forms"]):
            assigned = next((
                entry for entry in entries
                if entry.get("i") == form_index
                and entry.get("sprite") == form["sprite_index"]
            ), None)
            if assigned is None:
                raise ValueError(
                    f"Forma sin sprite asignado: {species['name']} "
                    f"{form['name']} i={form_index}"
                )
            sprite_index = assigned["sprite"]
            forms.append({
                "species": species["name"],
                "species_id": species["id"],
                "form_id": form["form_id"],
                "form_index": form_index,
                "form_key": form["form_key"],
                "source_form_name": form["name"],
                "form_name": assigned["name"],
                "icon_index": assigned["icon"],
                "sprite_index": sprite_index,
                "sprite_assigned": True,
                "sprite_file": f"web/assets/renders_front/{sprite_index}.png",
            })

    return {
        "version": 1,
        "description": "Índice completo de formas TRE y el sprite frontal asignado.",
        "form_count": len(forms),
        "forms": forms,
    }


def main():
    species_data = json.loads(SPECIES.read_text(encoding="utf-8"))
    index = json.loads(SPRITE_INDEX.read_text(encoding="utf-8"))["by_name"]
    pack = json.loads(OUTPUT.read_text(encoding="utf-8"))
    expected = _expected_forms(species_data, pack)

    output = {
        "v": pack.get("v", 1),
        "p": _build_p(pack, expected, index),
        "f": _build_f(expected),
        "id": _build_id(expected, pack.get("id") or {}),
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n",
                      encoding="utf-8")
    index = _build_index(species_data, output)
    INDEX_OUTPUT.write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
