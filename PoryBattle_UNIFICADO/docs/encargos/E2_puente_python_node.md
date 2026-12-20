# ENCARGO E2 — Puente Python ↔ Node y adaptador del plugin
## Objetivo
Que Porydroid (Python) pueda usar el conductor de la ROM (Node) sin saber nada del emulador: un proceso Node que habla JSON por líneas y un cliente Python con la misma forma que el conductor. **No está decidido si corre en el servidor o en el navegador**: diseña el protocolo independiente del transporte (stdin/stdout hoy; que se pueda cambiar a WebSocket sin tocar los métodos). No hagas versión de navegador salvo que se pida.

## Entregable (carpeta `entregas/E2_puente/`)
1. `server.js`: un proceso por combate, protocolo JSON-lines. Métodos: `init {rom, sim}`, `start {player, enemy, difficulty, idleFrames, double}`, `state`, `legal_actions`, `unsupported_actions`, `apply {action}`, `apply_turn {actions}` (dobles), `log`, `replay {log}`, `close`. Respuestas `{id, ok:true, result}` o `{id, ok:false, error:{type, message}}` con los tipos de error de `driver.js` (`UnsupportedAction`, `Error`). Un rechazo no mata el proceso.
2. `porybattle_rom_client.py`: clase `RomBattleClient` (lanza Node, tiempo límite por llamada, detecta proceso muerto, `close()` limpio, usable como `with`). Mismos nombres que el conductor, en snake_case.
3. `plugin_rom.py`: adaptador con la forma del plugin existente (`kit_python/porybattle/plugin.py`: `run(battle_input, publish)` y `register`), publicando eventos que cumplan el esquema de eventos del kit (`kit_python/porydroid/core/`, `contratos/INTERFACES.md`). Documenta qué eventos del conductor se mapean a cuáles del esquema y cuáles no tienen equivalente.
4. Modo `--fake` del servidor (respuestas simuladas, sin ROM) para pruebas unitarias.
5. `tests/`: unitarias con `--fake` (protocolo, errores, timeouts, proceso caído, cierre) e integración con ROM (`TRE_ROM`, `TRE_SIM`): un combate completo desde Python y su replay idéntico.
6. `INFORME.md`.

## Criterios de aceptación
- Un combate completo (equipo de `kit/equipo_final_sav.json` contra un rival a elegir, dificultad `normal`) jugado desde Python, con log y replay idénticos al hecho directamente en Node.
- Rechazos del conductor (acción ilegal, objeto) llegan a Python como excepciones tipadas sin romper el proceso.
- Ningún proceso Node huérfano tras `close()`, tras un error ni tras un tiempo límite (compruébalo).
- Determinismo: un log grabado en un proceso Node debe reproducirse idéntico en otro (el conductor ya congela el reloj; no lo estropees: no uses `Date.now` falso fuera de `driver.js`). Pruébalo.
- Un `apply` normal tarda ~1–2 s; el límite por llamada debe ser configurable (valor por defecto razonable, por ejemplo 60 s).

## No toques
`driver.js`, `simulador-tre/`, y el contenido de `kit_python/` (es de referencia; copia lo que necesites). Si el esquema de eventos del kit no puede expresar algo, repórtalo, no lo cambies.
