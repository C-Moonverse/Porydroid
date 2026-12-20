# HANDOFF E2 — pendiente para Porydroid / coordinador

## Estado
E2 entregado (ver INFORME.md). Pendiente una decisión sobre el no determinismo entre procesos.

## Hallazgo (causa PROBABLE, no cerrada)
El combate de la ROM depende de la hora de pared del ordenador, con granularidad de ~1 s.
Evidencia (mismo equipo, mismos specs, idleFrames=0, Node directo con `tests/directo.js`):
- Reloj real, 6 arranques espaciados 1,7 s → 6 combates distintos (9–16 acciones).
- Reloj real, 4 arranques simultáneos → los 4 iguales.
- `Date` congelado (`tests/evidencia/fixdate.js`, `node -r`), 4 arranques espaciados → los 4 idénticos (10 acciones, 15042 frames).
- `Date`+`Math.random` congelados → igual; `Math.random` no interviene.
- `Date` congelado en T, T+1, T+2, T+3 s → 15042, 20780, 21240, 15618 frames: cada segundo da un combate distinto.
NO VERIFICADO: qué parte exacta de la ROM/emulador lee la hora (sospecha: RTC del cartucho alimentado por el emulador).
Dentro de un mismo proceso el replay es idéntico (probado).

## Consecuencia
Un `log` no se reproduce en otro proceso. «Misma entrada → mismo combate» solo se cumple fijando la hora.

## HECHO: parámetro `clock` (en la carpeta de E2; `driver.js` sin tocar)
`init {clock}` congela `Date` en `server.js` antes de cargar el emulador; `RomBattleClient(clock=…)`; `log()` añade `clock`; `replay` rechaza logs de otro clock; `plugin_rom` usa `DEFAULT_CLOCK`. Probado con la ROM: Python (clock fijo) == Node directo arrancado 2,5 s después; dos procesos Python == . Pendiente de decisión del coordinador: si Porydroid debe guardar `clock` junto a cada log/semilla, y si se mueve al `driver.js` (API 1.0 congelada).

## Otras peticiones (ver INFORME §7)
Ampliar esquema v1 (switch/heal/faint/movimiento rival); leer texto de batalla en el driver para movimiento del rival/crítico/efectividad.
