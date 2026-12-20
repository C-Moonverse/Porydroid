# HANDOFF PoryBattle — B1–B3 (modo ROM, individual y doble) y revisión de E1–E3
Versión del paquete: 0.2.0 en VERSION (no se tocó: `contratos/compat.json` es del coordinador). B2 añade API pública y cambia comportamiento: se propone **0.3.0** en la entrega final, con `compat.json` e `INTERFACES.md` actualizados (ver «Para el coordinador»).

# B1 — validación contra la ROM
ROM: PkmnTeamRocket.gba, SHA-1 32d9e438ab791a0477fffe9f1cca750cab5a4a80 (verificado). Referencia: simulador de TRE ES 3.1 (libretro-mgba a WASM) ejecutado en Node.

## Qué se hizo
1. Stats: 20 especies × nivel 50 y 100 × 3 configuraciones (neutro sin EVs; Jolly 252/252; Modest con IVs y EVs mixtos) = 120 casos. Motor == stats leídos de la RAM: **0 diferencias**.
2. Daño: 53 pares (47 aleatorios con semilla fija, 3 inmunidades, 3 movimientos con dato distinto) × 6 muestras = 318 combates reales en el emulador. El rival solo usa Salpicadura. Se leyó el HP del rival antes y después del primer golpe, y los stats exactos de gBattleMons.
3. Datos: 847 movimientos del store (vía `S.move`) comparados con el catálogo de la ROM (tipo, categoría, potencia, precisión). Stats base: 1124 formas coinciden por nombre; 557 formas no tienen el mismo nombre en la ROM y quedan sin comparar.

## Resultados
- Daño dentro del rango del motor (85–100 %, ±1 HP): 290 de 318 muestras (269 normales, 9 compatibles con crítico, 12 inmunidades correctas).
- Con tolerancia de 3 HP y excluyendo Intimidar: 0 muestras fuera.
- 28 muestras fuera con ±1 HP: 17 por Intimidar del defensor (el motor no modela habilidades) y el resto por redondeo (el motor no redondea paso a paso; desviación máxima observada ≈ 3 HP, ≈ 7 % en la tirada mínima).

## Diferencias explicadas
| Diferencia | Causa | Estado |
|---|---|---|
| Intimidar del defensor baja el daño físico ≈ ×2/3 | el motor no modela habilidades ni etapas | cae en B2 (hook "no soportado") |
| Redondeo por pasos | el motor usa flotantes en STAB y efectividad | ≤ 3 HP; tolerancia fijada en `test_b1_rom.py` |
| Anillo Ígneo, Hidrocañón, Planta Feroz | ROM: potencia 100, precisión 100. Store: 105 y 95 | **Para el coordinador** (porydroid/ no se toca). Una muestra de Planta Feroz (30) solo es posible con potencia 100 |

## Hipótesis (no verificadas contra la ROM)
- Una fórmula tipo Gen 5+ con redondeos por paso, más Intimidar como etapa −1 que el crítico ignora, explica 304 de 306 muestras no inmunes. Los 2 restantes son consistentes con crítico/potencia, pero no se observó el crítico directamente.

## Qué NO se probó (🔒 o fuera de alcance)
- Los stats de la RAM los escribe el bridge del simulador, no la ROM: validan que motor y bridge coinciden, no que la ROM use esa fórmula. Para eso haría falta ejecutar CalculateMonStats de la ROM.
- Objetos, clima, estados, abilities distintas de Intimidar, dobles, movimientos multigolpe o de potencia variable.
- 6 muestras por par: no se cubre toda la tirada 85–100 %. Rendimiento en móvil.
- Sin bloqueantes sin explicar. Pendiente para otras tareas: B2 (habilidades y etapas), B3, B4, B5.

## Archivos
`tests/test_b1_rom.py` (5/5), `tests/fixtures/b1_*.json`, `tests/b1_tools/`. Pruebas previas: `test_engine.py` 16/16, `test_analitica.py` 7/7.

---
# B2 — hooks para lo que aún no existe (sin efectos inventados)
Criterio del plan: las acciones no soportadas se rechazan, no se ignoran. Prueba: `tests/test_b2_hooks.py` (31/31).

