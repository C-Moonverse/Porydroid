# INFORME A — Datos, formatos y EXP bloqueada

Instancia A · kit `PoryBattle_kit_dev` · catálogo `kit/simulador-tre/out/catalogos/moves.json` · ROM usada solo en exploración EXP (SHA-1 `32d9e438…`).

## Resumen

| Tarea | Estado |
|---|---|
| A1 Listas obtención/spoiler | **Hecho** — JSON + loader + pruebas |
| A2 Dificultades + subformatos + OHKO | **Hecho** — `formatos.json` + informe OHKO |
| A3 EXP bloqueada + EVs | **Hecho** — comportamiento verificado por mensajes; flag RAM NO VERIFICADA |

**Pruebas:** `python3 entregas/A_datos/tests/test_a_datos.py` → **39/39 OK**

## A1 — Listas

Fuente: `datos/LISTA_OBTENCION_SPOILER.txt` del kit.

Artefactos:
- `datos/listas_obtencion.json` — entradas completas + `by_status`
- `datos/listas_obtencion_nombres.json` — solo nombres por categoría
- `listas.py` — `load_*`, `is_blocked`, `blocked_reasons`

| Categoría | Conteo |
|---|---|
| not_obtainable | 161 |
| coming_soon | 52 |
| spoiler (sección SPOLIER) | 26 |
| theoretical | 5 |

Política: lo listado no entra en formatos limpios; **lo no listado se considera usable** en el simulador.

## A2 — Formatos

`datos/formatos.json`:

- Dificultades de producto: `facil`, `normal`, `dificil`, `competitivo`
- Subformatos de competitivo: `au`, `ubers`, `ou`, `uu`
- `ffa` → deprecado / fusionable en `au`
- `imposible` (5.ª del conductor ROM) → fuera del modelo de producto

Bans de especies por subformato: por ahora **solo** las listas de A1 (no se inventan bans de movimientos ni tiers OU).

### OHKO (catálogo ROM)

No hay movimientos con patrón clásico OHKO (`power==0` y `accuracy==30`): **0**.

| Nombre | id | power | accuracy | ¿OHKO? |
|---|---|---|---|---|
| Guillotina | 12 | 170 | 90 | No (rework) |
| Perforador | 32 | 150 | 90 | No (rework) |
| Fisura | 90 | 130 | 90 | No (rework) |
| Frío Absoluto | — | — | — | No está en el catálogo |

Coincide con la sospecha del dueño: los KO instantáneos “clásicos” no operan como tal en TRE ES 3.1.

## A3 — EXP y EVs

### Experiencia (VERIFICADO por texto de batalla)

Misma entrada, reloj fijado, `attachTextLog`:

| Nivel atacante | Mensaje EXP |
|---|---|
| 50 | `Mew ha ganado 31 puntos de experiencia adicionales.` |
| 100 | `Mew ha ganado 0 puntos de experiencia adicionales.` |
| 150 | *(sin mensaje de EXP)* |

**Implementación recomendada sin tocar WASM:** combates de simulador a **nivel ≥ 100** (como tests B3) ⇒ ganancia efectiva 0.

**Flag RAM** que desactiva EXP a cualquier nivel: **NO VERIFICADA** (no se localizó dirección en este encargo).

### EVs > 510

Documentado en `formatos.json` → `evs`: válidos en debug y rivales difíciles. El Lugia del save de ejemplo **es intencional**, no un bug de E3.

## Cómo reproducir

```bash
python3 entregas/A_datos/tests/test_a_datos.py
# exploración EXP (opcional, necesita TRE_ROM + TRE_SIM):
# ver exploracion/exp_por_nivel.txt
```

## Peticiones al coordinador

1. Si se necesita cortar EXP también a niveles <100, localizar la flag en RAM/WASM (fuera de alcance A sin más tiempo de reverse).
2. Listas de ban **por tier** (OU/Ubers/…) distintas de obtención: las define el dueño cuando quiera.
