# CORRECCIONES POSTERIORES (2026-12-17) — léelas antes que el resto
Este documento se escribió antes de varios hallazgos. Donde choque con esto, manda esto:
1. **La RAM del GBA es escribible y el estado se puede guardar/restaurar.** La memoria del emulador vive en el `HEAPU8` del WASM. La instancia de integración la localizó (`entregas/integracion/lib/block_exp.js`, anclas en EWRAM) y yo lo reverifiqué: escribir un HP en RAM se ve desde `host_read32`, y copiar los 124 MB de `HEAPU8` permite guardar (≈78 ms) y restaurar (≈31 ms) el combate completo; un turno restaurado sale idéntico y se puede probar otra jugada desde el mismo punto. Por tanto es **falso** lo que se dice más abajo de «no hay escritura de RAM ni guardado/restauración de estado» y varias «imposibles sin recompilar».
2. **Sin verificar aún** (ahora posibles en teoría): reescribir los flags de IA tras `start` para desacoplarlos de la dificultad, escribir opciones del juego (escena de batalla, velocidad de texto) para acelerar, cambiar objetos a mitad de combate, superar los 510 EVs escribiendo los stats después del arranque.
3. El bloqueo de experiencia de integración (`block_exp`) **altera el daño** de los Pokémon por debajo de nivel 100: fuerza el nivel en RAM y la fórmula de daño lo usa (medido: Mew nivel 50 inflige 61 en vez de 33, ×1,85). No usar tal cual con sets de nivel < 100.
4. El informe de C (objetos) concluye «no hay escritura de RAM»: quedó desfasado por el hallazgo de integración.
5. Competitivo no rechaza legendarios (el simulador no prohíbe especies por tier). Prohíbe habilidades, objetos y movimientos concretos, y **todos** los movimientos de sueño (no es una cláusula de uno a la vez).
6. La mochila queda bloqueada en todas las dificultades (decisión del dueño); la de Fácil además está vacía.

---

# CONTEXTO común — PoryBattle, modo ROM
Lee este archivo completo antes de tocar nada. Está escrito en español y todo lo que dice se midió en el emulador, salvo lo marcado como NO VERIFICADO. No lo completes con suposiciones: si algo falta, repórtalo.

## 1. Qué es el proyecto
PoryBattle será un plugin instalable de Porydroid para el servidor oficial de Pokémon TRE (ROM hack de Emerald). Permite jugar el combate de TRE por turnos contra la IA de la propia ROM, con equipo propio y rival elegible. Cuatro dificultades: Fácil, Normal, Difícil y Competitivo; Competitivo es una subcategoría con formatos (FFA, AU, Ubers, OU, UU). Las listas de bans y de Pokémon "rotos" **aún no existen**: las define la persona dueña del proyecto; no las inventes.
Decisión de arquitectura: **la ROM es el motor**. El daño, la IA, las habilidades, los objetos equipados y el clima los resuelve el juego dentro de un emulador. PoryBattle solo traduce acciones a teclas y lee la RAM. No reimplementes reglas de combate.

## 2. Material que tienes
- `kit/simulador-tre/`: emulador mGBA compilado a WebAssembly con un puente en C (`bridge/bridge.c`, `host.c`) y catálogos extraídos de la ROM (`out/catalogos/*.json`: species, moves, items, abilities, experience). Obra de un tercero; no se puede recompilar (falta el código del núcleo).
- `kit/porybattle_rom/`: el **conductor de turnos** (`driver.js`, API 1.1 CONGELADA (1.0 individual + dobles)) con su README y su prueba. Es la API que debes usar.
- `kit/tools/`: `png.js`, `ram.js` (dump/find/diff/screenshot), `text.js` (codificar y decodificar texto de Pokémon).
- `kit/tre-es31-hallazgos-verificados.md`: direcciones de la ROM verificadas por el autor del simulador.
- La **ROM no va incluida**: `PkmnTeamRocket.gba` (SHA-1 `32d9e438ab791a0477fffe9f1cca750cab5a4a80`, nivel máximo 150). Quien te la pasó la sube aparte. Variables: `TRE_ROM=/ruta/PkmnTeamRocket.gba`, `TRE_SIM=/ruta/kit/simulador-tre/`. Necesitas Node 18+ (sin red).