## Qué cambia
- `UnsupportedFeature(ValueError)` con `feature`, `detail` y `ctx`. Al ser subclase de `ValueError`, los llamadores actuales la siguen capturando.
- `apply()` rechaza: la acción `{"kind": "item"}`, movimientos de estado (268 en los datos) y movimientos físicos/especiales sin potencia fija (0 en los datos de hoy; la regla queda para cuando existan). Un `kind` desconocido es `ValueError`.
- Hooks `use_item`, `set_status`, `set_weather`, `set_terrain` y los parámetros `weather=` y `terrain=` del constructor: todos rechazan. Hoy no hay datos de efectos, así que no se simula nada.
- `legal_actions` ofrece solo movimientos de daño y cambios; `unsupported_actions(side)` lista lo rechazado con su motivo; `Battle.capabilities()` devuelve la tabla de lo soportado.
- Un Pokémon sin ningún movimiento simulable se rechaza al crear la batalla (antes jugaba «sin hacer nada»).
- Objetos equipados: por defecto se aceptan y se declaran en `unsupported_in_sets()` y en `no_simulado` de `plugin.run`. Con `strict_sets=True` se rechazan. **Decisión abierta:** el valor por defecto sigue siendo permisivo para no romper a quien ya envía sets con objeto; si prefieres rechazo por defecto, es cambiar un valor.
- Habilidades: se validan, pero ninguna se simula (Intimidar fue medido en B1). No se rechazan porque todo set trae habilidad y el motor no sabe cuáles importan.

## Errores previos corregidos (comprobados contra el motor 0.2.0)
- Una acción `item` o de tipo desconocido se aceptaba y el turno avanzaba con solo el rival atacando.
- Un movimiento de estado se aceptaba y hacía 0 de daño en silencio.
- Un movimiento inexistente hacía avanzar el turno; un cambio del usuario seguido de un movimiento rival inexistente dejaba el cambio aplicado a medias.
- Ahora `apply()` valida todo antes de mutar: turno, HP, activos, semilla y log quedan intactos tras un rechazo.
- La IA, `autoplay` y la dificultad fácil eligen solo entre movimientos soportados.

## Para el coordinador
- `INTERFACES.md`, sección PoryBattle: añadir `UnsupportedFeature`, `Battle.capabilities()`, `unsupported_actions`, `unsupported_in_sets`, los hooks, `weather/terrain/strict_sets` del constructor y la clave `no_simulado` de `plugin.run`.
- Los logs antiguos con acciones de estado u objeto ya no se pueden reproducir (`replay` lanza `UnsupportedFeature`). Si Maestro-& analiza logs viejos, debe capturarlo. No se pudo probar aquí: Maestro no está en el kit.
- Pendiente de B1: store con Anillo Ígneo, Hidrocañón y Planta Feroz en 105/95; la ROM dice 100/100.

## Límites
- Los efectos secundarios, multigolpe, recarga y prioridad de los movimientos de daño siguen aproximados como daño simple (declarado desde 0.2.0): el store no tiene datos estructurados para detectarlos y rechazarlos.
- Pruebas: `test_engine` 16/16, `test_analitica` 7/7, `test_b1_rom` 5/5, `test_b2_hooks` 31/31.

---
# Cambio de rumbo: la ROM como motor (decisión del usuario)
PoryBattle tendrá modo por turnos para personas (la velocidad no es crítica; replicar los gimmicks a mano no es viable). El motor Python de B1/B2 queda como respaldo y referencia. Aviso: al principio dije que Competitivo rechaza legendarios; no es así. El equipo del .sav falla en Competitivo por la Hipnosis de Crobat-& (cláusula de sueño de Smogon OU), no por los legendarios.

# B3a — conductor de turnos sobre la ROM (`porybattle_rom/`)
Prueba: `TRE_ROM=… TRE_SIM=… node porybattle_rom/tests/test_b3_driver.js` (11/11, ~1,5 min). Detalle en `porybattle_rom/README.md`.
- Movimientos (4 slots), cambio voluntario, reemplazo forzado tras KO, cadenas de cambios, rechazo de acciones ilegales sin avanzar el emulador, combate completo y replay exacto del log.
- Orden de resolución medido: el más rápido mueve primero; el empate de velocidad lo decide el azar de la ROM (11/5 en 16 semillas).
- Aprendido: los textos solo avanzan con A; la memoria del equipo no se reordena al cambiar (el conductor sigue el orden del menú); los stats del .sav a nivel 150 coinciden con la fórmula del motor y con el bridge.

