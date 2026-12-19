# Ranker-X — Esquema de evaluación (R1)

Estado: **BORRADOR v0.4.0 — PENDIENTE de revisión del coordinador.**
El plan exige esa revisión antes de programar; R2 se implementó sobre este
borrador por instrucción de trabajar en bloques. Si el coordinador cambia el
esquema, R2 se ajusta.

## 1. Qué es una evaluación
Una evaluación es un objeto con criterios. Cada criterio entrega un estado,
una puntuación (cuando hay datos), afirmaciones y una justificación en texto.
**No hay puntuación global inventada**: el veredicto sale de los estados.

```
Evaluacion {
  esquema: "ranker.evaluacion/1",
  objetivo: "pokemon" | "equipo",
  sujeto: { especie, rol, ... },
  criterios: [Criterio],
  veredicto: { nivel, resumen, pendientes[] },
  conocimiento_usado: [ids del paquete de conocimiento]   # hoy siempre []
}
Criterio {
  id, nombre,
  estado: "ok" | "atencion" | "problema" | "sin_datos",
  puntuacion: 0..10 | null,            # null si estado = sin_datos
  afirmaciones: [Afirmacion],
  justificacion: texto (se arma SOLO a partir de las afirmaciones)
}
Afirmacion {
  texto,
  ref: { tipo: "dato" | "regla", id, fuente, fecha }
}
```

## 2. Trazabilidad (regla central)
Toda afirmación lleva `ref`:
- `tipo: "dato"`: sale de un valor de entrada (stat, tipo, movimiento) o de la
  tabla de tipos (`core/type_chart.py`). `fuente` nombra el origen.
- `tipo: "regla"`: umbral o criterio de diseño de Ranker-X, listado en la
  sección 4 con su fecha. Es un criterio propio, **no** un dato de metagame.
- `tipo: "conocimiento"`: entrada del paquete de conocimiento
  (`plugins/ranker/conocimiento/paquete.json`: id, valor, fuente, fecha, versión).
  `ref.id` es el id de la entrada. Ranker-X solo afirma de metagame lo que está
  en el paquete. Hoy el paquete no trae tiers ni bans para TRE: no se afirma
  ninguno. Trae cambios de movimientos y
  cambios de stats (v0.2.0: sin datos de aventura, ORDEN §1) (ver `conocimiento/README.md`).

## 3. Criterios de la evaluación individual (R2)
| id | Qué mide | Datos que necesita | Sin ellos |
|---|---|---|---|
| `rol` | Rol de identidad según stats base | stats base (h,a,d,sa,sd,s) | `sin_datos` |
| `defensa_tipos` | Debilidades, 4x, resistencias e inmunidades por tipo | tipos de la especie | `sin_datos` |
| `ofensiva_coherencia` | Categoría de los movimientos vs stat ofensivo alto; naturaleza | stats, movimientos con categoría/poder, naturaleza (+/-) | `sin_datos` (parcial si falta la naturaleza) |
| `cobertura` | Tipos defensivos que el set golpea súper eficaz y los que no | movimientos con tipo y poder | `sin_datos` |
| `evs` | EVs válidos y alineados con el rol | EVs del set y rol | `sin_datos` |
| `objeto` | Coherencia del objeto con rol y movimientos | objeto del set (y movs/rol si hay) | `sin_datos` |
| `utilidad` | Estado, hazards, recuperación, setup, clima y terreno | movimientos (+ habilidad clima/terreno) | `sin_datos` |
| `velocidad` | Spe del set vs rivales concretos aportados por el llamante (`rivales`) | stats base (+ EVs/naturaleza aprox.) | `sin_datos` sin rivales |

Límites declarados de R2: **ninguno pendiente** (habilidades de tipo, objetos, utilidad/clima y velocidad ya cubiertos).

## 4. Reglas documentadas (fecha de creación: 2026-12-10; actualizadas 2026-12-15)
Cada regla es un criterio propio de Ranker-X. Sus umbrales son decisiones de
diseño **pendientes de revisión**; no son datos de fuente externa.

