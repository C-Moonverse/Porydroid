# INFORME E2 — Puente Python ↔ Node y adaptador del plugin

Estado: **funciona con la ROM real**, con un hallazgo importante (no determinismo entre procesos, §4) y una incoherencia previa del esquema (§3). Nada de lo marcado NO VERIFICADO está probado.

## 1. Qué se entrega
| Archivo | Función |
|---|---|
| `server.js` | Un proceso por combate, JSON por líneas en stdin/stdout. `node server.js [--fake] [--driver ruta]`. Transporte separado de la lógica (`protocolo.js` → `handle(petición)`), así un WebSocket futuro solo necesita otro `server`. stdout reservado al protocolo (lo que imprima el WASM va a stderr). Si stdin se cierra, el proceso sale solo (evita huérfanos). |
| `protocolo.js` | Métodos `init, start, state, legal_actions, unsupported_actions, apply, log, replay, close` (+ `ping`). Respuestas `{id, ok:true, result}` / `{id, ok:false, error:{type, message, ctx?}}`. Tipos: `UnsupportedAction` (con `ctx`), `Error`, `ProtocolError`. Un rechazo no mata el proceso. |
| `fake_driver.js` | Modo `--fake` (sin ROM, determinista). Solo en `--fake` hay métodos de prueba `_sleep _crash _garbage _big _hang _pid`. |
| `porybattle_rom_client.py` | `RomBattleClient` (with, timeout por llamada, `close()` idempotente, nombres snake_case iguales al driver). Excepciones: `RomError`(tipo `Error`), `UnsupportedAction`, `ProtocolError`, `RomTimeout`, `RomProcessDied`. Timeout y proceso caído matan el Node. `atexit` y `__del__` limpian. |
| `plugin_rom.py` | `run(battle_input, publish)` y `register(host)` (motor `porybattle_rom`). |
| `vendor/schema_v1.py` | Copia byte a byte del esquema del kit (un test comprueba que sigue idéntica). |
| `tests/` | `test_fake.py`, `test_rom.py`, `directo.js` (referencia Node), `fixtures/equipo_final_sav.json` (copia), `salida_*.txt`. |

El `.sav` adjunto no se usó (el equipo ya está en `equipo_final_sav.json`). No se tocó `driver.js`, `simulador-tre/`, `kit/porybattle_rom/tests/` ni `kit_python/`.

## 2. Cómo ejecutar
```
python3 tests/test_fake.py                       # sin ROM, ~30 s
TRE_ROM=<PkmnTeamRocket.gba> TRE_SIM=<simulador-tre/> python3 tests/test_rom.py   # ROM real, ~1 min
```
Uso del plugin: `plugin_rom.run({"battle_id","user_team","enemy_team","difficulty":"normal","idle_frames":0,"policy":"first_move"|"manual"(+"actions")|callable(state,legal),"max_turns":60,"rom","sim","timeout","client"}, publish)`. Devuelve `{winner, turns, precision:None, log, no_simulado, motor, terminado}`.
Entorno: Node v22, ROM SHA-1 32d9e438ab791a0477fffe9f1cca750cab5a4a80 (coincide con CONTEXTO.md). Prueba previa del conductor: `test_b3_driver.js` 11/11 OK (1 min 8 s).

## 3. Mapeo de eventos del driver → esquema v1
| Driver | Esquema v1 | Nota |
|---|---|---|
| inicio de `start` + estado | `battle_start` | equipos con id/level/maxhp; especies por catálogo si hay `sim`; el rival solo conoce el activo. Extras: difficulty, motor, idle_frames |
| `damage` (uno por evento) | `turn` | `actor` = bando contrario al dañado; `damage`; `target_hp_pct` del estado posterior; extras `ko`, `orden_fiable`, `fuente:"rom"`. Orden cronológico según `order` si coincide con los daños |
| `state.phase=="ended"` + outcome | `battle_end` | ganador por HP, contrastado con `outcome` (1 user, 2 enemy, 3 draw); extra `coherente` |
| `heal` | — **sin equivalente** | contado en `no_simulado.heal` |
| `switch` | — **sin equivalente** | contado en `no_simulado.switch`; opción `emit_switch_events` lo emite como `type:"switch"`, pero el esquema lo rechaza |
| `faint` | — | se refleja solo como `ko:true` en el `turn` del daño |
| movimiento del rival | `move: None` | el driver no lee el texto de batalla |

Hallazgo de esquema (se REPORTA, no se cambió): `EVENT_TYPES = {battle_start, turn, battle_end}`; el motor existente `porybattle_engine.py` emite `type:"switch"` (y extras `ko`, `precision`) y `host.publish` rechazaría `switch`. No puede expresarse: cambio, curación, KO como evento, movimiento del rival, crítico/efectividad.

