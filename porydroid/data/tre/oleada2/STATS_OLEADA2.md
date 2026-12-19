# STATS_OLEADA2

## Conteos

| Recurso | Cantidad |
|---------|----------|
| movepools (species) | 1068 |
| boss_usage (species con apariciones) | 538 |
| apariciones totales (boss+modos) | 2899 |
| encounter rows | 3039 |
| species con encounters | 654 |
| places con encounters | 222 |
| forms_index | 1068 |
| coverage_hints | 1068 |
| TM list (tml) | 259 |

## Top 10 más usados en hard (boss_usage)

- Alakazam: 30 apariciones
- Arcanine: 26 apariciones
- Weezing: 26 apariciones
- Gyarados: 25 apariciones
- Mewtwo: 25 apariciones
- Dragonite: 24 apariciones
- Crobat: 24 apariciones
- Salamence: 24 apariciones
- Metagross: 23 apariciones
- Raichu: 22 apariciones

## Samples

### movepools Bulbasaur (resumen)
- level_up: 18 | egg: 15 | tm: 66

### encounters Pikachu
- 6 filas

### forms con mega
- 98 species

## Notas
- `tmb` decodificado como bitfield base64 LSB-first vs `tml[]`.
- `rows` = `[species_id, place_index, method, min_lv, max_lv, rate, …, note, note2]`.
- boss_usage combina `cards.boss` + equipos de `modos.t` (source field).
- coverage_hints: tipos STAB + tipos de movimientos dañinos en level-up/TM (no egg).
- Claves `nat.json` documentadas en NAT_KEYS.md; `r` no se vende como meta oficial del hack.
