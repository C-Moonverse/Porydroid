# Plan de trabajo — PoryBattle (motor y lector)

## Kit y alcance
- Kit: `Kit_PoryBattle` (porybattle/ + núcleo y datos de Porydroid reducidos).
- Puede tocar: `porybattle/`. Usa Porydroid solo por `core.tre_store`, `core.type_chart`, `core.set_contract`.
- No puede tocar: la base, `maestro/` ni los plugins de análisis.
- Verificación: `python3 porybattle/tests/test_engine.py` y `test_analitica.py`.

## Estado de partida
- Motor 1v1 con equipos de hasta 6, cambios, reemplazo obligatorio tras KO, log v1 reproducible, `clone()`.
- Pruebas: motor 16/16, analítica 7/7.
- Límites declarados: sin objetos de combate, sin movimientos de estado con efecto, sin clima ni terreno; fórmulas aproximadas.

## Tareas (en orden)
### B1. Validación de fórmulas contra la ROM (prioridad alta)
- Con la ROM (SHA-1 32d9e438…) o las salidas de la simulación del amigo: 20 especies a nivel 50 y 100, y 50 pares movimiento/objetivo.
- Criterio: diferencias documentadas; las no explicadas son bloqueantes. Sin ROM queda 🔒 (no está en el kit).

### B2. Hooks para datos que aún no existen
- Objetos, estados y clima devuelven "no soportado" con error explícito.

### B3. Modo manual de turno
- Documentar `apply` y el orden de resolución. Pruebas de empate de velocidad y de reemplazo.

### B4. Rendimiento
- Medir `clone()` y `apply()`. Objetivo: evaluar una decisión de 6 acciones en menos de 50 ms por nodo.

### B5. IA de TRE (solo con desensamblado)

## Entrega
`PoryBattle_v<x.y.z>.zip` + `HANDOFF_porybattle.md`.
