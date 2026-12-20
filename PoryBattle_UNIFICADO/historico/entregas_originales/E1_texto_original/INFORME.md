# INFORME E1 — Texto de batalla

Instancia E1 · ROM `PkmnTeamRocket.gba` (SHA-1 `32d9e438ab791a0477fffe9f1cca750cab5a4a80`, comprobado) · Node v22.23.5 · sin dependencias nuevas.
Todo está en `entregas/E1_texto/`. No se editó `driver.js`, ni `simulador-tre/`, ni nada del kit (comprobado: ningún archivo de `kit/` es más nuevo que el zip original).

## 0. Resumen

**Entregado y funcionando:** `attachTextLog(battle)` deja en `battle.messages` la lista `[{frame, text}]` de cada `apply`, en español y sin códigos
de control, y ofrece `onMessage(fn)` y `detach()`. Los 10 escenarios mínimos del encargo están probados con su mensaje esperado **y** con captura de pantalla.
`tests/test_text.js`: **49/49 OK** (46 s), repetido 3 veces sin cambios. En 24 turnos distintos (93 mensajes) la captura coincide con una lectura
cuadro a cuadro: 0 perdidos y 0 sobrantes. En pantalla, de las 105 tiras revisadas a ojo, las 102 con texto coinciden con el texto capturado (las otras 3 salen en blanco: son el primer recuadro de una introducción, ver H6; ninguna es de un apply).

**Tres cosas que el coordinador debe saber (detalle en §3):**
1. **H1 — El emulador NO es determinista entre procesos**: la ROM lee la hora real al crearse y eso cambia el combate. Misma entrada, otro proceso, otro resultado.
   Dentro de un proceso sí es determinista (por eso `test_b3_driver.js` pasa). Afecta a cualquier `replay` de un log guardado. Solución encontrada y probada: fijar la hora solo mientras se crea el emulador.
2. **H2 — El búfer del texto es compartido** con avisos de menú, nombres y PP. No se puede leer "lo que haya" ni filtrar por fase; se encontró una señal fiable en un puntero de controlador.
3. **Límite: la introducción de `start()` no se captura** (los hooks ven 1 de 3 mensajes). Los applies sí.

## 1. Entregables

| Archivo | Qué es |
|---|---|
| `battle_text.js` | `attachTextLog(battle, opts)`, `decodificar(bytes)`, `leerBytes`, constantes |
| `DIRECCIONES_TEXTO.md` | Direcciones de RAM, cómo se hallaron y cómo se verificó cada una (con VERIFICADO / NO VERIFICADO) |
| `tests/test_text.js` | 49 pruebas con la ROM (`TRE_ROM`, `TRE_SIM`) |
| `tests/helpers.js`, `comparar.js`, `oraculo.js` | Apoyo: sets, reloj fijado, sondeo exacto cuadro a cuadro, comparador por apply |
| `tests/capturas_pantalla.js` | Genera las hojas de capturas (`capturas/hoja_*.png`) y compara con lo capturado |
| `capturas/` | 5 hojas PNG, `hojas.json` y `salida_capturas.txt` |
| `exploracion/` | Los 19 scripts con los que se descubrió todo, y `H1_reloj.txt` |

Uso:

```js
const { attachTextLog } = require("./battle_text.js");
const log = attachTextLog(battle);               // antes o después de battle.start(); no pulsa teclas ni avanza frames
const r = battle.apply({ kind: "move", slot: 0 });
battle.messages  // [{ frame: 1080, text: "¡Mew usó Psíquico!" }, { frame: 1448, text: "¡Es muy eficaz!" }, ...]  (solo ese apply)
battle.onMessage((msg, battle) => ...);          // aviso inmediato
log.detach();                                    // quita los hooks y onMessage
log.desconocidos();                              // códigos de control sin interpretar vistos (debería ser [])
```

## 2. Cómo funciona

1. Lee la cadena del búfer `0x02000738` en cada hook `step` y `tick` (solo `r32`, sin escribir).
2. Acepta una cadena como mensaje solo si, **mientras está en el búfer**, el puntero de controlador `0x03002EA8` o `0x03002EAC` vale `0x08057459`
   (el juego la está escribiendo en el recuadro), la fase es `busy` y no es el texto viejo del menú.
3. La limpia: `0xFE` → espacio, `0x39` → espacio (así se dibuja), `0x53 0x54` → `PKMN`, `FC 06 07` consumido, `0xFB` cierra página.
   Un código `FC` que no conozca queda visible como `{fc:xx}` (no se oculta).
4. `messages` se vacía al empezar cada apply (al pasar de la pantalla de decisión a otra fase) y al empezar un combate nuevo.

## 3. Hallazgos

