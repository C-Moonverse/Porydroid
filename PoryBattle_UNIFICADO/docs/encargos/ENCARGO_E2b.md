# ENCARGO E2b — Dobles, limpieza de `clock` y plugin para dobles (continuación de E2)
Tu entrega E2 fue revisada y **aceptada**: 63/63 pruebas sin ROM y 22/22 con ROM pasan también contra el conductor actual (1.1). Este encargo completa lo que no pudiste ver cuando trabajabas con el conductor 1.0.

## Qué cambió desde que empezaste
1. **El conductor ya es 1.1**: soporta combates dobles y **congela el reloj por su cuenta** (`FIXED_NOW`, solo mientras corre el emulador). Tu diagnóstico del no determinismo (hora de pared con granularidad de ~1 s) era correcto. Medido por el coordinador: con el conductor 1.1, `clock=1767225600000`, `clock=1767225603000` y `clock=None` dan **exactamente el mismo combate**. Tu parámetro `clock` ya no tiene efecto.
2. Además, el conductor ahora identifica a los activos por `id` (personalidad) y el equipo de ejemplo es la versión corregida por E3: úsalos.
3. Sustituye `kit/porybattle_rom/` y `kit/tools/` por los de este paquete y lee la sección «Dobles» y «Determinismo» de `kit/porybattle_rom/README.md` y el CONTEXTO nuevo.

## Tareas (carpeta `entregas/E2_puente/`, la misma que ya tienes)
**T1 — Dobles en el protocolo.** Aplica `PARCHE_dobles.diff` (ya verificado por el coordinador: partida doble completa desde Python, `apply_turn`, replay idéntico desde otro proceso y objetivo ilegal como `RomError` tipado) y complétalo:
- `start` acepta `double`; nuevo método `apply_turn {actions}`; el cliente tiene `start(..., double=False)` y `apply_turn(actions)`.
- `fake_driver.js` simula dobles (dos activos por bando, elección en dos pasos, `resolved`, `targets`) para poder probar sin ROM.
- Pruebas fake y con ROM: partida doble completa, objetivo ilegal, reemplazo forzado doble, `resolved` falso/verdadero, replay entre procesos, ningún Node huérfano.

**T2 — Retirar `clock`.** Ya no hace falta y tiene un coste real: `replay` rechaza logs válidos si el `clock` difiere. Elimina el congelado de `Date` en `server.js`, el parámetro de `init`, `RomBattleClient(clock=…)`, el campo `clock` del log, la comprobación de `replay` y `DEFAULT_CLOCK`. Acepta (e ignora, con un aviso en el docstring) un `clock` recibido para no romper llamadas existentes. Sustituye las pruebas de `clock` por una prueba entre procesos: dos procesos Python lanzados con >1,1 s de diferencia dan el mismo log (usa `kit/porybattle_rom/tests/det_child.js` como referencia). Actualiza `HANDOFF_E2.md` e `INFORME.md`: la causa ya está cerrada en el conductor.

**T3 — Plugin para dobles.** `plugin_rom.run` debe poder jugar dobles (`"double": true`, política `first_move`/`manual`/callable que recibe `state` y `legal` y devuelve una acción por elección) y publicar eventos que cumplan el esquema v1. Documenta el mapeo de eventos de dobles (qué batallador, qué Pokémon). Lo que el esquema no pueda expresar se **reporta, no se cambia** (igual que antes).

**T4 — Informe.** `INFORME.md` actualizado: qué cambió, salidas reales de las pruebas (copiadas, no resumidas), límites y peticiones.

## Criterios de aceptación
- `python3 tests/test_fake.py` y `TRE_ROM=… TRE_SIM=… python3 tests/test_rom.py` pasan, con pruebas de dobles incluidas.
- Una partida doble completa desde Python con log reproducible entre procesos.
- Sin `clock` en ninguna ruta de código salvo el aviso de compatibilidad.
- Sin Node huérfano en ningún caso.

## No toques
`kit/porybattle_rom/` (conductor), `kit/simulador-tre/` y `kit_python/`. Si necesitas algo del conductor, pídelo en «Peticiones al coordinador».
