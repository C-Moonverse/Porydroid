# INFORME C — Objetos, mochila bloqueada y aceleración (stub)

Instancia C · kit `PoryBattle_kit_dev` · ROM `PkmnTeamRocket.gba` (SHA-1 `32d9e438…`).

## Resumen

| Tarea | Estado |
|---|---|
| C1 Objetos equipados / debug | **Hecho** (diseño + evidencia API) |
| C2 Mochila bloqueada siempre | **Hecho** — 5/5 dificultades |
| C3 Enganche speed | **Stub** — B3 no entregó; contrato documentado |

**Pruebas:** `node entregas/C_objetos/tests/test_c_objetos.js` → **29/29 OK**

## C1 — Objetos en combate

### Evidencia VERIFICADA

1. **Escritura al iniciar combate:** `bridge._writeSpecs` pone `m.item` en offset `+4` (uint16) del mon-spec.
2. **`host_validate` / `host_start`:** aceptan sets con `Restos` (id 492): `validate → null`, `start → phase action`.
3. **Exports WASM:** `_host_read32` sí; **`_host_write32` no existe**. Lista completa en `exploracion/e01_salida.txt`.
4. **Mochila en batalla:** `apply({ kind: "item" })` → `UnsupportedAction` (driver y capa de política).

### Diseño mínimo (simulador)

| Vía | ¿Soportado? |
|---|---|
| Objeto equipado en el set (`item`) al `start` | Sí |
| Usar mochila en el menú de combate | No (bloqueado) |
| Cambiar objeto a mitad de combate vía API | No (sin write RAM en WASM) |

El dueño indicó que en **debug de la ROM** los objetos eran cambiables. Replicarlo exige export de escritura o menú debug en el WASM → **petición al coordinador / B**, no inventado aquí.

Utilidad: `lib/held_items.js` → `withHeldItem(set, id|nombre, engine)`.

## C2 — Mochila bloqueada en todas las dificultades

Política de producto unificada (`lib/bag_policy.js`):

> *mochila bloqueada en todas las dificultades (política de producto PoryBattle); los objetos equipados van en el set (campo item), no desde la mochila*

| Dificultad | UnsupportedAction | frames sin avanzar | unsupportedActions |
|---|---|---|---|
| facil | sí | sí | incluye item |
| normal | sí | sí | sí |
| dificil | sí | sí | sí |
| competitivo | sí | sí | sí |
| imposible | sí | sí | sí |

Capa superior: `installBagPolicy(battle)` (no se editó `driver.js`). El driver base también rechaza item (regresión OK).

## C3 — Aceleración (stub; B pendiente)

**Hecho:**
- `lib/fast_mode.js`: `PORYBATTLE_FAST=1` / `opts.fast` / `setFastMode` / `describeFastCapability`
- Detección: WASM actual **no** exporta `_host_set_speed` ni `_host_set_frameskip`
- Combate timed: ~1.6 s con y sin stub (no se exige mejora)

**Contrato esperado de B3:**

```text
engine.M._host_set_speed(factor)     // o
engine.M._host_set_frameskip(n)
```

Cuando exista, `setFastMode(battle, true)` lo activará. Hasta entonces **no se altera** el calendario de frames del conductor (determinismo).

Nota: el conductor ya llama `run(frames, render=false)`.

## Cómo reproducir

```bash
export TRE_ROM=/ruta/PkmnTeamRocket.gba
export TRE_SIM=kit/simulador-tre/
node entregas/C_objetos/exploracion/e01_held_item_start.js
node entregas/C_objetos/tests/test_c_objetos.js   # 29/29
```

## Peticiones al coordinador

1. Si se necesita cambiar objetos a mitad de combate (como debug ROM): export `_host_write32` o API de objeto equipado.
2. B3: localizar speed/frameskip real en el emulador o autorizar recompilar WASM.