### H1 — Misma entrada, distinto combate según el proceso (la hora real entra en el RTC) · IMPORTANTE
`CONTEXTO.md` dice que la misma entrada con la misma semilla da el mismo combate. Es cierto **dentro de un proceso**, no entre procesos.
Se vio porque un mismo script con los mismos parámetros daba turnos distintos en cada ejecución (con o sin el mensaje "DEF.~ESP. bajó", frames 1896/1912/2104…).

Descartado que fueran mis lecturas de RAM: `host_read32` lee un puntero directo y, además, congelar la hora lo arregla. Evidencia (`exploracion/H1_reloj.txt`):

```
=== H1: evidencia del reloj (regenerada) ===
-- e05: 3 procesos x 3 repeticiones SIN congelar el reloj (cada línea = un proceso: frames/hp jugador/hp rival)
frames=1896 hp=125/29 | frames=1896 hp=125/29 | frames=1896 hp=125/29
frames=1912 hp=119/13 | frames=1912 hp=119/13 | frames=1912 hp=119/13
frames=1912 hp=121/23 | frames=1912 hp=121/23 | frames=1912 hp=121/23
-- e05: igual pero con el reloj de Node congelado durante TODO el proceso
frames=1912 hp=119/19 | frames=1912 hp=119/19 | frames=1912 hp=119/19
frames=1912 hp=119/19 | frames=1912 hp=119/19 | frames=1912 hp=119/19
frames=1912 hp=119/19 | frames=1912 hp=119/19 | frames=1912 hp=119/19
-- e06: ¿en qué momento se lee la hora? (congelada solo durante create / solo durante start / nunca); 3 procesos cada uno
create  1912/119/19  1912/119/19
create  1912/119/19  1912/119/19
create  1912/119/19  1912/119/19
start   1896/119/35  1896/119/35
start   1912/120/25  1912/120/25
start   2072/120/31  2072/120/31
nada    1896/119/29  1896/119/29
nada    1912/118/19  1912/118/19
nada    1880/175/0  1880/175/0
```

Lectura: sin congelar, cada proceso da un resultado distinto (1912/119/25, 1896/121/29, 1896/117/29…) y las 3 repeticiones **dentro** de cada proceso son idénticas.
Con la hora congelada, los 9 resultados son idénticos. Congelarla **solo durante `RomBattle.create()`** basta (`create` → idéntico siempre);
congelarla solo durante `start()` no basta. Es decir: la ROM toma la hora al crearse el emulador.
**Consecuencia:** un log guardado de PoryBattle solo se reproduce igual en el mismo proceso, o en otro si se fija la hora al crear. Esto no es de E1, pero
cambia cómo se debe reproducir cualquier cosa (ver petición 1). Mis pruebas usan `tests/helpers.js::crearReproducible`, que fija la hora durante `create`.

### H2 — El búfer `0x02000738` es compartido
Contiene el aviso del menú, el panel del movimiento, nombres y PP del menú de movimientos, el nombre de la caja de vida al entrar un Pokémon **y** los mensajes.
Primer intento (descartado): quedarse con lo que haya en fase `busy`. Falla: el sondeo cuadro a cuadro vio, con fase `busy`, `"¿Qué debería hacer Mew?"`, `"TIPO/Psíquico"`,
`"Mew"`, `"Machamp♂"`, `"Salpicadura"`, `"PP"`, `"34/35"`. La señal `0x08057459` los descarta a todos y deja pasar todos los mensajes reales (49/49; con la señal quitada, 16 de las 49 pruebas fallan).

### H3 — La señal de "se está escribiendo un mensaje"
En `0x03002EA8`/`0x03002EAC` el valor `0x08057459` aparece en todos los mensajes (del jugador o del rival) y en ningún nombre de caja, panel ni aviso.
Que sea una función "esperar a que termine el texto" es una hipótesis (NO VERIFICADO); el comportamiento sí está probado. Tabla de valores en `DIRECCIONES_TEXTO.md` §2.

### H4 — Detalles de texto, verificados en pantalla
`0x39` (el charmap lo llama `~`) es el espacio que usa el juego dentro de los nombres de varias palabras y se ve como un espacio: `¡Machamp~enemigo…` es `¡Machamp enemigo…` y `Pistola~Agua` es `Pistola Agua` (`exploracion/e20_bytes_0x39.js`; en frases cortas como `No es muy eficaz…` no aparece: el `…` es `0xB0`). Los bytes `53 54` se dibujan como el logo `PK MN`, no como `ウエ`
(que es lo que da una decodificación genérica): la introducción real es `¡A luchar contra PKMN TRAINER Debugger!`. `0xFB` al final de `se debilitó` y de la introducción es fin de página.

