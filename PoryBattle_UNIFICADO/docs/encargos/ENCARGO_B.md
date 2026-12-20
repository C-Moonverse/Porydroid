# ENCARGO B — Esquema de eventos ampliado y aceleración de turnos

Trabaja en `entregas/B_eventos/`. Puedes extender el puente/plugin tomando como base `entregas_base/E2_puente/` y el mapeo de `plugin_rom.py`.

## Tareas (3)

### B1 — Ampliar eventos v1
- Añadir tipos o campos para: **cambio**, **curación**, **KO**, **movimiento del rival**.
- Mantener compatibilidad hacia atrás o documentar rotura + versión de esquema.
- Pruebas unitarias del validador (schema) con casos mínimos.

### B2 — Dobles en el esquema
- Expresar **batallador** y/o **objetivo** (o slot de activo) en los eventos de daño/KO/cambio.
- Mapear desde el conductor ROM (`orderBattlers`, `chooser`, `target`, eventos `switch` del driver) en el plugin.
- Lo que aún no se pueda leer de la ROM: NO VERIFICADO + `no_mapeado`, no inventar.

### B3 — Aceleración de emulación (reparto desde D)
- Localizar en `kit/simulador-tre` el control de velocidad / **speed turn** / frameskip (bridge, app.js, tre_core).
- Medir duración de N turns con y sin aceleración.
- Si se puede activar sin recompilar WASM: opción en cliente/conductor (preferible vía API pública del bridge). Si hace falta recompilar: informe + petición al coordinador, no recompilar aquí.

## Criterios
- Partida individual y doble publican los nuevos eventos cuando hay evidencia en RAM/resultado del conductor.
- Replay/determinismo no se rompe (E2b: sin clock en el puente).
- INFORME con tablas de mapeo evento ← fuente.

## No toques
Listas de bans (eso es A). Mochila/objetos (eso es C).
