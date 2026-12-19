# README_AI_CORPUS — Oleada 4 TRE → Porydroid Ranker / Analista / Maestro-&

## Archivos

| Archivo | Uso |
|---------|-----|
| `corpus_sets_tre.jsonl` | **1859** sets rivales (1 JSON por línea). Features planas: species, level, moves, item, nature, ability, region, difficulty. |
| `corpus_threats_tre.json` | Amenazas ordenadas por `usage_count` en combates hard. |
| `feature_examples_tre.json` | Ejemplos listos para prompts (top threats + coverage). |
| `availability_by_season_tre.json` | Regiones de encuentro + uso en hard; `board_seasons` raw. |

## Cómo usar

1. **Ranker / amenazas:** ordenar por `usage_count`; filtrar por `regions` / `difficulty`.
2. **Analista de equipo:** cruzar `coverage_types` del mon del jugador vs tipos de amenazas frecuentes.
3. **Maestro-& / reglas:** entrenar o promptar solo con `source: tre_hard` (este corpus). No mezclar `nat.r` sin flag.
4. **Sets:** cada línea de jsonl es un Pokémon de un equipo de la guía, no un team completo. Agrupar por `trainer_key`+`difficulty` para equipos.

## Límites éticos
- Datos públicos de guía fan.
- No republicar la guía ni hacerse pasar por ella.
- Sets = simulación local / ayuda al jugador de Porydroid.

## Conteos
- sets (jsonl lines): 1859
- threats: 538
- availability species: 925