### H5 — Lo que NO altera el emulador (importante para que las pruebas sean válidas)
- Dividir `run(n)` en n llamadas de 1 frame: estado y frames idénticos (`exploracion/e12_oraculo_equivale.js`: 3648 frames en ambos casos).
- Renderizar cada frame (`run(1, true)`): estado y frames idénticos (`e17_render_no_altera.js`: 3204 frames en ambos casos).
- `attachTextLog`: mismo estado final y mismos frames con y sin él (prueba en `test_text.js`).

### H6 — Primer recuadro de la introducción en blanco
En 3 de las 9 primeras tiras de introducción (8 escenarios y la partida larga: `hoja_A` tira 1, `hoja_B` tira 9, `hoja_C` tira 8) el recuadro sale vacío al recortar en el frame en que se apaga la señal.
Solo afecta a la primera frase de la introducción (`¡A luchar contra…!`), nunca a un apply. El texto capturado es correcto; se anota porque la tira no lo demuestra en esos 3 casos.

### Desvíos del plan
Previsto: leer el búfer y filtrar por fase. Real: hizo falta la señal del controlador (H2/H3). Primer método de capturas (esperar 110 frames dentro del callback): descartado,
porque alteraba el calendario de teclas y perdía mensajes que el juego avanza solo (`¡Adelante, Arcanine!` tras `¡Ya vale, Mew!`); se rehízo avanzando de 1 en 1 frame con render, sin alterar el combate (H5).

## 4. Criterios de aceptación — evidencia

| Criterio | Cómo se comprueba | Resultado |
|---|---|---|
| Escenarios mínimos, mensaje esperado + captura | `test_text.js` (mensajes en orden) + `capturas/hoja_A..C.png` | ✅ los 10, ver §4.2 |
| Coincide con la pantalla, sin duplicados ni perdidos, ≥ 10 turnos | `test_text.js` (24 turnos vs sondeo exacto) + `hoja_D1/D2` (12 turnos seguidos a ojo) | ✅ 24 turnos, 93 mensajes, 0/0; 48 tiras de 12 turnos coinciden |
| No cambia el determinismo | `test_text.js`: partida completa con/sin; replay del log con attachTextLog | ✅ estado y frames idénticos; mensajes idénticos apply a apply |
| Lo no fiable, declarado y marcado | líneas `LÍMITE` de `test_text.js` + §5 | ✅ |

### 4.1 Prueba de entrada (antes de empezar) — `test_b3_driver.js`
```
PASA  navegación de movimientos: los 4 slots gastan el PP correcto
PASA  cadena de 5 cambios voluntarios: entra siempre el Pokémon pedido
PASA  KO del activo: fase 'party', solo cambios legales y evento faint
PASA  reemplazo forzado: entra el pedido
PASA  cambio voluntario tras un reemplazo forzado: entra el pedido
PASA  rechaza objeto, cambio a un caído, id inexistente y movimiento inexistente, sin avanzar frames
PASA  combate completo termina con resultado
PASA  replay del log: estado final idéntico
PASA  empate de velocidad (Mew vs Mew, 16 semillas): lo resuelve el azar de la ROM, salen ambos órdenes (jugador 6, rival 10)
PASA  velocidades distintas: el más rápido mueve siempre primero (6 semillas, ambos lados)
PASA  ningún menú de movimientos abierto por accidente al avanzar texto
11/11 OK        (1 min 38 s)
```

### 4.2 Escenarios mínimos: mensaje esperado y captura

Mensajes reales capturados (idleFrames=0, hora fijada). "Hoja / tiras" indica dónde ver el recorte de pantalla de cada uno
(las hojas tienen dos columnas: la izquierda lleva las primeras tiras y la derecha el resto; las primeras tiras de cada escenario son la introducción).

| Escenario | Mensajes del apply (capturados) | Hoja / tiras |
|---|---|---|
| usar un movimiento + **supereficaz** | `¡Mew usó Psíquico!` · `¡Es muy eficaz!` · `¡Machamp enemigo usó Terremoto!` | A · 4-6 |
| **poco eficaz** | `¡Blastoise usó Pistola Agua!` · `No es muy eficaz…` · `¡Blastoise enemigo usó Salpicadura!` · `¡Pero no tuvo ningún efecto!` | A · 10-13 |
| **sin efecto** (inmunidad) | `¡Gengar enemigo usó Salpicadura!` · `¡Pero no tuvo ningún efecto!` · `¡Snorlax usó Placaje!` · `No afecta a Gengar enemigo…` | A · 17-20 |
| **golpe crítico** (Cuchillada) | `¡Blissey enemigo usó Salpicadura!` · `¡Pero no tuvo ningún efecto!` · `¡Arcanine usó Cuchillada!` · `¡Un golpe crítico!` | B · 5-8 |
| **fallo** (Electrocañón, precisión 50) | `¡Blissey enemigo usó Salpicadura!` · `¡Pero no tuvo ningún efecto!` · `¡Mew usó Electrocañón!` · `¡El ataque de Mew falló!` | B · 12-15 |
| **KO del rival** | `¡Solgaleo usó Meteoimpacto!` · `No es muy eficaz…` · `¡Magikarp enemigo se debilitó!` · `¡Blissey es el POKéMON enviado por PKMN TRAINER Debugger!` | B · 19-22 |
| **KO del jugador** | `¡Solgaleo enemigo usó Meteoimpacto!` · `No es muy eficaz…` · `¡Magikarp se debilitó!` (el conductor pide reemplazo: fase `party`) | C · 4-6 |
| **cambio forzado** (2.º apply del anterior) | `¡Adelante, Mew!` | C · 7 |
| **cambio voluntario** | `¡Ya vale, Mew! ¡Ven aquí!` · `¡Adelante, Arcanine!` | C · 11-12 |
| **habilidad al entrar** (Intimidación) | `¡Intimidación de Arcanine baja el Ataque de Machamp enemigo!` · `¡Machamp enemigo usó Terremoto!` · `¡Es muy eficaz!` | C · 13-15 |

