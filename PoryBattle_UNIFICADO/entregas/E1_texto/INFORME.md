# INFORME E1b — Texto de batalla en dobles y puntos de integración

Continuación de E1 (aceptada, 49/49). Conductor: `porybattle_rom` ≥1.1.1 del paquete E1b.

## Resumen

| Suite | Resultado |
|---|---|
| `tests/test_text.js` (E1 + parche intro) | **49/49 OK** |
| `tests/test_dobles_text.js` (nuevo E1b) | **15/15 OK** |

**Causa del fallo en dobles (E1):** `attachTextLog` solo miraba los controladores 0 y 1 (`0x03002EA8` y `+4`). En dobles actúan también los batalladores 2 y 3 (`+8`, `+12`); sus mensajes (p. ej. «Tyranitar usó Triturar», «Scizor usó Puño Bala») no se confirmaban y se perdían. **Corregido** con `textoActivo()` que recorre los 4 controladores.

**Repro (tras el arreglo):** un turno con los 4 Pokémon muestra Metagross, Tyranitar, Salamence y Scizor; 7 turnos vs oráculo: **0 perdidos, 0 sobrantes (44 msgs)**.

## T1 — Dobles
- `battle_text.js`: `N_CTRL=4`, `textoActivo(bb)`.
- `tests/oraculo.js`: usa la misma señal (antes también solo 0/1).
- Pruebas: intro en dobles, resolved false/true, ≥2 de 4 nombres en un turno, 7 turnos = oráculo.

## T2 — Puntos de integración (sin editar `driver.js`)
- Hook `applied` → `result.messages` (copia de `battle.messages` de ese apply).
- Tras `start()`, `battle.introMessages` (mensajes hasta el primer menú de decisión).
- `exportLog(battle)` = `battle.log()` + `introMessages` + `messages`.
- Replay con/sin `attachTextLog`: mismo estado en individual y dobles.

## T3 — Experiencia «0 puntos adicionales»
Aparece tras KO en individual y dobles (`X ha ganado 0 puntos de experiencia adicionales.`). **NO VERIFICADO** el significado exacto de «adicionales» (posible flag de batalla / redondeo / modo debug del entrenador Debugger). No bloquea la captura: el texto se lee igual que el resto.

## Cómo probar

```bash
TRE_ROM=PkmnTeamRocket.gba TRE_SIM=kit/simulador-tre/ \
  node entregas/E1_texto/tests/test_text.js          # 49/49

TRE_ROM=... TRE_SIM=... \
  node entregas/E1_texto/tests/test_dobles_text.js    # 15/15
```

## Límites
- Dos mensajes idénticos seguidos sin otro en medio → uno (sin cambios).
- `frame` = primer frame en que el hook ve el mensaje (0–16 frames después del real).
- Tras `ended` el conductor no avanza más texto.
- Solo TRE ES 3.1 (esta ROM).

## Peticiones al coordinador
Ninguna bloqueante.