| id | Regla |
|---|---|
| `R-ROL-1` | Rol por **función del set completo** (`capacidades.rol_por_funcion`, ORDEN §2.2): pivot (Ida y Vuelta, Ala Bis, Voltiocambio… + daño secundario) > setter/switcher de campo (clima o terreno por habilidad o movimiento) > pivot débil (Golpe Bajo, Rapidez) > atacante de cierre (setup o prioridad + daño; «con desgaste» si lo hay) > control de velocidad > desgaste/tanque. La precedencia es regla Ranker, **confirmar con el dueño**. Si el set no da señales funcionales, rol de identidad: `spreads.best_role_for_mon` (umbrales sobre stats base). |
| `R-DEF-1` | Debilidad = multiplicador total ≥ 2; 4x = 4; resistencia = 0 < m < 1; inmunidad = 0. Multiplicador = producto de la tabla de tipos. |
| `R-DEF-2` | **Recalibrada 2026-12-15.** Una sola debilidad 4x ya no se trata como fallo grave. Puntuación = clamp(round(10 − 1.5·n2 − 2.5·n4 + min(3, 0.25·resistencias + 0.8·inmunidades)), 0, 10) donde n2 = debilidades 2x puras y n4 = debilidades 4x. Estado: `ok` si score ≥ 8 o ≤ 1 debilidad total; `atencion` si score ≥ 5; `problema` si score < 5 o ≥ 5 debilidades o ≥ 2 de 4x. Así Bicho/Acero, Agua/Tierra y Acero/Hada salen altos (como en rankings competitivos). |
| `R-DEF-3` | **Nueva 2026-12-15.** Si el set indica habilidad con efecto de tipo, se aplica sobre la tabla antes de puntuar: inmunidad (Levitate→Tierra, Flash Fire→Fuego, Water Absorb/Dry Skin/Storm Drain→Agua, Volt Absorb/Lightning Rod/Motor Drive→Eléctrico, Sap Sipper→Planta, Earth Eater→Tierra, Well-Baked Body→Fuego); resistencia ×0.5 adicional (Thick Fat→Fuego/Hielo, Heatproof/Water Bubble→Fuego); debilidad ×2 adicional (Fluffy→Fuego). Nombres en inglés y español. Wonder Guard solo se anota. |
| `R-OFE-1` | Un movimiento ofensivo es el de categoría física/especial con poder > 0. |
| `R-OFE-2` | Stat ofensivo principal = el mayor entre Atk y SpA. Si la diferencia es ≥ 20 y la mayoría de movimientos ofensivos son de la categoría del stat menor, estado `problema`. |
| `R-OFE-3` | Si la naturaleza reduce el stat ofensivo principal, estado `problema`; si lo aumenta, es un dato favorable. |
| `R-COB-1` | Un tipo defensivo (de los 18, uno a la vez) está cubierto si algún movimiento ofensivo del set lo golpea con multiplicador ≥ 2. |
| `R-COB-2` | `ok` si cubre ≥ 7 de 18; `atencion` si cubre 4–6; `problema` si cubre ≤ 3. Puntuación = round(10 · cubiertos / 18). |
| `R-EVS-1` | EVs válidos: cada stat 0–252 y total ≤ 510. |
| `R-EVS-2` | Un rol ofensivo (sweepers, rompe-muros, glass cannon, bulky, trick room) debe tener ≥ 100 EVs en su stat ofensivo principal; un tank, ≥ 100 en HP o en su defensa principal. Si no, `atencion`. |
| `R-OBJ-1` | **Nueva 2026-12-15.** Objeto catalogado y sin conflicto con rol/movimientos → `ok` (≈9). Catálogo: Choice Band/Specs/Scarf, Restos/Lodo Negro, Chaleco Asalto, Vidasfera, Banda Focus, Botas Gruesas, Casco Dentado, Eviolita, etc. (EN/ES). |
| `R-OBJ-2` | **Nueva 2026-12-15.** Conflictos → `atencion`: Choice con ≥2 status; Chaleco con cualquier status; Vidasfera en rol tanque; Restos en sweeper frágil muy ofensivo; Banda Focus en bulk alto (HP+Def+SpD ≥ 280); Choice Band en perfil especial claro (y viceversa). Objeto no catalogado no se penaliza. |
| `R-UTL-1` | **Nueva 2026-12-15.** Clasifica movimientos de estado (y algunos de utilidad) en: hazard, hazard_control, recovery, status_cond, screen, setup, trick_room, weather, terrain, utility. Nombres EN/ES. |
| `R-UTL-2` | **Nueva 2026-12-15.** ≥2 categorías de utilidad o 1 + ofensiva → ok alto; solo ofensiva sin estado → ok neutro (set puro); poca utilidad y sin ofensiva → atención. |
| `R-CLI-1` | **Nueva 2026-12-15.** Clima/terreno detectado por movimiento (Sunny Day, Rain Dance, Sandstorm, Snowscape, Electric/Grassy/Psychic/Misty Terrain…) o por habilidad (Drought, Drizzle, Sand Stream, Snow Warning, surges, Orichalcum Pulse, Hadron Engine…). Se reporta en el criterio `utilidad`. |
| `R-VEL-1` | **Reescrita 2026-12-16 (ORDEN §0).** Spe de referencia ≈ base + EVs/8 + naturaleza (±10%). Solo se compara con rivales concretos dados en `rivales` (Spe base TRE): supera≥0.6 → `ok` 9; ≥0.35 → `ok` 7; si no `atencion` 5. Sin `rivales` el criterio es `sin_datos` (no se usan amenazas de aventura). |

