# PoryBattle como plugin de Porydroid

## Decisión
- El **constructor de sets** vive en Porydroid (contrato `core/set_contract.py`).
- **PoryBattle** es un plugin (`plugins/porybattle/`) que aporta dos piezas:
  1. **Motor** `porybattle`: ejecuta combates y publica eventos estructurados.
  2. **Lector** `analitica`: corre en un hilo propio, consume eventos y calcula estadísticas. No depende del motor, solo del esquema.

## Contratos
- Manifiesto `plugin.json`: `{id, name, version, entry, provides}`.
- `plugin.py` expone `register(host)`: registra motores (`register_engine`) y lectores (`register_reader`).
- Eventos (`core/plugins/schema.py`): `battle_start`, `turn`, `battle_end`. Un evento inválido se rechaza y no llega a ningún lector.
- Endpoints: `GET /api/plugins`, `GET /api/plugins/analitica/stats`, `POST /api/plugins/event`.

## Estado
- Hecho y probado: host de plugins, descubrimiento, esquema, lector de analítica, endpoints (`tools/test_plugins.py` 11/11).
- **Pendiente, motor:** `core/battle_engine.duel_until_ko` devuelve texto (`events` es una lista de frases). El adaptador del motor `porybattle` está sin implementar. Hace falta que el motor emita los eventos del esquema, con el daño por turno y el HP objetivo.
- **Pendiente, analítica de precisión:** el porcentaje tipo ajedrez requiere, por turno, el daño del movimiento elegido y el del mejor movimiento disponible. Eso sale de `best_move()`, pero el evento `turn` todavía no lo incluye.
- **Pendiente, editor visual** (Bloque 1, A1) en Porydroid.
- **Pendiente, A2 y A3** (pantalla ampliada y turbo) en PoryBattle: sin probar en navegador.

## Actualización: motor y precisión (adaptador del motor, hecho)
- `core/porybattle_engine.py`: combate 1v1 sobre los 4 movimientos reales del set (tre_store), stats Gen 3, orden por velocidad, IA con dificultad (`facil`, `normal`, `dificil`).
- Eventos `turn` incluyen precisión por decisión: `precision`, `chosen_damage`, `best_move`, `best_damage`.
- Informe `precision_report()`: precisión media y turnos clave (<70 %).
- Adaptador del plugin: `plugins/porybattle/plugin.py` → `engines["porybattle"]` publica al host; el lector `analitica` lo recibe.
- Endpoints: `POST /api/battle/start`, `POST /api/battle/step`, `POST /api/battle/autoplay` (salta al final), `GET /api/battle/report`.
- Pruebas: `tools/test_engine.py` 15/15.

## Límites explícitos
- Solo 1v1. Sin cambios, objetos de combate, clima ni terreno.
- Daño determinista (factor medio 0.925), sin críticos. No replica la ROM.
- Fórmulas aproximadas; la validación contra la ROM sigue pendiente (ver BLOQUE1_ESTADO).

## Actualización: equipos, cambios y Maestro-& post-combate
- Motor (`core/porybattle_engine.py`): equipos de 1 a 6, cambios de Pokémon, reemplazo obligatorio del usuario tras KO (registrado en el log), reemplazo por IA del rival, `clone()`, `log()` y `replay()` deterministas.
- Valor de posición en [-1, 1]: HP restante sumado por equipo, normalizado por el equipo más grande.
- Análisis (`core/maestro_analysis.py`): **post-combate**, desde el log. Evalúa todas las acciones legales de cada decisión del jugador simulando un turno. Precisión = valor elegida frente a la mejor.
- Sandbox: proceso aparte con `nice(15)`, presupuesto de nodos (marca `parcial`), tiempo límite (error explícito, sin resultado a medias).
- Endpoints: `POST /api/battle/start` (acepta `user_team`/`enemy_team`), `step`, `autoplay`, `GET /api/battle/log`, `POST /api/maestro/analyze`.
- Pruebas: `tools/test_maestro.py` 15/15.

## Límites (declarados, no simulados)
- Objetos de combate, movimientos de estado con efecto, clima y terreno: el store no tiene efectos estructurados. No se inventan valores.
- Fórmulas: aproximación estándar, no replica la ROM. La validación contra la ROM sigue pendiente.
- Sin críticos ni aleatoriedad real (factor medio 0.925).
- Los cambios ocurren al inicio del turno: el reemplazo tras KO consume un turno, aproximación de diseño.
