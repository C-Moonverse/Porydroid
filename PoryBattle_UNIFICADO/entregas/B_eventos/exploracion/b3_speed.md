# B3 — Aceleración de emulación

## Hallazgos (código del kit, sin recompilar)

### API WASM (`tre_core` / `build_wasm.sh`)
Exports: `_host_init`, `_host_run`, `_host_framebuffer`, `_host_set_keys`, `_host_make_base`,
`_host_start`, `_host_error`, `_host_outcome`, `_host_summary`, `_host_catalog`, `_host_validate`,
`_host_free`, `_host_alloc`, `_host_spec_size`, `_host_read32`, `_malloc`, `_free`.

**No hay** `_host_set_speed`, `_host_set_frameskip` ni similar.

`host_run(frames, render)` en `bridge/host.c` ejecuta `retro_run()` en bucle; el flag `render`
solo afecta al último frame del lote.

### UI (`app/app.js`)
`FRAME_MS = 1000 / 59.7275` limita la velocidad en el navegador (raf + acumulador).
Eso **no** aplica al conductor Node (`driver.js`), que llama `e.run(c, false)` sin espera.

### Conductor ROM
Ya corre “a máxima velocidad de CPU”: no hay sleep entre frames. Acelerar más en headless
sin saltar lógica de la ROM implica o bien frameskip en el núcleo mGBA (no exportado) o
recompilar el WASM con un export nuevo.

## Medición (headless)

Ver `b3_measure.js`: N applies con `render=false` (modo normal del driver).

Conclusión: **en el modo ROM de PoryBattle la emulación ya no está limitada por FRAME_MS**.
La ganancia real de “speed turn” sería para la **UI web** (multiplicar frames por raf o bajar FRAME_MS)
o un frameskip en C tras recompilar.

## Interfaz propuesta (para C3 / futuro)

```js
// Si se recompila:
Module._host_set_frameskip(n)  // saltar n-1 frames de render/lógica visual
// UI:
config.speed = 2  // run 2*FRAME_MS worth of frames per raf tick
```

**Petición al coordinador:** si se necesita frameskip real en headless, añadir export en `host.c` + `EXPORTED_FUNCTIONS`.
