"""
Verifica que la tarjeta de Dex (store TRE) reproduce exactamente las capturas del juego.
Uso: python3 tools/verify_dex.py   (desde la raíz del proyecto)
Salida: número de entradas exactas y lista de fallos. Debe ser 43/43.
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import tre_store as S  # noqa: E402

KEYS = ["hp", "atk", "def", "spa", "spd", "spe"]
caps = json.loads((ROOT / "data/tre/reconciliacion/formas_capturas_juego.json").read_text(encoding="utf-8"))["pokemon"]
ok, fallos = 0, []
reemplazadas = 0
usuario_ok = 0
from core import tre_store as _S
for e in caps:
    if e.get("reemplazado_por_usuario"):
        reemplazadas += 1
        continue
    card = S.form_card(f"{e['species']} {e['form']}") or S.form_card(e["species"])
    want = [e["stats"][k] for k in KEYS]
    got = [card["base_stats"][k] for k in KEYS] if card else None
    abil = [a["name"] for a in card["abilities"]] if card else None
    want_ab = [a["name"] for a in e["abilities"]]
    if got == want and abil == want_ab:
        ok += 1
    else:
        fallos.append((e["species"], e["form"], got, want, abil, want_ab))
print(f"exactas {ok}/{len(caps)-reemplazadas} (reemplazadas por pokemon_data.json: {reemplazadas})")
# Verificación del JSON del usuario (prioridad máxima)
usr = json.loads((ROOT / "data/tre/reconciliacion/formas_usuario_pokemon_data.json").read_text(encoding="utf-8"))["pokemon"]
for u in usr:
    c = S.form_card(f"{u['nombre']} {u['forma']}")
    st = u["estadisticas_base"]
    want_u = [st["ps"], st["ataque"], st["defensa"], st["ataque_especial"], st["defensa_especial"], st["velocidad"]]
    got_u = [c["base_stats"][k] for k in KEYS]
    if got_u == want_u and c["types"] == u["tipos"]:
        usuario_ok += 1
    else:
        fallos.append(("USUARIO", u["nombre"], u["forma"], got_u, want_u))
print(f"usuario exactas {usuario_ok}/{len(usr)}")
for f in fallos:
    print("FALLO", f)
sys.exit(0 if not fallos else 1)
