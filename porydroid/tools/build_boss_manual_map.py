"""Construye data/tre/reconciliacion/boss_manual_map.json a partir de la sección A revisada por el usuario.
Uso: python3 tools/build_boss_manual_map.py <lista_revisada.md>
- Especies: tabla manual (form_index decidido por stats/tipos de TREGuia + notas del usuario).
- Movimientos/habilidades/objetos: se toma el destino que escribió el usuario y se resuelve contra el catálogo TRE.
  Lo que no resuelve queda en `no_resuelto` (no se aplica)."""
import sys, re, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import boss_names as B
from core import tre_store as S

SPECIES = {  # nombre en JSON de jefes -> (especie TREGuia, form_index, nota)
 "Rayquaza-M": ("Rayquaza", 1, "Mega Rayquaza (rival con megaevolución)"),
 "Floette-E": ("Floette", 5, "Flor Eterna"),
 "Deoxys-S": ("Deoxys", 3, "Velocidad"), "Deoxys-A": ("Deoxys", 1, "Ataque"), "Deoxys-D": ("Deoxys", 2, "Defensa"),
 "Mewtwo Armadura": ("Mewtwo", 3, "Mewtwo Armor"), "Ultimate Project": ("Mewtwo", 4, "Ult. Project"),
 "Kyogre-P": ("Kyogre", 1, "Primigenio"), "Groudon-P": ("Groudon", 1, "Primigenio"),
 "Kabutops-S": ("Kabutops", 1, "Skeleton"), "Aerodactyl-S": ("Aerodactyl", 2, "Skeleton"), "Aerodactyl Esqueleto": ("Aerodactyl", 2, "Skeleton"),
 "Shaymin Cielo": ("Shaymin", 1, "Cielo"), "Salamance": ("Salamence", 0, "errata"),
 "Thundurus-T": ("Thundurus", 1, "Tótem/Therian"), "Tornadus-T": ("Tornadus", 1, "Tótem/Therian"),
 "Landorus-T": ("Landorus", 1, "Tótem/Therian"), "Landorus Therian": ("Landorus", 1, "Therian"),
 "Giratina-O": ("Giratina", 1, "Origen"), "Dialga-O": ("Dialga", 1, "Origen"), "Palkia-O": ("Palkia", 1, "Origen"),
 "Pikachu Starter": ("Pikachu", 1, "Compañero (Let's Go)"), "Eeve Starter": ("Eevee", 1, "Compañero (Let's Go)"),
 "Eevee Starter": ("Eevee", 1, "Compañero (Let's Go)"), "Jolteon Starter": ("Jolteon", 0, "errata"),
 "Código 0": ("Código Cero", 0, ""), "Darmanitan-Zen": ("Darmanitan", 2, "Zen"), "Darmanitan-G-Zen": ("Darmanitan", 3, "Galar Zen"),
 "Palafin Héroe": ("Palafin", 1, "Héroe"), "Honchcrow": ("Honchkrow", 0, "errata"),
 "Elective-X": ("Electivire-X", 0, "errata"), "Basculegion-F": ("Basculegion", 0, "según usuario: Basculegion (F podría ser forma idx1)"),
 "Ursaring Carmesí": ("Ursaluna", 1, "Luna Carmesí"), "Calyrex Espectral": ("Calyrex", 2, "Jinete Espectral"),
 "Calyrex Glaciar": ("Calyrex", 1, "Jinete Glacial"), "Necrozma-Crep": ("Necrozma", 1, "Melena Crepuscular (Dusk Mane, Psíquico/Acero)"),
 "Ferromoles": ("Ferromole", 0, "errata"), "Cradily-Y": ("Cradily-P", 0, "errata"),
 "Kyurem Blanco": ("Kyurem", 1, "Blanco"), "Kyurem Negro": ("Kyurem", 2, "Negro"),
 "Lycanrock-Dusk": ("Lycanroc", 2, "Crepuscular"), "Vikabolt": ("Vikavolt", 0, "errata"),
 "Urshifu-R": ("Urshifu", 1, "Fluido"), "Dragón-O": ("O-Dragon", 0, "Fakemon TRE"), "Infernare": ("Infernape", 0, "errata"),
 "Vigorish": ("Vigoroth", 0, "errata: Vigoroth (Espíritu Vital, Corpulencia, Relajo)"),
 "Rotom Horno": ("Rotom", 1, "Horno"), "Rotom Ventilador": ("Rotom", 4, "Ventilador"), "Zubat Inicial": ("Zubat", 1, "del inicio"),
}
SIN_REGISTRO = {"Dragón Sagrado": "Fakemon TRE sin registro en TREGuia", "Shibirefugu": "Fakemon TRE sin registro en TREGuia",
                "Missingno": "Fakemon (MissingNo.) sin registro en TREGuia"}
