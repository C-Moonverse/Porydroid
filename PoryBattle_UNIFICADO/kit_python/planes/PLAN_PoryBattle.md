# Plan de trabajo — PoryBattle 0.2.0 (motor y plugin)

## Kit y alcance
- Kit: `Kit_PoryBattle_v0.2.0.zip` (porybattle/ + núcleo y datos de Porydroid reducidos).
- Puede tocar: `porybattle/`.
- Usa Porydroid solo a través de `core.tre_store`, `core.type_chart`, `core.set_contract`.
- No puede tocar: `porydroid/` ni `maestro/`.

## Estado de partida
- Motor 1v1 con equipos de hasta 6, cambios, reemplazo obligatorio tras KO, log v1 reproducible, `clone()`.
- Pruebas: motor 16/16, analítica 7/7.
- Limitaciones declaradas: sin objetos de combate, sin movimientos de estado con efecto, sin clima ni terreno; fórmulas aproximadas.

## Tareas (en orden)
### B1. Validación de fórmulas contra la ROM (prioridad alta)
- Con la ROM del proyecto (SHA-1 32d9e438…) y las salidas de la simulación del amigo, generar casos: stats de 20 especies a nivel 50 y 100, y daño de 50 pares movimiento/objetivo.
- Comparar con el motor. Guardar tolerancias y diferencias en `tests/fixtures/`.
- Criterio: diferencias documentadas; cualquier diferencia no explicada se marca como bloqueante.
- Dependencia: acceso a la ROM o a sus salidas. Sin eso queda 🔒. La ROM no está en el kit.

### B2. Hooks para datos que aún no existen (sin efectos inventados)
- Interfaz para objetos de combate, estados y clima que hoy devuelva "no soportado" con error explícito.
- Criterio: las acciones no soportadas se rechazan, no se ignoran.

### B3. Modo manual de turno
- Documentar el bucle controlado por el jugador (`apply`) y el orden de resolución.
- Criterio: pruebas de empate de velocidad y de reemplazo tras KO.

### B4. Rendimiento
- Medir `clone()` y `apply()`. Objetivo: evaluar una decisión con 6 acciones en menos de 50 ms por nodo.
- Criterio: medición guardada en `tests/bench/`.

### B5. IA de TRE (solo con desensamblado)
- Reglas de cambio y setup como la IA de Pokémon. No se empieza sin el desensamblado de TRE.

## Pruebas para entregar
- `python3 tests/test_engine.py` y `python3 tests/test_analitica.py`.

## Entrega
`PoryBattle_v<x.y.z>.zip` + `HANDOFF_porybattle.md` con resultados de B1 (diferencias) y B4 (tiempos).
