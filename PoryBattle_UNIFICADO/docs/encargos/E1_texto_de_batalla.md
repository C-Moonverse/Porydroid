# ENCARGO E1 — Texto de batalla
## Objetivo
Que el conductor pueda entregar, junto a cada turno, **los mensajes que muestra el juego** ("¡Mew usó Psíquico!", "Es muy eficaz…", "¡Un golpe crítico!", "¡Blissey se debilitó!", "¡El ataque falló!", mensajes de habilidades como Intimidar, de cambio de Pokémon, etc.), con el frame en que aparecen. Hoy el conductor solo deriva eventos de cambios de HP.

## Entregable (carpeta `entregas/E1_texto/`)
1. `battle_text.js`: `attachTextLog(battle)` que se engancha con `battle.on(...)` (sin editar `driver.js`) y deja en `battle.messages` (reiniciado en cada `apply`) la lista `[{frame, text}]`, en español, sin códigos de control. Debe poder consultarse después de cada `apply` y, si hace falta, exponer también `onMessage(fn)`.
2. `DIRECCIONES_TEXTO.md`: qué direcciones de RAM contienen el texto mostrado (búfer de la cadena, buffers de nombres de movimiento/Pokémon, punteros), cómo las encontraste y cómo se verificó cada una. Marca NO VERIFICADO lo que no esté probado.
3. `tests/test_text.js`: pruebas que corren con la ROM (`TRE_ROM`, `TRE_SIM`).
4. `INFORME.md`.

## Criterios de aceptación (todos con salida real pegada en el informe)
- Escenarios mínimos, cada uno con su mensaje esperado y comprobado también con una captura (`screenshot`): usar un movimiento; supereficaz; poco eficaz; sin efecto (inmunidad); golpe crítico (puede requerir varias semillas `idleFrames`); fallo de un movimiento con precisión < 100; KO ("se debilitó") del rival y del jugador; cambio voluntario; cambio forzado; una habilidad que muestre texto al entrar (p. ej. Intimidar).
- El texto capturado coincide con lo que se ve en pantalla, sin duplicados ni mensajes perdidos, en al menos 10 turnos distintos.
- No cambia el determinismo: el replay de un log da el mismo estado final con y sin `attachTextLog`.
- Si un mensaje no se puede capturar de forma fiable, el informe lo dice y la prueba lo marca como límite conocido, no lo oculta.

## Pistas
Los nombres de Pokémon (por ejemplo "Blissey") aparecen codificados en varias zonas de EWRAM: usa `find` + `text.encode`. Para localizar el búfer del mensaje actual, vuelca la RAM antes y después de un mensaje y cruza varios eventos con `diff`. Los mensajes avanzan solo con A.

## No toques
`driver.js`, `simulador-tre/`, y cualquier archivo fuera de tu carpeta. No añadas dependencias.
