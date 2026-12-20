# INFORME E2b — Dobles, limpieza de `clock` y plugin para dobles

Continuación de E2 (aceptada). Conductor usado: `porybattle_rom` API 1.1 del paquete E2b.

## Qué cambió

### T1 — Dobles en el protocolo
- `protocolo.js`: método `apply_turn`; `start` acepta `double`.
- `porybattle_rom_client.py`: `start(..., double=False)`, `apply_turn(actions)`.
- `fake_driver.js`: simula dobles (2 `actives` por bando, `chooser` 0/2, `targets`, `resolved`, `applyTurn`, objetivo ilegal).
- Pruebas fake y ROM: partida doble, `resolved` falso/verdadero, objetivo ilegal, replay, sin Node huérfano.

### T2 — Retirar `clock`
- Eliminado el congelado de `Date` en el servidor (el conductor ≥1.1 ya lo hace).
- `init` acepta e **ignora** `clock` (compatibilidad).
- El log ya no lleva campo `clock`; `replay` no lo exige (un `clock` residual en logs antiguos se ignora).
- Prueba entre procesos: dos Python con >1,1 s de diferencia dan el **mismo log** (fake y ROM).

### T3 — Plugin para dobles
- `plugin_rom.run(..., double=True)`: una acción por elección (policy `first_move` / `manual` / callable).
- Eventos del esquema v1: el batallador no cabe → se cuenta en `no_mapeado.dobles_batallador` (no se cambia el esquema).

## Cómo probar

```bash
cd E2_puente
python3 tests/test_fake.py
# 73/73

TRE_ROM=/ruta/PkmnTeamRocket.gba \
TRE_SIM=/ruta/simulador-tre \
PORYBATTLE_DRIVER=/ruta/porybattle_rom/driver.js \
python3 tests/test_rom.py
# 29/29
```

## Resultados reales (esta máquina)

### Fake — `python3 tests/test_fake.py`
```
APROBADAS 73 · FALLOS 0
```
Incluye protocolo, rechazos, timeouts, plugin, determinismo entre procesos y dobles (resolved, targets, apply_turn, objetivo ilegal, plugin).

### ROM — `python3 tests/test_rom.py`
```
[vía Python] 10 acciones, 9 turnos, ganador=user, 17 s
[2º proceso Python, +1,2 s] 10 acciones, ganador=user
PASA  log reproducible entre dos procesos Python (>1,1 s de diferencia, sin clock)
PASA  log no lleva campo clock
[dobles ROM] 11 elecciones, phase=ended, actions=11
[plugin dobles] turns=4 terminado=False
APROBADAS 29 · FALLOS 0
```
Conductor de referencia: `node kit/porybattle_rom/tests/test_b3_driver.js` → **12/12 OK**.

## Límites
- El esquema v1 no distingue batallador ni objetivo en dobles; se reporta en `no_mapeado`.
- Un turno ROM sigue costando ~1–3 s (animaciones).
- Mochila/objetos: siguen rechazados (`UnsupportedAction`).

## Peticiones al coordinador
Ninguna bloqueante. Si el esquema v1 se amplía con batallador/objetivo, el plugin podrá emitirlos sin cambiar el conductor.
