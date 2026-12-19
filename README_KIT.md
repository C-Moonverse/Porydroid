# Kit Ranker-X para la instancia de analista (2026-12-17)

Contenido
- `porydroid/` : núcleo, datos TRE (`data/`), plugins (incluye `plugins/ranker/`). Sin interfaz web ni sprites.
- `tests/`     : pruebas de Ranker-X (`test_*.py`).
- `run_tests.sh`: ejecuta todas las pruebas.
- `docs/ORDEN_competitivo_analista.md`: orden de trabajo de esta fase.
- `HANDOFF_RANKER_REMODELADO.md`: estado, contratos y decisiones pendientes.

Uso
    ./run_tests.sh

Reglas de la orden que aplican aquí: no tocar el motor de cálculo E2 (lo gestiona el dueño), no inventar datos (lo que falte va como «sin datos»), no tocar la evaluación de aventura de Analista-Y.
