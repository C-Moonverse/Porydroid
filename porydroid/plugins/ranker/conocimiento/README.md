# Paquete de conocimiento de Ranker-X (v0.2.0)

Ranker-X solo afirma de metagame lo que está en `paquete.json`. Cada entrada lleva
`id`, `tipo`, `valor`, `fuente`, `fecha` y `version`; `base_conocimiento.validar` rechaza las que no.
Se regenera con `python3 plugins/ranker/conocimiento/generar.py` (reproducible: un test compara el resultado con el archivo).

## Contenido (50 entradas)
| tipo | entradas | fuente (id) | archivo de origen |
|---|---|---|---|
| `cambio_movimiento` | 47 | `tre-move-changes` | `porydroid/data/tre_move_changes.json` (Hackrom) |
| `cambio_stats` | 3 | `tre-stats-hackrom` | `porydroid/data/tre/reconciliacion/stats_reconciliacion.json` (CAMBIOS_en_STATS, Hackrom) |

**v0.2.0 (2026-12-16):** se eliminó `amenaza_hard` (538 entradas del corpus de combates hard de la Guía). Ranker-X es competitivo; la aventura es de Analista-Y.
Ningún criterio de Ranker lee `trainers_hard_tre.json`, `jefes_hard_limpios.json` ni `corpus_threats_tre.json`.

## Fecha
`fecha` = **fecha de recepción del dato (2026-12-10)**. Los archivos no traen la fecha en que la Guía o el
documento Hackrom los publicó, y no se inventa. Cada fuente lo declara en `fecha_tipo`.
Cuando Porydroid entregue la fecha de extracción, se cambia en `generar.py` y se regenera.

## Qué NO hay
No hay fuente de tiers, bans, usos de torneo, sets populares ni amenazas del metajuego competitivo para TRE, así que Ranker-X no afirma ninguno.
Decisión pendiente del dueño (ORDEN §2.4): qué fuente se usa para el metajuego. Mientras tanto el criterio `amenazas_metajuego` sale «sin datos».
Las amenazas **por capacidad** (prioridad, desgaste, control de campo, tanque con recuperación) no usan este paquete: se calculan de los
movimientos y habilidades (ver `capacidades.py`).

## Uso hoy
Los cambios de movimiento y de stats ya los aplica `tre_store`; aquí quedan como conocimiento citable.
