# ENCARGO E1b — Texto de batalla en dobles y puntos de integración (continuación de E1)
Tu entrega E1 fue revisada y **aceptada**: tus 49 pruebas pasan también con el conductor actual y las hojas de capturas coinciden con el texto reportado. Hallazgos del coordinador y trabajo pendiente.

## Qué cambió en el conductor (≥1.1.1)
1. Ya congela el reloj por su cuenta (tu petición 1).
2. Con algún hook de `step` registrado, `step()` avanza en trozos de ≤16 frames (tu petición 2): ahora `attachTextLog` ve **los 3 mensajes de la introducción** en `start()` (antes 1 de 3). Una aserción de tu test describía el límite antiguo; está corregida en `PARCHE_test_text.diff` (aplícala).
3. Soporta combates dobles (`start(..., idleFrames, true)`), con `state().player.actives[]`, `enemy.actives[]` y cuatro controladores (`0x03002EA8 + 4·batallador`).
4. `active.id` identifica al Pokémon por personalidad (con Impostor la especie mostrada cambia).
Sustituye `kit/porybattle_rom/` y `kit/tools/` por los de este paquete; el equipo de ejemplo es la versión corregida por E3.

## Problema encontrado (reproduce con `repro_dobles.js`)
Tu captura funciona en dobles (introducción de dos Pokémon, habilidades, clima, golpe crítico), pero **faltan mensajes**: en un turno donde actúan los 4, solo salen los de Metagross y Salamence; no salen «Tyranitar usó Triturar» ni «Scizor usó Puño Bala». Sospecha (NO VERIFICADA): detectas el estado de texto mirando solo el controlador del batallador 0.

## Tareas (carpeta `entregas/E1_texto/`)
**T1 — Dobles.** Haz que la captura sea completa en dobles: cada mensaje que ves en pantalla debe aparecer en `battle.messages`, sin duplicados. Revisa los cuatro controladores (o detecta el cambio de búfer sin depender de ellos; justifícalo). Verifica con hojas de capturas como en E1, ≥10 turnos de dobles que incluyan: los 4 Pokémon actuando, KO con reemplazo forzado, golpe crítico, movimiento de área, y un cambio. Añade pruebas y márcalas dobles.
**T2 — Puntos de integración.** Sin editar `driver.js`: (a) con el hook `applied`, añade `result.messages` (los mensajes de ese apply) al resultado; (b) tras `start()`, `battle.introMessages`; (c) `exportLog(battle)` = `battle.log()` + `messages`, y una prueba de que el replay reproduce los mismos textos y frames.
**T3 — Informe.** Actualiza límites y `INFORME.md` con la salida real de todas las pruebas. Averigua (o marca NO VERIFICADO) qué significa el mensaje «Metagross ha ganado 0 puntos de experiencia adicionales», que aparece en dobles.

## Criterios
- Tus 49 pruebas siguen pasando (con el parche) y las nuevas de dobles también.
- En una prueba visual, el texto capturado coincide con las capturas en dobles.
- El replay no cambia con ni sin `attachTextLog` (también en dobles).

## No toques
`kit/porybattle_rom/` y `kit/simulador-tre/`. Pide lo que necesites en «Peticiones al coordinador».