Cómo se comprobó la pantalla: `tests/capturas_pantalla.js` avanza el combate de 1 en 1 frame con render y recorta las filas 112-160 (el recuadro de texto) en el frame
en que el juego **termina de escribir** cada mensaje; apila las tiras en orden. Después se comparó a ojo, tira a tira, con la lista de arriba.
Resultado: **las 32 tiras de mensajes de apply de los 8 escenarios y las 45 de la partida larga coinciden con el texto capturado, y el orden y el reparto por apply también** (el script además comprueba que la lista de `attachTextLog` es igual a la de mensajes
que terminan de escribirse en pantalla: `true` en los 9 casos). Es una comprobación visual hecha por mí, **no OCR**: conviene que alguien eche un vistazo a las hojas.
Las 3 tiras en blanco de la introducción son H6.

Salida de `tests/capturas_pantalla.js` (`capturas/salida_capturas.txt`):
```
01_usar_y_supereficaz  (idle=0)  turnos: attachTextLog == lo que termina de escribirse en pantalla: true
   [introducción de start(): pantalla 3 mensajes, attachTextLog 1]
    1. (intro) ¡A luchar contra PKMN TRAINER Debugger!
    2. (intro) ¡Machamp es el Pokémon enviado por PKMN TRAINER Debugger!
    3. (intro) ¡Adelante, Mew!
    4. ¡Mew usó Psíquico!
    5. ¡Es muy eficaz!
    6. ¡Machamp enemigo usó Terremoto!
02_poco_eficaz  (idle=0)  turnos: attachTextLog == lo que termina de escribirse en pantalla: true
   [introducción de start(): pantalla 3 mensajes, attachTextLog 1]
    7. (intro) ¡A luchar contra PKMN TRAINER Debugger!
    8. (intro) ¡Blastoise es el Pokémon enviado por PKMN TRAINER Debugger!
    9. (intro) ¡Adelante, Blastoise!
   10. ¡Blastoise usó Pistola Agua!
   11. No es muy eficaz…
   12. ¡Blastoise enemigo usó Salpicadura!
   13. ¡Pero no tuvo ningún efecto!
03_sin_efecto  (idle=0)  turnos: attachTextLog == lo que termina de escribirse en pantalla: true
   [introducción de start(): pantalla 3 mensajes, attachTextLog 1]
   14. (intro) ¡A luchar contra PKMN TRAINER Debugger!
   15. (intro) ¡Gengar es el Pokémon enviado por PKMN TRAINER Debugger!
   16. (intro) ¡Adelante, Snorlax!
   17. ¡Gengar enemigo usó Salpicadura!
   18. ¡Pero no tuvo ningún efecto!
   19. ¡Snorlax usó Placaje!
   20. No afecta a Gengar enemigo…
-> capturas/hoja_A.png (20 tiras)

04_critico  (idle=0)  turnos: attachTextLog == lo que termina de escribirse en pantalla: true
   [introducción de start(): pantalla 4 mensajes, attachTextLog 1]
    1. (intro) ¡A luchar contra PKMN TRAINER Debugger!
    2. (intro) ¡Blissey es el Pokémon enviado por PKMN TRAINER Debugger!
    3. (intro) ¡Adelante, Arcanine!
    4. (intro) ¡Intimidación de Arcanine baja el Ataque de Blissey enemigo!
    5. ¡Blissey enemigo usó Salpicadura!
    6. ¡Pero no tuvo ningún efecto!
    7. ¡Arcanine usó Cuchillada!
    8. ¡Un golpe crítico!
05_fallo  (idle=0)  turnos: attachTextLog == lo que termina de escribirse en pantalla: true
   [introducción de start(): pantalla 3 mensajes, attachTextLog 1]
    9. (intro) ¡A luchar contra PKMN TRAINER Debugger!
   10. (intro) ¡Blissey es el Pokémon enviado por PKMN TRAINER Debugger!
   11. (intro) ¡Adelante, Mew!
   12. ¡Blissey enemigo usó Salpicadura!
   13. ¡Pero no tuvo ningún efecto!
   14. ¡Mew usó Electrocañón!
   15. ¡El ataque de Mew falló!
06_ko_rival  (idle=0)  turnos: attachTextLog == lo que termina de escribirse en pantalla: true
   [introducción de start(): pantalla 3 mensajes, attachTextLog 1]
   16. (intro) ¡A luchar contra PKMN TRAINER Debugger!
   17. (intro) ¡Magikarp es el Pokémon enviado por PKMN TRAINER Debugger!
   18. (intro) ¡Adelante, Solgaleo!
   19. ¡Solgaleo usó Meteoimpacto!
   20. No es muy eficaz…
   21. ¡Magikarp enemigo se debilitó!
   22. ¡Blissey es el POKéMON enviado por PKMN TRAINER Debugger!
-> capturas/hoja_B.png (22 tiras)

07_ko_jugador_y_forzado  (idle=0)  turnos: attachTextLog == lo que termina de escribirse en pantalla: true
   [introducción de start(): pantalla 3 mensajes, attachTextLog 1]
    1. (intro) ¡A luchar contra PKMN TRAINER Debugger!
    2. (intro) ¡Solgaleo es el Pokémon enviado por PKMN TRAINER Debugger!
    3. (intro) ¡Adelante, Magikarp!
    4. ¡Solgaleo enemigo usó Meteoimpacto!
    5. No es muy eficaz…
    6. ¡Magikarp se debilitó!
    7. ¡Adelante, Mew!
08_cambio_voluntario_e_intimidacion  (idle=0)  turnos: attachTextLog == lo que termina de escribirse en pantalla: true
   [introducción de start(): pantalla 3 mensajes, attachTextLog 1]
    8. (intro) ¡A luchar contra PKMN TRAINER Debugger!
    9. (intro) ¡Machamp es el Pokémon enviado por PKMN TRAINER Debugger!
   10. (intro) ¡Adelante, Mew!
   11. ¡Ya vale, Mew! ¡Ven aquí!
   12. ¡Adelante, Arcanine!
   13. ¡Intimidación de Arcanine baja el Ataque de Machamp enemigo!
   14. ¡Machamp enemigo usó Terremoto!
   15. ¡Es muy eficaz!
-> capturas/hoja_C.png (15 tiras)

PARTIDA LARGA (idle=0): 12 applies, 45 mensajes; attachTextLog == pantalla: true
  turno 1:
    4. ¡Blissey enemigo usó Cuchillada!
    5. ¡Blissey usó Cuchillada!
  turno 2:
    6. ¡Blissey usó Electrocañón!
    7. ¡El ataque de Blissey falló!
    8. ¡Blissey enemigo usó Cuchillada!
  turno 3:
    9. ¡Blissey usó Doble Patada!
   10. ¡Es muy eficaz!
   11. Nº de golpes: 2.
   12. ¡Blissey enemigo usó Cuchillada!
  turno 4:
   13. ¡Blissey usó Salpicadura!
   14. ¡Pero no tuvo ningún efecto!
   15. ¡Blissey enemigo usó Cuchillada!
  turno 5:
   16. ¡Ya vale, Blissey! ¡Ven aquí!
   17. ¡Adelante, Snorlax!
   18. ¡Blissey enemigo usó Cuchillada!
  turno 6:
   19. ¡Blissey enemigo usó Electrocañón!
   20. ¡El ataque de Blissey enemigo falló!
   21. ¡Snorlax usó Terremoto!
  turno 7:
   22. ¡Blissey enemigo usó Electrocañón!
   23. ¡El ataque de Blissey enemigo falló!
   24. ¡Snorlax usó Placaje!
   25. ¡Blissey enemigo se debilitó!
   26. Blissey ha ganado 0 puntos de experiencia adicionales.
   27. Snorlax ha ganado 0 puntos de experiencia adicionales.
   28. ¡Blissey es el POKéMON enviado por PKMN TRAINER Debugger!
  turno 8:
   29. ¡Blissey enemigo usó Doble Patada!
   30. ¡Es muy eficaz!
   31. Nº de golpes: 2.
   32. ¡Snorlax usó Salpicadura!
   33. ¡Pero no tuvo ningún efecto!
  turno 9:
   34. ¡Blissey enemigo usó Doble Patada!
   35. ¡Es muy eficaz!
   36. Nº de golpes: 2.
   37. ¡Snorlax usó Golpe Cuerpo!
  turno 10:
   38. ¡Ya vale, Snorlax! ¡Ven aquí!
   39. ¡Tu puedes, Arcanine!
   40. ¡Intimidación de Arcanine baja el Ataque de Blissey enemigo!
   41. ¡Blissey enemigo usó Doble Patada!
   42. Nº de golpes: 2.
  turno 11:
   43. ¡Arcanine usó Trueno!
   44. ¡El ataque de Arcanine falló!
   45. ¡Blissey enemigo usó Placaje!
  turno 12:
   46. ¡Arcanine usó Salpicadura!
   47. ¡Pero no tuvo ningún efecto!
   48. ¡Blissey enemigo usó Placaje!
-> capturas/hoja_D1.png (tiras 1-24), hoja_D2.png (25-48); las 3 primeras son la introducción de start()
```

