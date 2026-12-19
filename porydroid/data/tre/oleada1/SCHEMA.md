# SCHEMA — Oleada 1 TRE → Porydroid

## Archivos

| Archivo | Descripción |
|---------|-------------|
| `species_tre.json` | Lista de especies con formas anidadas (stats, tipos, habilidades, texto dex, categoría) |
| `dex_entries_tre.json` | Una fila por **forma** con `flavor_text` (`tx`) y `category` (`ca`) |
| `items_tre.json` | Catálogo completo desde `calc.it` (~363) |
| `ITEMS_DISPLAY.md` | Contrato de fallback visual sin sprite roto |
| `moves_tre.json` | Movimientos desde `calc.mv` + cruce con `dex.moves` / `en.mv` |
| `abilities_tre.json` | Habilidades ES + EN opcional |
| `natures_tre.json` | 25 naturalezas con plus/minus best-effort |
| `typechart_tre.json` | Matriz NxN + `tc_raw` (N=21) |
| `trainers_hard_tre.json` | Combates por región/lugar con equipos por dificultad (`f`/`n`) |
| `obtain_tre.json` | Código de obtención + etiqueta de `methods` |
| `evolution_tre.json` | Familias evo + aristas `from→to` con método |
| `meta_tre.json` | Fuente, avisos, regiones, notas de diseño |
| `STATS_OLEADA1.md` | Conteos y problemas |

## Campos clave species.forms[]
- `form_id`, `form_key` (`base`/`mega`/`gmax`/`reg`/`alt`/`hack`/`totem`)
- `types[]`, `base_stats{hp,atk,def,spa,spd,spe}`, `abilities[]`
- `dex_text`, `category`, `height_dm`, `weight_hg`
- `is_custom` (heurística)

## Trainers
- Clave original: `region|PLACE|id`
- `difficulties.f` / `difficulties.n`: equipos completos (moves, iv, ev, item…)
- Algunos slots del dump son enteros (placeholders); se omiten.

## Ítems
- Ver `ITEMS_DISPLAY.md` para el contrato de UI sin imagen rota.

## Límites (módulo G)
- No se empaquetan spritesheets ni la PWA.
- Valores desconocidos → `null`.
- No se inventan datos Smogon.
