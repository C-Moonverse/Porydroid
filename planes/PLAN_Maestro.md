# Plan de trabajo — Maestro-& (análisis post-combate)

## Kit y alcance
- Kit: `Kit_Maestro` (maestro/ + porybattle/ de solo lectura + núcleo reducido).
- Puede tocar: `maestro/`. Lee logs; nunca accede a una batalla en curso.
- No puede tocar la base ni `porybattle/`.
- Verificación: `python3 maestro/tests/test_maestro.py`.

## Estado de partida
- Análisis sobre todas las acciones legales, sandbox (nice, presupuesto, tiempo límite), resultado determinista.
- Parámetros en `config.json` y perfiles (`base`, `estricto`). `calibrar.py` mide, no entrena.
- Pruebas: 15/15.
- Decisión 3 (ver PLAN_GENERAL): el coach legacy `maestro.py` de la base se solapa con este plugin.

## Tareas (en orden)
### M1. Contrato de resultado (la base lo consumirá en P1–P4)
- Congelar el JSON de `evaluate_sandboxed` con ejemplo en `tests/fixtures/resultado_v1.json` y un test de esquema.

### M2. Robustez del sandbox
- Windows (spawn), logs de 200 turnos, presupuesto 1 (parcial).

### M3. Acciones con efecto (depende de PoryBattle B2)

### M4. Calibración con logs etiquetados
- Logs revisados por una persona. Perfil nuevo evaluado en un conjunto aparte. No cambiar `base` sin aprobación.

### M5. Explicación de decisiones
- Texto corto a partir de valores ya calculados.

## Entrega
`Maestro_v<x.y.z>.zip` + `HANDOFF_maestro.md`.
