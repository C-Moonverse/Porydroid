# Contrato motor de cálculo — Ranker ↔ E2

**Versión:** `ranker.motor_calculo/1`  
**Estado:** dueño confirmó (2026-12-17) que **E2 expondrá** el cálculo. Ranker solo define la interfaz.

## Operaciones

| Método | Entrada | Salida |
|---|---|---|
| `stats(mon)` | `MonSpec` | HP/Atk/Def/SpA/SpD/Spe finales o `disponible: false` |
| `damage(query)` | atacante, defensor, movimiento (+ clima/terreno opcional) | `damage_min`/`max`, % HP, `hits_to_ko_min`/`max` |
| `speed_order(query)` | dos mons + movimientos opcionales | Spe efectivas, `first`: a\|b\|tie, motivo |

## `MonSpec`
`species`, `level`, `item`, `ability`, `nature`, `evs`, `ivs`, `moves` — compatible con `entrada` de casos de referencia.

## Stub actual
`MotorSinDatos`: todo con `disponible: false` y `motivo` explícito.  
Conectar E2: `set_motor(adaptador_e2)`.

## Qué no hace Ranker
- No calcula daño con fórmulas propias.
- No toca el puente Python↔Node / ROM.
- No inventa rivales de metajuego (decisión B del dueño).

## Puerta Fase 2
Cuando el adaptador E2 esté registrado, los resultados de un conjunto de combates deben coincidir con la ROM (verificación del dueño).
