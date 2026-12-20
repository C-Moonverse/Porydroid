#!/usr/bin/env python3
"""Pruebas del encargo A (sin ROM obligatoria salvo la de ohko ya materializada en JSON)."""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from listas import load_listas, load_nombres, load_formatos, is_blocked, blocked_reasons

ok = fail = 0
def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"PASA  {name}")
    else:
        fail += 1
        print(f"FALLA {name}" + (f" — {extra}" if extra else ""))

def main():
    L = load_listas()
    N = load_nombres()
    F = load_formatos()

    # --- A1 carga y conteos
    check("listas_obtencion.json carga", "by_status" in L and "entries" in L)
    for cat in ("not_obtainable", "coming_soon", "spoiler", "theoretical"):
        check(f"categoría {cat} presente", cat in L["by_status"] and cat in N)
    check("conteos coherentes con by_status", all(L["counts"][k] == len(L["by_status"][k]) for k in L["by_status"]))
    check("hay entradas", len(L["entries"]) >= 200, str(len(L["entries"])))

    # 5 controles por categoría (o todos si hay menos)
    controls = {
        "not_obtainable": ["Celebi", "Kyogre", "Arceus", "Mewtwo Armor", "Missigno"],
        "coming_soon": ["Great Tusk", "Koraidon", "Miraidon", "Ogerpon", "Iron Valiant"],
        "spoiler": ["Rampardos X", "Bastiodon X", "Tyrantrum X", "Archeops X", "Genesect X"],
        "theoretical": ["Magnezone Z", "Charizard Z", "Venusaur Z", "Articuno Z", "Moltres Z"],
    }
    for cat, names in controls.items():
        have = set(L["by_status"][cat])
        for n in names:
            if n in have or any(n in x for x in have):
                check(f"control {cat}: {n}", True)
            else:
                # try partial for mega lines
                hit = any(n.lower() in x.lower() for x in have)
                check(f"control {cat}: {n}", hit, f"no en {cat}, sample={list(have)[:3]}")

    check("Celebi bloqueado", is_blocked("Celebi", L))
    check("Mew NO bloqueado (no está en lista)", not is_blocked("Mew", L))
    check("blocked_reasons Celebi", "not_obtainable" in blocked_reasons("Celebi", L))

    # --- A2 formatos
    diffs = F["difficulties"]
    check("4 dificultades de producto", set(diffs) == {"facil", "normal", "dificil", "competitivo"})
    subs = diffs["competitivo"]["subformats"]
    check("subformatos competitivo", set(subs) == {"au", "ubers", "ou", "uu"})
    check("FFA deprecado documentado", "ffa" in F.get("deprecated", {}))
    check("ohko_check presente", "ohko_check" in F and "conclusion" in F["ohko_check"])
    check("0 patrones OHKO vanilla", len(F["ohko_check"]["vanilla_pattern_power0_acc30"]) == 0)
    classic = {c["name"]: c for c in F["ohko_check"]["classic_names_checked"]}
    for n in ("Guillotina", "Perforador", "Fisura"):
        check(f"{n} no es OHKO en catálogo", classic.get(n, {}).get("is_ohko") is False, str(classic.get(n)))

    # --- A3 docs en formatos
    check("política EVs documentada", "sum_over_510" in F.get("evs", {}))

    print(f"\n{ok}/{ok+fail} OK")
    return 0 if fail == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
