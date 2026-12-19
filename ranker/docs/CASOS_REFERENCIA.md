# Casos de referencia — Ranker-X (Fase 1)

**Estado:** formato propuesto. El dueño debe **aprobar el schema** y rellenar `aprobado_por` + `fecha` en cada caso.

## Campos

| Campo | Obligatorio | Descripción |
|---|---|---|
| `id` | sí | Identificador estable (`ref-zapdos-lluvia`) |
| `tipo` | sí | `set` \| `equipo` |
| `entrada` | sí | Set/equipo: `species`, `item`, `ability`, `level`, `evs`, `nature`, `ivs`, `moves` y/o `showdown` |
| `plan_esperado` | sí | Plan en lenguaje natural (como lo diría el dueño) |
| `veredicto_esperado` | sí | Texto libre o nivel `ok`/`atencion`/`problema`/`sin_datos` |
| `razones` | sí | Lista de razones que sostienen el veredicto |
| `particion` | sí | `ajuste` (rúbrica) \| `reserva` (solo medición final) |
| `aprobado_por` | para usar en medición | Nombre/id del dueño; vacío = borrador |
| `fecha` | para usar en medición | `YYYY-MM-DD` |
| `estado` | no | `borrador` \| `aprobado` \| `rechazado` |
| `notas` | no | Comentarios |

## Cargador

```python
from casos_referencia import cargar_casos, validar_forma, es_aprobado
casos = cargar_casos("tests/casos_referencia", solo_aprobados=True)  # solo firmados
borradores = cargar_casos("tests/casos_referencia", solo_aprobados=False)
```

## Semillas (ORDEN)

1. Zapdos — pivot de lluvia  
2. Tapu Lele — switcher de campo  
3. Relicanth-P — atacante de cierre con desgaste  

Sets tomados de `lista_pokemon_potencial_TRE-4.md` (2026-12-17). **Borradores** hasta aprobación del dueño.