### 4.3 Salida completa de `tests/test_text.js` (49/49 OK, 46 s)
```
PASA   decodificar: la introducción real ('¡A luchar contra PKMN TRAINER Debugger!') sin códigos de control
PASA   decodificar: 0xFE (salto de línea) se convierte en un espacio
PASA   decodificar: el byte 0x39 ('~' en el charmap) se dibuja como espacio en pantalla y sale como espacio
PASA   decodificar: FC 06 07 (fuente) se consume entera y no deja códigos
PASA   decodificar: 0xFB al final cierra la página y en medio separa dos páginas
PASA   decodificar: un código FC desconocido NO se oculta: queda como {fc:1e} y se informa
PASA   usar un movimiento + supereficaz (Mew Psíquico vs Machamp): mensajes esperados en orden ["¡Mew usó Psíquico!","¡Es muy eficaz!"]
PASA   usar un movimiento + supereficaz (Mew Psíquico vs Machamp): lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, 3 mensajes)
PASA   usar un movimiento + supereficaz (Mew Psíquico vs Machamp): todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja
PASA   poco eficaz (Pistola Agua vs Blastoise): mensajes esperados en orden ["¡Blastoise usó Pistola Agua!","No es muy eficaz…"]
PASA   poco eficaz (Pistola Agua vs Blastoise): lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, 4 mensajes)
PASA   poco eficaz (Pistola Agua vs Blastoise): todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja
PASA   sin efecto / inmunidad (Placaje vs Gengar): mensajes esperados en orden ["¡Snorlax usó Placaje!","No afecta a Gengar enemigo…"]
PASA   sin efecto / inmunidad (Placaje vs Gengar): lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, 4 mensajes)
PASA   sin efecto / inmunidad (Placaje vs Gengar): todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja
PASA   golpe crítico: existe una semilla (idleFrames) que lo provoca
PASA   golpe crítico (Cuchillada, idleFrames=0): mensajes esperados en orden ["¡Arcanine usó Cuchillada!","¡Un golpe crítico!"]
PASA   golpe crítico (Cuchillada, idleFrames=0): lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, 4 mensajes)
PASA   golpe crítico (Cuchillada, idleFrames=0): todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja
PASA   fallo de un movimiento con precisión < 100: existe una semilla que lo provoca
PASA   fallo de Electrocañón (precisión 50, idleFrames=0): mensajes esperados en orden ["¡Mew usó Electrocañón!","¡El ataque de Mew falló!"]
PASA   fallo de Electrocañón (precisión 50, idleFrames=0): lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, 4 mensajes)
PASA   fallo de Electrocañón (precisión 50, idleFrames=0): todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja
PASA   KO del rival (Solgaleo vs Magikarp): mensajes esperados en orden ["¡Solgaleo usó Meteoimpacto!","¡Magikarp enemigo se debilitó!"]
PASA   KO del rival (Solgaleo vs Magikarp): lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, 4 mensajes)
PASA   KO del rival (Solgaleo vs Magikarp): todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja
PASA   KO del jugador + cambio forzado (Magikarp vs Solgaleo, entra Mew): mensajes esperados en orden ["¡Solgaleo enemigo usó Meteoimpacto!","¡Magikarp se debilitó!","¡Adelante, Mew!"]
PASA   KO del jugador + cambio forzado (Magikarp vs Solgaleo, entra Mew): lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, 4 mensajes)
PASA   KO del jugador + cambio forzado (Magikarp vs Solgaleo, entra Mew): todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja
PASA   KO del jugador: tras el KO el conductor pide reemplazo (fase 'party') y el cambio forzado deja solo '¡Adelante, Mew!' en SU lista (no arrastra el KO)
PASA   cambio voluntario + habilidad al entrar (Mew → Arcanine, Intimidación): mensajes esperados en orden ["¡Ya vale, Mew! ¡Ven aquí!","¡Adelante, Arcanine!","¡Intimidación de Arcanine baja el Ataque de Machamp enemigo!"]
PASA   cambio voluntario + habilidad al entrar (Mew → Arcanine, Intimidación): lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, 5 mensajes)
PASA   cambio voluntario + habilidad al entrar (Mew → Arcanine, Intimidación): todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja
PASA   partida larga (idleFrames=0): 12 applies, todos iguales al sondeo exacto
PASA   partida larga (idleFrames=7): 12 applies, todos iguales al sondeo exacto
PASA   en total 24 turnos distintos (>= 10): 0 mensajes perdidos y 0 duplicados/sobrantes en 93 mensajes
PASA   el 'frame' del mensaje es el primer frame en que el hook lo ve: entre 0 y 13 frames después del instante exacto (<= 16)
PASA   lo que el filtro descarta (16 textos distintos) son solo avisos del menú, panel de movimientos (tipo, nombres, PP) y nombres de caja de vida
PASA   no apareció ningún código de control desconocido en las partidas largas
        textos distintos capturados en las partidas largas (32): ["¡Blissey enemigo usó Cuchillada!","¡Blissey usó Cuchillada!","¡Blissey usó Electrocañón!","¡El ataque de Blissey falló!","¡Blissey usó Doble Patada!","¡Es muy eficaz!","Nº de golpes: 2.","¡Blissey usó Salpicadura!","¡Pero no tuvo ningún efecto!","¡Ya vale, Blissey! ¡Ven aquí!","¡Adelante, Snorlax!","¡Blissey enemigo usó Electrocañón!","¡El ataque de Blissey enemigo falló!","¡Snorlax usó Terremoto!","¡Snorlax usó Placaje!","¡Blissey enemigo se debilitó!","Blissey ha ganado 0 puntos de experiencia adicionales.","Snorlax ha ganado 0 puntos de experiencia adicionales.","¡Blissey es el POKéMON enviado por PKMN TRAINER Debugger!","¡Blissey enemigo usó Doble Patada!","¡Snorlax usó Salpicadura!","¡Snorlax usó Golpe Cuerpo!","¡Ya vale, Snorlax! ¡Ven aquí!","¡Tu puedes, Arcanine!","¡Intimidación de Arcanine baja el Ataque de Blissey enemigo!","¡Arcanine usó Trueno!","¡El ataque de Arcanine falló!","¡Blissey enemigo usó Placaje!","¡Arcanine usó Salpicadura!","¡Snorlax está paralizado! ¡Quizás no se mueva!","¡Un golpe crítico!","¡Blissey enemigo está paralizado! ¡Quizás no se mueva!"]
PASA   combate completo (2 applies) con y sin attachTextLog: estado final y nº de frames idénticos
PASA   replay del log CON attachTextLog da el mismo estado final que la partida original SIN él
PASA   los mensajes (texto y frame) de la repetición coinciden con los de la partida original, apply a apply
        mensajes del último apply (fin del combate): ["¡Solgaleo usó Meteoimpacto!","¡Blissey enemigo se debilitó!"]
PASA   messages se reinicia en cada apply: el segundo apply no arrastra los mensajes del primero
PASA   onMessage avisa de cada mensaje, en el mismo orden y con los mismos datos que messages
PASA   start() de un combate nuevo vacía messages: no queda nada del combate anterior
PASA   detach() deja los hooks como estaban y quita onMessage
PASA   tras detach() ya no se registra nada
PASA   engancharlo antes o después de start() da los mismos mensajes del apply
PASA   límite de la introducción: lo que ven los hooks en start() es un subconjunto de lo que ve el sondeo cuadro a cuadro
LÍMITE  introducción de start() — los hooks ven 1 de 3 mensajes (["¡A luchar contra PKMN TRAINER Debugger!"] frente a ["¡A luchar contra PKMN TRAINER Debugger!","¡Machamp es el Pokémon enviado por PKMN TRAINER Debugger!","¡Adelante, Mew!"]): start() avanza 300+idleFrames y 700 frames sin disparar hooks. NO se garantiza captura de la introducción; los applies sí.
LÍMITE  dos mensajes iguales seguidos — si el juego mostrara dos veces el MISMO texto sin otro distinto entre medias, la lectura del búfer no cambia y se vería uno solo. NO VERIFICADO si el juego lo hace; no apareció en las partidas probadas.
LÍMITE  resolución del frame — 'frame' = primer frame en que un hook ve el mensaje; el instante real es anterior en 0 a 16 frames (medido arriba).
LÍMITE  mensajes tras el fin del combate — el conductor deja de avanzar al detectar el resultado (fase 'ended'); lo que el juego mostraría después no se pulsa ni se captura.

49/49 OK
```

