# INFORME B — Eventos v1.1 y aceleración

Instancia B · base `entregas_base/E2_puente` · conductor `kit/porybattle_rom`.

## Resumen

| Tarea | Estado |
|---|---|
| B1 Ampliar eventos v1 | **Hecho** — schema 1.1 + validador + mapeo |
| B2 Dobles (batallador/objetivo) | **Hecho** cuando hay `orderBattlers` / `action.target` |
| B3 Speed WASM | **Localizado**: no hay export; headless ya a tope de CPU |

**Pruebas (sin ROM):**
- `tests/test_schema_v1_1.py` → **16/16 OK**
- `tests/test_map_events.py` → **16/16 OK**

## B1 — Esquema v1.1

Archivo: `vendor/schema_v1_1.py` (v1 intacto en `schema_v1.py`).

| Tipo | Campos obligatorios | Notas |
|---|---|---|
| `battle_start` | battle_id, user_team, enemy_team | = v1 |
| `turn` | battle_id, turn, actor, move, damage, target_hp_pct | + opcionales |
| `battle_end` | battle_id, winner | = v1 |
| **`switch`** | battle_id, turn, actor, to | nuevo |
| **`heal`** | battle_id, turn, actor, amount | nuevo |
| **`faint`** | battle_id, turn, actor | nuevo (quien cae) |

Opcionales en `turn`: `ko`, `battler`, `target`, `slot`, `move_source`, `orden_fiable`, `fuente`.

Compatibilidad: eventos v1 siguen validando. Lectores v1 rechazan tipos nuevos si usan `schema_v1` o `version="1.0"`.

### Mapeo evento ← fuente

| Evento | Fuente conductor | Evidencia |
|---|---|---|
| `turn` (daño) | `result.events` type `damage` + `order` / `orderBattlers` | driver `_diff` + timeline |
| `turn.move` usuario | `action.name` si `kind==move` | acción del jugador |
| `turn.move` rival | siempre `null`, `move_source=unknown_enemy` | **NO VERIFICADO** en API: el conductor no expone el move enemigo |
| `faint` | daño con `hp==0` | mismo damage event |
| `switch` | `result.events` type `switch` | driver compara species de actives |
| `heal` | `result.events` type `heal` | driver `_diff` HP sube |

## B2 — Dobles

| Campo | Cuándo se rellena |
|---|---|
| `battler` | Si hay exactamente un `orderBattlers` alineado al `side` dañado |
| `slot` | Fallback: índice en `state.*.actives` por `id` |
| `target` | Si la acción del usuario es `move` y trae `target` |

Si no hay dato: el campo **no se inventa**; `no_mapeado["dobles_batallador_sin_dato"]` cuenta turns sin batallador/slot.

## B3 — Aceleración

Ver `exploracion/b3_speed.md`.

- WASM **no** exporta control de velocidad/frameskip (lista de exports en el md).
- UI web limita con `FRAME_MS ≈ 16.7 ms`; el **conductor Node no** (ya `run(..., render=false)`).
- Medición headless: `exploracion/b3_measure_out.txt`.

**Petición:** si hace falta frameskip real, recompilar con export nuevo (no hecho aquí).

## Cómo probar

```bash
python3 entregas/B_eventos/tests/test_schema_v1_1.py
python3 entregas/B_eventos/tests/test_map_events.py
# opcional ROM:
TRE_ROM=... TRE_SIM=kit/simulador-tre/ node entregas/B_eventos/exploracion/b3_measure.js
```
