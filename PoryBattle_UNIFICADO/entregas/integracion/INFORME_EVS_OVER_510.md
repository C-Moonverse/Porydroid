# EVs > 510 — bypass de validación WASM

## Problema
`_host_validate` / `start` rechazan equipos con suma de EVs > 510 en las 5 dificultades.
En TRE (debug / rivales difíciles) EVs > 510 son **válidos por diseño**.

## Solución (código)
`entregas/integracion/lib/evs_over_510.js`

1. **`clampEvsForStart(evs)`** — EVs legales para pasar el WASM.  
2. **`calcStats({ baseStats, level, ivs, evs, nature })`** — stats con EVs reales.  
3. **`prepareMon` / `prepareTeam`** — deja `evs` clamp + `_desiredEvs` + `_targetStats`.  
4. **`installEvsOver510(battle)`** — tras `start`, escribe Atk/Def/Spe/SpA/SpD/HP en `gBattleMons` y HP party.

## Uso en Codespace
```js
const { prepareTeam, installEvsOver510 } = require("./lib/evs_over_510.js");
// baseStatsBySpeciesId: Map id → {hp,atk,def,spe,spa,spd} desde catálogo del engine
const player = prepareTeam(rawPlayer, baseStatsBySpeciesId);
const enemy = prepareTeam(rawEnemy, baseStatsBySpeciesId);
installEvsOver510(battle);
battle.start(player, enemy, "normal", 0);
```

## Tests
```bash
node entregas/integracion/tests/test_evs_over_510_unit.js   # sin ROM
# Con ROM: comprobar state().actives[0].stats tras start con EVs 252×6
```

## Límites
- Escritura RAM **no verificada en esta sesión** (sin TRE_ROM aquí).
- Si el juego **recalcula** stats al cambiar de mon, usar `{ everyStep: true }` o reaplicar en switch.
- Hace falta `baseStats` (o `_targetStats` ya calculados) para el write.