### 4.4 Las pruebas detectan los fallos (mutantes del módulo)
Con una copia temporal de `battle_text.js` alterada a propósito:
- **Sin la señal del controlador** (se acepta cualquier cadena): fallan **16 de las 49** pruebas: la coincidencia con el sondeo cuadro a cuadro y la limpieza del texto (sin menú ni nombres de caja) en 6 escenarios, el cambio forzado, las 2 partidas largas y el total de 24 turnos.
- **Sin vaciar `messages` en cada apply**: fallan **15 de las 49**: la coincidencia en los 9 escenarios (se arrastra lo del apply anterior), las 2 partidas largas y el total, la del cambio forzado, la de reinicio, la de `onMessage` y la de enganchar antes o después de `start()`.
- **Sin tratar `0x39` como espacio**: fallan **8 de las 49**: 2 unitarias (introducción y `0x39`), 4 escenarios cuyo texto lleva `enemigo` (`Gengar~enemigo…`), el de `Pistola~Agua` y la de reinicio por apply.

## 5. Límites conocidos (también marcados `LÍMITE` en la prueba)

1. **Introducción de `start()` no fiable**: los hooks ven 1 mensaje de los 3 que muestra la pantalla (`¡A luchar contra…!` sí; `¡X es el Pokémon enviado por…!` y `¡Adelante, Y!` no), en los 9 combates probados; en el escenario del crítico son 4 en pantalla, porque la introducción incluye `¡Intimidación de Arcanine baja el Ataque de Blissey enemigo!`, y tampoco se capta.
   `start()` avanza 300+idleFrames y 700 frames sin disparar hooks. La prueba lo mide y no lo oculta.
