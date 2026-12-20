# Integración — movimiento rival + EXP bloqueada

## Movimiento del rival
`lib/move_trace.js` — RAM `0x02000556` — test **4/4 OK**

## Bloqueo de experiencia (IMPLEMENTADO)

`lib/block_exp.js` → `installBlockExp(battle)`

| Set level | Sin bloqueo | Con `installBlockExp` |
|---|---|---|
| 50 | 31 puntos | **0 puntos** |
| 30 | (ganaría EXP) | **0 puntos** |

Mecanismo VERIFICADO:
1. Localizar EWRAM en `HEAPU8` del WASM (anclas `0x020000A8`…).
2. En cada `step`/`tick`, forzar nivel del **party del jugador** (`0x020395C8 + i*100 + 0x54`) a ≥100.
3. También batalladores 0 y 2 en `gBattleMons` (offset 44).

No hace falta recompilar WASM ni subir el nivel del set al `start` (stats del combate siguen los del set original salvo que el juego recalcule).

Prueba: `tests/test_block_exp.js` → **4/4 OK**

```js
const { installBlockExp } = require("./lib/block_exp.js");
installBlockExp(battle); // antes o con start
```
