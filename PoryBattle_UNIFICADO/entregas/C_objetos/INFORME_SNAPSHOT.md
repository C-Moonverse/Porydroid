# snapshot() / restore()

## Enfoque
Sin `host_snapshot` en el WASM, el restore **correcto** es:

```text
snapshot → { log: battle.log() }
restore  → battle.replay(log)
```

El driver ya congela `Date.now` y reproduce combates idénticos entre procesos.

## API
```js
const { installSnapshot } = require("./lib/snapshot.js");
installSnapshot(battle);
const s = battle.snapshot();
battle.apply({ kind: "move", slot: 0 });
battle.restore(s); // vuelve al punto s

// 1 nivel de búsqueda
const ranking = battle.branchSearch((b, result) => {
  // score heurístico
  return result.events.filter(e => e.type === "faint" && e.side === "enemy").length;
});
```

## EWRAM opcional
`snapshot(battle, { ewram: true })` puede volcar 256 KiB (diagnóstico).  
Restaurar solo EWRAM **no** restaura registros CPU del núcleo → no usar como restore de combate.

## Futuro (recompilar WASM)
```c
API int host_snapshot(void *buf, size_t n);
API int host_restore(const void *buf, size_t n);
// retro_serialize / unserialize
```
Eso daría restore O(1) para minimax profundo.