## 3. Cómo se usa el conductor
```js
const { RomBattle } = require("kit/porybattle_rom/driver.js");
const b = await RomBattle.create(process.env.TRE_ROM);   // una vez, ~1,3 s
b.start(playerSpecs, enemySpecs, "normal", idleFrames, isDouble);  // specs = formato del simulador (ver bridge.js: species, level, item, moves[4], abilitySlot, nature, ivs, evs, seed...)
b.state(); b.legalActions(); b.apply({kind:"move", slot:0}); b.apply({kind:"switch", id:2});
b.applyTurn([a0, a1]);   // dobles: una elección por Pokémon, `resolved` indica que el turno se ejecutó
b.log(); b.replay(log);
b.on("tick"|"step"|"applied", fn);     // puntos de extensión: úsalos en vez de editar driver.js
```
Fases: `action`, `party` (cambio forzado tras KO), `ended`, `busy`. Más detalle en `kit/porybattle_rom/README.md`.

## 4. Reglas del trabajo
1. **Congelado**: no edites `driver.js`, `simulador-tre/` ni `porybattle_rom/tests/`. Si necesitas algo de ellos, pídelo en tu informe (sección "Peticiones al coordinador") y usa los hooks mientras tanto.
2. **Evidencia**: cada afirmación sobre la ROM, la RAM o el formato del .sav va con la prueba que la sostiene (script, volcado, captura). Marca NO VERIFICADO lo que sea hipótesis.
3. **No inventes datos de juego**: ni listas de bans, ni efectos de movimientos, ni direcciones. Si no lo encuentras, dilo.
4. **Pruebas**: cada entrega trae pruebas ejecutables y dice cómo correrlas. Las pruebas que necesitan la ROM leen `TRE_ROM`/`TRE_SIM`.
5. **Alcance**: trabaja solo dentro de tu carpeta `entregas/<tu_encargo>/`. Si dos entregas necesitan lo mismo, no lo dupliques: repórtalo.
6. **Entrega**: un zip con tu carpeta e `INFORME.md` (qué hiciste, cómo probarlo, resultados reales de las pruebas, límites, peticiones). No reportes éxito sin haber corrido las pruebas; pega la salida.

## 5. Lo medido sobre el emulador (hechos)
- **Determinismo**: mismas entradas, misma semilla y **reloj congelado** → mismo combate, también entre procesos distintos. El juego lee el reloj del sistema y eso cambiaba su azar de un proceso a otro; el conductor congela `Date.now` solo mientras corre el emulador. Si usas el emulador sin el conductor, congélalo tú. El azar de la ROM depende además del contador de frames: 5 frames de diferencia cambian el daño. La «semilla» de PoryBattle son los frames de espera antes de la primera entrada (`idleFrames`). El emulador solo avanza cuando se lo ordenas, así que el tiempo de reflexión de una persona no influye.
- **Calendario de teclas fijo**: las esperas y pulsaciones de `advance()` (A 2 frames, espera 14) y de los menús son parte del determinismo. **No las cambies.**
- **Textos de batalla**: avanzan **solo con A**; B no avanza los mensajes tipo "se debilitó". En el menú de acción A selecciona, así que `advance()` comprueba la fase antes de cada pulsación.
- **Fase de decisión** = puntero del controlador (`0x03002EA8`): `0x0805500D` menú de acción, `0x08054031` menú de movimientos. Pantalla de equipo: `gMain.callback2` (`0x03005CCC+4`) `== 0x0814FF35`; combate normal `== 0x0807798D`.
- **Menús**: cursor de acción: Izquierda+Arriba lo lleva a Luchar; Abajo desde ahí = Pokémon. Movimientos: Izquierda+Arriba = slot 0, +Derecha = 1, +Abajo = 2, +Derecha+Abajo = 3. Pantalla de equipo: Abajo × posición, A, A ("Cambiar / Detalles / Salir").
- **Dobles**: cada bando tiene 2 activos (batalladores 0/2 del jugador, 1/3 del rival); el primero elige, luego el segundo, con pantalla de objetivo entre medias cuando hace falta. **En dobles la memoria del equipo SÍ se reordena**: se identifica a cada Pokémon por su personalidad (cada uno necesita `seed` distinta).
- **Orden del equipo** (individual): la memoria del equipo NO se reordena al cambiar; la pantalla de equipo muestra el activo en la posición 0. El conductor lleva el orden aparte y expone los Pokémon por su índice original (`id`).
- **Dificultades probadas**: las 5 juegan un combate completo con el conductor (3 contra 3, nivel 100, equipo válido para Competitivo) sin atascos ni menús accidentales. La IA de Difícil y Competitivo hizo cambios voluntarios de Pokémon; en Normal, Fácil e Imposible no se observó en esa prueba (una sola partida por dificultad: no es concluyente). Individual en las 5 dificultades y doble en `normal` y `dificil`.
- **Orden de resolución**: el más rápido mueve primero; el empate de velocidad lo decide el azar de la ROM (salen ambos órdenes).
- **Capturas**: `screenshot()` avanza 1 frame (renderiza). Úsala solo para explorar, no en pruebas de replay.
- **El emulador solo expone** `_host_*`: init, catalog, start, validate, set_keys, run, framebuffer, outcome, summary, read32 (lectura de RAM), make_base, spec_size, alloc/free, error. **No hay escritura de RAM, ni guardado/restauración de estado.**
- **Dificultades del simulador** (5, la presentación usa 4): Fácil (flags IA CHECK_BAD_MOVE, mochila permitida solo al jugador, **pero la mochila está VACÍA**: los 7 bolsillos solo muestran «Cerrar mochila»; el simulador no carga objetos y no se pueden añadir sin escritura de RAM); Normal (BASIC, mochila bloqueada); Difícil (BASIC+HP_AWARE+TRY_TO_2HKO+SMART_SWITCHING+SMART_MON_CHOICES, mochila bloqueada); Competitivo (SMART+HP_AWARE+WEIGH_ABILITY_PREDICTION, mochila bloqueada, cláusulas Smogon [Gen 9] OU); Imposible. **Cláusulas e IA están atadas a la dificultad dentro del WASM.** El simulador NO prohíbe especies por tier (un Solgaleo pasa la validación de Competitivo); sí prohíbe habilidades (Velo Arena, Manto Níveo, Trampa Arena, Sombratrampa, Veleta), objetos, movimientos de evasión/OHKO/sueño, nicknames y especies repetidas.
- **Valores de flags de IA leídos de la RAM**: Competitivo `0x0A234107`, Difícil `0x00024127` (`gAiThinkingStruct` en el puntero `0x02000434`, `aiFlags` u64[4] en +0x14; `gDebugAIFlags` en `0x02000BA0`).