## 3b. Criterios de la evaluación de equipo (R3)
Entrada: lista de sets (hasta 6). Cada miembro se evalúa con R2 y el equipo con estos criterios:
| id | Qué mide | Datos que necesita |
|---|---|---|
| `tamano` | Equipo completo | número de miembros |
| `roles` | Roles repetidos, equilibrio físico/especial, falta de Tank | stats base |
| `debilidades_compartidas` | Tipos que golpean súper eficaz a varios miembros | tipos |
| `sin_resistencia` | Tipos que ningún miembro resiste ni es inmune a ellos | tipos |
| `cobertura_equipo` | Unión de la cobertura ofensiva de todos los miembros | movimientos con tipo/poder |
| `amenazas_capacidad` | Respuesta del equipo a arquetipos de amenaza por capacidad (prioridad que deja a 1 PS, desgaste, control de campo, tanque con recuperación), más rivales concretos opcionales (`rivales`) | movimientos, habilidades y objetos del equipo; movepools |
| `amenazas_metajuego` | Amenazas del metajuego competitivo | **sin fuente para TRE** → `sin_datos` (ORDEN §2.4, decisión del dueño) |

Un miembro sin datos de especie no entra en los criterios que lo necesitan y se lista en `pendientes`.

## 4b. Reglas del equipo (fecha de creación: 2026-12-10)
Criterios de diseño de Ranker-X, **pendientes de revisión**; no son datos de fuente externa.

| id | Regla |
|---|---|
| `R-EQ-1` | Tamaño: 6 miembros `ok` (10); 1–5 `atencion` (round(10·n/6)); más de 6 `problema` (0). |
| `R-EQ-2` | Rol repetido (mismo id de rol, según `R-ROL-1`): 3 o más miembros `problema`; 2 `atencion`. |
| `R-EQ-3` | Con 3 o más miembros ofensivos que comparten categoría principal (todos físicos o todos especiales), `atencion`. |
| `R-EQ-4` | Equipo de 6 sin ningún miembro de rol Tank (físico, especial o mixto), `atencion`. |
| `R-EQ-5` | Por tipo atacante: débil = miembro con multiplicador ≥ 2; resiste = miembro con multiplicador < 1 (incluye inmunes). `problema` si algún tipo tiene ≥ 3 débiles, o ≥ 2 débiles y 0 que resisten; `atencion` si algún tipo tiene 2 débiles. Puntuación = 10 − 3·(tipos problema) − (tipos atención), mínimo 0. |
| `R-EQ-6` | Tipos sin ningún miembro que resista: ≤ 2 `ok`; 3–5 `atencion`; ≥ 6 `problema`. Puntuación = 10 − n, mínimo 0. |
| `R-EQ-7` | Cobertura del equipo (unión, según `R-COB-1`): ≥ 14 de 18 `ok`; 10–13 `atencion`; ≤ 9 `problema`. Puntuación = round(10 · cubiertos / 18). |
| `R-EQ-8` | Puntuación de roles = 10 − 3·(roles ×3 o más) − (roles ×2) − (1 si R-EQ-3) − (1 si R-EQ-4), mínimo 0. |

