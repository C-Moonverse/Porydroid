# Bloqueo EXP v2 — sin alterar nivel de combate

Fecha: 2026-12-20  
Prioridad: línea 1 de `01_ESTADO_Y_PENDIENTES.md`

## Cambio
- **Antes:** forzaba nivel ≥100 en **party y batalladores** (gBattleMons) → 0 EXP pero nivel de combate alterado.
- **Ahora (default):** solo fuerza nivel en **gPlayerParty** (`+0x54`). **gBattleMons no se toca.**
- Guarda niveles de party y los **restaura en `detach()`**.
- Legacy: `installBlockExp(b, { alsoBattleMons: true })` recupera el comportamiento viejo.

## Política sin ROM
`applyBlockExpToSpecs(specs, 100)` — para competitivo L100/150 no hace falta parche.

## Verificación en Codespace
```bash
export TRE_ROM=/ruta/PkmnTeamRocket.gba
export TRE_SIM=/ruta/kit/simulador-tre
node entregas/integracion/tests/test_block_exp.js
```
Sin `TRE_ROM` el test hace **SKIP** (exit 0).

## Pendiente si falla en ROM
Localizar flag nativa de EXP (A3: no verificada) o ventana exacta de award para forzar solo ese frame.
