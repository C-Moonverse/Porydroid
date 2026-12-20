# Plan de trabajo — Maestro-& 0.2.0 (análisis post-combate)

## Kit y alcance
- Kit: `Kit_Maestro_v0.2.0.zip` (maestro/ + porybattle/ de solo lectura + núcleo reducido de Porydroid).
- Puede tocar: `maestro/`. Lee logs; nunca accede a una batalla en curso.
- No puede tocar: `porydroid/` ni `porybattle/`.

## Estado de partida
- Análisis sobre todas las acciones legales, sandbox (nice, presupuesto, tiempo límite), resultado determinista.
- Parámetros en `config.json` y perfiles (`base`, `estricto`).
- `calibrar.py` mide distribuciones; no entrena.
- Pruebas: 15/15.

## Tareas (en orden)
### M1. Contrato de resultado para la interfaz (P4 de Porydroid depende de esto)
- Congelar el JSON de `evaluate_sandboxed`: campos, tipos y ejemplo en `tests/fixtures/resultado_v1.json`.
- Criterio: un test que valida el esquema del resultado.

### M2. Robustez del sandbox
- Probar en Windows (spawn), con logs de 200 turnos y con presupuesto 1 (parcial).
- Criterio: nunca devuelve un resultado a medias sin marcar `parcial`; el error es explícito.

### M3. Evaluación de acciones con efecto (depende de PoryBattle B2)
- Incluir objetos, estados y clima cuando PoryBattle los exponga.
- Hasta entonces, el campo `alcance` del resultado lo declara.

### M4. Calibración con datos reales (depende de logs etiquetados)
- Logs revisados por una persona (decisión buena o mala).
- Medir umbrales con `calibrar.py` y proponer un perfil nuevo. No cambiar `base` sin aprobación.
- Criterio: el perfil nuevo se evalúa en un conjunto aparte, no en el mismo con el que se midió.

### M5. Explicación de decisiones
- Por cada decisión clave, texto corto con el motivo (valor de la mejor frente a la elegida).
- Criterio: el texto sale de valores ya calculados, sin nuevas simulaciones.

## Pruebas para entregar
- `python3 tests/test_maestro.py`.

## Entrega
`Maestro_v<x.y.z>.zip` + `HANDOFF_maestro.md` con el esquema de M1 y los tiempos de M2.
