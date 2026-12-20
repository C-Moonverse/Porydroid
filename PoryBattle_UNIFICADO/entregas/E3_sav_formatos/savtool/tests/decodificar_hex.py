#!/usr/bin/env python3
"""Decodifica con savtool estructuras de Pokémon (hex) leídas de la RAM de la ROM. Entrada: JSON [hex,...] por stdin."""
import json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, ".."))
import savtool as S
CAT = S.Catalogos(os.path.join(os.environ["TRE_SIM"], "out", "catalogos"))
CM = S.cargar_charmap(os.path.join(os.environ["TRE_SIM"], "tools", "charmap_es.txt"))
out = []
for h in json.load(sys.stdin):
    estado, r = S.decodificar(bytes.fromhex(h), CAT, CM)
    out.append(dict(estado=estado, **{k: r[k] for k in ("pid", "especie_id", "movimientos", "ivs", "evs", "slot_habilidad_guardado",
                    "modificador_naturaleza", "item", "amistad", "pp_bonus", "nivel_equipo", "stats_guardados", "idioma", "tiene_especie") if k in r}))
print(json.dumps(out))