# destino escrito por el usuario que no es nombre de catálogo -> destino que usamos (con motivo)
OVERRIDE_TARGET = {
 ("move", "cambio de cancha"): ("Cambiocancha", "Court Change = Cambiocancha (name_en); el usuario aceptó Cambiomarcha=Shift Gear"),
 ("ability", "Torm.Arena"): ("Chorro Arena", "Tyranitar: Sand Stream = Chorro Arena; 'Tormenta de Arena' no existe como habilidad"),
 ("move", "Retroceso"): ("Doble Filo", "decisión del usuario: Retroceso = Doble Filo (Salamence/Vigoroth/Eevee/Pidgeot)"),
 ("move", "retroceso"): ("Doble Filo", "decisión del usuario; cambia el Sorpresa anterior: Salamence hoenn-s5-main-020 ya lleva Sorpresa aparte"),
 ("move", "colm.psíquico"): ("Psicocolm.", "Psychic Fangs = Psicocolm. (name_en)"),
 ("move", "danza victoria"): ("Danza Triunfal", "Victory Dance = Danza Triunfal (name_en)"),
 ("move", "aqua yet"): ("Acua Jet", "Aqua Jet = Acua Jet (name_en)"),
 ("item", "Mewstal Z"): ("Mewnium Z", "inferido: Z exclusivo de Mew"),
 ("item", "Solgaleostal Z"): ("Solganium Z", "inferido: Z exclusivo de Solgaleo"),
 ("item", "Ultranecrostal Z"): ("Ultranecrozium Z", "inferido: Z exclusivo de Necrozma"),
 ("item", "Snorlastal Z"): ("Snorlium Z", "inferido: Z exclusivo de Snorlax"),
 ("item", "Lucarionita Z"): ("Lucarita Z", "inferido: catálogo tiene Lucarita Z"),
}
SKIP = {("ability", "Refleluz")}  # Refleluz = objeto mal puesto como habilidad; Retroceso sin decidir

line_re = re.compile(r"^- \[(.)\] `(.+?)` \((\d+)\) \[(.+?)\] → (.*?) \*\((.*)\)\*\s*$")
kinds = {"### Movimientos": "move", "### Habilidades": "ability", "### Objetos": "item", "### Especies": "species"}

def main(md):
    out = {"species": {}, "move": {}, "ability": {}, "item": {}, "sin_registro": SIN_REGISTRO,
           "ability_erronea": {}, "no_resuelto": [], "inferidos": {}, "erratas_catalogo": {}}
    for n, (sp, idx, nota) in SPECIES.items():
        s = S.species(sp)
        if not s:
            out["no_resuelto"].append(f"species:{n}->{sp} (no existe)"); continue
        forms = s.get("forms") or []
        if idx >= len(forms):
            out["no_resuelto"].append(f"species:{n}->{sp}[{idx}] (índice fuera de rango)"); continue
        out["species"][n] = {"species": s["name"], "form_index": idx, "form_name": forms[idx].get("name"), "nota": nota}
    kind = None
    for ln in Path(md).read_text(encoding="utf-8").splitlines():
        for h, k in kinds.items():
            if ln.startswith(h):
                kind = k
        m = line_re.match(ln)
        if not m or kind in (None, "species"):
            continue
        ok, orig, _n, _id, target, note = m.groups()
        if ok != "x" or (kind, orig) in SKIP:
            continue
        if (kind, orig) in OVERRIDE_TARGET:
            tgt, why = OVERRIDE_TARGET[(kind, orig)]
            lv, nm, _ = B.resolve(kind, tgt)
            if nm:
                out[kind][orig] = nm; out["inferidos"][f"{kind}:{orig}"] = {"destino": nm, "motivo": why}
            else:
                out["no_resuelto"].append(f"{kind}:{orig}->{tgt}")
            continue
        cands = [re.sub(r"\s*\(.*?\)", "", c).strip() for c in re.split(r"/", target)]
        cands += [target.strip()]
        got = None
        for c in cands:
            lv, nm, _ = B.resolve(kind, c)
            if nm:
                got = nm; break
        if got:
            out[kind][orig] = got
        else:
            out["no_resuelto"].append(f"{kind}:{orig}->{target}")
    # Deoxys-S: el campo habilidad trae el objeto Refleluz
    out["mon_overrides"] = {"arch7-s2-main-018": {"Deoxys-S": {"ability": "Psicogénesis", "motivo": "usuario/captura: Deoxys Velocidad = Psicogénesis; el campo ability traía el objeto Refleluz"}}}
    out["ability_erronea"]["Refleluz"] = "es un objeto (Refleluz); el campo 'ability' de ese Pokémon está mal; habilidad real sin decidir"
    p = ROOT / "data/tre/reconciliacion/boss_manual_map.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: len(v) for k, v in out.items()})
    print("no resuelto:", *out["no_resuelto"], sep="\n  ")

main(sys.argv[1])
