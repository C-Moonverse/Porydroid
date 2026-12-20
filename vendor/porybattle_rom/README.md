# PoryBattle — modo ROM (conductor de turnos)
> **Nota 2026-12-17:** donde este README dice que no se puede escribir RAM ni guardar estado, véase `docs/CONTEXTO.md` («Correcciones posteriores»): la RAM es escribible vía `HEAPU8` y el estado se guarda/restaura copiando la memoria del WASM (verificado). El conductor aún no expone `snapshot()/restore()`.
La ROM es el motor: IA rival, daño, habilidades, objetos equipados y clima los resuelve el propio juego dentro del emulador (libretro-mgba en WASM del simulador de TRE). Este módulo solo traduce acciones a teclas y lee el estado de la RAM. No reimplementa reglas.

## Requisitos
Node 18+, el simulador de TRE (`simulador-tre/`, variable `TRE_SIM`) y la ROM (`TRE_ROM`). Sin red.

## API (`driver.js`)
```js
const { RomBattle } = require("./driver.js");
const b = await RomBattle.create(ROM_PATH);          // una vez (~1,3 s)
b.start(playerSpecs, enemySpecs, "normal", idleFrames, isDouble);  // specs del simulador; idleFrames = semilla de azar; isDouble = combate doble (≥2 por bando)
b.phase();            // "action" | "party" (cambio forzado) | "ended" | "busy"
b.state();            // activos (stats, HP, etapas, habilidad, movimientos con PP), equipos (id = índice original)
b.legalActions();     // {kind:"move",slot} | {kind:"switch",id}
b.unsupportedActions();   // objetos: se rechazan, no se ignoran
b.apply(action);      // -> {phase, resolved, chooser, events, order, timeline, state}; lanza si la acción no es legal
b.applyTurn([a0, a1]);   // dobles: un turno = una elección por Pokémon; resolved=true cuando el turno se ejecutó
b.log(); b.replay(log);   // log = specs + acciones; replay vuelve a jugarlo y da el mismo resultado
```
Rechazos: `UnsupportedAction` (objeto de combate) o `Error` (no legal). Un rechazo no avanza el emulador.

## Dobles (API 1.1, aditiva)
- `start(..., idleFrames, true)`. Cada bando tiene 2 activos: `state().player.actives` / `enemy.actives`; `state().chooser` = batallador que elige (0 izquierdo, 2 derecho). Rivales: batalladores 1 y 3.
- Movimiento: `{kind:"move", slot, target}`; `target` = batallador objetivo (rivales 1 y 3; aliado: 2 si elige el 0, 0 si elige el 2). `legalActions()` lista los `targets` posibles. Si el movimiento no pide objetivo (de área, propio), `target` se ignora.
- Cambio: `{kind:"switch", id}`, también en la misma fase `action`. Los cambios de un turno se ejecutan al resolverse el turno; el conductor no ofrece al segundo Pokémon un Pokémon que el primero ya eligió.
- `apply` devuelve `resolved:false` tras la primera elección del turno y `true` tras la última. Los reemplazos forzados (dos seguidos si caen ambos) llegan como fase `party`.
- Cada Pokémon del equipo necesita una `seed` distinta (su personalidad lo identifica: **la memoria del equipo se reordena en dobles**, el conductor lo sigue por personalidad, no por posición).

## Identidad de los activos
`state().player.active.id` (y `actives[i].id`) es el índice original del Pokémon, leído de su personalidad (`BattleMon+0x4C`). Con Impostor, Transformación o Ilusión la `species` mostrada cambia pero el `id` no. Los cambios se verifican por `id`.

## Hooks
`b.on("step"|"tick"|"applied", fn)`. Con algún hook de `step` registrado, `step()` avanza en trozos de ≤16 frames (el estado resultante es el mismo; sin hooks no cambia nada), de modo que los hooks ven también la introducción de `start()`.

## Determinismo
El juego lee el reloj del sistema (RTC) y eso cambia su azar de un proceso a otro. El conductor **congela `Date.now` solo mientras corre el emulador** (`FIXED_NOW`), y así el mismo log da el mismo combate en cualquier proceso (probado con dos procesos con más de 1 s de diferencia, en individual y en dobles). Si usas el emulador sin el conductor, congela tú el reloj. Antes de esta corrección el replay solo era idéntico dentro del mismo proceso.

## Cómo funciona el turno
- Calendario de teclas fijo por acción (pulsaciones y esperas en frames). La ROM usa el contador de frames como azar: mismas acciones y misma semilla dan el mismo combate; 5 frames de diferencia cambian el daño. El tiempo que tarde la persona no influye, porque el emulador solo corre cuando se le ordena.
- Fase de decisión = puntero del controlador de batalla (`0x03002EA8`): `0x0805500D` menú de acción, `0x08054031` menú de movimientos; la pantalla de equipo es `gMain.callback2 == 0x0814FF35`.
- Los textos de batalla avanzan solo con A (los de "se debilitó" ignoran B). `advance()` pulsa A hasta la siguiente decisión.
- Controladores de batalla: `0x03002EA8 + 4·batallador`. Objetivo en dobles: `0x08053B7D`; cursor de objetivo en `0x020003DC` (valor = batallador); cursor del equipo en `0x02038D81` (0–3 = posiciones, 7 = Salir).
- Menús: Luchar = Izquierda+Arriba+A; movimiento n = Izquierda+Arriba (+Derecha/+Abajo)+A; cambiar = Pokémon (Abajo) → pantalla de equipo → Abajo×posición → A → "Cambiar".
- La pantalla de equipo muestra el activo en la posición 0 y la memoria del equipo NO se reordena: el conductor lleva el orden del menú (`menuOrder`) y expone los Pokémon por su índice original (`id`).
- PP de cada movimiento activo: `gBattleMons[k] + 0x25 + slot`. Vida: `+0x2A` / `+0x2E`.

## Orden de resolución (medido)
El más rápido mueve primero siempre; en empate de velocidad decide el azar de la ROM (ambos órdenes aparecen). `apply().order` da el orden en que cada lado perdió vida; `timeline` el frame de cada cambio.

## Límites (B3a)
- Individual (5 dificultades probadas) y doble (probado en `normal` y `dificil`). La mochila de `facil` está permitida pero **vacía** (el simulador no carga objetos y el WASM no permite escribir RAM), así que el uso de objetos sigue rechazándose (`UnsupportedAction`).
- No se observó el aviso "¿quieres cambiar de Pokémon?" del modo Elección en `normal`; si aparece en otra dificultad, `advance()` lo contestaría con A.
- Un turno tarda ~1,5 s de CPU, casi todo animaciones. Acelerarlo (saltar animaciones) queda para después.
- Eventos: derivados de cambios de HP; no se lee el texto de batalla (movimiento usado, crítico, efectividad).
