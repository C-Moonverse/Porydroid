# ENCARGO C — Objetos, mochila bloqueada y speed en el conductor

Trabaja en `entregas/C_objetos/`. Base: conductor + hallazgos de debug de la ROM.

## Tareas (3)

### C1 — Objetos en combate
- Investigar en ROM/debug **cómo se asignan o cambian objetos** en batalla (el dueño indica que en modo debug eran cambiables).
- Direcciones / flujos VERIFICADOS con script.
- Diseño mínimo para que el simulador pueda **usar objetos equipados** en sets (no mochila).

### C2 — Mochila siempre bloqueada
- Política de producto: **mochila bloqueada en todas las dificultades** (Fácil incluida).
- Ajustar conductor o capa superior para que `item` de mochila siga siendo `UnsupportedAction` de forma uniforme.
- Tests: las 5 dificultades rechazan uso de mochila; no avanzar el emulador al rechazar.

### C3 — Enganche de aceleración al flujo de combate (reparto desde D)
- Coordinado con B3: si B expone “cómo se acelera el WASM”, C lo **engancha** al ciclo `apply` / `advance` del uso real (cliente E2 o driver hooks) y deja una opción `fast: true` o env `PORYBATTLE_FAST=1`.
- Si B3 aún no entregó: documentar interfaz esperada y dejar stub con prueba que se salta.
- Medir al menos un combate completo timed con/sin fast.

## Criterios
- INFORME con evidencia de RAM/debug para objetos.
- Mochila: política única, tests en ≥2 dificultades (ideal 5).
- No recompilar WASM sin luz verde; no inventar efectos de objetos no leídos de la ROM.

## No toques
Esquema de eventos global (B). Listas de obtención (A).
