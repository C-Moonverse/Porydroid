"""
Construye data/tre/objetos/objetos_tre.json: catálogo unificado de objetos TRE.

Fuentes (en orden de prioridad para el texto de efecto):
  1. CAMBIOS_en_OBJETOS.txt  (reglas modificadas de TRE, documento del proyecto)
  2. pokemon_tre_items.json   (efectos ya recopilados)
Obtención: OBTENCIÓN_OBJETOS.txt y, si falta, pokemon_tre_items.json.
Iconos: data/item_icon_map.json → web/assets/items_icons/<id>.png
Nada se inventa: sin fuente, efecto = null y se marca.
"""
import json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/mnt/project")


def nk(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s)


# Alias explícitos: nombre en documento -> nombre en items_tre (abreviado en la guía).
ALIASES = {
    "Piedra Espíritu": "P.Espíritu",
    "Diente Marino": "Diente Mar.",
    "Super Mineral Evolutivo": "Súper Min.Evo.",
}


def parse_doc(path):
    """'Nombre: texto' con continuaciones. Devuelve {nk(nombre): (nombre, texto)}."""
    out, cur = {}, None
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or set(line) <= set("-=") or line.isupper() and ":" not in line:
            cur = None
            continue
        m = re.match(r"^([^:]{2,60}):\s*(.+)$", line)
        if m and not line.startswith(("-", "+")):
            name, text = m.group(1).strip(), m.group(2).strip()
            cur = (name, text)
            out.setdefault(nk(name), (name, text))
        elif cur and line[0] in "-+" or (cur and line[0].islower()):
            n, t = cur
            out[nk(n)] = (n, t + " " + line.lstrip("- "))
    return out


def parse_obtain(path):
    out = {}
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([^:]{2,60}):\s*(.+)$", raw.strip())
        if m:
            out.setdefault(nk(m.group(1)), (m.group(1).strip(), m.group(2).strip()))
    return out


def walk_pory(node, acc):
    if isinstance(node, list):
        for it in node:
            if isinstance(it, dict) and it.get("nombre"):
                acc.setdefault(nk(it["nombre"]), it)
    elif isinstance(node, dict):
        for v in node.values():
            walk_pory(v, acc)


def main():
    items = json.loads((ROOT / "data/tre/oleada1/items_tre.json").read_text(encoding="utf-8"))
    icon_map = json.loads((ROOT / "data/item_icon_map.json").read_text(encoding="utf-8"))
    pory = json.loads((ROOT / "data/pokemon_tre_items.json").read_text(encoding="utf-8"))["categorias"]
    pory_idx = {}
    walk_pory(pory, pory_idx)
    doc_fx = parse_doc(PROJ / "CAMBIOS_en_OBJETOS.txt")
    doc_ob = parse_obtain(PROJ / "OBTENCIÓN_OBJETOS.txt")
    for doc_name, cat_name in ALIASES.items():
        for d in (doc_fx, doc_ob):
            if nk(doc_name) in d:
                d[nk(cat_name)] = (cat_name, d[nk(doc_name)][1])

    confirmed = json.loads((ROOT / "data/tre/objetos/efectos_confirmados.json").read_text(encoding="utf-8"))
    out, stats = [], {"efecto_confirmado": 0, "efecto_doc": 0, "efecto_pory": 0, "sin_efecto": 0, "obtencion": 0, "icono": 0}
    for it in items:
        k = nk(it["name"])
        rec = {"id": str(it["id"]), "name": it["name"], "code": it.get("code"),
               "category": it.get("category"), "efecto": None, "efecto_fuente": None,
               "obtencion": None, "obtencion_fuente": None, "icono": None}
        if it["name"] in confirmed:
            rec["efecto"], rec["efecto_fuente"] = confirmed[it["name"]]["efecto"], confirmed[it["name"]]["fuente"]
            stats["efecto_confirmado"] += 1
        elif k in doc_fx:
            rec["efecto"], rec["efecto_fuente"] = doc_fx[k][1], "CAMBIOS_en_OBJETOS"
            stats["efecto_doc"] += 1
        elif k in pory_idx and pory_idx[k].get("efecto"):
            rec["efecto"], rec["efecto_fuente"] = pory_idx[k]["efecto"], "pokemon_tre_items"
            stats["efecto_pory"] += 1
        else:
            stats["sin_efecto"] += 1
        if k in doc_ob:
            rec["obtencion"], rec["obtencion_fuente"] = doc_ob[k][1], "OBTENCIÓN_OBJETOS"
        elif k in pory_idx and pory_idx[k].get("obtencion"):
            rec["obtencion"], rec["obtencion_fuente"] = pory_idx[k]["obtencion"], "pokemon_tre_items"
        if rec["obtencion"]:
            stats["obtencion"] += 1
        iid = icon_map.get(it["name"]) or icon_map.get(it["name"].upper()) or str(it["id"])
        icon = f"assets/items_icons/{iid}.png"
        if (ROOT / "web" / icon).exists():
            rec["icono"] = "/" + icon
            stats["icono"] += 1
        out.append(rec)

    in_items = {nk(i["name"]) for i in items}
    stats["doc_sin_item"] = sorted({nk(v[0]) for d in (doc_fx,) for k, v in d.items() if k not in in_items})
    stats["sin_efecto_final"] = sum(1 for r in out if r["efecto"] is None)
    dest = ROOT / "data/tre/objetos/objetos_tre.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    stats["doc_sin_item"] = len(stats["doc_sin_item"])
    # Megapiedras: descripción genérica derivada del nombre (marcada como genérica)
    for rec in out:
        m = re.match(r"^(.*?)ita( ?[XYZ])?$", rec["name"])
        if rec["efecto"] is None and m:
            base = m.group(1).strip()
            if base and not rec["name"].lower().startswith(("disco", "tabla", "gema")):
                suf = (m.group(2) or "").strip()
                rec["efecto"] = f"Permite a {base} {suf} megaevolucionar en combate (efecto genérico de megapiedra)." .replace("  ", " ")
                rec["efecto_fuente"] = "genérico (megapiedra)"
                stats["megapiedra_generica"] = stats.get("megapiedra_generica", 0) + 1
    stats["sin_efecto_final"] = sum(1 for r in out if r["efecto"] is None)
    (ROOT / "data/tre/objetos/objetos_tre.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"total": len(out), **stats}, ensure_ascii=False))


if __name__ == "__main__":
    main()