## 4c. Reglas de explicación (R4)
La explicación es un texto armado con las afirmaciones de la evaluación. No agrega datos.
| id | Regla |
|---|---|
| `R-EXP-1` | Cada línea de la explicación lleva `ref` (dato o regla con fuente y fecha). Una línea sin `ref` no se emite. |
| `R-EXP-2` | La explicación no menciona tiers, bans ni sets populares. Solo habla de tipos, stats, movimientos, reglas de este documento y entradas del paquete de conocimiento (citadas con `ref` de tipo `conocimiento`). |
| `R-EXP-3` | Los nombres de tipo salen en español. |
| `R-SUG-1` | Cobertura ofensiva: se sugieren los 3 tipos que golpean súper eficaz al mayor número de tipos hoy sin cobertura (empate: orden de la tabla de tipos). |
| `R-SUG-2` | Debilidad: para un tipo problemático se listan los tipos defensivos que lo resisten o son inmunes (tabla de tipos), con los inmunes primero. |
| `R-SUG-3` | Rol repetido: sugerir cambiar uno de los miembros repetidos por un rol distinto. |
| `R-SUG-4` | Falta de Tank (R-EQ-4): sugerir un miembro de rol Tank. |
| `R-SUG-5` | Desequilibrio (R-EQ-3): sugerir un atacante de la categoría que falta. |
| `R-SUG-6` | EVs insuficientes (R-EVS-2): sugerir subir los EVs del stat indicado hasta 100 como mínimo. |
| `R-SUG-7` | Coherencia ofensiva (R-OFE-2/3): sugerir movimientos de la categoría del stat principal o una naturaleza que no lo reduzca. |
| `R-SUG-8` | Respuesta defensiva (R-EQ-6): se sugieren los 3 tipos defensivos únicos que resisten o son inmunes a más tipos de la lista sin resistencia (empate: orden de la tabla de tipos). |
| `R-SUG-9` | Arquetipo de capacidad sin respuesta (R-AME-2): se sugiere qué sumar (prioridad, control de peligros/recuperación, setter de campo, estado/phazing/Mofa), para los 3 primeros. |
| `R-VER-1` | El nivel del veredicto sigue la sección 5. |

## 4d. Reglas de amenazas (reescritas 2026-12-16, ORDEN §2.3/§2.4)
Ranker-X es competitivo: **no** usa combates hard, entrenadores ni jefes. Criterios de diseño **pendientes de revisión**.
| id | Regla |
|---|---|
| `R-AME-1` | Arquetipos de amenaza por **capacidad** (`capacidades.ARQUETIPOS`): daño con prioridad que deja a 1 PS, desgaste, control de campo, tanque con recuperación. Un rival aportado en `rivales` se describe con `capacidades.capacidades_especie` (movepool + habilidades + stats TRE; sin datos de aventura). |
| `R-AME-2` | Respuesta del equipo por arquetipo (solo con los sets del propio equipo): prioridad → prioridad propia o Banda Focus; desgaste → control de peligros, recuperación, Botas Gruesas o Restos; campo → setter propio o Mofa; tanque → movimiento de estado, forzar cambio (Remolino, Cola Dragón, Rugido) o Mofa/anulación. Estado: 0 sin respuesta `ok`; 1–2 `atencion`; ≥ 3 `problema`. Puntuación = 10 − 2,5·n. |
| `R-AME-3` | Amenazas del metajuego competitivo: **sin fuente para TRE** → `sin_datos` con la razón. No se rellena con aventura. |

Funciones de movimiento (ORDEN §2.1): `desgaste`, `prioridad` (raw[6] > 0 de `moves_tre.json`, más los nombres de la ORDEN), `prioridad_condicional` (Fitoimpulso: va primero en Campo de Hierba; raw[6]=0), `control_campo`, `control_velocidad`, `pivot`, `recuperacion`. Cada función lleva su fuente; lo que añade Ranker y no está en la ORDEN va marcado «regla Ranker, confirmar». Un movimiento fuera del movepool de la especie (`movepools_tre.json`) no se cuenta como legal.

## 5. Veredicto
`nivel` = el peor estado entre los criterios con datos, sin contar `rol`, que
es informativo (`problema` > `atencion` > `ok`). Si ningún criterio tiene datos, `nivel = "sin_datos"`. `pendientes`
lista los criterios `sin_datos` y los límites declarados de la sección 3.

## 6. Preguntas para el coordinador
1. ¿Se aprueba que no exista puntuación global y el veredicto salga del peor estado?
2. ¿Se aprueban los umbrales de la sección 4 o se prefieren otros?
3. ¿Los datos de la evaluación llegan por contrato desde la base/Analista-Y, o Ranker-X lee `tre_store` directamente? Hoy `datos_tre.py` lee `core.tre_store` (solución provisional; sin contrato en `INTERFACES.md`).