## 4. Hallazgo: la ROM no es determinista entre procesos
Mismo equipo, mismos specs, mismo `idleFrames=0`, solo variando el momento de arranque del proceso (Node directo, 6 procesos lanzados con 1,7 s de diferencia): acciones/frames finales = 14/19804, 14/20124, 15/20584, 16/20932, 9/15030, 15/20248. Cuatro procesos lanzados a la vez: los cuatro 15/21256. Dentro de un mismo proceso, `replay` sí reproduce idéntico (probado). **Causa NO VERIFICADA** (sospecha: reloj real/RTC o semilla dependiente del tiempo); es de driver/emulador, no del puente. Consecuencia: «el log es idéntico a hacerlo en Node» solo es comprobable arrancando ambos a la vez; `test_rom.py` lo hace (hasta 3 intentos; pasó en el 1.º) y además prueba el replay en el mismo proceso. Un log guardado puede NO reproducirse en otro proceso: afecta a cualquier feature de «repetir combate» (SKILL/driver dicen determinista; conviene revisarlo).

> **Resuelto en esta entrega con `clock`:** la causa es la hora de pared (con `Date` congelado, arranques espaciados dan combates idénticos; cada segundo de diferencia cambia el combate; mecanismo interno NO VERIFICADO). `init` acepta `clock` (ms desde 1970 UTC); `server.js` congela `Date` antes de cargar el emulador; `RomBattleClient(clock=…)` lo guarda en `log()['clock']` y `replay` rechaza (ValueError) un log de otro clock; `plugin_rom` usa por defecto `DEFAULT_CLOCK` (2026-01-01Z; `clock=None` = hora real, no reproducible). Con clock fijo: log y estado final de Python idénticos a Node directo arrancado 2,5 s después, y dos procesos Python distintos dan el mismo log. Nota: con clock fijo, mismo equipo + mismo `idleFrames` = siempre el mismo combate; para variar, cambiar `idle_frames` o `clock`.

