# PoryBattle — desde E1b hasta integración

## Zips de entrega (`zips/`)
- E1b_entrega.zip — texto dobles
- E2b_entrega.zip — puente dobles / sin clock
- A_datos_entrega.zip — listas + formatos + EXP nivel ≥100
- B_eventos_entrega.zip — eventos v1.1
- C_objetos_entrega.zip — mochila bloqueada + items al inicio

## Fuentes (`entregas/`)
A_datos, B_eventos, C_objetos, **integracion** (movimiento rival + política EXP)

## Base (`entregas_base/`)
E1_texto (E1b), E2_puente (E2b)

## Kit completo
Usar también `PoryBattle_kit_dev.zip` del mismo directorio de artefactos (conductor + WASM + tools).
No se duplica aquí para no inflar el bundle.

## Integración nueva
- `entregas/integracion/lib/move_trace.js` — nombre del move del rival (0x02000556) ✅ 4/4
- `entregas/integracion/lib/exp_policy.js` — cap a nivel 100 (única vía sin recompilar WASM)
- Objetos: solo los del set al start
- Sin bans por tier

## ROM
No incluida. TRE_ROM + SHA-1 32d9e438…