## 6. Mapa de RAM verificado
- `gBattleMons` `0x0200055C`, 0x68 bytes por batallador (0 = jugador, 1 = rival): +0x00 especie (u16, id interno), +0x02..+0x0B atk, def, spe, spa, spd (u16), +0x0C movimientos (4×u16), +0x20 habilidad (u16), +0x22/+0x23 tipos, +0x25..+0x28 PP, +0x2A HP, +0x2C nivel (u8), +0x2E HP máx. +0x18..+0x1F etapas (base 6): NO VERIFICADO.
- Equipos: jugador `0x020395C8`, rival `0x02039370`, 100 bytes por Pokémon (nivel +0x54, HP +0x56, HP máx +0x58, stats +0x5A..+0x62; personalidad en +0x00). Contadores: `0x02039369` (jugador), `0x0203936A` (rival).
- Estructuras del juego: tabla de especies `gSpeciesInfo` en ROM `0x089758C0`, 168 bytes por entrada, 1699 entradas. Los ids de especie son **internos**, no el número de Pokédex: las formas alternas (megas, Arceus por tipo, fakemons de TRE) ocupan su propia entrada.
- Texto: codificación propia (`tools/text.js`, `charmap_es.txt`), terminador `0xFF`. Direcciones de los búferes de texto de batalla: **no conocidas**.

## 7. Equipo de ejemplo
`kit/equipo_final_sav.json` (6 Pokémon de nivel 150 sacados de un .sav de final de juego: Dun, Mew, Magmortar-Y, Solgaleo, Crobat-& y Ho-Oh): úsalo como set real de pruebas (versión corregida por E3: naturaleza real y slots de habilidad verificados; el Mew lleva Impostor, así que **en combate muestra otra especie: identifica por `active.id`, no por nombre**). Sus stats guardados coinciden con la ROM.

## 8. Errores ya cometidos (no los repitas)
- El primer lector de .sav tenía la tabla de subestructuras con 4 entradas cambiadas y sectores de tamaño equivocado; el checksum válido no lo detectaba. Usa `savtool` (E3).
- Se comparó la especie activa con la especie esperada para verificar un cambio: falla con Impostor/Transformación/Ilusión. Se compara la personalidad.
- Se afirmó que Competitivo rechaza legendarios: falso. Rechazaba un movimiento de sueño (Hipnosis).
- Se avanzó texto con B: no sirve tras un KO.
- Se asumió que el Pokémon activo es siempre el primero del equipo en memoria: falso.
- Se leyó una pantalla de equipo antes de que aceptara entrada: hace falta esperar ~60 frames tras abrirla.