## 5. Resultados reales
### tests/test_fake.py
```
PASA  init devuelve info del servidor fake
PASA  start devuelve la fase 'action'
PASA  state: fase, equipos y HP máx 600 (100+10×nivel50, del fake)
PASA  legal_actions: 2 movimientos y 1 cambio
PASA  unsupported_actions lista el objeto
PASA  apply devuelve phase/events/order/state con daño a ambos
PASA  log lleva spec y la acción jugada
PASA  replay en el mismo proceso: estado final idéntico
PASA  log tras el replay igual al original
PASA  objeto → UnsupportedAction con ctx de la acción
PASA  movimiento inexistente → RomError tipo 'Error' (no UnsupportedAction)
PASA  cambio al activo → RomError tipo 'Error' (no UnsupportedAction)
PASA  id inexistente → RomError tipo 'Error' (no UnsupportedAction)
PASA  tras 4 rechazos el proceso sigue vivo, mismo pid, y el estado no avanzó
PASA  método desconocido → ProtocolError, el proceso sigue
PASA  una línea que no es JSON no mata el proceso
PASA  apply sin action → error del servidor, sin morir
PASA  tras los errores, un apply legal funciona
PASA  with: al salir, el proceso Node ya no existe
PASA  close() es idempotente
PASA  clock: Date.now() y new Date() congelados en el servidor (no avanzan 1,1 s)
PASA  clock: init devuelve el clock
PASA  log lleva el clock y replay lo acepta
PASA  replay con log de otro clock → ValueError
PASA  sin clock: hora real (avanza)
PASA  clock inválido → error de init tipado, proceso muerto
PASA  llamar antes de init → ProtocolError y el proceso sigue hasta close
PASA  si el cliente cierra stdin, el servidor sale solo (código 0)
PASA  el id de la petición vuelve intacto (también si es texto)
PASA  llamada lenta → RomTimeout en ~0,5 s (no espera los 4 s)
PASA  tras el timeout el proceso Node está muerto
PASA  tras el timeout el cliente queda cerrado y avisa
PASA  timeout por llamada (parámetro) sobre un proceso colgado, y muere
PASA  proceso que cae sin responder → RomProcessDied con el código 3
PASA  …y no queda proceso
PASA  proceso matado desde fuera (SIGKILL) → RomProcessDied
PASA  salida corrupta del servidor → ProtocolError y se cierra el proceso
PASA  Node inexistente → RomProcessDied claro
PASA  respuesta de 5 MB en una línea
PASA  excepción dentro de with: el proceso se cierra igualmente
PASA  si Python muere con SIGKILL, el Node hijo termina solo (sin huérfanos)
PASA  si Python sale sin close() (atexit), el Node hijo termina
PASA  run: todos los eventos cumplen el esquema v1 del kit
PASA  run: battle_start primero y battle_end último con ganador coherente
PASA  run: cada 'turn' del usuario trae el nombre del movimiento y el del rival None
PASA  run: log devuelto contiene las acciones jugadas
PASA  daño total del usuario == HP máximo del rival (600): el rival acabó a 0
PASA  el daño del rival no supera el HP máx. de los suyos (1200)
PASA  el último daño del usuario marca ko=True
PASA  policy manual: juega solo las acciones dadas y no emite battle_end si no terminó
PASA  policy callable (jugada interactiva): elige el slot 1 mientras tiene PP (10 usos en el fake) y termina el combate
PASA  run con acción de objeto → UnsupportedAction (propagada) y battle_start ya publicado
PASA  run no deja procesos Node tras el rechazo
PASA  mapeo: daños en el orden de 'order' (primero el rival), actor = bando contrario
PASA  mapeo: orden_fiable True cuando 'order' coincide con los daños
PASA  mapeo: si 'order' no coincide (p. ej. un cambio parece daño) → orden_fiable False
PASA  mapeo: heal y faint sin daño no generan eventos 'turn' (no hay equivalente)
PASA  mapeo: daño que deja a 0 → ko True y target_hp_pct 0.0
PASA  mapeo: una acción de cambio no atribuye nombre de movimiento
PASA  ganador por HP y código: coherente / incoherente
PASA  register registra el motor 'porybattle_rom'
PASA  vendor/schema_v1.py es idéntico al esquema del kit (si el kit está al lado)
PASA  al terminar, ningún server.js huérfano

APROBADAS 63 · FALLOS 0
rc=0
```
### tests/test_rom.py (ROM real; equipo de 6 nivel 150 de `equipo_final_sav.json` vs Tyranitar+Metagross nivel 150, `normal`, idleFrames 0)
```
[vía Python, clock fijo] 10 acciones, 8 turnos, ganador=user, 16 s, no_simulado={'heal': 0, 'switch': 3, 'orden_no_fiable': 5, 'rechazos': []}
[Node directo, clock fijo, 2,5 s después] 10 acciones, outcome=1 · log idéntico: True
PASA  el combate completo termina (fase 'ended')
PASA  log desde Python IDÉNTICO al de Node directo arrancado en otro momento (clock fijo)
PASA  el log guarda el clock usado
PASA  estado final desde Python idéntico al de Node directo
PASA  todos los eventos publicados cumplen el esquema v1
PASA  battle_start/battle_end presentes; ganador == ganador por código de resultado de la ROM
PASA  el ganador coincide con el outcome de Node directo (1→user, 2→enemy)
PASA  battle_start nombra los 6 del equipo con maxhp > 0
PASA  hay eventos 'turn' con daño > 0 de ambos bandos
PASA  replay con un log de otro clock → ValueError claro (no reproducible)
PASA  replay en el mismo proceso del puente: estado final idéntico al del combate original
PASA  log tras el replay == log original
PASA  [ROM] tras close(): Node terminado
PASA  segundo proceso Python con el mismo clock: log idéntico (reproducible entre procesos)
PASA  [ROM] objeto → UnsupportedAction tipada
PASA  [ROM] acción ilegal → RomError 'Error' tipada
PASA  [ROM] tras los rechazos: proceso vivo, mismo pid y emulador sin avanzar (frames iguales)
  tiempos de apply (s): [2.62, 1.69, 0.36, 1.57, 1.65, 1.68]
PASA  apply normal: mediana entre 0.3 y 3 s (objetivo ~1–2 s)
PASA  [ROM] tras close() (sesión de rechazos): Node terminado
PASA  [ROM] timeout de 0,05 s en un apply real → RomTimeout y el proceso Node muere
PASA  [ROM] tras un error dentro de with: Node terminado
PASA  ningún server.js huérfano al terminar

APROBADAS 22 · FALLOS 0
rc=0
```
Criterios: combate completo desde Python ✔; log y estado final idénticos a Node directo (arranque simultáneo) ✔; rechazos (objeto, acción ilegal) como excepciones tipadas sin romper el proceso, emulador sin avanzar ✔; sin Node huérfano tras `close()`, tras error, tras timeout, tras SIGKILL de Python y tras salida sin close (fake) ✔; `apply` medianas 1.1–1.4 s (rango 0.26–2.8 s; los primeros turnos con cambio/aperturas de menú son más lentos) ✔; timeout configurable (defecto 60 s; init 120 s) ✔.

## 6. Límites / NO VERIFICADO
- Causa del no determinismo (§4). Códigos de `outcome` distintos de 1 y 2 (3=empate asumido por bridge.h, sin probar).
- Daño por retroceso/clima/estado no se distingue de un ataque: se atribuye al bando contrario (NO VERIFICADO).
- `order` puede fallar con cambios voluntarios; se marca `orden_fiable:false` (5 de ~10 turnos en la prueba real, por los cambios).
- Solo dificultad `normal`; sin objetos (el driver los rechaza); política por defecto ingenua (primer movimiento).
- Rival: solo se conoce la especie del activo.
- Transporte WebSocket no construido (no pedido). Probado solo en Linux.

## 7. Peticiones al coordinador
1. Decidir si el esquema v1 debe ampliarse con `switch`, `heal`, `faint` y movimiento/efectividad del rival (hoy `switch` ya choca con el motor existente).
2. Investigar el no determinismo entre procesos (driver/simulador); no he tocado esos módulos.
3. Si se quiere el movimiento del rival y crítico/efectividad, el driver debería leer el texto de batalla.
4. Confirmar si `emit_switch_events` debe seguir apagado.
