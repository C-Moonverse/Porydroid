# Plan de trabajo — Analista-Y (análisis individual, team builder, simulador simple, jefes)

## Kit y alcance
- Kit: `Kit_Analisis` (plugins/analisis/ + núcleo base para importar + datos de jefes).
- Puede tocar: `plugins/analisis/`.
- No puede importar `ranker` ni `spreads` de Ranker-X directamente (ver decisión 1 de PLAN_GENERAL).
- Verificación: `python3 tests/test_smoke.py` y `node --test tests/js/`.

## Estado de partida (verificado)
- Los 8 módulos importan desde el kit después de reescribir sus importaciones relativas (las copias; los originales de la base no cambiaron).
- Lógica del editor de sets (validación, mapeo, filtro de movimientos): 11/11.
- **Bug:** `analyst.py` importa `ranker`. Eso deja `/api/analyze` sin veredicto. Es la primera tarea.
- Pendiente: `team_builder` depende de `spreads` (decisión 1).

## Tareas (en orden)
### A1. Quitar la dependencia de Ranker-X en `analyst.py` (bloqueante)
- El veredicto se calcula con lógica propia del análisis, sin `ranker`.
- Criterio: la prueba "analyst no depende de ranker" pasa, y `/api/analyze` devuelve un veredicto.

### A2. Cobertura de equipo (decisión 1)
- Según la decisión del coordinador: mover la cobertura por tipo a la base, o duplicarla con su propia versión.
- Criterio: la prueba "team_builder no depende de spreads" pasa.

### A3. Simulador simple (SE, OUT, THR, CLEAN)
- Verificar cada métrica contra casos conocidos.
- Criterio: pruebas por métrica con valores calculados a mano.

### A4. Jefes
- Índice de jefes y su resolución de nombres (`boss_names`). Hoy 211 combates y 1077 Pokémon resueltos.
- Criterio: `audit_bosses` sin pendientes.

### A5. Editor de sets, lógica
- Ya está en el kit (11/11). Falta exponerla como API para la base (P3 de Porydroid).
- Criterio: endpoints de validación y mapeo usados por la base.

### A6. Integración con Gerente-Z
- Registrar el plugin, exponer su API y su versión en `plugin.json`.
- Criterio: `host.module("analisis")` funciona desde la base.

## Pruebas para entregar
- `python3 tests/test_smoke.py` sin fallos. Las pendientes se entregan listadas.
- `node --test tests/js/`.

## Entrega
`Analisis_v<x.y.z>.zip` + `HANDOFF_analisis.md` con la lista de PENDIENTES.
