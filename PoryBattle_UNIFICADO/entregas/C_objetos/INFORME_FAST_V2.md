# Fast mode v2 — pacing del conductor

## Contexto
B3: el WASM **no** tiene `_host_set_speed`. En Node la emulación ya va sin tope de FPS de la UI.
Cuello de botella: esperas del driver (`press(hold, wait)`, `step(0, n)`).

## Qué hace
`installFastPacing(battle, { fast: true, scale: 0.35 })`
- Multiplica hold/wait de `press` (mínimos 2 / 3).
- Acorta `step(0, n)` idle con n>8 (mínimo 6 frames).
- `PORYBATTLE_FAST=1` y opcional `PORYBATTLE_FAST_SCALE=0.35`.

## Uso Codespace
```js
const { installFastPacing } = require("./lib/fast_mode.js");
installFastPacing(battle); // lee env PORYBATTLE_FAST
// o
installFastPacing(battle, { fast: true, scale: 0.25 });
```

## Tests
`node entregas/C_objetos/tests/test_fast_mode_unit.js` (sin ROM)

## Nota determinismo
Logs grabados con FAST on/off **no** son intercambiables (cambia el calendario de teclas).
Para replay bit-a-bit, dejar FAST off.