## B3b — dificultades y mochila (probado)
- Las 5 dificultades juegan un combate completo con el conductor (3 contra 3, nivel 100, equipos válidos para Competitivo): sin atascos ni menús accidentales. Difícil y Competitivo hicieron cambios voluntarios de Pokémon (una sola partida por dificultad: no concluyente).
- **La mochila de Fácil está vacía** (7 bolsillos comprobados con capturas). El simulador no carga objetos y no se pueden añadir sin escribir en la RAM, que el WASM no permite. Corrijo lo que dije antes: usar objetos no se puede hacer solo, ni siquiera en Fácil, y el Deluxe Pack de la presentación requiere recompilar el WASM o que el simulador cargue una mochila.

## Falta en B3 (siguientes pasos)
1. ~~Mochila~~ bloqueada por lo anterior. Queda el conductor listo para abrirla si algún día tiene objetos.
2. ~~Combates dobles~~ hechos (B3c, abajo).
3. Leer el texto de batalla para un log más rico.
4. Puente Python (plugin Porydroid) ↔ Node, y decidir dónde corre (servidor o navegador).
5. Acelerar (saltar intro y animaciones) si hace falta.

## Presentación del plugin vs el simulador (para el coordinador)
| Presentación | Simulador hoy |
|---|---|
| 4 dificultades | 5: Fácil, Normal, Difícil, Competitivo, Imposible |
| Normal = misma Battle_IA que el modo difícil de TRE, sin curación ni bayas pero con inyecciones X | Normal = BASIC (CHECK_BAD_MOVE, TRY_TO_FAINT, CHECK_VIABILITY) y mochila bloqueada del todo |
| Difícil = IA que se adapta a tu equipo | BASIC + HP_AWARE, TRY_TO_2HKO, SMART_SWITCHING, SMART_MON_CHOICES; mochila bloqueada |
| Competitivo = IA de Difícil + flags competitivos | SMART + HP_AWARE, WEIGH_ABILITY_PREDICTION + cláusulas y prohibiciones de Smogon [Gen 9] OU |
| Fácil con mochila para ambos y Deluxe Pack del rival | Fácil: CHECK_BAD_MOVE y mochila permitida solo al jugador; el rival es el entrenador de depuración y sus objetos no están expuestos (por verificar) |
Mochila selectiva (X sí, curación no): el simulador solo bloquea o permite la mochila entera; el filtro por objeto lo puede hacer el conductor del lado del jugador. Que el rival use objetos requeriría datos del entrenador de depuración. «Misma Battle_IA que Difícil de TRE»: habría que leer los flags reales de los entrenadores del juego en la ROM (no están en los hallazgos).

---
# B3c — combates dobles (API 1.1 del conductor, aditiva)
Prueba: `node porybattle_rom/tests/test_b3_doubles.js` (17/17, ~1,5 min). Individuales: `test_b3_driver.js` (12/12).
- Dos activos por bando, elección del batallador 0 y luego del 2, selección de objetivo (cada golpe aislado: solo cae el rival elegido, los 4 casos), cambios de uno o de los dos Pokémon en el mismo turno, reemplazos forzados (también dos seguidos), rechazos sin tocar el emulador, combates completos en `normal` y `dificil` con replay idéntico.
- `apply` devuelve `resolved:false` tras la primera elección del turno; `applyTurn([a0, a1])` encadena las dos.
- Aprendido: **en dobles la memoria del equipo se reordena**, así que identifico a cada Pokémon por su personalidad (cada uno necesita `seed` distinta). Cursor del equipo en `0x02038D81` (0–3, 7 = Salir), cursor de objetivo en `0x020003DC`, controladores `0x03002EA8 + 4·batallador`, pantalla de objetivo `0x08053B7D`.
- Falta: dobles en `facil`, `competitivo` e `imposible`; movimientos que apuntan al aliado (la mecánica está, no la probé con uno); eventos de dobles más ricos (quién golpeó a quién sale del orden de los HP, no del texto).