2. **Resolución del frame**: `frame` es el primer frame en que un hook ve el mensaje; el real es anterior en 0–16 frames (medido: 0 a 13 en 93 mensajes).
3. **Dos mensajes idénticos seguidos** (sin otro distinto entre medias) se verían como uno. NO VERIFICADO que el juego lo haga; no apareció.
4. **Tras el fin del combate**: el conductor deja de avanzar al detectar el resultado; lo que el juego mostraría después no se captura. El último apply sí incluye el `¡X se debilitó!` final.
5. **Solo TRE ES 3.1** (esta ROM): la dirección `0x02000738` y el valor `0x08057459` son de esta ROM; en otra hay que repetir la búsqueda (`exploracion/e02`, `e11`).
6. **Tipos de mensaje no probados**: clima, terreno, estados distintos de la parálisis, objetos (el conductor no los admite), megaevolución, dobles. Sí probados: movimiento, eficacia (3 tipos), crítico, fallo, parálisis, golpes múltiples, KO, relevos, habilidad (Intimidación), experiencia.
7. Códigos no vistos en el búfer: `FA`, `FB` en medio de un texto y `FC` salvo `06`. `FC 07/09` sin argumentos es una suposición. Un `FC` desconocido queda como `{fc:xx}` y `desconocidos()` lo informa (en las pruebas: ninguno).
8. Mensajes de más de 256 bytes se ignorarían (el mayor visto mide 56).
9. La comprobación en pantalla es visual y manual (H6, no OCR).

