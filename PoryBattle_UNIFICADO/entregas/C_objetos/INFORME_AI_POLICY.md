# IA desacoplada de dificultad

## Origen (código WASM kit)
`bridge.c` escribe al start:
```
G_DEBUG_AI_FLAGS (0x02000BA0) = tb_ai_flags(difficulty)
```
La **misma** `difficulty` alimenta `tb_validate_team` (cláusulas Competitivo/Imposible).

## Producto
| Quieres | start difficulty | AI preset |
|---|---|---|
| AU / FFA libre + IA fuerte | `dificil` | `competitivo` |
| OU con cláusulas WASM | `competitivo` | `competitivo` |
| Rival “imposible” sin validar bans extra | `dificil` | `imposible` |

## API
```js
const { installAiPolicy, policyForSubformat } = require("./lib/ai_policy.js");
const pol = policyForSubformat("au");
installAiPolicy(battle, { ai: pol.ai });
battle.start(player, enemy, pol.startDifficulty, 0);
```

## Verificación Codespace
Tras start, `readAiFlags(battle)` debe coincidir con `aiFlagsFor("competitivo")`.