# Corrección importante: el replay NO era reproducible entre procesos
Lo medí al notar que el mismo combate daba 12 elecciones en una ejecución y 10 en otra. Dentro de un mismo proceso el resultado se repetía idéntico (por eso mis pruebas de replay pasaban), pero **en procesos distintos cambiaba**: el juego lee el reloj del sistema (RTC) y eso altera su azar. Con `Date.now` congelado, tres procesos distintos dieron exactamente el mismo combate (doble e individual).
- Arreglo: el conductor congela el reloj solo mientras corre el emulador (`FIXED_NOW`); el resto del programa usa el reloj real. Añadida una prueba entre procesos (dos procesos con >1 s de diferencia, mismo resultado) en ambas suites.
- Lo que dije antes («mismas acciones y misma semilla dan el mismo combate») solo valía dentro de un proceso. Ahora vale entre procesos con el reloj congelado.
- Efecto en B1: las muestras de daño se tomaron con reloj real en varios procesos; sus conclusiones (rangos, Intimidar, potencias) no dependen del reloj, pero no son reproducibles bit a bit. Si hace falta reproducirlas, hay que regenerarlas con el conductor actual.
- Los zips E1–E3 ya llevan el conductor corregido. Si un log se grabó con el conductor 1.0 (sin reloj congelado), no se puede asumir que se reproduzca.

---
# Entregas de las instancias (revisadas el 2026-12-14)
Todas aceptadas; reverifiqué sus pruebas con la ROM contra el conductor actual.
| Entrega | Resultado reverificado | Pendiente |
|---|---|---|
| **E1** texto de batalla | 49/49; hojas de capturas coinciden con el texto | E1b: dobles (faltan mensajes de 2 de los 4 Pokémon), `result.messages`, `introMessages`, log con texto |
| **E2** puente Python↔Node | 63/63 sin ROM y 22/22 con ROM | E2b: dobles (parche verificado), retirar `clock` (ya redundante con el conductor ≥1.1: 4 `clock` distintos dan el mismo combate), plugin de dobles |
| **E3** `.sav` y formatos | `run_all.sh` TODO OK (savtool, formatos 53/53, equipo 24/24, habilidad 22/22) | datos: Lugia con EVs > 510 en el .sav; 2 Pokémon «extra» y los sectores 15–27 sin identificar; listas de bans |
Todo en `PoryBattle_E*b_paquete.zip` donde corresponde (E1b y E2b).

## Errores míos que E3 encontró (corregidos)
- Mi `sav_reader.py` tenía la tabla de subestructuras con 4 entradas cambiadas (personalidad % 24 ∈ {3, 4, 9, 10}): afectaba al 14 % de los Pokémon que decodifiqué. El checksum seguía siendo válido, así que mi «todos pasan la comprobación de integridad» no demostraba que los campos estuvieran bien. Los 6 del equipo se leían bien por suerte.
- Usaba sectores de 0xF80 bytes (son 0xFF4): partía los Pokémon de caja en el límite de sector. Mi cuenta de «88 Pokémon» era incorrecta (hay 89 válidos en la caja del .sav 1).
- Dejé el slot de habilidad fijo en 0 (lo marqué sin verificar): era distinto en 5 de 6.
- Retiré `sav_reader.py` y `equipo_final_sav.txt`. La implementación de referencia es `savtool` (E3) y el equipo de ejemplo del kit es la versión corregida.

## Cambios del conductor (1.1.1)
- Identifica a los activos por personalidad (`BattleMon+0x4C`, expuesto como `active.id`): con Impostor (el Mew del equipo) la especie mostrada cambia desde que entra, y mi comprobación de cambios por especie fallaba.
- Con hooks de `step`, `step()` avanza en trozos de ≤16 frames; sin hooks no cambia nada. Los hashes de combates con y sin hooks siguen siendo idénticos.
- Suites tras los cambios: individual 12/12, dobles 17/17, E1 49/49.

## Decisiones abiertas para el dueño del proyecto
1. Esquema de eventos v1 de Porydroid: no expresa cambios, curaciones, KO ni el movimiento del rival. ¿Se puede ampliar?
2. Listas de bans y Pokémon obtenibles/spoilers para los formatos (el mecanismo de E3 está listo; las listas están vacías).
3. Dónde corre PoryBattle (servidor o navegador).
4. Qué hacer con el Lugia de ese .sav (EVs por encima de 510).