## 6. Peticiones al coordinador

1. **(H1, la más importante)** Fijar la hora del emulador al crearlo, en el conductor o en `Engine.create`, o decidir otra solución. Mientras no se haga, `replay` de un log
   solo es reproducible dentro del mismo proceso y cualquier prueba de otras instancias que compare resultados entre procesos puede ser inestable. Mi solución, probada, está en `tests/helpers.js::crearReproducible` (envuelve `RomBattle.create` con `Date` fijo).
2. Si interesa capturar la introducción del combate: partir los pasos largos de `start()` (`step(0, 300+idleFrames)` y `press(A,4,700)`) en trozos de ≤ 16 frames.
   Es equivalente para el emulador (dividir `run` no cambia el estado: H5), pero eso es editar `driver.js`.
3. Decidir si `apply()` debe devolver `messages` en su resultado: lo dejé solo en `battle.messages` para no cambiar el resultado que ya consumen otras partes.
4. Mirar las hojas `capturas/hoja_*.png` (un minuto): es la única comprobación visual y la he hecho yo.
5. Si se guardan logs para repetir combates, valorar guardar también los mensajes (`attachTextLog` los entrega por apply con su frame).

## 7. Cómo reproducir

```
TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/kit/simulador-tre/ node entregas/E1_texto/tests/test_text.js        # ~46 s
TRE_ROM=... TRE_SIM=... node entregas/E1_texto/tests/capturas_pantalla.js                                            # regenera capturas/
TRE_ROM=... node entregas/E1_texto/exploracion/e05_determinismo.js 3                                                 # H1 (repetir en procesos distintos)
```
`TRE_SIM` es opcional (por defecto `kit/simulador-tre/`). La ROM no se incluye.
